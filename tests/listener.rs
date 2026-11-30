// SPDX-License-Identifier: Apache-2.0
//! Dinleyici testleri (E6, SPEC §6 Listener / §3.16): token, Host, Origin, Upgrade, yol kurali, siniflar, yalniz 127.0.0.1.
mod common;
#[path = "common/mockup.rs"]
mod mockup;
use common::*;
use mockup::*;
use std::time::Duration;

fn jr() -> Reply {
    Reply::Json(200, vec![("content-type", "application/json".into())], br#"{"ok":true}"#.to_vec())
}
fn setup_cfg(c: kakure::proxy::Config) -> (Mock, u16, String) {
    let m = Mock::start(|_| jr());
    let (p, t) = start_proxy(&m.url(), c);
    (m, p, t)
}
fn setup() -> (Mock, u16, String) {
    setup_cfg(cfg())
}
fn body() -> Vec<u8> {
    request(&[user_msg("merhaba")]).into_bytes()
}

#[test]
fn e6_wrong_or_missing_token_is_404() {
    let (m, p, t) = setup();
    let mut tok2 = t.clone();
    tok2.replace_range(..1, if t.starts_with('A') { "B" } else { "A" });
    for path in ["/v1/messages".to_string(), "/".to_string(), format!("/{tok2}/v1/messages"), format!("/{}/v1/messages", &t[..21]), format!("/{t}x/v1/messages"), format!("/{}", t.to_lowercase().replace(&t, "zz"))] {
        let r = Client::connect(p).request("POST", &path, &[], &body());
        assert_eq!(r.status, 404, "{path}");
        assert!(r.text().contains("not_found_error"));
    }
    let g = Client::connect(p).request("GET", "/v1/models", &[], b"");
    assert_eq!(g.status, 404);
    assert_eq!(m.count(), 0, "yetkisiz istek upstream'e gitti");
}

#[test]
fn e6_host_origin_and_fetch_metadata_are_rejected() {
    let (m, p, t) = setup();
    let path = format!("/{t}/v1/messages");
    for (name, h) in [
        ("yanlis host", vec![("host", "evil.example:80")]),
        ("yanlis port", vec![("host", "127.0.0.1:1")]),
        ("localhost", vec![("host", "localhost")]),
        ("host portsuz", vec![("host", "127.0.0.1")]),
        ("origin", vec![("origin", "http://evil.example")]),
        ("sec-fetch-site", vec![("sec-fetch-site", "cross-site")]),
        ("sec-fetch-mode", vec![("sec-fetch-mode", "cors")]),
    ] {
        let r = Client::connect(p).request("POST", &path, &h, &body());
        assert_eq!(r.status, 403, "{name}");
    }
    // dogru host: gecer
    assert_eq!(Client::connect(p).request("POST", &path, &[], &body()).status, 200);
    assert_eq!(m.count(), 1, "yalniz gecerli istek upstream'e gitmeli");
    // DNS rebinding: dogru token olsa bile yanlis host reddedilir (token'dan once)
    let r = Client::connect(p).request("GET", &format!("/{t}/v1/models"), &[("host", "attacker.test")], b"");
    assert_eq!(r.status, 403);
}

#[test]
fn e6_options_has_no_cors_and_websocket_is_426() {
    let (_m, p, t) = setup();
    let r = Client::connect(p).request("OPTIONS", &format!("/{t}/v1/messages"), &[], b"");
    assert_eq!(r.status, 404);
    assert!(r.headers.iter().all(|(k, _)| !k.to_ascii_lowercase().starts_with("access-control-")), "CORS basligi var");
    let r = Client::connect(p).request("GET", &format!("/{t}/v1/messages"), &[("connection", "Upgrade"), ("upgrade", "websocket")], b"");
    assert_eq!(r.status, 426);
    // token olmadan upgrade: 426 degil 404 (bilgi sizmaz)
    let r = Client::connect(p).request("GET", "/v1/messages", &[("connection", "Upgrade"), ("upgrade", "websocket")], b"");
    assert_eq!(r.status, 404);
}

#[test]
fn e6_routing_unknown_endpoints_and_bodyless_passthrough() {
    let (m, p, t) = setup();
    // govdeli tanimayan endpoint: native 400, mesajda yol, upstream'e gitmez
    for path in ["/v1/files", "/v1/messages/batches", "/v1/embeddings"] {
        let r = Client::connect(p).request("POST", &format!("/{t}{path}"), &[], &body());
        assert_eq!(r.status, 400, "{path}");
        assert!(r.text().contains(path), "{}", r.text());
        assert!(!r.text().contains(&t), "token yanitta");
    }
    assert_eq!(m.count(), 0);
    // govdesiz GET/HEAD: gecis (token soyulur, sorgu korunur)
    let r = Client::connect(p).request("GET", &format!("/{t}/v1/models?limit=3"), &[("x-api-key", "k")], b"");
    assert_eq!((r.status, r.text().as_str()), (200, r#"{"ok":true}"#));
    assert_eq!(m.last().path, "/v1/models?limit=3");
    assert_eq!(m.last().header("x-api-key"), Some("k"));
    let r = Client::connect(p).request("HEAD", &format!("/{t}/api/hello"), &[], b"");
    assert_eq!(r.status, 200);
    assert!(r.body.is_empty());
    assert_eq!((m.last().method.as_str(), m.last().path.as_str()), ("HEAD", "/api/hello"));
    // bilinen prefix disinda govdesiz GET: 404
    assert_eq!(Client::connect(p).request("GET", &format!("/{t}/secret"), &[], b"").status, 404);
    // count_tokens da redaksiyondan gecer
    let em = email(&mut Rng::new(3));
    let b = request(&[user_msg(&format!("mail {em}"))]);
    assert_eq!(Client::connect(p).request("POST", &format!("/{t}/v1/messages/count_tokens"), &[], b.as_bytes()).status, 200);
    assert_eq!(count(&m.last().body, em.as_bytes()), 0);
    assert_eq!(m.last().path, "/v1/messages/count_tokens");
}

#[test]
fn e6_hop_by_hop_and_credential_headers() {
    let (m, p, t) = setup();
    let r = Client::connect(p).request(
        "POST",
        &format!("/{t}/v1/messages"),
        &[("connection", "keep-alive, x-secret-hop"), ("x-secret-hop", "1"), ("te", "trailers"), ("proxy-authorization", "Basic zzz"), ("authorization", "Bearer abc"), ("x-api-key", "k1"), ("anthropic-beta", "b1"), ("accept-encoding", "gzip, br")],
        &body(),
    );
    assert_eq!(r.status, 200);
    let up = m.last();
    assert_eq!((up.header("authorization"), up.header("x-api-key"), up.header("anthropic-beta")), (Some("Bearer abc"), Some("k1"), Some("b1")));
    assert!(up.header("x-secret-hop").is_none() && up.header("te").is_none() && up.header("proxy-authorization").is_none());
    assert_eq!(up.header("accept-encoding"), Some("identity"));
    assert_eq!(up.header("host"), Some(format!("127.0.0.1:{}", m.port).as_str()));
}

#[test]
fn e6_limits_header_body_timeouts_and_connection_cap() {
    let mut c = cfg();
    c.header_timeout = Duration::from_millis(300);
    c.body_gap = Duration::from_millis(300);
    c.max_conns = 2;
    let (m, p, t) = setup_cfg(c);
    // yavas baslik: sunucu kapatir
    let mut cl = Client::connect(p);
    cl.s.set_read_timeout(Some(Duration::from_secs(5))).unwrap();
    std::io::Write::write_all(&mut cl.s, b"POST /x HTTP/1.1\r\nHost").unwrap();
    let r = cl.read_resp(std::time::Instant::now(), false);
    assert!(r.closed, "yavas baslik baglantisi kapanmadi");
    // yavas govde: 408
    let mut cl = Client::connect(p);
    let head = format!("POST /{t}/v1/messages HTTP/1.1\r\nhost: 127.0.0.1:{p}\r\ncontent-length: 100\r\n\r\nabcde");
    let r = cl.raw(head.as_bytes(), false);
    assert_eq!(r.status, 408, "{}", r.text());
    // dev baslik (> 64 KB): ya 431 ya kapanma; upstream'e gitmez
    let mut cl = Client::connect(p);
    let big = format!("POST /{t}/v1/messages HTTP/1.1\r\nhost: 127.0.0.1:{p}\r\nx-big: {}\r\ncontent-length: 0\r\n\r\n", "a".repeat(80 << 10));
    let r = cl.raw(big.as_bytes(), false);
    assert!(r.closed || r.status == 431 || r.status == 400, "dev baslik kabul edildi: {}", r.status);
    // baglanti siniri (2): iki bosta baglanti dolunca ucuncu kapatilir
    let a = Client::connect(p);
    let b = Client::connect(p);
    std::thread::sleep(Duration::from_millis(100));
    let mut c3 = Client::connect(p);
    c3.s.set_read_timeout(Some(Duration::from_secs(3))).unwrap();
    let r = c3.request("POST", &format!("/{t}/v1/messages"), &[], &body());
    assert!(r.closed && r.status == 0, "baglanti siniri uygulanmadi: {}", r.status);
    drop((a, b));
    assert_eq!(m.count(), 0);
}

fn listening_on(port: u16) -> Vec<String> {
    let mut v = Vec::new();
    for f in ["/proc/net/tcp", "/proc/net/tcp6"] {
        for l in std::fs::read_to_string(f).unwrap_or_default().lines().skip(1) {
            let c: Vec<&str> = l.split_whitespace().collect();
            if c.get(3) == Some(&"0A") && c[1].ends_with(&format!(":{port:04X}")) {
                v.push(c[1].to_string());
            }
        }
    }
    v
}

#[test]
fn e6_binds_loopback_only_on_random_port() {
    let (_m, p, t) = setup();
    assert_eq!(listening_on(p), vec![format!("0100007F:{p:04X}")], "yalniz 127.0.0.1 dinlenmeli");
    let (_m2, p2, t2) = setup();
    assert_ne!((p, &t), (p2, &t2));
    assert_eq!(t.len(), 22);
    assert!(t.chars().all(|c| c.is_ascii_alphanumeric()));
    let t3 = kakure::listener::new_token().unwrap();
    assert!(t3.len() == 22 && t3 != t);
}
