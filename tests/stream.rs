// SPDX-License-Identifier: Apache-2.0
//! I5: SSE stream restore -- her bayt ofsetinde bolme + 1000 tohumlu rastgele cok-parcali bolme; hold-back <= L_MAX-1; bozuk placeholder dokunulmaz.
mod common;
use common::*;
use kakure::restore::StreamRestorer;
use kakure::vault::L_MAX;
use kakure::{Redactor, Vault};
use serde_json::Value;

struct Fx {
    r: Redactor,
    email: String,
    tok: String,
    pem: String,
    p_email: String,
    p_tok: String,
    p_pem: String,
}

fn fixture() -> Fx {
    let mut rng = Rng::new(42);
    let (email, tok, pem) = (email(&mut rng), secret(&mut rng, 2), secret(&mut rng, 12));
    let mut r = Redactor::new(KEY);
    let out = r.redact(request(&[user_msg(&format!("{email} {tok}\n{pem}"))]).as_bytes()).unwrap().unwrap().to_vec();
    let ph = placeholders(&out);
    assert_eq!(ph.len(), 3);
    let s = |i: usize| String::from_utf8(ph[i].clone()).unwrap();
    Fx { r, email, tok, pem, p_email: s(0), p_tok: s(1), p_pem: s(2) }
}

