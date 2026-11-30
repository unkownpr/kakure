#![forbid(unsafe_code)]
//! Ölçüm iskeleti (ürün değil). Modlar:
//!  --fake-upstream PORT | --proxy PORT UPSTREAM_PORT [passthrough] | --bench-client PORT SIZE N WARM FILE
//!  --bench-scan FILE ITERS | --bench-vault FILE ITERS
mod scan;
#[cfg(test)]
mod tests;

use bytes::Bytes;
use http_body_util::{BodyExt, Full};
use hyper::{body::{Body, Frame, Incoming}, service::service_fn, Request, Response};
use hyper_util::rt::TokioIo;
use scan::{Restorer, Scanner, Vault};
use std::{cell::RefCell, convert::Infallible, hint::black_box, pin::Pin, rc::Rc, task::{ready, Context, Poll}, time::Instant};
use tokio::{io::{AsyncRead, AsyncWrite}, net::{TcpListener, TcpStream}};

type E = Box<dyn std::error::Error + Send + Sync>;
type Sender = hyper::client::conn::http1::SendRequest<Full<Bytes>>;
type Pool = Rc<RefCell<Vec<Sender>>>;

/// Sahte upstream gövdesi: veriyi `chunk` baytlık parçalar halinde verir (SSE akışının vekili).
struct Chunks { data: Bytes, pos: usize }
impl Body for Chunks {
    type Data = Bytes;
    type Error = Infallible;
    fn poll_frame(mut self: Pin<&mut Self>, _: &mut Context<'_>) -> Poll<Option<Result<Frame<Bytes>, Infallible>>> {
        let s = &mut *self;
        if s.pos >= s.data.len() { return Poll::Ready(None) }
        let e = (s.pos + 4096).min(s.data.len());
        let f = s.data.slice(s.pos..e);
        s.pos = e;
        Poll::Ready(Some(Ok(Frame::data(f))))
    }
}

/// Yanıt akışında restore uygular (carry ile).
struct RestoreBody { inner: Incoming, rs: Restorer, vault: Rc<RefCell<Vault>>, done: bool, pt: bool }
impl Body for RestoreBody {
    type Data = Bytes;
    type Error = hyper::Error;
    fn poll_frame(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Option<Result<Frame<Bytes>, hyper::Error>>> {
        let s = &mut *self;
        loop {
            let mut out = Vec::new();
            match ready!(Pin::new(&mut s.inner).poll_frame(cx)) {
                Some(Ok(f)) => match f.into_data() {
                    Ok(d) if s.pt => return Poll::Ready(Some(Ok(Frame::data(d)))), // passthrough: tanı ölçümü
                    Ok(d) => s.rs.push(&s.vault.borrow(), &d, &mut out),
                    Err(f) => return Poll::Ready(Some(Ok(f))),
                },
                Some(Err(e)) => return Poll::Ready(Some(Err(e))),
                None if s.done => return Poll::Ready(None),
                None => { s.done = true; s.rs.finish(&mut out) }
            }
            if !out.is_empty() { return Poll::Ready(Some(Ok(Frame::data(out.into())))) }
            if s.done { return Poll::Ready(None) }
        }
    }
}

async fn serve<F, Fut, B>(port: u16, f: F) -> std::io::Result<()>
where F: Fn(Request<Incoming>) -> Fut + Clone + 'static, Fut: std::future::Future<Output = Result<Response<B>, E>> + 'static,
      B: Body<Data = Bytes> + 'static, B::Error: Into<E> {
    let l = TcpListener::bind(("127.0.0.1", port)).await?;
    loop {
        let (s, _) = l.accept().await?;
        s.set_nodelay(true)?;
        let f = f.clone();
        tokio::task::spawn_local(async move {
            let _ = hyper::server::conn::http1::Builder::new().serve_connection(TokioIo::new(s), service_fn(f)).await;
        });
    }
}

async fn start<S: AsyncRead + AsyncWrite + Unpin + Send + 'static>(s: S) -> Result<Sender, E> {
    let (tx, conn) = hyper::client::conn::http1::handshake(TokioIo::new(s)).await?;
    tokio::task::spawn_local(async { let _ = conn.await; });
    Ok(tx)
}
async fn connect(port: u16) -> Result<Sender, E> {
    let tcp = TcpStream::connect(("127.0.0.1", port)).await?;
    tcp.set_nodelay(true)?;
    start(tcp).await
}

