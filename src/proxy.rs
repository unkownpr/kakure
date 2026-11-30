// SPDX-License-Identifier: Apache-2.0
//! Vekil cekirdegi. Istek: tamponla -> decode -> `Redactor::redact` -> ilet. Yanit: durum+basliklar aynen,
//! SSE ise `StreamRestorer` ile akit (tamponlama yok), degilse `restore_body`. Kimlik bilgisi header'lari aynen gecer,
//! hicbir yere yazilmaz.
use crate::{
    decode::{self, DecodeError},
    listener::{self, Fail, Kind},
    report::Report,
    restore::{self, Counts, StreamRestorer},
    upstream::{Client, Target, UpError},
    walk::MAX_BODY,
    Flight, Redactor,
};
use bytes::Bytes;
use zeroize::{Zeroize, Zeroizing};
use http_body_util::{BodyExt, Full};
use hyper::{
    body::{Body, Frame, Incoming, SizeHint},
    header::{HeaderMap, HeaderName, HeaderValue, ACCEPT_ENCODING, CONNECTION, CONTENT_ENCODING, CONTENT_LENGTH, CONTENT_TYPE, HOST},
    Method, Request, Response, Uri,
};
use std::{
    cell::{Cell, RefCell},
    convert::Infallible,
    pin::Pin,
    rc::Rc,
    task::{ready, Context, Poll},
    time::{Duration, Instant},
};

/// Sinirlar ve sureler. Urun varsayilanlari SPEC §6; testler kisaltabilir (kullaniciya acik ayar degil).
#[derive(Clone)]
pub struct Config {
    pub header_timeout: Duration,
    pub body_gap: Duration,
    pub connect_timeout: Duration,
    pub upstream_header_timeout: Duration,
    pub max_conns: usize,
    /// Olcum ikilisi: redaksiyon ve restore kapali (yalniz mimari yuk). Urun ikilisi bunu asla set etmez.
    pub passthrough: bool,
    /// `--strict` (M1: yalniz bilinmeyen block tipi -> 400).
    pub strict: bool,
}
impl Default for Config {
    fn default() -> Self {
        Self {
            header_timeout: Duration::from_secs(10),
            body_gap: Duration::from_secs(60),
            connect_timeout: Duration::from_secs(10),
            upstream_header_timeout: Duration::from_secs(600),
            max_conns: 64,
            passthrough: false,
            strict: false,
        }
    }
}

pub struct State {
    pub cfg: Config,
    pub host: String,
    pub token: String,
    pub redactor: RefCell<Redactor>,
    pub client: Client,
    pub report: RefCell<Report>,
    pub conns: Cell<usize>,
    host_up: HeaderValue,
}

impl State {
    pub fn new(cfg: Config, port: u16, token: String, target: Target, tls: Option<tokio_rustls::TlsConnector>, report: Report) -> Result<Rc<Self>, crate::Error> {
        let host_up = HeaderValue::from_str(&target.host_header()).expect("host");
        let client = Client::new(target, tls, cfg.connect_timeout, cfg.upstream_header_timeout);
        let mut red = Redactor::with_random_key()?;
        red.set_strict(cfg.strict);
        Ok(Rc::new(Self {
            host: format!("127.0.0.1:{port}"),
            token,
            redactor: RefCell::new(red),
            client,
            report: RefCell::new(report),
            conns: Cell::new(0),
            host_up,
            cfg,
        }))
    }
}

