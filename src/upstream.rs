// SPDX-License-Identifier: Apache-2.0
//! Upstream h1 istemcisi: rustls(ring) + webpki-roots (+ ortamdan ek CA), keep-alive havuzu, yonlendirme takibi yok.
//! Duz HTTP yalniz loopback hedefte (test); baska her hedef https. Havuzda timer yok: bosta kalma suresi pop/push aninda kontrol edilir.
use bytes::Bytes;
use http_body_util::Full;
use hyper::{body::Incoming, client::conn::http1, header::HeaderMap, Method, Request, Response, Uri};
use hyper_util::rt::TokioIo;
use rustls::pki_types::{pem::PemObject, CertificateDer, ServerName};
use std::{cell::RefCell, net::IpAddr, sync::Arc, time::{Duration, Instant}};
use tokio::net::TcpStream;
use tokio_rustls::TlsConnector;

const POOL_MAX: usize = 8;
const IDLE: Duration = Duration::from_secs(60);

type Sender = http1::SendRequest<Full<Bytes>>;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum UpError {
    /// TCP/TLS baglantisi kurulamadi ya da kopti.
    Connect,
    Timeout,
    /// Upstream protokol hatasi.
    Proto,
}

#[derive(Clone, Debug)]
pub struct Target {
    pub tls: bool,
    pub host: String,
    pub port: u16,
    /// Baslangic ve sondaki `/` olmadan (bos olabilir): upstream yoluna eklenir.
    pub base_path: String,
}

fn loopback(h: &str) -> bool {
    h.eq_ignore_ascii_case("localhost") || h.trim_matches(['[', ']']).parse::<IpAddr>().is_ok_and(|a| a.is_loopback())
}

impl Target {
    pub fn anthropic() -> Self {
        Self { tls: true, host: "api.anthropic.com".into(), port: 443, base_path: String::new() }
    }
    /// `https://host[:port][/yol]`; `http://` yalniz loopback. Kullanici bilgisi, sorgu ve parca reddedilir.
    pub fn parse(url: &str) -> Result<Self, &'static str> {
        let (tls, rest) = match (url.strip_prefix("https://"), url.strip_prefix("http://")) {
            (Some(r), _) => (true, r),
            (_, Some(r)) => (false, r),
            _ => return Err("upstream URL https:// (ya da loopback icin http://) ile baslamali"),
        };
        let (auth, path) = rest.find('/').map_or((rest, ""), |i| (&rest[..i], &rest[i..]));
        if auth.is_empty() || auth.contains('@') || path.contains(['?', '#']) {
            return Err("upstream URL gecersiz (kullanici bilgisi/sorgu/parca yok)");
        }
        let (host, port) = match auth.rfind(':').filter(|&i| !auth.ends_with(']') && i > 0) {
            Some(i) => (&auth[..i], auth[i + 1..].parse::<u16>().map_err(|_| "upstream portu gecersiz")?),
            None => (auth, if tls { 443 } else { 80 }),
        };
        let host = host.trim_matches(['[', ']']);
        if !tls && !loopback(host) {
            return Err("duz http upstream yalniz loopback hedefte izinli");
        }
        Ok(Self { tls, host: host.into(), port, base_path: path.trim_end_matches('/').into() })
    }
    /// `Host:` degeri (varsayilan port yazilmaz).
    pub fn host_header(&self) -> String {
        let h = if self.host.contains(':') { format!("[{}]", self.host) } else { self.host.clone() };
        if self.port == if self.tls { 443 } else { 80 } {
            h
        } else {
            format!("{h}:{}", self.port)
        }
    }
}

/// `NODE_EXTRA_CA_CERTS` / `SSL_CERT_FILE` yollari (set olanlar). Mozilla koklerine EKLENIR (SPEC §6).
pub fn extra_ca_paths() -> Vec<String> {
    ["NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE"].iter().filter_map(|k| std::env::var(k).ok()).filter(|v| !v.is_empty()).collect()
}

/// `extra`: PEM baytlari. Okunamayan/gecersiz sertifikalar atlanir (sayilari doner).
pub fn tls_connector(extra: &[Vec<u8>]) -> (TlsConnector, usize) {
    let mut roots = rustls::RootCertStore::empty();
    roots.extend(webpki_roots::TLS_SERVER_ROOTS.iter().cloned());
    let mut bad = 0;
    for pem in extra {
        for c in CertificateDer::pem_slice_iter(pem) {
            if c.map_err(drop).and_then(|c| roots.add(c).map_err(drop)).is_err() {
                bad += 1;
            }
        }
    }
    let p = Arc::new(rustls::crypto::ring::default_provider());
    let mut cfg = rustls::ClientConfig::builder_with_provider(p)
        .with_safe_default_protocol_versions()
        .expect("rustls surumleri")
        .with_root_certificates(roots)
        .with_no_client_auth();
    cfg.alpn_protocols = vec![b"http/1.1".to_vec()];
    (TlsConnector::from(Arc::new(cfg)), bad)
}