async fn handle(req: Request<Incoming>, up: u16, v: Rc<RefCell<Vault>>, pool: Pool, pt: bool) -> Result<Response<RestoreBody>, E> {
    let (parts, body) = req.into_parts();
    let raw = body.collect().await?.to_bytes();
    let red = if pt { raw.to_vec() } else { v.borrow_mut().redact(&raw) }; // tamponla + maskele (pt: tanı için maskesiz)
    let uri = parts.uri.path_and_query().map_or("/", |p| p.as_str()).to_string();
    let req = Request::builder().method(parts.method).uri(uri).header("host", "127.0.0.1").body(Full::new(Bytes::from(red)))?;
    let mut tx = loop {
        let c = pool.borrow_mut().pop();
        match c {
            Some(mut s) => if s.ready().await.is_ok() { break s },
            None => break connect(up).await?,
        }
    };
    let resp = tx.send_request(req).await?;
    pool.borrow_mut().push(tx); // keep-alive havuzu; bir sonraki istek ready() ile gövdenin bitmesini bekler
    let (mut p, inc) = resp.into_parts();
    p.headers.remove("content-length");
    p.headers.remove("transfer-encoding");
    Ok(Response::from_parts(p, RestoreBody { inner: inc, rs: Restorer::default(), vault: v, done: false, pt }))
}

#[cfg(feature = "tls")]
fn tls_config() -> std::sync::Arc<rustls::ClientConfig> {
    let mut roots = rustls::RootCertStore::empty();
    roots.extend(webpki_roots::TLS_SERVER_ROOTS.iter().cloned());
    let p = std::sync::Arc::new(rustls::crypto::ring::default_provider());
    std::sync::Arc::new(rustls::ClientConfig::builder_with_provider(p).with_safe_default_protocol_versions().unwrap().with_root_certificates(roots).with_no_client_auth())
}
/// Gerçek el sıkışma yolu: derlenir/linklenir, spike'ta ÇALIŞTIRILMAZ (upstream TLS bağlı değil).
#[cfg(feature = "tls")]
#[inline(never)]
async fn tls_probe(c: tokio_rustls::TlsConnector, tcp: TcpStream) -> std::io::Result<()> {
    use tokio::io::AsyncWriteExt;
    let mut s = c.connect(rustls::pki_types::ServerName::try_from("localhost").unwrap(), tcp).await?;
    s.write_all(b"x").await
}

fn pct(v: &[f64], q: f64) -> f64 { v[((q * v.len() as f64).ceil() as usize).clamp(1, v.len()) - 1] }

async fn bench_client(port: u16, size: usize, n: usize, warm: usize, file: &str) -> Result<(), E> {
    let data = std::fs::read(file)?;
    let body = Bytes::from(data.iter().cycle().take(size).copied().collect::<Vec<u8>>());
    let mut tx = connect(port).await?;
    let (mut tot, mut first) = (vec![], vec![]);
    for i in 0..warm + n {
        let req = Request::post("/v1/x").header("host", "x").body(Full::new(body.clone()))?;
        let t0 = Instant::now();
        let mut b = tx.send_request(req).await?.into_body();
        let (mut got, mut f1) = (Vec::with_capacity(size), None);
        while let Some(f) = b.frame().await {
            if let Ok(d) = f?.into_data() {
                f1.get_or_insert_with(|| t0.elapsed());
                got.extend_from_slice(&d);
            }
        }
        let t = t0.elapsed();
        assert!(got == body, "echo uyuşmazlığı (restore(redact(x)) != x)");
        if i >= warm { tot.push(t.as_secs_f64() * 1e3); first.push(f1.unwrap().as_secs_f64() * 1e3) }
    }
    tot.sort_by(f64::total_cmp);
    first.sort_by(f64::total_cmp);
    println!("LAT size={size} n={n} p50_total_ms={:.4} p99_total_ms={:.4} p50_first_ms={:.4} p99_first_ms={:.4}", pct(&tot, 0.5), pct(&tot, 0.99), pct(&first, 0.5), pct(&first, 0.99));
    Ok(())
}