fn ev(name: &str, data: &str) -> String {
    format!("event: {name}\ndata: {data}\n\n")
}
fn delta(i: usize, kind: &str, key: &str, val: &str) -> String {
    ev("content_block_delta", &format!(r#"{{"type":"content_block_delta","index":{i},"delta":{{"type":"{kind}","{key}":{}}}}}"#, js(val)))
}
fn pieces(rng: &mut Rng, s: &str) -> Vec<String> {
    let cs: Vec<char> = s.chars().collect();
    let mut out = Vec::new();
    let mut i = 0;
    while i < cs.len() {
        let n = rng.range(1, 9).min(cs.len() - i);
        out.push(cs[i..i + n].iter().collect());
        i += n;
    }
    out
}

/// Tam SSE akisi (thinking + text + tool_use) ve tool argumani J (restore oncesi).
fn stream(fx: &Fx, seed: u64) -> (String, String, String) {
    let mut rng = Rng::new(seed);
    let text = format!(
        "Hi {}, key {}! [[ -n x ]] a[[1,2]] [[EMAIL_zzzzzzzzzz]] [EMAIL_x] [[email_abcdefghij]] \"q\" \\ \u{e9}\u{1f600} end\n{} [[SEC",
        fx.p_email, fx.p_tok, fx.p_pem
    );
    let j = format!(r#"{{"command":"echo {}","pem":"{}","bad":"[[EMAIL_notfound12]]","{}":"kv","n":3}}"#, fx.p_email, fx.p_pem, fx.p_email);
    let mut s = String::new();
    s += &ev("message_start", r#"{"type":"message_start","message":{"id":"msg_1","type":"message","role":"assistant","content":[],"model":"m","usage":{"input_tokens":1,"output_tokens":1}}}"#);
    s += &ev("content_block_start", r#"{"type":"content_block_start","index":0,"content_block":{"type":"thinking","thinking":""}}"#);
    for p in pieces(&mut rng, &format!("think {} and {}", fx.p_tok, fx.p_email)) {
        s += &delta(0, "thinking_delta", "thinking", &p);
    }
    s += &delta(0, "signature_delta", "signature", &format!("Eq{}", fx.p_tok));
    s += &ev("content_block_stop", r#"{"type":"content_block_stop","index":0}"#);
    s += &ev("content_block_start", r#"{"type":"content_block_start","index":1,"content_block":{"type":"text","text":""}}"#);
    s += &ev("ping", r#"{"type": "ping"}"#);
    for (k, p) in pieces(&mut rng, &text).into_iter().enumerate() {
        s += &delta(1, "text_delta", "text", &p);
        if k % 5 == 2 {
            s += &ev("ping", r#"{"type": "ping"}"#);
        }
    }
    s += &ev("content_block_stop", r#"{"type":"content_block_stop","index":1}"#);
    s += &ev("content_block_start", r#"{"type":"content_block_start","index":2,"content_block":{"type":"tool_use","id":"toolu_1","name":"Bash","input":{}}}"#);
    for p in pieces(&mut rng, &j) {
        s += &delta(2, "input_json_delta", "partial_json", &p);
    }
    s += &ev("content_block_stop", r#"{"type":"content_block_stop","index":2}"#);
    s += &ev("message_delta", r#"{"type":"message_delta","delta":{"stop_reason":"tool_use"},"usage":{"output_tokens":9}}"#);
    s += &ev("message_stop", r#"{"type":"message_stop"}"#);
    (s, text, j)
}

fn run(v: &Vault, parts: &[&[u8]]) -> (Vec<u8>, usize) {
    let mut sr = StreamRestorer::new();
    let mut out = Vec::new();
    for p in parts {
        sr.feed(v, p, &mut out);
    }
    sr.finish(&mut out);
    (out, sr.max_carry)
}

fn events(b: &[u8]) -> Vec<Value> {
    String::from_utf8(b.to_vec()).unwrap().split("\n\n").filter(|e| !e.is_empty()).map(|e| serde_json::from_str(e.lines().find_map(|l| l.strip_prefix("data: ")).unwrap()).unwrap()).collect()
}

#[test]
fn stream_semantics() {
    let fx = fixture();
    let (s, text, j) = stream(&fx, 1);
    let (out, mc) = run(fx.r.vault(), &[s.as_bytes()]);
    assert!(mc < L_MAX);
    let (ie, oe) = (events(s.as_bytes()), events(&out));
    assert_eq!(ie.len(), oe.len(), "event sayisi/sirasi degismemeli (sentez/dusurme yok)");
    // ping bekleyen event'i atlayip aninda gecer (SPEC §3.12 madde 5); geri kalan siralama ayni
    let np = |v: &[Value]| v.iter().filter(|e| e["type"] != "ping").cloned().collect::<Vec<_>>();
    assert_eq!(ie.len() - np(&ie).len(), oe.len() - np(&oe).len());
    for (a, b) in np(&ie).iter().zip(&np(&oe)) {
        assert_eq!(a["type"], b["type"]);
        assert_eq!(a["index"], b["index"]);
    }
    // thinking / signature: bayt-ozdes (I4, yanit yonu)
    let strip = |b: &[u8]| -> Vec<String> { String::from_utf8(b.to_vec()).unwrap().split("\n\n").filter(|e| e.contains("thinking_delta") || e.contains("signature_delta")).map(String::from).collect() };
    assert_eq!(strip(s.as_bytes()), strip(&out));
    assert_eq!(strip(&out).len(), pieces_count(&s, "thinking_delta") + 1);
    // text: restore; bozuklar dokunulmadi; sondaki yarim onek aynen
    let got: String = oe.iter().filter(|e| e["delta"]["type"] == "text_delta").map(|e| e["delta"]["text"].as_str().unwrap()).collect();
    let want = text.replace(&fx.p_email, &fx.email).replace(&fx.p_tok, &fx.tok).replace(&fx.p_pem, &fx.pem);
    assert_eq!(got, want);
    assert!(got.contains("[[EMAIL_zzzzzzzzzz]]") && got.contains("[EMAIL_x]") && got.contains("[[email_abcdefghij]]") && got.ends_with("[[SEC"));
    // tool: tum argumanlar son delta'da, yalniz inert deger (email) restore; anahtar, PEM ve bilinmeyen id kalir
    let tj: Vec<&Value> = oe.iter().filter(|e| e["delta"]["type"] == "input_json_delta").collect();
    let n_in = ie.iter().filter(|e| e["delta"]["type"] == "input_json_delta").count();
    assert_eq!(tj.len(), n_in);
    assert!(tj[..n_in - 1].iter().all(|e| e["delta"]["partial_json"] == ""));
    let joined: String = tj.iter().map(|e| e["delta"]["partial_json"].as_str().unwrap()).collect();
    let v: Value = serde_json::from_str(&joined).unwrap();
    assert_eq!(v["command"], format!("echo {}", fx.email));
    assert_eq!(v["pem"], fx.p_pem.as_str());
    assert_eq!(v["bad"], "[[EMAIL_notfound12]]");
    assert_eq!(v[fx.p_email.as_str()], "kv");
    assert_eq!(v["n"], 3);
    let _ = j;
}

fn pieces_count(s: &str, kind: &str) -> usize {
    s.matches(&format!(r#""type":"{kind}""#)).count()
}

#[test]
fn i5_every_byte_split() {
    let fx = fixture();
    for seed in [1u64, 2, 3].into_iter().take(if quick() { 1 } else { 3 }) {
        let (s, _, _) = stream(&fx, seed);
        let b = s.as_bytes();
        let (want, _) = run(fx.r.vault(), &[b]);
        for i in (0..=b.len()).step_by(if quick() { 7 } else { 1 }) {
            let (got, mc) = run(fx.r.vault(), &[&b[..i], &b[i..]]);
            assert!(got == want, "seed {seed}: bolme {i} farkli cikti");
            assert!(mc < L_MAX, "hold-back {mc} >= L_MAX");
        }
        // bayt bayt
        let parts: Vec<&[u8]> = b.chunks(1).collect();
        assert!(run(fx.r.vault(), &parts).0 == want);
    }
}

#[test]
fn i5_random_multi_part_splits() {
    let fx = fixture();
    let (s, _, _) = stream(&fx, 9);
    let b = s.as_bytes();
    let (want, _) = run(fx.r.vault(), &[b]);
    let mut rng = Rng::new(77);
    for _ in 0..scale(1000) {
        let k = rng.range(2, 40);
        let mut cuts: Vec<usize> = (0..k).map(|_| rng.below(b.len() + 1)).collect();
        cuts.sort_unstable();
        let mut parts: Vec<&[u8]> = Vec::new();
        let mut p = 0;
        for c in cuts.iter().copied().chain([b.len()]) {
            parts.push(&b[p..c]);
            p = c;
        }
        let (got, mc) = run(fx.r.vault(), &parts);
        assert!(got == want, "rastgele bolme farkli: {cuts:?}");
        assert!(mc < L_MAX);
    }
}

#[test]
fn holdback_reaches_but_never_exceeds_lmax_minus_1() {
    let fx = fixture();
    // bilinmeyen ama gramere uyan, en uzun TYPE (SECRET): 20 bayt onek, sonra kapanis
    let a = "x[[SECRET_abcdefghij]";
    let s = delta(0, "text_delta", "text", a) + &delta(0, "text_delta", "text", "] y") + &ev("content_block_stop", r#"{"type":"content_block_stop","index":0}"#);
    let (out, mc) = run(fx.r.vault(), &[s.as_bytes()]);
    assert_eq!(mc, L_MAX - 1);
    assert_eq!(events(&out).len(), 3);
    assert_eq!(events(&out)[0]["delta"]["text"], "x");
    assert_eq!(events(&out)[1]["delta"]["text"], "[[SECRET_abcdefghij]] y");
    // akis sonunda tamamlanmamis onek aynen cikar
    let s2 = delta(0, "text_delta", "text", "end [[SECRET_abcdefghi");
    let (out2, _) = run(fx.r.vault(), &[s2.as_bytes()]);
    assert_eq!(out2, s2.as_bytes());
}

#[test]
fn single_char_deltas_keep_event_count() {
    let fx = fixture();
    let t = format!("a {} b", fx.p_email);
    let mut s = String::new();
    for c in t.chars() {
        s += &delta(0, "text_delta", "text", &c.to_string());
    }
    s += &ev("content_block_stop", r#"{"type":"content_block_stop","index":0}"#);
    let (out, mc) = run(fx.r.vault(), &[s.as_bytes()]);
    assert!(mc < L_MAX);
    let oe = events(&out);
    assert_eq!(oe.len(), t.chars().count() + 1);
    let got: String = oe.iter().filter_map(|e| e["delta"]["text"].as_str()).collect();
    assert_eq!(got, format!("a {} b", fx.email));
}

#[test]
fn zero_copy_fast_path_counts() {
    let fx = fixture();
    let mut s = String::new();
    for _ in 0..10 {
        s += &delta(0, "text_delta", "text", "plain text without brackets");
    }
    let mut sr = StreamRestorer::new();
    let mut out = Vec::new();
    sr.feed(fx.r.vault(), s.as_bytes(), &mut out);
    sr.finish(&mut out);
    assert_eq!(out, s.as_bytes());
    assert_eq!(sr.counts.zero_copy_events, 10);
}

#[test]
fn crlf_and_garbage_pass_through() {
    let fx = fixture();
    let s = format!(": comment\r\n\r\nevent: x\r\ndata: not json\r\n\r\ndata: {{\"type\":\"content_block_delta\",\"index\":0,\"delta\":{{\"type\":\"text_delta\",\"text\":\"{}\"}}}}\r\n\r\nrandom tail without newline", fx.p_email);
    let (out, _) = run(fx.r.vault(), &[s.as_bytes()]);
    let want = s.replace(&fx.p_email, &fx.email);
    assert_eq!(String::from_utf8(out).unwrap(), want);
}

/// SPEC §7 lineerlik kapisi (sure degil, sayac): tamamlanmamis event her feed'de bastan taranmaz.
fn big_event(n: usize) -> Vec<u8> {
    let mut e = b"event: content_block_delta\ndata: {\"type\":\"content_block_delta\",\"index\":0,\"delta\":{\"type\":\"text_delta\",\"text\":\"".to_vec();
    e.resize(e.len() + n, b'a');
    e.extend_from_slice(b"\"}}\n\n");
    e
}

fn work(v: &Vault, ev: &[u8], chunk: usize) -> u64 {
    let mut sr = StreamRestorer::new();
    let mut out = Vec::new();
    for p in ev.chunks(chunk) {
        sr.feed(v, p, &mut out);
    }
    sr.finish(&mut out);
    assert_eq!(out, ev, "cikti ozdes olmali");
    sr.work
}

#[test]
fn restorer_is_linear_in_event_size() {
    let fx = fixture();
    let n = if quick() { 256 << 10 } else { 2 << 20 };
    let (e1, e2) = (big_event(n), big_event(2 * n));
    let (whole, small, small2) = (work(fx.r.vault(), &e1, e1.len()), work(fx.r.vault(), &e1, 64), work(fx.r.vault(), &e2, 64));
    let len = e1.len() as u64;
    assert!(whole <= 3 * len, "tek parca: {whole} bayt, girdi {len}");
    assert!(small <= 3 * len, "64 B parca: {small} bayt, girdi {len}");
    assert!(small2 * 10 <= small * 22, "n iki katina cikinca {small} -> {small2} (> 2.2x)");
    // parca boyutu kuculunce is artmaz
    let (c1, c2) = (work(fx.r.vault(), &e1, 1024), work(fx.r.vault(), &e1, 16));
    assert!(c2 <= c1 + c1 / 10 + 1024, "parca 1024 -> 16: {c1} -> {c2}");
}