pub struct Client {
    pub target: Target,
    tls: Option<TlsConnector>,
    pool: RefCell<Vec<(Sender, Instant)>>,
    connect_timeout: Duration,
    header_timeout: Duration,
}

impl Client {
    /// `tls`: https hedefte zorunlu (`tls_connector`), loopback http'de yok sayilir.
    pub fn new(target: Target, tls: Option<TlsConnector>, connect_timeout: Duration, header_timeout: Duration) -> Self {
        let tls = if target.tls { Some(tls.unwrap_or_else(|| tls_connector(&[]).0)) } else { None };
        Self { target, tls, pool: RefCell::new(Vec::new()), connect_timeout, header_timeout }
    }

    fn take(&self) -> Option<Sender> {
        let mut p = self.pool.borrow_mut();
        p.retain(|(s, t)| !s.is_closed() && !(s.is_ready() && t.elapsed() > IDLE));
        let i = p.iter().rposition(|(s, _)| s.is_ready())?;
        Some(p.swap_remove(i).0)
    }
    fn put(&self, s: Sender) {
        let mut p = self.pool.borrow_mut();
        if p.len() >= POOL_MAX {
            p.remove(0);
        }
        p.push((s, Instant::now()));
    }

    async fn connect(&self) -> Result<Sender, UpError> {
        let t = &self.target;
        let fut = async {
            let tcp = TcpStream::connect((t.host.as_str(), t.port)).await.map_err(|_| UpError::Connect)?;
            let _ = tcp.set_nodelay(true);
            match &self.tls {
                Some(c) => {
                    let name = ServerName::try_from(t.host.clone()).map_err(|_| UpError::Connect)?;
                    let s = c.connect(name, tcp).await.map_err(|_| UpError::Connect)?;
                    handshake(TokioIo::new(s)).await
                }
                None => handshake(TokioIo::new(tcp)).await,
            }
        };
        tokio::time::timeout(self.connect_timeout, fut).await.map_err(|_| UpError::Timeout)?
    }

    async fn attempt(&self, tx: &mut Sender, m: &Method, uri: &Uri, h: &HeaderMap, body: &Bytes) -> Result<Response<Incoming>, Fail> {
        tx.ready().await.map_err(Fail::Hyper)?;
        let mut r = Request::new(Full::new(body.clone()));
        *r.method_mut() = m.clone();
        *r.uri_mut() = uri.clone();
        *r.headers_mut() = h.clone();
        match tokio::time::timeout(self.header_timeout, tx.send_request(r)).await {
            Ok(x) => x.map_err(Fail::Hyper),
            Err(_) => Err(Fail::Timeout),
        }
    }

    /// Istegi gonderir; yanit basliklari gelince doner (govde akar). Havuzdan gelen bayat baglantida bir kez yeniden dener.
    pub async fn send(&self, m: &Method, uri: &Uri, h: &HeaderMap, body: &Bytes) -> Result<Response<Incoming>, UpError> {
        if let Some(mut tx) = self.take() {
            match self.attempt(&mut tx, m, uri, h, body).await {
                Ok(r) => {
                    self.put(tx);
                    return Ok(r);
                }
                Err(Fail::Hyper(e)) if e.is_canceled() || e.is_incomplete_message() || e.is_closed() => {} // bayat baglanti: yenisiyle dene
                Err(f) => return Err(f.into()),
            }
        }
        let mut tx = self.connect().await?;
        let r = self.attempt(&mut tx, m, uri, h, body).await?;
        self.put(tx);
        Ok(r)
    }
}

enum Fail {
    Hyper(hyper::Error),
    Timeout,
}
impl From<Fail> for UpError {
    fn from(f: Fail) -> Self {
        match f {
            Fail::Timeout => UpError::Timeout,
            Fail::Hyper(e) if e.is_closed() || e.is_canceled() || e.is_incomplete_message() => UpError::Connect,
            Fail::Hyper(_) => UpError::Proto,
        }
    }
}

async fn handshake<T: hyper::rt::Read + hyper::rt::Write + Unpin + 'static>(io: T) -> Result<Sender, UpError> {
    let (tx, conn) = http1::handshake(io).await.map_err(|_| UpError::Connect)?;
    tokio::task::spawn_local(async move {
        let _ = conn.await;
    });
    Ok(tx)
}