/// ≥5 tekrar × `iters` yineleme; ısınma 10 yineleme. Her tekrar bir MB/s ve ms/100KB örneği.
fn run(label: &str, op: &str, bytes: usize, iters: usize, mut f: impl FnMut()) {
    (0..10).for_each(|_| f());
    let mut mbps: Vec<f64> = (0..5).map(|_| {
        let t = Instant::now();
        (0..iters).for_each(|_| f());
        bytes as f64 * iters as f64 / 1e6 / t.elapsed().as_secs_f64()
    }).collect();
    mbps.sort_by(f64::total_cmp);
    let ms = |m: f64| 102400.0 / (m * 1e6) * 1e3;
    println!("RESULT input={label} op={op} iters={iters} reps=5 MBps_med={:.1} min={:.1} max={:.1} ms100KB_med={:.4} min={:.4} max={:.4}",
        mbps[2], mbps[0], mbps[4], ms(mbps[2]), ms(mbps[4]), ms(mbps[0]));
}
fn docs_of<'a>(raw: &'a [u8], file: &str) -> Vec<&'a [u8]> { if file.ends_with(".bin") { raw.split(|&b| b == 0).collect() } else { vec![raw] } }

fn bench_scan(file: &str, iters: usize) {
    let raw = std::fs::read(file).unwrap();
    let docs = docs_of(&raw, file);
    let total: usize = docs.iter().map(|d| d.len()).sum();
    let (sc, mut v, mut sp) = (Scanner::new(), Vault::new(), vec![]);
    run(file, "scan_only", total, iters, || docs.iter().for_each(|d| { sp.clear(); sc.spans(d, &mut sp); black_box(sp.len()); }));
    run(file, "redact_cold_vault", total, iters, || docs.iter().for_each(|d| { v.clear(); black_box(v.redact(d)); }));
}

/// M5: 1024 değerli dolu vault ile geçiş B maliyeti (tek belge girdisi).
fn bench_vault(file: &str, iters: usize) {
    let raw = std::fs::read(file).unwrap();
    let mut v = Vault::new();
    run(file, "redact_empty_vault", raw.len(), iters, || { black_box(v.redact(&raw)); });
    v.clear(); // dolu vault: ilk 1024 giriş sentetik secret olsun
    let (mut x, mut fill) = (12345u64, String::new());
    for _ in 0..1024 {
        fill.push_str("ghp_");
        for _ in 0..36 { x = x.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); fill.push(b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"[(x >> 33) as usize % 62] as char) }
        fill.push(' ');
    }
    v.redact(fill.as_bytes());
    println!("INFO vault_entries={} (hedef 1024 + girdiden gelen FP'ler)", v.len());
    v.rebuild();
    run(file, "redact_full_vault_prebuilt_ac", raw.len(), iters, || { black_box(v.redact(&raw)); });
    run(file, "redact_full_vault_rebuild_ac", raw.len(), iters, || { v.rebuild(); black_box(v.redact(&raw)); });
    let t = Instant::now();
    (0..iters).for_each(|_| v.rebuild());
    println!("RESULT input={file} op=ac_rebuild_only iters={iters} ms_per_rebuild={:.4}", t.elapsed().as_secs_f64() * 1e3 / iters as f64);
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let n = |i: usize| a[i].parse::<usize>().unwrap();
    let rt = tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap();
    let local = tokio::task::LocalSet::new();
    match a.get(1).map(String::as_str) {
        Some("--fake-upstream") => local.block_on(&rt, serve(n(2) as u16, |req: Request<Incoming>| async move {
            let data = req.into_body().collect().await?.to_bytes();
            Ok::<_, E>(Response::builder().header("content-type", "text/event-stream").body(Chunks { data, pos: 0 })?)
        })).unwrap(),
        Some("--proxy") => local.block_on(&rt, async {
            #[cfg(feature = "tls")]
            {
                let c = tokio_rustls::TlsConnector::from(black_box(tls_config()));
                if black_box(false) { let _ = tls_probe(c, connect_raw().await).await; }
            }
            let (up, v, pool, pt) = (n(3) as u16, Rc::new(RefCell::new(Vault::new())), Pool::default(), a.get(4).is_some_and(|x| x == "passthrough"));
            serve(n(2) as u16, move |req| handle(req, up, v.clone(), pool.clone(), pt)).await
        }).unwrap(),
        Some("--bench-client") => local.block_on(&rt, bench_client(n(2) as u16, n(3), n(4), n(5), &a[6])).unwrap(),
        Some("--bench-scan") => bench_scan(&a[2], n(3)),
        Some("--bench-vault") => bench_vault(&a[2], n(3)),
        _ => { eprintln!("kullanım: bkz. dosya başlığı"); std::process::exit(2) }
    }
}
#[cfg(feature = "tls")]
async fn connect_raw() -> TcpStream { TcpStream::connect("127.0.0.1:1").await.unwrap() }