/// Yanit govdesi (Send gerekmez: tek is parcacigi).
pub enum Out {
    Full(Full<Bytes>),
    Inc(Incoming),
    Restore(Box<RestoreBody>),
    /// Yanit govdesi + bu request'in vault girislerini sabitleyen `Flight`: govde bitince / baglanti kopunca (Drop) birakilir.
    Held(Box<Out>, Flight),
}
impl Body for Out {
    type Data = Bytes;
    type Error = hyper::Error;
    fn poll_frame(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Option<Result<Frame<Bytes>, hyper::Error>>> {
        match self.get_mut() {
            Out::Full(b) => Pin::new(b).poll_frame(cx).map_err(|e| match e {}),
            Out::Inc(b) => Pin::new(b).poll_frame(cx),
            Out::Restore(b) => Pin::new(&mut **b).poll_frame(cx),
            Out::Held(b, _) => Pin::new(&mut **b).poll_frame(cx),
        }
    }
    fn is_end_stream(&self) -> bool {
        match self {
            Out::Full(b) => b.is_end_stream(),
            Out::Inc(b) => b.is_end_stream(),
            Out::Restore(_) => false,
            Out::Held(b, _) => b.is_end_stream(),
        }
    }
    fn size_hint(&self) -> SizeHint {
        match self {
            Out::Full(b) => b.size_hint(),
            Out::Inc(b) => b.size_hint(),
            Out::Restore(_) => SizeHint::default(),
            Out::Held(b, _) => b.size_hint(),
        }
    }
}

/// SSE yaniti: parca geldikce restore; `[`'siz/tutulan durumsuz event'ler upstream baytlariyla aynen gecer.
pub struct RestoreBody {
    inner: Incoming,
    rs: StreamRestorer,
    st: Rc<State>,
    // ponytail: `Bytes::from(take(out))` hyper'a gider ve sifirlanamaz (hyper API'si); yalniz degismeyen/bos yolda out sifirlanir.
    out: Zeroizing<Vec<u8>>,
    done: bool,
}
impl Body for RestoreBody {
    type Data = Bytes;
    type Error = hyper::Error;
    fn poll_frame(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Option<Result<Frame<Bytes>, hyper::Error>>> {
        let s = &mut *self;
        loop {
            wipe_out(&mut s.out);
            match ready!(Pin::new(&mut s.inner).poll_frame(cx)) {
                Some(Ok(f)) => match f.into_data() {
                    Ok(d) => {
                        s.rs.feed(s.st.redactor.borrow().vault(), &d, &mut s.out);
                        if s.out[..] == d[..] {
                            return Poll::Ready(Some(Ok(Frame::data(d)))); // degismedi: upstream baytlari, tahsis yok
                        }
                    }
                    Err(f) => return Poll::Ready(Some(Ok(f))),
                },
                Some(Err(e)) => return Poll::Ready(Some(Err(e))),
                None if s.done => return Poll::Ready(None),
                None => {
                    s.done = true;
                    s.rs.finish(&mut s.out);
                }
            }
            if !s.out.is_empty() {
                return Poll::Ready(Some(Ok(Frame::data(Bytes::from(std::mem::take(&mut *s.out))))));
            }
            if s.done {
                return Poll::Ready(None);
            }
        }
    }
}
impl Drop for RestoreBody {
    fn drop(&mut self) {
        self.st.report.borrow_mut().add_restore(&self.rs.counts);
    }
}

fn wipe_out(v: &mut Vec<u8>) {
    v.as_mut_slice().zeroize();
    v.clear();
}

fn fail_resp(f: Fail) -> Response<Out> {
    let mut r = Response::new(Out::Full(Full::new(Bytes::from(f.body))));
    *r.status_mut() = hyper::StatusCode::from_u16(f.status).unwrap_or(hyper::StatusCode::BAD_GATEWAY);
    let h = r.headers_mut();
    h.insert(CONTENT_TYPE, HeaderValue::from_static("application/json"));
    if f.no_retry {
        h.insert(HeaderName::from_static("x-should-retry"), HeaderValue::from_static("false"));
    }
    if f.close {
        h.insert(CONNECTION, HeaderValue::from_static("close"));
    }
    r
}

fn up_fail(e: UpError) -> Fail {
    match e {
        UpError::Timeout => Fail::new(504, "timeout_error", "upstream did not respond in time"),
        UpError::Connect => Fail::new(502, "api_error", "could not reach upstream"),
        UpError::Proto => Fail::new(502, "api_error", "upstream protocol error"),
    }
}

/// Hop-by-hop (RFC 9110 §7.6.1) + `Connection`'da adlandirilanlar.
fn hop(name: &HeaderName, listed: &[String]) -> bool {
    matches!(name.as_str(), "connection" | "keep-alive" | "proxy-authenticate" | "proxy-authorization" | "te" | "trailer" | "transfer-encoding" | "upgrade" | "proxy-connection")
        || listed.iter().any(|l| l == name.as_str())
}
fn listed(h: &HeaderMap) -> Vec<String> {
    h.get_all(CONNECTION)
        .iter()
        .filter_map(|v| v.to_str().ok())
        .flat_map(|v| v.split(','))
        .map(|t| t.trim().to_ascii_lowercase())
        .filter(|t| !t.is_empty() && t != "keep-alive" && t != "close")
        .collect()
}

pub async fn handle(st: Rc<State>, req: Request<Incoming>) -> Result<Response<Out>, Infallible> {
    let mut flight = None;
    Ok(match inner(&st, req, &mut flight).await {
        Ok(r) => match flight {
            Some(f) => r.map(|b| Out::Held(Box::new(b), f)),
            None => r,
        },
        Err(f) => fail_resp(f),
    })
}

async fn inner(st: &Rc<State>, req: Request<Incoming>, flight: &mut Option<Flight>) -> Result<Response<Out>, Fail> {
    let (parts, body) = req.into_parts();
    let route = listener::check(&parts, &st.host, &st.token)?;
    st.report.borrow_mut().seen += 1;
    let t0 = Instant::now();
    let (route_name, rewrite) = match route.kind {
        Kind::Passthrough => ("gecis", false),
        Kind::Messages => ("messages", true),
        Kind::CountTokens => ("count_tokens", true),
    };

    // ---- istek yonu
    let (fwd_body, masked, in_len) = if rewrite {
        let r = prepare(st, &parts, body, flight).await;
        let mut rep = st.report.borrow_mut();
        rep.scanned += r.is_ok() as u64;
        rep.rejected += r.is_err() as u64;
        r?
    } else {
        (Bytes::new(), 0, 0)
    };
    let fwd_body = Wipe(fwd_body);
    let mut hdrs = HeaderMap::with_capacity(parts.headers.len() + 2);
    let ex = listed(&parts.headers);
    for (k, v) in parts.headers.iter() {
        if hop(k, &ex) || matches!(*k, HOST | CONTENT_LENGTH | CONTENT_ENCODING | ACCEPT_ENCODING) || k == "expect" {
            continue;
        }
        let mut v = v.clone();
        if k == "x-api-key" || k == "authorization" {
            v.set_sensitive(true);
        }
        hdrs.append(k.clone(), v);
    }
    hdrs.insert(HOST, st.host_up.clone());
    hdrs.insert(ACCEPT_ENCODING, HeaderValue::from_static("identity"));
    let base = &st.client.target.base_path;
    let uri: Uri = format!("{base}{}", route.pq).parse().map_err(|_| Fail::new(400, "invalid_request_error", "invalid request path"))?;
    let method = parts.method.clone();
    if rewrite {
        st.report.borrow_mut().sample_added(t0.elapsed());
    }

    // ---- upstream
    let resp = st.client.send(&method, &uri, &hdrs, &fwd_body.0).await.map_err(up_fail)?;
    let (mut rp, inc) = resp.into_parts();
    let ex = listed(&rp.headers);
    let names: Vec<HeaderName> = rp.headers.keys().filter(|k| hop(k, &ex)).cloned().collect();
    for n in names {
        rp.headers.remove(n);
    }
    st.report.borrow_mut().log_line(route_name, rp.status.as_u16(), in_len, masked, t0.elapsed().as_secs_f64() * 1e3);

    // ---- yanit yonu
    let sse = rp.headers.get(CONTENT_TYPE).and_then(|v| v.to_str().ok()).is_some_and(|v| v.trim_start().to_ascii_lowercase().starts_with("text/event-stream"));
    let encoded = rp.headers.get(CONTENT_ENCODING).is_some_and(|v| !v.as_bytes().eq_ignore_ascii_case(b"identity"));
    let nobody = method == Method::HEAD || rp.status.as_u16() == 204 || rp.status.as_u16() == 304 || rp.status.is_informational();
    if !rewrite || st.cfg.passthrough || encoded || nobody {
        return Ok(Response::from_parts(rp, Out::Inc(inc)));
    }
    if sse {
        rp.headers.remove(CONTENT_LENGTH);
        let rb = RestoreBody { inner: inc, rs: StreamRestorer::new(), st: st.clone(), out: Zeroizing::new(Vec::new()), done: false };
        return Ok(Response::from_parts(rp, Out::Restore(Box::new(rb))));
    }
    // JSON (non-stream): tamponla, restore_body
    let mut raw = Vec::new();
    let mut inc = inc;
    while let Some(f) = inc.frame().await {
        match f {
            Ok(f) => {
                if let Ok(d) = f.into_data() {
                    if raw.len() + d.len() > MAX_BODY {
                        return Err(Fail::new(502, "api_error", "upstream response is too large"));
                    }
                    raw.extend_from_slice(&d);
                }
            }
            Err(_) => return Err(Fail::new(502, "api_error", "upstream response was interrupted")),
        }
    }
    let mut out = Zeroizing::new(Vec::new());
    let mut c = Counts::default();
    let res = restore::restore_body(st.redactor.borrow().vault(), &raw, &mut out, &mut c);
    if res.is_ok() {
        st.report.borrow_mut().add_restore(&c); // govde degismese de (hepsi tutuldu) sayilar ozete girer
    }
    let body = if matches!(res, Ok(true)) {
        Bytes::from(std::mem::take(&mut *out)) // ponytail: hyper'a giden Bytes sifirlanamaz
    } else {
        Bytes::from(raw)
    };
    rp.headers.remove(CONTENT_LENGTH);
    Ok(Response::from_parts(rp, Out::Full(Full::new(body))))
}

/// `b` tek sahipliyse icerigini sifirlar.
// ponytail: `Bytes` baska bir kopyayla paylasiliyorsa (hyper/upstream havuzu) sifirlanmaz; hyper'dan gelen kare tamponlari ve
// `Vec` buyurken birakilan eski blok da kapsam disi. Tavan: bu kopyalar bellekten bosaltilana kadar duz metin kalir.
fn wipe(b: Bytes) {
    if let Ok(mut m) = b.try_into_mut() {
        m.as_mut().zeroize();
    }
}

/// Upstream'e giden govde: `inner` bitince (her cikis yolunda) sifirlanir.
struct Wipe(Bytes);
impl Drop for Wipe {
    fn drop(&mut self) {
        wipe(std::mem::take(&mut self.0));
    }
}

/// Govdeyi oku -> decode -> redakte et. Donus: (upstream govdesi, bu istekte maskelenen sayi, okunan bayt).
/// Basarida `flight`: yanit bitene kadar bu istegin vault girislerini sabitler (SPEC §3.11).
async fn prepare(st: &Rc<State>, parts: &hyper::http::request::Parts, body: Incoming, flight: &mut Option<Flight>) -> Result<(Bytes, u64, usize), Fail> {
    let raw = Bytes::from(listener::read_body(parts, body, st.cfg.body_gap).await?);
    let n = raw.len();
    let t = Instant::now();
    let mut ces = parts.headers.get_all(CONTENT_ENCODING).iter();
    let ce = match (ces.next(), ces.next()) {
        (None, _) => Ok(None),
        (Some(v), None) => v.to_str().map(Some).map_err(|_| decode_fail(DecodeError::Unsupported)),
        _ => Err(decode_fail(DecodeError::Unsupported)),
    };
    let body = match ce.and_then(|ce| decode::decode(raw.clone(), ce).map_err(decode_fail)) {
        Ok(b) => b,
        Err(f) => {
            wipe(raw);
            return Err(f);
        }
    };
    drop(raw); // duz govdede `body` ile ayni tampon: tek sahip kalir
    if st.cfg.passthrough {
        return Ok((body, 0, n));
    }
    let mut r = st.redactor.borrow_mut();
    let before: u64 = r.stats().masked.iter().sum();
    let res = r.redact(&body).map(|o| o.map(Bytes::copy_from_slice));
    if res.is_ok() {
        *flight = Some(r.hold());
    }
    r.wipe();
    let masked = r.stats().masked.iter().sum::<u64>() - before;
    drop(r);
    let out = match res {
        Ok(None) => body,
        Ok(Some(b)) => {
            wipe(body);
            b
        }
        Err(e) => {
            wipe(body);
            return Err(Fail::core(e));
        }
    };
    st.report.borrow_mut().sample_scan(n, t.elapsed());
    Ok((out, masked, n))
}

fn decode_fail(e: DecodeError) -> Fail {
    match e {
        DecodeError::Unsupported => Fail::new(415, "invalid_request_error", "unsupported content encoding"),
        DecodeError::Bomb => Fail::new(415, "invalid_request_error", "decompressed body is too large or too compressible"),
        DecodeError::Corrupt => Fail::new(400, "invalid_request_error", "request body is not valid gzip"),
    }
}

