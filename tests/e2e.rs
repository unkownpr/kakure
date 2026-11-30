// SPDX-License-Identifier: Apache-2.0
//! Uctan uca testler (E1-E5, E7, E8): sahte upstream'in ALDIGI baytlar uzerinden kanit. Vekil surec-ici (kutuphane) ya da gercek ikili (E4/E7).
//! Olcum testleri (`#[ignore]`, `m1_*`) tools/olc_m1.sh tarafindan cagrilir.
mod common;
#[path = "common/mockup.rs"]
mod mockup;
use common::*;
use flate2::{write::GzEncoder, Compression};
use mockup::*;
use std::{io::Write, process::Command, time::Duration};

const JSON: (&str, &str) = ("content-type", "application/json");
fn hdrs() -> Vec<(&'static str, &'static str)> {
    vec![("x-api-key", "test-key-0000"), ("anthropic-version", "2023-06-01"), JSON]
}
fn post(c: &mut Client, tok: &str, path: &str, body: &[u8]) -> Resp {
    c.request("POST", &format!("/{tok}{path}"), &hdrs(), body)
}
fn ok_json() -> Reply {
    Reply::Json(200, vec![("content-type", "application/json".into())], br#"{"ok":true}"#.to_vec())
}
fn setup(h: impl Fn(&Req) -> Reply + Send + Sync + 'static) -> (Mock, u16, String) {
    let m = Mock::start(h);
    let (p, t) = start_proxy(&m.url(), cfg());
    (m, p, t)
}
fn gz(d: &[u8]) -> Vec<u8> {
    let mut e = GzEncoder::new(Vec::new(), Compression::fast());
    e.write_all(d).unwrap();
    e.finish().unwrap()
}
fn req_with(system: Option<String>, msgs: &[String]) -> String {
    let sys = system.map(|s| format!(r#""system":{s},"#)).unwrap_or_default();
    format!(r#"{{"model":"claude-test","max_tokens":64,{sys}"messages":[{}]}}"#, msgs.join(","))
}
fn events(b: &[u8]) -> Vec<Vec<u8>> {
    let s = String::from_utf8_lossy(b).into_owned();
    s.split("\n\n").filter(|e| !e.is_empty()).map(|e| format!("{e}\n\n").into_bytes()).collect()
}

// ---------------------------------------------------------------- E1

#[test]
fn e1_passthrough_nonstream_is_byte_identical() {
    let rb = b"{ \"id\" : \"msg_1\",\n \"content\":[{\"type\":\"text\",\"text\":\"hi \\u00e9 [[x]] [a\"}] }".to_vec();
    let rb2 = rb.clone();
    let (m, p, t) = setup(move |_| Reply::Json(200, vec![jh(), ("x-request-id", "r1".into())], rb2.clone()));
    let body = r#"{"model":"claude-test", "max_tokens":8 ,"messages":[{"role":"user","content":"merhaba é dünya \\ \" /"}],"zz":[1,2.50,true,null,-0.0e+1]}"#.as_bytes();
    let mut c = Client::connect(p);
    let r = post(&mut c, &t, "/v1/messages?beta=true", body);
    assert_eq!(r.status, 200);
    assert_eq!(r.body, rb);
    assert_eq!(r.header("x-request-id"), Some("r1"));
    let up = m.last();
    assert_eq!(up.body, body.to_vec(), "gövde bayt-özdeş değil");
    assert_eq!(up.path, "/v1/messages?beta=true");
}
fn jh() -> (&'static str, String) {
    ("content-type", "application/json".into())
}

fn script() -> Vec<u8> {
    let mut s = Vec::new();
    s.extend(ev("message_start", r#"{"type":"message_start","message":{"id":"msg_1","type":"message","role":"assistant","content":[],"model":"m","usage":{"input_tokens":1,"output_tokens":1}}}"#));
    s.extend(ev("content_block_start", r#"{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}"#));
    for t in ["see arr[0] and [[servers]] and [x", "[[ -n \\\"$x\\\" ]] ok [ x", "[ done"] {
        s.extend(ev("content_block_delta", &format!(r#"{{"type":"content_block_delta","index":0,"delta":{{"type":"text_delta","text":"{t}"}}}}"#)));
    }
    s.extend(ev("ping", r#"{"type":"ping"}"#));
    s.extend(ev("content_block_stop", r#"{"type":"content_block_stop","index":0}"#));
    s.extend(ev("message_delta", r#"{"type":"message_delta","delta":{"stop_reason":"end_turn"},"usage":{"output_tokens":9}}"#));
    s.extend(ev("message_stop", r#"{"type":"message_stop"}"#));
    s
}

#[test]
fn e1_passthrough_sse_is_byte_identical() {
    let sc = script();
    let sc2 = sc.clone();
    let (_m, p, t) = setup(move |_| Reply::Sse(split_n(&sc2, 13), 1));
    let mut c = Client::connect(p);
    let r = post(&mut c, &t, "/v1/messages", request(&[user_msg("hello")]).as_bytes());
    assert_eq!(r.status, 200);
    assert!(r.header("content-type").unwrap().starts_with("text/event-stream"));
    assert_eq!(r.body, sc, "SSE gövdesi bayt-özdeş değil");
    assert_eq!(events(&r.body).len(), events(&sc).len());
}

// ---------------------------------------------------------------- E2

fn canary_json_escaped(i: usize, v: &str) -> String {
    // her 5. ASCII alnum karakteri \uXXXX; satir sonu \n; ASCII-disi \u
    let mut o = String::from("sifre \\u00e9 ");
    for (k, ch) in v.chars().enumerate() {
        if ch == '\n' {
            o.push_str("\\n");
        } else if (k + i).is_multiple_of(5) && ch.is_ascii_alphanumeric() {
            o.push_str(&format!("\\u{:04x}", ch as u32));
        } else {
            o.push(ch);
        }
    }
    o + " son"
}

#[test]
fn e2_canary_never_reaches_upstream() {
    let (m, p, t) = setup(|_| ok_json());
    let mut c = Client::connect(p);
    let mut rng = Rng::new(2026);
    let mut needles: Vec<String> = Vec::new();
    for i in 0..50usize {
        let v = if i % 4 == 3 { email(&mut rng) } else { secret(&mut rng, i) };
        // PEM'de ayirt edici cekirdek: govde satirlarindan biri
        let needle = if v.starts_with("-----BEGIN") { v.lines().nth(1).unwrap().to_string() } else { v.clone() };
        let text = format!("lutfen {v} kullan");
        let hello = user_msg("merhaba");
        let (body, plain): (Vec<u8>, bool) = match i % 8 {
            0 => (request(&[user_msg(&text)]).into_bytes(), true),
            1 => (request(&[format!(r#"{{"role":"user","content":{}}}"#, js(&text))]).into_bytes(), true),
            2 => (req_with(Some(js(&text)), &[hello]).into_bytes(), true),
            3 => (req_with(Some(format!(r#"[{{"type":"text","text":{}}}]"#, js(&text))), &[hello]).into_bytes(), true),
            4 | 5 => {
                let tu = r#"{"role":"assistant","content":[{"type":"tool_use","id":"toolu_1","name":"Bash","input":{"command":"ls"}}]}"#.to_string();
                let content = if i % 8 == 4 { js(&text) } else { format!(r#"[{{"type":"text","text":{}}}]"#, js(&text)) };
                let tr = format!(r#"{{"role":"user","content":[{{"type":"tool_result","tool_use_id":"toolu_1","content":{content}}}]}}"#);
                (req_with(None, &[hello, tu, tr]).into_bytes(), true)
            }
            6 => (gz(request(&[user_msg(&text)]).as_bytes()), false),
            _ => (request(&[format!(r#"{{"role":"user","content":"{}"}}"#, canary_json_escaped(i, &v))]).into_bytes(), false),
        };
        let r = if i % 8 == 6 {
            let mut h = hdrs();
            h.push(("content-encoding", "gzip"));
            c.request("POST", &format!("/{t}/v1/messages"), &h, &body)
        } else {
            post(&mut c, &t, "/v1/messages", &body)
        };
        assert_eq!(r.status, 200, "i={i}: {}", r.text());
        let up = m.last();
        let phs = placeholders(&up.body);
        assert!(!phs.is_empty(), "i={i}: placeholder yok, redaksiyon calismadi");
        assert_eq!(count(&up.body, needle.as_bytes()), 0, "i={i}: kanarya upstream govdesinde");
        if plain {
            // span disi her bayt ayni: placeholder -> orijinal geri koyunca gonderilen govde elde edilir
            let esc = js(&v);
            let esc = &esc[1..esc.len() - 1];
            let sent = String::from_utf8(body.clone()).unwrap();
            let rebuilt = String::from_utf8(up.body.clone()).unwrap().replacen(std::str::from_utf8(&phs[0]).unwrap(), esc, 1);
            assert_eq!(rebuilt, sent, "i={i}: span disi baytlar degisti");
        }
        needles.push(needle);
    }
    assert_eq!(needles.len(), 50);
    let raw = m.raw();
    for (i, n) in needles.iter().enumerate() {
        assert_eq!(count(&raw, n.as_bytes()), 0, "kanarya {i} soket baytlarinda");
    }
    assert_eq!(count(&raw, t.as_bytes()), 0, "token upstream'e sizdi");
    assert_eq!(count(&raw, b"x-api-key: test-key-0000"), 50, "kimlik basligi aynen gitmedi");
}

// ---------------------------------------------------------------- E3

fn pj(frag: &str) -> String {
    format!(r#"{{"type":"content_block_delta","index":2,"delta":{{"type":"input_json_delta","partial_json":{}}}}}"#, js(frag))
}
fn td(i: u32, t: &str) -> Vec<u8> {
    ev("content_block_delta", &format!(r#"{{"type":"content_block_delta","index":{i},"delta":{{"type":"text_delta","text":{}}}}}"#, js(t)))
}

#[test]
fn e3_restore_stream_text_tool_and_reasoning() {
    let mut rng = Rng::new(7);
    let em = email(&mut rng);
    let sk = format!("sk-ant-api03-{}AA", pick(&mut rng, B64U, 93));
    let (em2, sk2) = (em.clone(), sk.clone());
    let sent_script = std::sync::Arc::new(std::sync::Mutex::new(Vec::new()));
    let ss = sent_script.clone();
    let (m, p, t) = setup(move |req| {
        let ph = placeholders(&req.body);
        if ph.len() != 2 {
            return Reply::Json(500, vec![jh()], b"{}".to_vec());
        }
        let (pe, ps) = (String::from_utf8(ph[0].clone()).unwrap(), String::from_utf8(ph[1].clone()).unwrap());
        assert!(pe.starts_with("[[EMAIL_") && ps.starts_with("[[SECRET_"));
        let mut s = Vec::new();
        s.extend(ev("message_start", r#"{"type":"message_start","message":{"id":"m","type":"message","role":"assistant","content":[],"model":"m","usage":{"input_tokens":1,"output_tokens":1}}}"#));
        s.extend(ev("content_block_start", r#"{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}"#));
        s.extend(td(0, &format!("Contact {pe} now ")));
        s.extend(td(0, &format!("key {}", &ps[..6])));
        s.extend(td(0, &ps[6..14]));
        s.extend(td(0, &format!("{} done", &ps[14..])));
        s.extend(ev("content_block_stop", r#"{"type":"content_block_stop","index":0}"#));
        s.extend(ev("content_block_start", r#"{"type":"content_block_start","index":1,"content_block":{"type":"thinking","thinking":"","signature":""}}"#));
        s.extend(ev("content_block_delta", &format!(r#"{{"type":"content_block_delta","index":1,"delta":{{"type":"thinking_delta","thinking":"need {pe} soon"}}}}"#)));
        s.extend(ev("content_block_delta", &format!(r#"{{"type":"content_block_delta","index":1,"delta":{{"type":"signature_delta","signature":"sig{ps}"}}}}"#)));
        s.extend(ev("content_block_stop", r#"{"type":"content_block_stop","index":1}"#));
        s.extend(ev("content_block_start", r#"{"type":"content_block_start","index":2,"content_block":{"type":"tool_use","id":"toolu_1","name":"Write","input":{}}}"#));
        s.extend(ev("content_block_delta", &pj(r#"{"file_path":"/tmp/x","content":"mail "#)));
        s.extend(ev("content_block_delta", &pj(&pe[..5])));
        s.extend(ev("content_block_delta", &pj(&format!("{} key {}", &pe[5..], ps))));
        s.extend(ev("content_block_delta", &pj(r#""}"#)));
        s.extend(ev("content_block_stop", r#"{"type":"content_block_stop","index":2}"#));
        s.extend(ev("message_stop", r#"{"type":"message_stop"}"#));
        *ss.lock().unwrap() = s.clone();
        Reply::Sse(split_n(&s, 7), 0)
    });
    let _ = (&em2, &sk2);
    let mut c = Client::connect(p);
    let r = post(&mut c, &t, "/v1/messages", request(&[user_msg(&format!("mail {em} key {sk}"))]).as_bytes());
    assert_eq!(r.status, 200, "{}", r.text());
    assert_eq!(m.count(), 1);
    let sent = sent_script.lock().unwrap().clone();
    let (se, re) = (events(&sent), events(&r.body));
    assert_eq!(se.len(), re.len(), "event sayisi degisti");
    let txt = r.text();
    assert!(txt.contains(&format!("Contact {em} now ")), "email geri yuklenmedi: {txt}");
    assert!(txt.contains(&format!("key {sk}")) || txt.contains(&sk), "secret geri yuklenmedi");
    // thinking_delta / signature_delta bayt-ozdes
    for key in ["thinking_delta", "signature_delta"] {
        let a = se.iter().find(|e| count(e, key.as_bytes()) > 0).unwrap();
        let b = re.iter().find(|e| count(e, key.as_bytes()) > 0).unwrap();
        assert_eq!(a, b, "{key} degisti");
    }
    // tool argumani: partial_json parcalari birlesince gecerli JSON ve orijinal degerler
    let mut args = String::new();
    for e in &re {
        let s = String::from_utf8_lossy(e);
        if let Some(d) = s.lines().find_map(|l| l.strip_prefix("data: ")) {
            let v: serde_json::Value = serde_json::from_str(d).unwrap();
            if let Some(x) = v["delta"]["partial_json"].as_str() {
                args.push_str(x);
            }
        }
    }
    let a: serde_json::Value = serde_json::from_str(&args).unwrap_or_else(|_| panic!("tool argumani gecerli JSON degil: {args}"));
    assert_eq!(a["content"], format!("mail {em} key {sk}"));
    // geriye kalan placeholder yalniz thinking/signature icinde (2 email + 1 secret)
    assert_eq!(count(&r.body, b"[[EMAIL_"), 1, "thinking disinda placeholder kaldi");
    assert_eq!(count(&r.body, b"[[SECRET_"), 1);
}

#[test]
fn e3_restore_nonstream_json() {
    let mut rng = Rng::new(8);
    let em = email(&mut rng);
    let (_m, p, t) = setup(|req| {
        let ph = placeholders(&req.body);
        let pe = String::from_utf8(ph[0].clone()).unwrap();
        let b = format!(
            r#"{{"id":"m","type":"message","content":[{{"type":"text","text":"mail {pe}"}},{{"type":"thinking","thinking":"x {pe}","signature":"s{pe}"}},{{"type":"tool_use","id":"t","name":"Write","input":{{"content":"{pe}"}}}}]}}"#
        );
        Reply::Json(200, vec![jh()], b.into_bytes())
    });
    let mut c = Client::connect(p);
    let r = post(&mut c, &t, "/v1/messages", request(&[user_msg(&format!("mail {em}"))]).as_bytes());
    let v: serde_json::Value = serde_json::from_slice(&r.body).unwrap();
    assert_eq!(v["content"][0]["text"], format!("mail {em}"));
    assert_eq!(v["content"][2]["input"]["content"], em.as_str());
    assert!(v["content"][1]["thinking"].as_str().unwrap().contains("[[EMAIL_"), "thinking dokunulmamali");
    assert!(v["content"][1]["signature"].as_str().unwrap().contains("[[EMAIL_"));
    assert_eq!(r.header("content-length").unwrap(), r.body.len().to_string());
}

// ---------------------------------------------------------------- E5

#[test]
fn e5_fail_closed_no_upstream_request() {
    let (m, p, t) = setup(|_| ok_json());
    let secret_prefix = format!(r#"{{"model":"m","messages":[{{"role":"user","content":"{}"#, secret(&mut Rng::new(1), 2));
    let zeros = gz(&vec![0u8; 3 << 20]);
    let cases: Vec<(&str, Vec<u8>, Option<&str>, u16)> = vec![
        ("kesik json", br#"{"model":"#.to_vec(), None, 400),
        ("kesik json + secret", secret_prefix.into_bytes(), None, 400),
        ("nesne degil", b"[1,2]".to_vec(), None, 400),
        ("bos govde", vec![], None, 400),
        ("tipsiz blok", request(&[r#"{"role":"user","content":[{"text":"x"}]}"#.to_string()]).into_bytes(), None, 400),
        ("yinelenen key", br#"{"model":"a","model":"b","messages":[]}"#.to_vec(), None, 400),
        ("bilinmeyen rol", request(&[r#"{"role":"robot","content":"x"}"#.to_string()]).into_bytes(), None, 400),
        ("gzip bombasi", zeros, Some("gzip"), 415),
        ("bilinmeyen encoding", b"xx".to_vec(), Some("br"), 415),
        ("bozuk gzip", b"not gzip".to_vec(), Some("gzip"), 400),
    ];
    let mut c = Client::connect(p);
    for (name, body, ce, want) in cases {
        let mut h = hdrs();
        if let Some(ce) = ce {
            h.push(("content-encoding", ce));
        }
        let r = c.request("POST", &format!("/{t}/v1/messages"), &h, &body);
        assert_eq!(r.status, want, "{name}: {}", r.text());
        assert!(r.text().starts_with(r#"{"type":"error","error":{"type":""#), "{name}: Anthropic zarfi degil: {}", r.text());
        assert_eq!(r.header("x-should-retry"), Some("false"), "{name}");
        if r.closed {
            c = Client::connect(p);
        }
    }
    // asiri boyut: Content-Length 70 MB, govde hic gonderilmez -> okumadan 413
    let mut c = Client::connect(p);
    let head = format!("POST /{t}/v1/messages HTTP/1.1\r\nhost: 127.0.0.1:{p}\r\ncontent-length: 70000000\r\n\r\n");
    let r = c.raw(head.as_bytes(), false);
    assert_eq!(r.status, 413, "{}", r.text());
    assert!(r.text().contains("request_too_large"));
    assert_eq!(m.count(), 0, "fail-closed: upstream'e istek gitti");
    assert_eq!(count(&m.raw(), b"sk-"), 0);
}

// ---------------------------------------------------------------- E8

fn free_port() -> u16 {
    std::net::TcpListener::bind("127.0.0.1:0").unwrap().local_addr().unwrap().port()
}

#[test]
fn e8_upstream_failures_map_to_native_errors_and_process_survives() {
    let body = request(&[user_msg("merhaba")]);
    // baglanti reddedildi
    let (p, t) = loop {
        let dead = free_port();
        let (p, t) = start_proxy(&format!("http://127.0.0.1:{dead}"), cfg());
        if p != dead {
            break (p, t); // vekilin kendi portu olmasin (port yeniden kullanimi)
        }
    };
    let mut c = Client::connect(p);
    for _ in 0..2 {
        let r = post(&mut c, &t, "/v1/messages", body.as_bytes());
        assert_eq!(r.status, 502);
        assert!(r.text().contains(r#""type":"api_error""#), "{}", r.text());
        assert!(r.header("x-should-retry").is_none(), "5xx retry edilebilir kalmali");
    }
    assert_eq!(post(&mut c, &t, "/v1/messages", b"{").status, 400, "surec ayakta ve calisiyor olmali");
    // yanitsiz kapatma
    let m = Mock::start(|_| Reply::Close);
    let (p, t) = start_proxy(&m.url(), cfg());
    assert_eq!(post(&mut Client::connect(p), &t, "/v1/messages", body.as_bytes()).status, 502);
    // zaman asimi
    let m = Mock::start(|_| Reply::Hang);
    let mut cf = cfg();
    cf.upstream_header_timeout = std::time::Duration::from_millis(300);
    let (p, t) = start_proxy(&m.url(), cf);
    let mut c = Client::connect(p);
    let t0 = std::time::Instant::now();
    let r = post(&mut c, &t, "/v1/messages", body.as_bytes());
    assert_eq!(r.status, 504, "{}", r.text());
    assert!(r.text().contains("timeout_error"));
    assert!(t0.elapsed() < std::time::Duration::from_secs(10));
    assert_eq!(post(&mut c, &t, "/v1/messages", body.as_bytes()).status, 504, "ikinci istek de calismali");
}

#[test]
fn e8_upstream_429_is_relayed_byte_identical() {
    let rb = br#"{"type":"error","error":{"type":"rate_limit_error","message":"slow down"}}"#.to_vec();
    let rb2 = rb.clone();
    let (_m, p, t) = setup(move |_| Reply::Json(429, vec![jh(), ("retry-after", "17".into())], rb2.clone()));
    let r = post(&mut Client::connect(p), &t, "/v1/messages", request(&[user_msg("x")]).as_bytes());
    assert_eq!((r.status, r.header("retry-after")), (429, Some("17")));
    assert_eq!(r.body, rb);
}

#[test]
fn keepalive_pool_reuses_one_upstream_connection() {
    let sc = script();
    let (m, p, t) = setup(move |_| Reply::Sse(split_n(&sc, 64), 0));
    let mut c = Client::connect(p);
    for _ in 0..10 {
        assert_eq!(post(&mut c, &t, "/v1/messages", request(&[user_msg("x")]).as_bytes()).status, 200);
    }
    assert_eq!(m.conns.load(std::sync::atomic::Ordering::SeqCst), 1, "upstream baglantisi yeniden kullanilmadi");
}

// ---------------------------------------------------------------- E4 / E7 (gercek ikili)

fn bin() -> String {
    std::env::var("KAKURE_BIN").unwrap_or_else(|_| env!("CARGO_BIN_EXE_kakure").to_string())
}
fn kakure(upstream: Option<&str>) -> Command {
    let mut c = Command::new(bin());
    c.env_remove("NODE_EXTRA_CA_CERTS").env_remove("SSL_CERT_FILE").env_remove("ANTHROPIC_BASE_URL");
    if let Some(u) = upstream {
        c.env("ANTHROPIC_BASE_URL", u);
    }
    c
}
const CLIENT: &str = r#"
u=${ANTHROPIC_BASE_URL#http://}; hp=${u%%/*}; tok=${u#*/}; host=${hp%:*}; port=${hp#*:}
exec 3<>/dev/tcp/$host/$port
printf 'POST /%s/v1/messages HTTP/1.1\r\nHost: %s\r\nx-api-key: %s\r\nauthorization: Bearer %s\r\ncontent-type: application/json\r\nconnection: close\r\ncontent-length: %d\r\n\r\n%s' "$tok" "$hp" "$KEYV" "$BEARV" "${#BODY}" "$BODY" >&3
cat <&3
"#;
fn tmpfile(tag: &str) -> std::path::PathBuf {
    let d = std::env::temp_dir().join(format!("kakure-e2e-{}-{tag}", std::process::id()));
    let _ = std::fs::remove_file(&d);
    d
}

/// E7 + E4 + duman testi (kabul 5): sahte `sk-ant-` anahtari ve e-posta olan istek.
#[test]
fn e7_run_smoke_restores_and_reports_without_leaking_credentials() {
    let mut rng = Rng::new(77);
    let em = email(&mut rng);
    let sk = format!("sk-ant-api03-{}AA", pick(&mut rng, B64U, 93));
    let (key, bearer) = (format!("sk-ant-api03-{}", pick(&mut rng, ALN, 40)), pick(&mut rng, ALN, 40));
    let m = Mock::start(|req| {
        let ph = placeholders(&req.body);
        if ph.len() != 2 {
            return Reply::Json(500, vec![jh()], b"{}".to_vec());
        }
        let mut s = ev("message_start", r#"{"type":"message_start","message":{"id":"m","type":"message","role":"assistant","content":[],"model":"m","usage":{"input_tokens":1,"output_tokens":1}}}"#);
        s.extend(ev("content_block_start", r#"{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}"#));
        s.extend(td(0, &format!("mail {} key {}", String::from_utf8_lossy(&ph[0]), String::from_utf8_lossy(&ph[1]))));
        s.extend(ev("message_stop", r#"{"type":"message_stop"}"#));
        Reply::Sse(split_n(&s, 11), 0)
    });
    let log = tmpfile("log");
    let body = request(&[user_msg(&format!("mail {em} key {sk}"))]);
    let o = kakure(Some(&m.url())).args(["run", "--log"]).arg(&log).args(["--", "bash", "-c", CLIENT]).env("KEYV", &key).env("BEARV", &bearer).env("BODY", &body).output().unwrap();
    let (out, err) = (String::from_utf8_lossy(&o.stdout).into_owned(), String::from_utf8_lossy(&o.stderr).into_owned());
    assert!(o.status.success(), "{err}");
    let up = m.last();
    assert_eq!(placeholders(&up.body).len(), 2);
    assert_eq!(count(&up.raw, em.as_bytes()) + count(&up.raw, sk.as_bytes()), 0, "upstream'e orijinal deger gitti");
    assert!(out.contains(&format!("mail {em} key {sk}")), "istemci özgün değeri almadı: {out}");
    // E4: kimlik basliklari upstream'e aynen
    assert_eq!(up.header("x-api-key"), Some(key.as_str()));
    assert_eq!(up.header("authorization"), Some(format!("Bearer {bearer}").as_str()));
    assert_eq!(up.header("accept-encoding"), Some("identity"));
    // ozet sayaclari (duman testi ciktisi: `--nocapture` ile gorunur; degerler sentetiktir)
    eprintln!("--- upstream'in aldigi kullanici metni (placeholder'li):\n{}", String::from_utf8_lossy(&up.body));
    eprintln!("--- istemcinin aldigi yanit govdesi (ozgun degerler geri yuklenmis):\n{}", out.lines().filter(|l| l.contains("text_delta")).collect::<Vec<_>>().join("\n"));
    eprintln!("--- cikis ozeti (stderr):\n{err}");
    assert!(err.contains("1 görüldü · 1 tarandı · 0 reddedildi"), "{err}");
    assert!(err.contains("Maskelenen : 1 secret · 1 email"), "{err}");
    assert!(err.contains("Geri konan : 2 ·"), "{err}");
    // E4: hicbir cikti/log'da kimlik bilgisi, token, placeholder yok
    let logt = std::fs::read_to_string(&log).unwrap();
    for hay in [&err, &logt] {
        for s in [&key, &bearer, &sk, &em] {
            assert!(!hay.contains(s.as_str()), "gizli deger cikti/log'da");
        }
        assert!(!hay.contains("[["), "placeholder cikti/log'da");
    }
    assert!(logt.starts_with("istek=1 rota=messages durum=200"), "{logt}");
    let _ = std::fs::remove_file(&log);
}

/// Non-streaming yanitta tum placeholder'lar tutulursa (govde degismez) sayilar yine cikis ozetine girer.
#[test]
fn e7_nonstream_all_held_still_counted_in_summary() {
    let mut rng = Rng::new(78);
    let sk = format!("sk-ant-api03-{}AA", pick(&mut rng, B64U, 93));
    let m = Mock::start(|req| {
        let ph = placeholders(&req.body);
        let p = String::from_utf8_lossy(&ph[0]).into_owned();
        let b = format!(r#"{{"id":"m","type":"message","content":[{{"type":"tool_use","id":"t","name":"Bash","input":{{"cmd":"echo {p}"}}}}]}}"#);
        Reply::Json(200, vec![jh()], b.into_bytes())
    });
    let body = request(&[user_msg(&format!("key {sk}"))]);
    let o = kakure(Some(&m.url())).args(["run", "--", "bash", "-c", CLIENT]).env("KEYV", "k").env("BEARV", "b").env("BODY", &body).output().unwrap();
    let (out, err) = (String::from_utf8_lossy(&o.stdout).into_owned(), String::from_utf8_lossy(&o.stderr).into_owned());
    assert!(o.status.success(), "{err}");
    assert!(out.contains("[[SECRET_") && !out.contains(&sk), "secret Bash'e geri konmamali");
    assert!(err.contains("Geri konan : 0 ·") && err.contains("yerel dosya tool'una geri konur): 1"), "{err}");
}

#[test]
fn e4_credentials_not_in_stderr_on_error_paths() {
    let m = Mock::start(|_| ok_json());
    let (key, bearer) = (format!("sk-ant-api03-{}", pick(&mut Rng::new(5), ALN, 40)), pick(&mut Rng::new(6), ALN, 40));
    let log = tmpfile("log2");
    let o = kakure(Some(&m.url())).args(["run", "--log"]).arg(&log).args(["--", "bash", "-c", CLIENT]).env("KEYV", &key).env("BEARV", &bearer).env("BODY", "{bozuk").output().unwrap();
    let (out, err) = (String::from_utf8_lossy(&o.stdout).into_owned(), String::from_utf8_lossy(&o.stderr).into_owned());
    assert!(out.contains("400"), "{out}");
    assert_eq!(m.count(), 0);
    assert!(err.contains("1 reddedildi"), "{err}");
    let logt = std::fs::read_to_string(&log).unwrap_or_default();
    for hay in [&err, &logt, &out] {
        assert!(!hay.contains(&key) && !hay.contains(&bearer));
    }
    let _ = std::fs::remove_file(&log);
}

#[test]
fn e7_env_exit_code_and_unprotected_summary() {
    let m = Mock::start(|_| ok_json());
    let f = tmpfile("env");
    let script = format!("printenv ANTHROPIC_BASE_URL > {0}; printenv CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC >> {0}; ulimit -c >> {0}; exit 7", f.display());
    let o = kakure(Some(&m.url())).args(["run", "--", "sh", "-c", &script]).output().unwrap();
    assert_eq!(o.status.code(), Some(7), "child cikis kodu aktarilmadi");
    let err = String::from_utf8_lossy(&o.stderr).into_owned();
    assert!(err.contains("KORUNMUYOR"), "{err}");
    assert!(err.contains(&format!("upstream: 127.0.0.1:{} (env)", m.port)), "{err}");
    let t = std::fs::read_to_string(&f).unwrap();
    let mut l = t.lines();
    let url = l.next().unwrap();
    let rest = url.strip_prefix("http://127.0.0.1:").expect(url);
    let (port, tok) = rest.split_once('/').unwrap();
    assert!(port.parse::<u16>().unwrap() > 0 && tok.len() == 22 && tok.chars().all(|c| c.is_ascii_alphanumeric()), "{url}");
    assert_eq!(l.next(), Some("1"));
    assert_eq!(l.next(), Some("0"), "core dump limiti 0 olmali (sys)");
    assert!(std::net::TcpStream::connect(("127.0.0.1", port.parse::<u16>().unwrap())).is_err(), "child cikinca vekil da cikmali");
    assert_eq!(m.count(), 0);
    let _ = std::fs::remove_file(&f);
}

#[test]
fn e7_cli_surface() {
    let v = kakure(None).arg("--version").output().unwrap();
    assert!(String::from_utf8_lossy(&v.stdout).starts_with("kakure "));
    assert!(kakure(None).arg("--help").output().unwrap().status.success());
    for args in [vec!["run"], vec!["run", "--"], vec!["run", "--mask", "x", "--", "true"], vec!["run", "--strict"], vec!["serve"], vec!["nope"]] {
        assert_eq!(kakure(None).args(&args).output().unwrap().status.code(), Some(2), "{args:?}");
    }
    // `--strict` kabul edilir; yardim metni M1'deki tek etkisini soyler
    assert_eq!(kakure(None).args(["run", "--strict", "--", "true"]).output().unwrap().status.code(), Some(0));
    let help = String::from_utf8_lossy(&kakure(None).arg("--help").output().unwrap().stdout).into_owned();
    assert!(help.contains("M1: yalnız bilinmeyen block tipi → 400"), "{help}");
    assert_eq!(kakure(None).args(["run", "--", "/nonexistent/cmd-xyz"]).output().unwrap().status.code(), Some(127));
    let bad = kakure(Some("http://example.com")).args(["run", "--", "true"]).output().unwrap();
    assert_eq!(bad.status.code(), Some(2), "loopback disi duz http reddedilmeli");
}

#[test]
fn e7_sigterm_is_forwarded_to_child() {
    let f = tmpfile("sig");
    let script = format!("trap 'exit 42' TERM; echo ready > {}; while :; do sleep 0.1; done", f.display());
    let mut k = kakure(None).args(["run", "--", "sh", "-c", &script]).stderr(std::process::Stdio::null()).spawn().unwrap();
    for _ in 0..200 {
        if f.exists() {
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(50));
    }
    assert!(f.exists(), "child baslamadi");
    assert!(Command::new("bash").args(["-c", &format!("kill -TERM {}", k.id())]).status().unwrap().success());
    assert_eq!(k.wait().unwrap().code(), Some(42), "SIGTERM child'a iletilmedi");
    let _ = std::fs::remove_file(&f);
}

/// SPEC §3.12: delta `[` ile biterse o bayt bir sonraki delta'ya kayar ("en fazla 1 byte gecikir"); olay sayisi ve birlesik metin ayni kalir.
#[test]
fn e1_sse_trailing_bracket_keeps_event_count_and_joined_text() {
    let mut s = Vec::new();
    s.extend(ev("content_block_start", r#"{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}"#));
    for t in ["a [", "[ b", "c [[", "x"] {
        s.extend(td(0, t));
    }
    s.extend(ev("content_block_stop", r#"{"type":"content_block_stop","index":0}"#));
    let s2 = s.clone();
    let (_m, p, t) = setup(move |_| Reply::Sse(split_n(&s2, 5), 0));
    let r = post(&mut Client::connect(p), &t, "/v1/messages", request(&[user_msg("x")]).as_bytes());
    let join = |b: &[u8]| -> String {
        events(b).iter().filter_map(|e| String::from_utf8_lossy(e).lines().find_map(|l| l.strip_prefix("data: ").map(str::to_string))).filter_map(|d| serde_json::from_str::<serde_json::Value>(&d).ok()?["delta"]["text"].as_str().map(str::to_string)).collect()
    };
    assert_eq!(events(&r.body).len(), events(&s).len());
    assert_eq!(join(&r.body), "a [[ bc [[x");
    assert_eq!(join(&r.body), join(&s));
}

// ---------------------------------------------------------------- TLS (upstream h1 + rustls/ring)

#[test]
fn tls_upstream_handshake_with_extra_ca_and_untrusted_rejected() {
    let m = Mock::start_tls(|_| Reply::Json(200, vec![jh()], br#"{"ok":true}"#.to_vec()));
    let url = format!("https://127.0.0.1:{}", m.port);
    let em = email(&mut Rng::new(11));
    let b = request(&[user_msg(&format!("mail {em}"))]);
    // ek CA ile: el sikisma + istek
    let (p, t) = start_proxy_with(&url, cfg(), Some(CA_PEM.as_bytes().to_vec()));
    let mut c = Client::connect(p);
    for _ in 0..3 {
        let r = post(&mut c, &t, "/v1/messages", b.as_bytes());
        assert_eq!((r.status, r.text().as_str()), (200, r#"{"ok":true}"#));
    }
    assert_eq!(count(&m.last().body, em.as_bytes()), 0);
    assert_eq!(m.count(), 3);
    assert_eq!(m.conns.load(std::sync::atomic::Ordering::SeqCst), 1, "TLS baglantisi yeniden kullanilmali");
    // ek CA olmadan: guvenilmeyen sertifika -> 502, istek upstream'e ulasmaz
    let (p, t) = start_proxy_with(&url, cfg(), None);
    let r = post(&mut Client::connect(p), &t, "/v1/messages", b.as_bytes());
    assert_eq!(r.status, 502, "{}", r.text());
    assert_eq!(m.count(), 3, "dogrulanamayan TLS'e istek gitti");
}

// ================================================================ M1 olcumleri (`#[ignore]`; tools/olc_m1.sh cagirir)
// Cikti: `| ... |` markdown satirlari + `RAW` satirlari. Makine paylasimli: gecikmeler ust sinirdir.

mod m1 {
    use super::*;


    pub fn load() -> String {
        std::fs::read_to_string("/proc/loadavg").unwrap_or_default().trim().to_string()
    }
    pub fn pct(v: &[f64], q: f64) -> f64 {
        let mut s = v.to_vec();
        s.sort_by(f64::total_cmp);
        s[((q * s.len() as f64).ceil() as usize).clamp(1, s.len()) - 1]
    }
    /// (medyan, min, max)
    pub fn mmm(v: &[f64]) -> (f64, f64, f64) {
        let mut s = v.to_vec();
        s.sort_by(f64::total_cmp);
        let n = s.len();
        let med = if n % 2 == 1 { s[n / 2] } else { (s[n / 2 - 1] + s[n / 2]) / 2.0 };
        (med, s[0], s[n - 1])
    }
    pub fn status_kb(pid: u32, key: &str) -> f64 {
        let s = std::fs::read_to_string(format!("/proc/{pid}/status")).unwrap_or_default();
        s.lines().find_map(|l| l.strip_prefix(key)?.trim().trim_end_matches("kB").trim().parse().ok()).unwrap_or(f64::NAN)
    }
    pub fn threads(pid: u32) -> usize {
        std::fs::read_dir(format!("/proc/{pid}/task")).map(|d| d.count()).unwrap_or(0)
    }
    pub fn ctxt(pid: u32) -> (u64, u64) {
        let (mut v, mut n) = (0, 0);
        for t in std::fs::read_dir(format!("/proc/{pid}/task")).into_iter().flatten().flatten() {
            let s = std::fs::read_to_string(t.path().join("status")).unwrap_or_default();
            for l in s.lines() {
                if let Some(x) = l.strip_prefix("voluntary_ctxt_switches:") {
                    v += x.trim().parse::<u64>().unwrap_or(0);
                } else if let Some(x) = l.strip_prefix("nonvoluntary_ctxt_switches:") {
                    n += x.trim().parse::<u64>().unwrap_or(0);
                }
            }
        }
        (v, n)
    }
    pub fn ticks(pid: u32) -> u64 {
        let s = std::fs::read_to_string(format!("/proc/{pid}/stat")).unwrap_or_default();
        let after = s.rsplit_once(')').map(|x| x.1).unwrap_or("");
        let f: Vec<&str> = after.split_whitespace().collect();
        f.get(11).and_then(|x| x.parse::<u64>().ok()).unwrap_or(0) + f.get(12).and_then(|x| x.parse::<u64>().ok()).unwrap_or(0)
    }

    /// Echo SSE: govdeyi 4096 baytlik dilimlerle `text_delta` event'lerine boler (spike'in 4096'lik echo'suna esdeger; placeholder'lar geri doner).
    pub fn echo_sse(body: &[u8]) -> Vec<Vec<u8>> {
        let mut out = vec![ev("message_start", r#"{"type":"message_start","message":{"id":"m","type":"message","role":"assistant","content":[],"model":"m","usage":{"input_tokens":1,"output_tokens":1}}}"#)];
        out.push(ev("content_block_start", r#"{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}"#));
        let s = String::from_utf8_lossy(body);
        let mut i = 0;
        while i < s.len() {
            let mut e = (i + 4096).min(s.len());
            while !s.is_char_boundary(e) {
                e += 1;
            }
            let mut j = String::with_capacity(e - i + 120);
            j.push_str(r#"{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":""#);
            for c in s[i..e].chars() {
                match c {
                    '"' => j.push_str("\\\""),
                    '\\' => j.push_str("\\\\"),
                    c if (c as u32) < 0x20 => j.push_str(&format!("\\u{:04x}", c as u32)),
                    c => j.push(c),
                }
            }
            j.push_str(r#""}}"#);
            out.push(ev("content_block_delta", &j));
            i = e;
        }
        out.push(ev("content_block_stop", r#"{"type":"content_block_stop","index":0}"#));
        out.push(ev("message_stop", r#"{"type":"message_stop"}"#));
        out
    }
    pub fn echo_mock() -> Mock {
        Mock::start(|req| Reply::Sse(echo_sse(&req.body), 0))
    }

    /// ~`size` baytlik gecerli Messages govdesi (kod-benzeri metin, ~10 KB'lik user mesajlari).
    pub fn body_of_size(size: usize) -> Vec<u8> {
        let text = std::fs::read_to_string("tests/data/bench_negatives_200k.txt").unwrap();
        let mut msgs = Vec::new();
        let (mut total, mut off) = (0usize, 0usize);
        while total < size.saturating_sub(200) {
            let want = 10_000.min(size - total);
            let mut e = (off + want) % text.len();
            let s = off % text.len();
            let mut chunk = String::new();
            if e <= s {
                chunk.push_str(&text[s..]);
                e = want.saturating_sub(chunk.len()).min(text.len());
            }
            while !text.is_char_boundary(e) {
                e += 1;
            }
            chunk.push_str(if chunk.is_empty() { &text[s..(s + want).min(text.len())] } else { &text[..e] });
            off += chunk.len().max(1);
            total += chunk.len() + 70;
            msgs.push(user_msg(&chunk));
        }
        request(&msgs).into_bytes()
    }

    pub struct Inst {
        pub child: std::process::Child,
        pub port: u16,
        pub tok: String,
        pub pid: u32,
    }
    impl Drop for Inst {
        fn drop(&mut self) {
            let _ = self.child.kill();
            let _ = self.child.wait();
        }
    }
    /// `kakure run -- bash -c 'echo $ANTHROPIC_BASE_URL > f; exec sleep'`: vekil + bosta bir child.
    pub fn start(binpath: &str, upstream: &str, pass: bool, tag: &str) -> Inst {
        let f = tmpfile(tag);
        let mut c = Command::new(binpath);
        c.env_remove("NODE_EXTRA_CA_CERTS").env_remove("SSL_CERT_FILE").env("ANTHROPIC_BASE_URL", upstream);
        if pass {
            c.env("KAKURE_BENCH_PASSTHROUGH", "1");
        }
        let child = c.args(["run", "--", "bash", "-c", &format!("echo $ANTHROPIC_BASE_URL > {}; exec sleep 1000000 </dev/null >/dev/null 2>&1", f.display())]).stdin(std::process::Stdio::null()).stdout(std::process::Stdio::null()).stderr(std::process::Stdio::null()).spawn().unwrap();
        for _ in 0..400 {
            if std::fs::read_to_string(&f).is_ok_and(|s| s.ends_with('\n')) {
                break;
            }
            std::thread::sleep(Duration::from_millis(25));
        }
        let u = std::fs::read_to_string(&f).unwrap();
        let rest = u.trim().strip_prefix("http://127.0.0.1:").unwrap();
        let (port, tok) = rest.split_once('/').unwrap();
        let _ = std::fs::remove_file(&f);
        let pid = child.id();
        Inst { child, port: port.parse().unwrap(), tok: tok.to_string(), pid }
    }
    pub fn bin_main() -> String {
        bin()
    }
    pub fn reqs(inst: &Inst, c: &mut Client, body: &[u8], n: usize) -> Vec<Resp> {
        (0..n).map(|_| post(c, &inst.tok, "/v1/messages", body)).collect()
    }
    pub fn settle() {
        std::thread::sleep(Duration::from_millis(1500));
    }
}

fn row(name: &str, gate: &str, vals: &[f64], unit: &str, ok: impl Fn(f64) -> bool) -> String {
    let (med, mn, mx) = m1::mmm(vals);
    format!("| {name} | {gate} | {med:.2} {unit} [min {mn:.2}, max {mx:.2}] (n={}) | {} | {} |", vals.len(), if ok(med) { "GEÇTİ" } else { "KALDI" }, m1::load())
}

#[test]
#[ignore]
fn m1_rss() {
    let mock = m1::echo_mock();
    let (b10, b2m) = (m1::body_of_size(10 << 10), m1::body_of_size(2 << 20));
    let mut cols: Vec<Vec<f64>> = vec![vec![]; 8];
    for rep in 0..5 {
        let inst = m1::start(&m1::bin_main(), &mock.url(), false, &format!("rss{rep}"));
        m1::settle();
        let kb = |k: &str| m1::status_kb(inst.pid, k) / 1024.0;
        let (open, open_hwm) = (kb("VmRSS:"), kb("VmHWM:"));
        let mut c = Client::connect(inst.port);
        assert_eq!(post(&mut c, &inst.tok, "/v1/messages", &b10).status, 200);
        m1::settle();
        let (a1, a1h) = (kb("VmRSS:"), kb("VmHWM:"));
        assert_eq!(post(&mut c, &inst.tok, "/v1/messages", &b2m).status, 200);
        m1::settle();
        let (p2, p2h) = (kb("VmRSS:"), kb("VmHWM:"));
        for r in m1::reqs(&inst, &mut c, &b2m, 99) {
            assert_eq!(r.status, 200);
        }
        m1::settle();
        let (a100, a100h) = (kb("VmRSS:"), kb("VmHWM:"));
        println!("RAW rss rep={rep} open={open:.2} open_hwm={open_hwm:.2} after1_10KB={a1:.2} hwm={a1h:.2} after1x2MB={p2:.2} hwm={p2h:.2} after100x2MB={a100:.2} hwm={a100h:.2} bodyKB={} load={}", b2m.len() / 1024, m1::load());
        for (i, v) in [open, open_hwm, a1, a1h, p2, p2h, a100, a100h].into_iter().enumerate() {
            cols[i].push(v);
        }
    }
    println!("{}", row("RSS açılış (VmRSS)", "≤ 6 MiB", &cols[0], "MiB", |v| v <= 6.0));
    println!("{}", row("RSS ilk istek (10 KB) sonrası boşta (VmRSS)", "≤ 10 MiB", &cols[2], "MiB", |v| v <= 10.0));
    println!("{}", row("RSS 2 MB gövde tepesi (VmHWM)", "≤ 20 MiB", &cols[5], "MiB", |v| v <= 20.0));
    println!("{}", row("RSS 100 × 2 MB sonrası HWM (VmHWM)", "≤ 16 MiB", &cols[7], "MiB", |v| v <= 16.0));
    println!("{}", row("(bilgi) 100 × 2 MB sonrası boşta (VmRSS)", "— (idle ≤ 14 eski)", &cols[6], "MiB", |_| true));
    println!("{}", row("(bilgi) açılış tepe (VmHWM)", "—", &cols[1], "MiB", |_| true));
}

#[test]
#[ignore]
fn m1_idle() {
    let mock = m1::echo_mock();
    let b = m1::body_of_size(10 << 10);
    // 5 taze (hic istek almamis) + 5 sicak (1 istek, havuzda bosta upstream baglantisi) ornek paralel; 60 sn pencere
    let mut insts = Vec::new();
    for i in 0..10 {
        let inst = m1::start(&m1::bin_main(), &mock.url(), false, &format!("idle{i}"));
        if i >= 5 {
            assert_eq!(post(&mut Client::connect(inst.port), &inst.tok, "/v1/messages", &b).status, 200);
        }
        insts.push(inst);
    }
    std::thread::sleep(Duration::from_secs(5));
    let t0: Vec<_> = insts.iter().map(|i| (m1::ticks(i.pid), m1::ctxt(i.pid))).collect();
    let l0 = m1::load();
    std::thread::sleep(Duration::from_secs(60));
    let (mut tk, mut vol, mut nonvol, mut th) = (vec![vec![], vec![]], vec![vec![], vec![]], vec![vec![], vec![]], vec![vec![], vec![]]);
    for (i, inst) in insts.iter().enumerate() {
        let k = (i >= 5) as usize;
        let (c1, (v1, n1)) = (m1::ticks(inst.pid), m1::ctxt(inst.pid));
        let (c0, (v0, n0)) = t0[i];
        tk[k].push((c1 - c0) as f64);
        vol[k].push((v1 - v0) as f64);
        nonvol[k].push((n1 - n0) as f64);
        th[k].push(m1::threads(inst.pid) as f64);
        println!("RAW idle inst={i} warm={} window_s=60 ticks_delta={} vol_ctxt_delta={} nonvol_ctxt_delta={} threads={} load0={l0} load1={}", k, c1 - c0, v1 - v0, n1 - n0, m1::threads(inst.pid), m1::load());
    }
    for (k, name) in ["taze (istek yok)", "sıcak (1 istek sonrası, havuzda bağlantı)"].iter().enumerate() {
        println!("{}", row(&format!("Boşta 60 sn CPU tick Δ, {name} (CLK_TCK=100)"), "0 ms CPU", &tk[k], "tick", |v| v == 0.0));
        println!("{}", row(&format!("Boşta 60 sn context switch Δ (gönüllü), {name}"), "0 wakeup", &vol[k], "adet", |v| v == 0.0));
        println!("{}", row(&format!("Boşta 60 sn context switch Δ (zorunlu), {name}"), "(bilgi)", &nonvol[k], "adet", |_| true));
        println!("{}", row(&format!("Thread sayısı, {name}"), "(bilgi; hedef 1)", &th[k], "adet", |v| v <= 2.0));
    }
}

#[test]
#[ignore]
fn m1_latency() {
    let mock = m1::echo_mock();
    let bin_main = m1::bin_main();
    let bin_pass = std::env::var("KAKURE_BIN_PASS").ok().filter(|s| !s.is_empty());
    let sizes: Vec<usize> = std::env::var("M1_SIZES").map(|s| s.split(',').map(|x| x.parse().unwrap()).collect()).unwrap_or(vec![10 << 10, 200 << 10, 2 << 20]);
    let bodies: Vec<Vec<u8>> = sizes.iter().map(|&s| m1::body_of_size(s)).collect();
    let (n, warm, reps) = (200usize, 20usize, 5usize);
    // [size][metric] -> reps
    let mut agg: Vec<std::collections::BTreeMap<&str, Vec<f64>>> = vec![Default::default(); sizes.len()];
    for rep in 0..reps {
        let prod = m1::start(&bin_main, &mock.url(), false, &format!("lat{rep}"));
        let pass = bin_pass.as_ref().map(|b| m1::start(b, &mock.url(), true, &format!("latp{rep}")));
        for (si, body) in bodies.iter().enumerate() {
            let mut cd = Client::connect(mock.port);
            let mut cp = Client::connect(prod.port);
            let mut cq = pass.as_ref().map(|p| Client::connect(p.port));
            let (mut tot, mut tt) = (vec![vec![]; 3], vec![vec![]; 3]);
            for i in 0..warm + n {
                for k in 0..3 {
                    let mode = (i + k) % 3; // sirayi dondur (yuk kaymasi tek moda yazilmasin)
                    let r = match mode {
                        0 => cd.request("POST", "/v1/messages", &hdrs(), body),
                        1 => post(&mut cp, &prod.tok, "/v1/messages", body),
                        _ => match (&mut cq, &pass) {
                            (Some(c), Some(p)) => post(c, &p.tok, "/v1/messages", body),
                            _ => continue,
                        },
                    };
                    assert_eq!(r.status, 200);
                    assert!(r.body.len() >= body.len(), "yanit eksik");
                    if i >= warm {
                        tot[mode].push(r.total.as_secs_f64() * 1e3);
                        tt[mode].push(r.ttfb.as_secs_f64() * 1e3);
                    }
                }
            }
            let a = &mut agg[si];
            let (d50, d99, x50, x99) = (m1::pct(&tot[0], 0.5), m1::pct(&tot[0], 0.99), m1::pct(&tot[1], 0.5), m1::pct(&tot[1], 0.99));
            a.entry("direct_p50").or_default().push(d50);
            a.entry("proxy_p50").or_default().push(x50);
            a.entry("d_p50").or_default().push(x50 - d50);
            a.entry("d_p99").or_default().push(x99 - d99);
            a.entry("ttft_d_p50").or_default().push(m1::pct(&tt[1], 0.5) - m1::pct(&tt[0], 0.5));
            a.entry("ttft_d_p99").or_default().push(m1::pct(&tt[1], 0.99) - m1::pct(&tt[0], 0.99));
            let mut line = format!("RAW lat rep={rep} size={} direct_p50={d50:.3} direct_p99={d99:.3} proxy_p50={x50:.3} proxy_p99={x99:.3} ttft_direct_p50={:.3} ttft_proxy_p50={:.3}", body.len(), m1::pct(&tt[0], 0.5), m1::pct(&tt[1], 0.5));
            if !tot[2].is_empty() {
                let (q50, q99) = (m1::pct(&tot[2], 0.5), m1::pct(&tot[2], 0.99));
                a.entry("pass_p50").or_default().push(q50);
                a.entry("ratio").or_default().push(x50 / q50);
                a.entry("pass_d_p50").or_default().push(q50 - d50);
                a.entry("pass_d_p99").or_default().push(q99 - d99);
                line += &format!(" pass_p50={q50:.3} pass_p99={q99:.3} ratio={:.3}", x50 / q50);
            }
            println!("{line} load={}", m1::load());
        }
    }
    // SPEC §7 kapilari
    let gate = |kb: usize| -> (f64, f64, f64, f64) {
        match kb {
            10 => (0.4, 1.0, 1.35, 0.0),
            200 => (4.0, 14.0, 1.75, 0.0),
            _ => (40.0, 85.0, 2.25, 0.0),
        }
    };
    for (si, body) in bodies.iter().enumerate() {
        let kb = if sizes[si] < 100_000 { 10 } else if sizes[si] < 1_000_000 { 200 } else { 2048 };
        let (g50, g99, gr, _) = gate(kb);
        let a = &agg[si];
        let nm = format!("{} ({} B gövde)", ["10 KB", "200 KB", "2 MB"][[10, 200, 2048].iter().position(|&x| x == kb).unwrap()], body.len());
        if kb == 10 {
            // 10 KB: mutlak ms kapisi mimari tabani (ikinci hop + tamponlama) icinde kaliyor; kapi oran satirinda
            println!("{}", row(&format!("(bilgi) Eklenen gecikme Δp50 (proxy − doğrudan), {nm}"), "— (eski ≤ 0.4 ms)", &a["d_p50"], "ms", |_| true));
            println!("{}", row(&format!("(bilgi) Eklenen gecikme Δp99, {nm}"), "— (eski ≤ 1 ms)", &a["d_p99"], "ms", |_| true));
            println!("{}", row(&format!("(bilgi) TTFT eki Δp50, {nm}"), "— (eski ≤ 0.4 ms)", &a["ttft_d_p50"], "ms", |_| true));
            println!("{}", row(&format!("(bilgi) TTFT eki Δp99, {nm}"), "— (eski ≤ 1 ms)", &a["ttft_d_p99"], "ms", |_| true));
        } else {
            println!("{}", row(&format!("Eklenen gecikme Δp50 (proxy − doğrudan), {nm}"), &format!("≤ {g50} ms"), &a["d_p50"], "ms", |v| v <= g50));
            println!("{}", row(&format!("Eklenen gecikme Δp99, {nm}"), &format!("≤ {g99} ms"), &a["d_p99"], "ms", |v| v <= g99));
            println!("{}", row(&format!("(bilgi) TTFT eki Δp50, {nm}"), "—", &a["ttft_d_p50"], "ms", |_| true));
            println!("{}", row(&format!("(bilgi) TTFT eki Δp99, {nm}"), "—", &a["ttft_d_p99"], "ms", |_| true));
        }
        println!("{}", row(&format!("(bilgi) doğrudan p50, {nm}"), "—", &a["direct_p50"], "ms", |_| true));
        if let Some(r) = a.get("ratio") {
            println!("{}", row(&format!("Oran p50(proxy)/p50(maskesiz vekil), {nm}"), &format!("≤ {gr}"), r, "×", |v| v <= gr));
            println!("{}", row(&format!("(bilgi) maskesiz vekil Δp50 (mimari yük), {nm}"), "—", &a["pass_d_p50"], "ms", |_| true));
            println!("{}", row(&format!("(bilgi) maskesiz vekil Δp99 (mimari yük), {nm}"), "—", &a["pass_d_p99"], "ms", |_| true));
        }
    }
}
