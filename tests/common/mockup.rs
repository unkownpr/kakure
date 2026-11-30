// SPDX-License-Identifier: Apache-2.0
//! Surec-ici sahte Anthropic upstream (SSE ve non-stream; istegi/ham baytlari kaydeder), engelleyen std istemcisi ve vekil baslaticilari.
//! Yalniz 127.0.0.1 rastgele portlar. Gercek API ve gercek kimlik bilgisi yok.
#![allow(dead_code)]
use std::{
    io::{Read, Write},
    net::{TcpListener, TcpStream},
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};

#[derive(Clone, Debug)]
pub struct Req {
    pub method: String,
    pub path: String,
    pub headers: Vec<(String, String)>,
    pub body: Vec<u8>,
    /// Basliklar + govde: sokete gelen ham baytlar.
    pub raw: Vec<u8>,
}
impl Req {
    pub fn header(&self, k: &str) -> Option<&str> {
        self.headers.iter().find(|(n, _)| n.eq_ignore_ascii_case(k)).map(|(_, v)| v.as_str())
    }
}

pub enum Reply {
    /// Tek parca: durum, basliklar, govde.
    Json(u16, Vec<(&'static str, String)>, Vec<u8>),
    /// `text/event-stream`, chunked; her eleman ayri HTTP chunk'i (+ arada `pause` ms).
    Sse(Vec<Vec<u8>>, u64),
    /// Okur, hic yanit vermez (acik birakir).
    Hang,
    /// Okur, yanitsiz kapatir.
    Close,
}

pub struct Mock {
    pub port: u16,
    /// Kabul edilen TCP baglanti sayisi.
    pub conns: Arc<std::sync::atomic::AtomicUsize>,
    pub reqs: Arc<Mutex<Vec<Req>>>,
    /// Tum baglantilardan gelen HER bayt (kismi okumalar dahil).
    pub raw_all: Arc<Mutex<Vec<u8>>>,
}
impl Mock {
    pub fn start(h: impl Fn(&Req) -> Reply + Send + Sync + 'static) -> Mock {
        Self::start_inner(h, false)
    }
    /// TLS (HTTP/1.1) sahte upstream; sertifika `CA_PEM` ile imzali, SAN: localhost + 127.0.0.1.
    pub fn start_tls(h: impl Fn(&Req) -> Reply + Send + Sync + 'static) -> Mock {
        Self::start_inner(h, true)
    }
    fn start_inner(h: impl Fn(&Req) -> Reply + Send + Sync + 'static, tls: bool) -> Mock {
        let l = TcpListener::bind("127.0.0.1:0").unwrap();
        let port = l.local_addr().unwrap().port();
        let (reqs, raw_all, h) = (Arc::new(Mutex::new(Vec::new())), Arc::new(Mutex::new(Vec::new())), Arc::new(h));
        let (r2, a2, c2) = (reqs.clone(), raw_all.clone(), Arc::new(std::sync::atomic::AtomicUsize::new(0)));
        let conns = c2.clone();
        let scfg = tls.then(server_config);
        std::thread::spawn(move || {
            for s in l.incoming().flatten() {
                c2.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
                let (r, a, h) = (r2.clone(), a2.clone(), h.clone());
                let _ = s.set_nodelay(true);
                let cfg = scfg.clone();
                std::thread::spawn(move || match cfg {
                    Some(c) => conn(rustls::StreamOwned::new(rustls::ServerConnection::new(c).unwrap(), s), r, a, h),
                    None => conn(s, r, a, h),
                });
            }
        });
        Mock { port, conns, reqs, raw_all }
    }
    pub fn count(&self) -> usize {
        self.reqs.lock().unwrap().len()
    }
    pub fn last(&self) -> Req {
        self.reqs.lock().unwrap().last().cloned().expect("upstream istek almadi")
    }
    pub fn raw(&self) -> Vec<u8> {
        self.raw_all.lock().unwrap().clone()
    }
    pub fn url(&self) -> String {
        format!("http://127.0.0.1:{}", self.port)
    }
}

/// Kayit tavani: olcum testleri milyonlarca bayt akitir; kayit bu esikten sonra durur (e2e testleri cok altinda kalir).
const REC_CAP: usize = 64 << 20;

fn conn<S: Read + Write>(mut s: S, reqs: Arc<Mutex<Vec<Req>>>, all: Arc<Mutex<Vec<u8>>>, h: Arc<impl Fn(&Req) -> Reply>) {
    let mut buf: Vec<u8> = Vec::new();
    let mut tmp = vec![0u8; 64 << 10];
    loop {
        // baslik sonu
        let he = loop {
            if let Some(p) = buf.windows(4).position(|w| w == b"\r\n\r\n") {
                break p + 4;
            }
            match s.read(&mut tmp) {
                Ok(0) | Err(_) => return,
                Ok(n) => {
                    {
                        let mut a = all.lock().unwrap();
                        if a.len() < REC_CAP {
                            a.extend_from_slice(&tmp[..n]);
                        }
                    }
                    buf.extend_from_slice(&tmp[..n]);
                }
            }
        };
        let head = String::from_utf8_lossy(&buf[..he]).into_owned();
        let mut lines = head.split("\r\n");
        let mut rl = lines.next().unwrap().split(' ');
        let (method, path) = (rl.next().unwrap().to_string(), rl.next().unwrap_or("").to_string());
        let headers: Vec<(String, String)> = lines.filter(|l| !l.is_empty()).filter_map(|l| l.split_once(':')).map(|(k, v)| (k.trim().to_string(), v.trim().to_string())).collect();
        let cl: usize = headers.iter().find(|(k, _)| k.eq_ignore_ascii_case("content-length")).and_then(|(_, v)| v.parse().ok()).unwrap_or(0);
        while buf.len() < he + cl {
            match s.read(&mut tmp) {
                Ok(0) | Err(_) => return,
                Ok(n) => {
                    {
                        let mut a = all.lock().unwrap();
                        if a.len() < REC_CAP {
                            a.extend_from_slice(&tmp[..n]);
                        }
                    }
                    buf.extend_from_slice(&tmp[..n]);
                }
            }
        }
        let req = Req { method, path, headers, body: buf[he..he + cl].to_vec(), raw: buf[..he + cl].to_vec() };
        buf.drain(..he + cl);
        if all.lock().unwrap().len() < REC_CAP {
            reqs.lock().unwrap().push(req.clone());
        }
        let head_only = req.method == "HEAD";
        match h(&req) {
            Reply::Json(st, hd, body) => {
                let mut o = format!("HTTP/1.1 {st} X\r\ncontent-length: {}\r\n", body.len()).into_bytes();
                for (k, v) in hd {
                    o.extend_from_slice(format!("{k}: {v}\r\n").as_bytes());
                }
                o.extend_from_slice(b"\r\n");
                if !head_only {
                    o.extend_from_slice(&body);
                }
                if s.write_all(&o).is_err() {
                    return;
                }
            }
            Reply::Sse(chunks, pause) => {
                if s.write_all(b"HTTP/1.1 200 OK\r\ncontent-type: text/event-stream\r\ncache-control: no-cache\r\ntransfer-encoding: chunked\r\n\r\n").is_err() {
                    return;
                }
                for c in chunks.iter().filter(|c| !c.is_empty()) {
                    let mut o = format!("{:x}\r\n", c.len()).into_bytes();
                    o.extend_from_slice(c);
                    o.extend_from_slice(b"\r\n");
                    if s.write_all(&o).is_err() {
                        return;
                    }
                    if pause > 0 {
                        std::thread::sleep(Duration::from_millis(pause));
                    }
                }
                if s.write_all(b"0\r\n\r\n").is_err() {
                    return;
                }
            }
            Reply::Hang => loop {
                std::thread::sleep(Duration::from_secs(3600));
            },
            Reply::Close => return,
        }
    }
}

/// `data` parcalarini `n` baytlik dilimlere boler (SSE byte-bolme testleri).
pub fn split_n(data: &[u8], n: usize) -> Vec<Vec<u8>> {
    data.chunks(n.max(1)).map(|c| c.to_vec()).collect()
}

/// SSE event'i: `event: <ty>\ndata: <json>\n\n`.
pub fn ev(ty: &str, json: &str) -> Vec<u8> {
    format!("event: {ty}\ndata: {json}\n\n").into_bytes()
}

pub struct Resp {
    pub status: u16,
    pub headers: Vec<(String, String)>,
    pub body: Vec<u8>,
    /// Istek gonderiminden ilk govde baytina.
    pub ttfb: Duration,
    pub total: Duration,
    /// Sunucu baglantiyi kapatti (EOF goruldu).
    pub closed: bool,
}
impl Resp {
    pub fn header(&self, k: &str) -> Option<&str> {
        self.headers.iter().find(|(n, _)| n.eq_ignore_ascii_case(k)).map(|(_, v)| v.as_str())
    }
    pub fn text(&self) -> String {
        String::from_utf8_lossy(&self.body).into_owned()
    }
}

pub struct Client {
    pub s: TcpStream,
    pub port: u16,
    buf: Vec<u8>,
}
impl Client {
    pub fn connect(port: u16) -> Client {
        let s = TcpStream::connect(("127.0.0.1", port)).unwrap();
        s.set_nodelay(true).unwrap();
        s.set_read_timeout(Some(Duration::from_secs(60))).unwrap();
        Client { s, port, buf: Vec::new() }
    }
    /// `Host` verilmezse `127.0.0.1:<port>` eklenir; `Content-Length` otomatik.
    pub fn request(&mut self, method: &str, path: &str, headers: &[(&str, &str)], body: &[u8]) -> Resp {
        let mut o = format!("{method} {path} HTTP/1.1\r\n");
        if !headers.iter().any(|(k, _)| k.eq_ignore_ascii_case("host")) {
            o += &format!("host: 127.0.0.1:{}\r\n", self.port);
        }
        for (k, v) in headers {
            o += &format!("{k}: {v}\r\n");
        }
        if !body.is_empty() || method == "POST" {
            o += &format!("content-length: {}\r\n", body.len());
        }
        o += "\r\n";
        let mut b = o.into_bytes();
        b.extend_from_slice(body);
        self.raw(&b, method == "HEAD")
    }
    pub fn raw(&mut self, bytes: &[u8], head: bool) -> Resp {
        let t0 = Instant::now();
        let _ = self.s.write_all(bytes);
        self.read_resp(t0, head)
    }
    pub fn read_resp(&mut self, t0: Instant, head_only: bool) -> Resp {
        let mut tmp = vec![0u8; 64 << 10];
        let mut closed = false;
        let mut fill = |me: &mut Client| -> bool {
            match me.s.read(&mut tmp) {
                Ok(0) | Err(_) => {
                    closed = true;
                    false
                }
                Ok(n) => {
                    me.buf.extend_from_slice(&tmp[..n]);
                    true
                }
            }
        };
        let he = loop {
            if let Some(p) = self.buf.windows(4).position(|w| w == b"\r\n\r\n") {
                break p + 4;
            }
            if !fill(self) {
                return Resp { status: 0, headers: vec![], body: vec![], ttfb: t0.elapsed(), total: t0.elapsed(), closed: true };
            }
        };
        let head = String::from_utf8_lossy(&self.buf[..he]).into_owned();
        let mut lines = head.split("\r\n");
        let status: u16 = lines.next().unwrap().split(' ').nth(1).unwrap().parse().unwrap();
        let headers: Vec<(String, String)> = lines.filter(|l| !l.is_empty()).filter_map(|l| l.split_once(':')).map(|(k, v)| (k.trim().to_string(), v.trim().to_string())).collect();
        self.buf.drain(..he);
        let get = |k: &str| headers.iter().find(|(n, _)| n.eq_ignore_ascii_case(k)).map(|(_, v)| v.clone());
        let mut body = Vec::new();
        let mut ttfb = None;
        let mark = |b: &Vec<u8>, t: &mut Option<Duration>| {
            if !b.is_empty() && t.is_none() {
                *t = Some(t0.elapsed());
            }
        };
        if head_only || status == 204 || status == 304 {
        } else if get("transfer-encoding").is_some_and(|v| v.eq_ignore_ascii_case("chunked")) {
            loop {
                let le = loop {
                    if let Some(p) = self.buf.windows(2).position(|w| w == b"\r\n") {
                        break Some(p);
                    }
                    if !fill(self) {
                        break None;
                    }
                };
                let Some(le) = le else { break };
                let n = usize::from_str_radix(std::str::from_utf8(&self.buf[..le]).unwrap().split(';').next().unwrap().trim(), 16).unwrap();
                self.buf.drain(..le + 2);
                if n == 0 {
                    while !self.buf.windows(2).any(|w| w == b"\r\n") && fill(self) {}
                    self.buf.drain(..2.min(self.buf.len()));
                    break;
                }
                while self.buf.len() < n + 2 {
                    if !fill(self) {
                        break;
                    }
                }
                let take = n.min(self.buf.len());
                body.extend_from_slice(&self.buf[..take]);
                mark(&body, &mut ttfb);
                self.buf.drain(..(n + 2).min(self.buf.len()));
            }
        } else if let Some(cl) = get("content-length").and_then(|v| v.parse::<usize>().ok()) {
            while self.buf.len() < cl {
                if !fill(self) {
                    break;
                }
                if !self.buf.is_empty() && ttfb.is_none() {
                    ttfb = Some(t0.elapsed());
                }
            }
            let take = cl.min(self.buf.len());
            body.extend_from_slice(&self.buf[..take]);
            self.buf.drain(..take);
            mark(&body, &mut ttfb);
        } else {
            while fill(self) {}
            body = std::mem::take(&mut self.buf);
            mark(&body, &mut ttfb);
        }
        let total = t0.elapsed();
        Resp { status, headers, body, ttfb: ttfb.unwrap_or(total), total, closed }
    }
}

/// Vekili (kutuphane) ayri is parcacigi + current-thread runtime'da baslatir. Doner: (port, token).
pub fn start_proxy(upstream_url: &str, cfg: kakure::proxy::Config) -> (u16, String) {
    start_proxy_with(upstream_url, cfg, None)
}
pub fn start_proxy_with(upstream_url: &str, cfg: kakure::proxy::Config, extra_ca: Option<Vec<u8>>) -> (u16, String) {
    let (tx, rx) = std::sync::mpsc::channel();
    let url = upstream_url.to_string();
    std::thread::spawn(move || {
        let rt = tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap();
        let local = tokio::task::LocalSet::new();
        local.block_on(&rt, async move {
            let l = kakure::listener::Listener::bind().await.unwrap();
            let target = kakure::upstream::Target::parse(&url).unwrap();
            let tls = target.tls.then(|| kakure::upstream::tls_connector(&extra_ca.into_iter().collect::<Vec<_>>()).0);
            let st = kakure::proxy::State::new(cfg, l.port, l.token.clone(), target, tls, kakure::report::Report::new(None)).unwrap();
            tx.send((l.port, l.token.clone())).unwrap();
            l.serve(st).await;
        });
    });
    rx.recv().unwrap()
}

pub fn cfg() -> kakure::proxy::Config {
    kakure::proxy::Config::default()
}

fn server_config() -> Arc<rustls::ServerConfig> {
    use rustls::pki_types::{pem::PemObject, CertificateDer, PrivateKeyDer};
    let certs: Vec<CertificateDer<'static>> = CertificateDer::pem_slice_iter(LEAF_PEM.as_bytes()).map(|c| c.unwrap()).collect();
    let key = PrivateKeyDer::from_pem_slice(LEAF_KEY.as_bytes()).unwrap();
    let p = Arc::new(rustls::crypto::ring::default_provider());
    let mut c = rustls::ServerConfig::builder_with_provider(p).with_safe_default_protocol_versions().unwrap().with_no_client_auth().with_single_cert(certs, key).unwrap();
    c.alpn_protocols = vec![b"http/1.1".to_vec()];
    Arc::new(c)
}

// Sentetik, tek kullanimlik test PKI'si (openssl ile uretildi; yalniz bu testler; gercek anahtar degil).
pub const CA_PEM: &str = "-----BEGIN CERTIFICATE-----
MIIBmDCCAT+gAwIBAgIUHtvimsOn/YYWjcYTNoBIBOLhDogwCgYIKoZIzj0EAwIw
GTEXMBUGA1UEAwwOa2FrdXJlLXRlc3QtY2EwIBcNMjYxMTMwMTYwMjAzWhgPMjEy
NjExMDYxNjAyMDNaMBkxFzAVBgNVBAMMDmtha3VyZS10ZXN0LWNhMFkwEwYHKoZI
zj0CAQYIKoZIzj0DAQcDQgAEN1FW5/v3SE+/t69BoEKYHuu16GGCUmDuvNcImwId
AdVxaoxUr1W7m9kRhmwMpz31KGwGFB2xW0r7389viRG7XaNjMGEwHQYDVR0OBBYE
FHVumUhOb526pkelOalLN0v36BCeMB8GA1UdIwQYMBaAFHVumUhOb526pkelOalL
N0v36BCeMA8GA1UdEwEB/wQFMAMBAf8wDgYDVR0PAQH/BAQDAgIEMAoGCCqGSM49
BAMCA0cAMEQCIHkUSz9XCSl+V7mS5/dH145tr0926IpFQsy3TcBcOeUQAiBEympI
0d6gFKx/zoFuWIhDC5N49Sa5txe1yPXIog68DA==
-----END CERTIFICATE-----
";
const LEAF_PEM: &str = "-----BEGIN CERTIFICATE-----
MIIBvjCCAWSgAwIBAgIUfdPVb4heUrwuC1g62dXgbV35yu8wCgYIKoZIzj0EAwIw
GTEXMBUGA1UEAwwOa2FrdXJlLXRlc3QtY2EwIBcNMjYxMTMwMTYwMjAzWhgPMjEy
NjExMDYxNjAyMDNaMBQxEjAQBgNVBAMMCWxvY2FsaG9zdDBZMBMGByqGSM49AgEG
CCqGSM49AwEHA0IABPoIqFdyN3g8B0JApAiVTUYz0E3B5/mNYm9wvnsbjsbiuu2m
TcQ7F9t9UWUTqAoBY7mJcWRzvndLDDUJOlHE13GjgYwwgYkwGgYDVR0RBBMwEYIJ
bG9jYWxob3N0hwR/AAABMAkGA1UdEwQCMAAwCwYDVR0PBAQDAgeAMBMGA1UdJQQM
MAoGCCsGAQUFBwMBMB0GA1UdDgQWBBTWBPF6sWzfVkvgvid8fmnZnqWwwjAfBgNV
HSMEGDAWgBR1bplITm+duqZHpTmpSzdL9+gQnjAKBggqhkjOPQQDAgNIADBFAiEA
jl6iBLNTnJf0Ap/yF9o8Boq9jdwtQILye/0S6PtXaBQCIEwnVzdNoic5OlXvHa3a
HGOGxabOF+XvoW5BP3R0ljZV
-----END CERTIFICATE-----
";
const LEAF_KEY: &str = "-----BEGIN PRIVATE KEY-----
MIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQgkbHZGqsjeEEZJChY
DVlCekQy0tcF4qC0eu+fZZpFET+hRANCAAT6CKhXcjd4PAdCQKQIlU1GM9BNwef5
jWJvcL57G47G4rrtpk3EOxfbfVFlE6gKAWO5iXFkc753Sww1CTpRxNdx
-----END PRIVATE KEY-----
";
