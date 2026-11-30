// SPDX-License-Identifier: Apache-2.0
//! Dinleyici (SPEC §6 Listener, §3.16): yalniz 127.0.0.1, rastgele port, calistirma basina rastgele yol token'i,
//! tam `Host` kontrolu, `Origin`/`Sec-Fetch-*` reddi, boyut ve sure siniri, yol yonlendirme.
use crate::{error::Error, proxy::State, walk::MAX_BODY};
use http_body_util::BodyExt;
use hyper::{
    body::Incoming,
    header::{CONTENT_LENGTH, HOST, ORIGIN, TRANSFER_ENCODING, UPGRADE},
    http::request::Parts,
    service::service_fn,
    Method,
};
use hyper_util::rt::{TokioIo, TokioTimer};
use ring::rand::{SecureRandom, SystemRandom};
use std::{rc::Rc, time::Duration};
use tokio::net::TcpListener;

pub const MAX_HEADER: usize = 64 << 10;

/// Istemciye donecek yerel hata: Anthropic hata zarfi + durum. Mesaj hicbir deger/token/header icermez.
pub struct Fail {
    pub status: u16,
    pub body: Vec<u8>,
    pub no_retry: bool,
    pub close: bool,
}

impl Fail {
    pub fn new(status: u16, kind: &str, msg: &str) -> Self {
        let mut body = Vec::with_capacity(128 + msg.len());
        body.extend_from_slice(br#"{"type":"error","error":{"type":""#);
        body.extend_from_slice(kind.as_bytes());
        body.extend_from_slice(br#"","message":"kakure: "#);
        for b in msg.bytes() {
            if matches!(b, b'"' | b'\\') {
                body.push(b'\\');
            }
            body.push(if b < 0x20 { b' ' } else { b });
        }
        body.extend_from_slice(br#""}}"#);
        // 5xx'te SDK retry'i istenir (gecici upstream sorunu); 4xx kalici.
        Self { status, body, no_retry: status < 500, close: false }
    }
    pub fn closing(mut self) -> Self {
        self.close = true;
        self
    }
    /// Cekirdek hatasi: dialect-native 400 + `x-should-retry: false`.
    pub fn core(e: Error) -> Self {
        Self { status: e.status(), body: e.body(), no_retry: true, close: false }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Kind {
    Messages,
    CountTokens,
    /// Govdesiz GET/HEAD: buffer'siz gecis.
    Passthrough,
}

pub struct Routed {
    pub kind: Kind,
    /// Upstream'e gidecek yol+sorgu (token soyulmus).
    pub pq: String,
}

/// 128-bit base62 token (22 karakter; red ornekleme ile duzgun dagilim).
pub fn new_token() -> Result<String, Error> {
    const A: &[u8; 62] = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";
    let rng = SystemRandom::new();
    let mut t = String::with_capacity(22);
    let mut b = [0u8; 64];
    while t.len() < 22 {
        rng.fill(&mut b).map_err(|_| Error::Rng)?;
        for &x in b.iter().filter(|&&x| x < 248) {
            if t.len() < 22 {
                t.push(A[x as usize % 62] as char);
            }
        }
    }
    Ok(t)
}

/// Sabit-zamanli karsilastirma (uzunluk token sabit oldugundan sizmaz).
fn ct_eq(a: &[u8], b: &[u8]) -> bool {
    a.len() == b.len() && a.iter().zip(b).fold(0u8, |d, (x, y)| d | (x ^ y)) == 0
}

/// Host -> Origin/Sec-Fetch -> token -> Upgrade -> yol. Siralama: kimlik dogrulamasiz istek yol/vault hakkinda bilgi almaz.
pub fn check(p: &Parts, host: &str, token: &str) -> Result<Routed, Fail> {
    let mut hosts = p.headers.get_all(HOST).iter();
    match (hosts.next(), hosts.next()) {
        (Some(h), None) if h.as_bytes() == host.as_bytes() => {}
        _ => return Err(Fail::new(403, "permission_error", "forbidden host")),
    }
    if p.headers.contains_key(ORIGIN) || p.headers.keys().any(|k| k.as_str().starts_with("sec-fetch-")) {
        return Err(Fail::new(403, "permission_error", "browser requests are not allowed"));
    }
    let full = p.uri.path_and_query().map_or("/", |x| x.as_str());
    let path = p.uri.path();
    let seg = path.strip_prefix('/').and_then(|s| s.split('/').next()).unwrap_or("");
    if !ct_eq(seg.as_bytes(), token.as_bytes()) {
        return Err(Fail::new(404, "not_found_error", "not found"));
    }
    if p.headers.get(UPGRADE).is_some() {
        return Err(Fail::new(426, "invalid_request_error", "websocket upgrade is not supported").closing());
    }
    let rest = &path[1 + token.len()..];
    let rest = if rest.is_empty() { "/" } else { rest };
    let pq = {
        let r = &full[1 + token.len()..];
        if r.is_empty() { "/".to_string() } else if r.starts_with('/') { r.to_string() } else { format!("/{r}") }
    };
    let cl = p.headers.get(CONTENT_LENGTH).and_then(|v| v.to_str().ok()?.parse::<u64>().ok());
    let has_body = cl.is_some_and(|n| n > 0) || p.headers.contains_key(TRANSFER_ENCODING);
    let kind = match (&p.method, rest) {
        (&Method::POST, "/v1/messages") => Kind::Messages,
        (&Method::POST, "/v1/messages/count_tokens") => Kind::CountTokens,
        (&Method::GET | &Method::HEAD, r) if !has_body => {
            if r.starts_with("/v1/") || r.starts_with("/api/") {
                Kind::Passthrough
            } else {
                return Err(Fail::new(404, "not_found_error", "not found"));
            }
        }
        (&Method::OPTIONS, _) => return Err(Fail::new(404, "not_found_error", "not found")),
        _ => return Err(Fail::new(400, "invalid_request_error", &format!("unsupported endpoint: {rest}")).closing()),
    };
    Ok(Routed { kind, pq })
}

/// Govdeyi sinirla okur; kare basina bosluk suresi `gap`. `Content-Length > 64 MB` okumadan 413.
pub async fn read_body(p: &Parts, mut body: Incoming, gap: Duration) -> Result<Vec<u8>, Fail> {
    let cl = p.headers.get(CONTENT_LENGTH).and_then(|v| v.to_str().ok()?.parse::<usize>().ok());
    let big = || Fail::new(413, "request_too_large", "request body is too large").closing();
    if cl.is_some_and(|n| n > MAX_BODY) {
        return Err(big());
    }
    let mut out = Vec::with_capacity(cl.unwrap_or(0).min(MAX_BODY));
    loop {
        match tokio::time::timeout(gap, body.frame()).await {
            Err(_) => return Err(Fail::new(408, "invalid_request_error", "request body timed out").closing()),
            Ok(None) => return Ok(out),
            Ok(Some(Err(_))) => return Err(Fail::new(400, "invalid_request_error", "could not read request body").closing()),
            Ok(Some(Ok(f))) => {
                if let Ok(d) = f.into_data() {
                    if out.len() + d.len() > MAX_BODY {
                        return Err(big());
                    }
                    out.extend_from_slice(&d);
                }
            }
        }
    }
}

pub struct Listener {
    pub tcp: TcpListener,
    pub port: u16,
    pub token: String,
}

impl Listener {
    /// 127.0.0.1:0 (rastgele port) + yeni token.
    pub async fn bind() -> std::io::Result<Self> {
        let tcp = TcpListener::bind(("127.0.0.1", 0)).await?;
        let port = tcp.local_addr()?.port();
        let token = new_token().map_err(|_| std::io::Error::other("rng"))?;
        Ok(Self { tcp, port, token })
    }
    pub fn base_url(&self) -> String {
        format!("http://127.0.0.1:{}/{}", self.port, self.token)
    }

    /// Kabul dongusu (`spawn_local` icinde calisir). Baglanti siniri dolunca yeni baglanti kapatilir.
    // ponytail: SPEC "dolunca en eski idle kapanir"; burada yeni baglanti reddedilir (idle takibi yok). Gerekirse idle listesi eklenir.
    pub async fn serve(self, st: Rc<State>) {
        loop {
            let s = match self.tcp.accept().await {
                Ok((s, _)) => s,
                Err(_) => {
                    tokio::time::sleep(Duration::from_millis(50)).await;
                    continue;
                }
            };
            if st.conns.get() >= st.cfg.max_conns {
                continue; // drop = kapat
            }
            let _ = s.set_nodelay(true);
            st.conns.set(st.conns.get() + 1);
            let st = st.clone();
            tokio::task::spawn_local(async move {
                let st2 = st.clone();
                let svc = service_fn(move |req| crate::proxy::handle(st2.clone(), req));
                let _ = hyper::server::conn::http1::Builder::new()
                    .timer(TokioTimer::new())
                    .header_read_timeout(st.cfg.header_timeout)
                    .max_buf_size(MAX_HEADER)
                    .serve_connection(TokioIo::new(s), svc)
                    .await;
                st.conns.set(st.conns.get() - 1);
            });
        }
    }
}

