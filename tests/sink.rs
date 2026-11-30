// SPDX-License-Identifier: Apache-2.0
//! SPEC §3.13 (M1): tool argumani restore'u sink'e bagli. SECRET yalniz LOCAL tool'a ve assistant metnine geri konur;
//! NET/MCP/UNKNOWN/SHELL'de placeholder yerinde kalir ("tut") ve sayacta gorunur. PII hucreleri tabloya gore.
mod common;
use common::*;
use kakure::restore::{restore_body, Counts, StreamRestorer};
use kakure::Redactor;
use serde_json::Value;

const KEY: [u8; 32] = [7; 32];

struct Fx {
    r: Redactor,
    tok: String,
    pem: String,
    email: String,
    p_tok: String,
    p_pem: String,
    p_email: String,
}

fn fixture() -> Fx {
    let mut rng = Rng::new(11);
    let (tok, pem, email) = (secret(&mut rng, 2), secret(&mut rng, 12), email(&mut rng));
    let mut r = Redactor::new(KEY);
    let out = r.redact(request(&[user_msg(&format!("{tok}\n{pem}\n{email}"))]).as_bytes()).unwrap().unwrap().to_vec();
    let ph = placeholders(&out);
    assert_eq!(ph.len(), 3);
    let s = |i: usize| String::from_utf8(ph[i].clone()).unwrap();
    let (p_tok, p_pem, p_email) = (s(0), s(1), s(2));
    assert!(p_tok.starts_with("[[SECRET_") && p_pem.starts_with("[[SECRET_") && p_email.starts_with("[[EMAIL_"));
    Fx { r, tok, pem, email, p_tok, p_pem, p_email }
}

/// (tool adi, secret geri konmali mi)
const NAMES: [(&str, bool); 12] = [
    ("Write", true),
    ("Edit", true),
    ("apply_patch", true),
    ("Bash", false),
    ("shell", false),
    ("WebFetch", false),
    ("web_search", false),
    ("mcp__x__y", false),
    ("mcp__", false),
    ("execute_command", false),
    ("write", true),
    ("bash", false), // buyuk/kucuk harf duyarli: tabloda yok -> UNKNOWN
];

fn input(fx: &Fx) -> String {
    format!(r#"{{"a":"x {} y","pem":"{}","e":"{}","c":{{"d":["{}"]}},"{}":"k"}}"#, fx.p_tok, fx.p_pem.replace('"', ""), fx.p_email, fx.p_tok, fx.p_tok)
}

fn check_input(fx: &Fx, name: &str, local: bool, inp: &Value, held: Option<u64>) {
    let s = |v: &Value| v.as_str().unwrap().to_string();
    // key konumundaki placeholder asla restore edilmez
    assert!(inp.as_object().unwrap().keys().any(|k| k == &fx.p_tok), "{name}: key restore edildi");
    if local {
        assert_eq!(s(&inp["a"]), format!("x {} y", fx.tok), "{name}");
        assert_eq!(s(&inp["pem"]), fx.pem.replace('"', ""), "{name}");
        assert_eq!(s(&inp["c"]["d"][0]), fx.tok, "{name}");
    } else {
        assert_eq!(s(&inp["a"]), format!("x {} y", fx.p_tok), "{name}: secret geri kondu");
        assert_eq!(s(&inp["pem"]), fx.p_pem, "{name}");
        assert_eq!(s(&inp["c"]["d"][0]), fx.p_tok, "{name}");
    }
    // email (PII, inert): her sink'te geri konur
    assert_eq!(s(&inp["e"]), fx.email, "{name}");
    if let Some(h) = held {
        assert_eq!(h, if local { 0 } else { 3 }, "{name}: tutulan sayaci");
    }
}

#[test]
fn nonstream_sink_table() {
    let fx = fixture();
    for (name, local) in NAMES {
        let resp = format!(
            r#"{{"type":"message","content":[{{"type":"text","text":"t {} {}"}},{{"type":"tool_use","id":"t","name":"{name}","input":{}}}]}}"#,
            fx.p_tok,
            fx.p_email,
            input(&fx)
        );
        let mut o = Vec::new();
        let mut c = Counts::default();
        assert!(restore_body(fx.r.vault(), resp.as_bytes(), &mut o, &mut c).unwrap(), "{name}");
        let v: Value = serde_json::from_slice(&o).unwrap();
        assert_eq!(v["content"][0]["text"], format!("t {} {}", fx.tok, fx.email), "{name}: assistant metni");
        check_input(&fx, name, local, &v["content"][1]["input"], Some(c.held));
    }
}

#[test]
fn nonstream_missing_or_odd_name_is_unknown() {
    let fx = fixture();
    // ad yok, ad sayi, ad kacisli ("Write" = Write: kacis cozulur -> LOCAL)
    for (nm, local) in [("", false), (r#""name":5,"#, false), (r#""name":"\u0057rite","#, true)] {
        let resp = format!(r#"{{"type":"message","content":[{{"type":"tool_use","id":"t",{nm}"input":{{"a":"{}"}}}}]}}"#, fx.p_tok);
        let mut o = Vec::new();
        let mut c = Counts::default();
        let ch = restore_body(fx.r.vault(), resp.as_bytes(), &mut o, &mut c).unwrap();
        assert_eq!(ch, local, "{nm}");
        if local {
            assert!(String::from_utf8(o).unwrap().contains(&fx.tok));
        }
    }
}

fn ev(name: &str, data: &str) -> String {
    format!("event: {name}\ndata: {data}\n\n")
}

fn stream(fx: &Fx, name: &str) -> String {
    let mut rng = Rng::new(5);
    let mut s = ev("content_block_start", r#"{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}"#);
    s += &ev("content_block_delta", &format!(r#"{{"type":"content_block_delta","index":0,"delta":{{"type":"text_delta","text":"t {} {}"}}}}"#, fx.p_tok, fx.p_email));
    s += &ev("content_block_stop", r#"{"type":"content_block_stop","index":0}"#);
    s += &ev("content_block_start", &format!(r#"{{"type":"content_block_start","index":1,"content_block":{{"type":"tool_use","id":"toolu_1","name":"{name}","input":{{}}}}}}"#));
    let j = input(fx);
    let cs: Vec<char> = j.chars().collect();
    let mut i = 0;
    while i < cs.len() {
        let n = rng.range(1, 7).min(cs.len() - i);
        let p: String = cs[i..i + n].iter().collect();
        s += &ev("content_block_delta", &format!(r#"{{"type":"content_block_delta","index":1,"delta":{{"type":"input_json_delta","partial_json":{}}}}}"#, js(&p)));
        i += n;
    }
    s += &ev("content_block_stop", r#"{"type":"content_block_stop","index":1}"#);
    s
}

#[test]
fn stream_sink_table() {
    let fx = fixture();
    for (name, local) in NAMES {
        let s = stream(&fx, name);
        for chunk in [s.len(), 13, 1] {
            let mut sr = StreamRestorer::new();
            let mut out = Vec::new();
            for p in s.as_bytes().chunks(chunk) {
                sr.feed(fx.r.vault(), p, &mut out);
            }
            sr.finish(&mut out);
            let (mut text, mut args) = (String::new(), String::new());
            for e in String::from_utf8(out).unwrap().split("\n\n").filter(|e| !e.is_empty()) {
                let v: Value = serde_json::from_str(e.lines().find_map(|l| l.strip_prefix("data: ")).unwrap()).unwrap();
                text += v["delta"]["text"].as_str().unwrap_or("");
                args += v["delta"]["partial_json"].as_str().unwrap_or("");
            }
            assert_eq!(text, format!("t {} {}", fx.tok, fx.email), "{name}/{chunk}");
            let inp: Value = serde_json::from_str(&args).unwrap_or_else(|_| panic!("{name}: gecersiz JSON {args}"));
            check_input(&fx, name, local, &inp, Some(sr.counts.held));
        }
    }
}

#[test]
fn parsed_debug_hides_id() {
    let fx = fixture();
    let p = kakure::restore::parse_placeholder(fx.p_tok.as_bytes());
    assert!(matches!(p, kakure::restore::Parsed::Full { .. }));
    let id = &fx.p_tok["[[SECRET_".len()..fx.p_tok.len() - 2];
    assert!(!format!("{p:?}").contains(id));
}

// ---- hedef yalniz ust duzey content block'tan turetilir (ic ice type/name sink'i baypas edemez)

fn nonstream(v: &kakure::Vault, resp: &str) -> String {
    let mut o = Vec::new();
    let mut c = Counts::default();
    let ch = restore_body(v, resp.as_bytes(), &mut o, &mut c).unwrap();
    if ch { String::from_utf8(o).unwrap() } else { resp.to_string() }
}

fn stream_args(v: &kakure::Vault, name: &str, input: &str, chunk: usize) -> String {
    let mut s = ev("content_block_start", &format!(r#"{{"type":"content_block_start","index":0,"content_block":{{"type":"tool_use","id":"toolu_1","name":"{name}","input":{{}}}}}}"#));
    let cs: Vec<char> = input.chars().collect();
    for p in cs.chunks(chunk) {
        let p: String = p.iter().collect();
        s += &ev("content_block_delta", &format!(r#"{{"type":"content_block_delta","index":0,"delta":{{"type":"input_json_delta","partial_json":{}}}}}"#, js(&p)));
    }
    s += &ev("content_block_stop", r#"{"type":"content_block_stop","index":0}"#);
    let mut sr = StreamRestorer::new();
    let mut out = Vec::new();
    sr.feed(v, s.as_bytes(), &mut out);
    sr.finish(&mut out);
    let mut args = String::new();
    for e in String::from_utf8(out).unwrap().split("\n\n").filter(|e| !e.is_empty()) {
        let v: Value = serde_json::from_str(e.lines().find_map(|l| l.strip_prefix("data: ")).unwrap()).unwrap();
        args += v["delta"]["partial_json"].as_str().unwrap_or("");
    }
    args
}

#[test]
fn embedded_blocks_cannot_bypass_sink() {
    let fx = fixture();
    let p = &fx.p_tok;
    let t = |ty: &str, nm: &str, inner: &str| format!(r#"{{"x":{{"type":"{ty}","name":"{nm}","input":{{"a":"{inner}"}},"text":"{inner}"}}}}"#);
    let blocks = |inner: &str| format!(r#"{{"blocks":[{{"type":"text","text":"{inner}"}}]}}"#);
    // (dis tool adi, input, restore beklenir mi)
    let mut cases: Vec<(&str, String, bool)> = vec![
        ("mcp__slack__post", blocks(p), false),
        ("Bash", t("tool_use", "Write", p), false),
        ("Write", t("tool_use", "Bash", p), true),
    ];
    for n in ["Bash", "WebFetch", "mcp__a__b", "unknown_tool", "Write"] {
        cases.push((n, t("text", "", p), n == "Write"));
    }
    for (name, inp, local) in &cases {
        let resp = format!(r#"{{"content":[{{"type":"tool_use","id":"t","name":"{name}","input":{inp}}}]}}"#);
        let o = nonstream(fx.r.vault(), &resp);
        assert_eq!(o.contains(&fx.tok), *local, "nonstream {name} {inp}: {o}");
        assert_eq!(o.contains(p.as_str()), !*local, "nonstream {name} {inp}: {o}");
        for chunk in [inp.len(), 5] {
            let a = stream_args(fx.r.vault(), name, inp, chunk);
            assert_eq!(a.contains(&fx.tok), *local, "stream {name} {inp}: {a}");
            assert_eq!(a.contains(p.as_str()), !*local, "stream {name} {inp}: {a}");
        }
    }
}

#[test]
fn only_top_level_blocks_are_destinations() {
    let fx = fixture();
    let p = &fx.p_tok;
    for resp in [
        format!(r#"{{"error":{{"content":[{{"type":"text","text":"{p}"}}]}}}}"#),
        format!(r#"{{"content":[{{"type":"tool_result","content":[{{"type":"text","text":"{p}"}}]}}]}}"#),
        format!(r#"{{"content":[{{"type":"text","meta":{{"type":"text","text":"{p}"}}}}]}}"#),
        format!(r#"{{"content":[[{{"type":"text","text":"{p}"}}]]}}"#),
        // hedef kosulunun her kolu ayri ayri: holder != content, parent != kok, derinlik != 3
        format!(r#"{{"messages":[{{"type":"text","text":"{p}"}}]}}"#),
        format!(r#"{{"error":{{"content":{{"type":"text","text":"{p}"}}}}}}"#),
        format!(r#"{{"meta":{{"x":{{"type":"text","text":"{p}"}}}}}}"#),
        format!(r#"{{"messages":[{{"type":"tool_use","id":"t","name":"Write","input":{{"a":"{p}"}}}}]}}"#),
    ] {
        let o = nonstream(fx.r.vault(), &resp);
        assert_eq!(o, resp, "dokunulmamali");
    }
}

#[test]
fn non_inert_pii_follows_sink_table() {
    let mut v = kakure::Vault::new(KEY);
    v.begin_request();
    for val in ["foo; rm -rf x", "-rf", "say \"hi\" now"] {
        let ix = v.intern(kakure::Type::Term, val.as_bytes(), 1).unwrap();
        let mut ph = Vec::new();
        v.write_placeholder(ix, &mut ph);
        let ph = String::from_utf8(ph).unwrap();
        let inp = format!(r#"{{"a":"{ph}"}}"#);
        // SPEC §3.13: SHELL/UNKNOWN/MCP tut; LOCAL ve NET (WebFetch) geri koy
        for (name, restored) in [("Bash", false), ("unknown_tool", false), ("mcp__a__b", false), ("Write", true), ("WebFetch", true)] {
            let resp = format!(r#"{{"content":[{{"type":"tool_use","id":"t","name":"{name}","input":{inp}}}]}}"#);
            let o = nonstream(&v, &resp);
            let got: Value = serde_json::from_str(&o).unwrap();
            let a = got["content"][0]["input"]["a"].as_str().unwrap().to_string();
            assert_eq!(a, if restored { val.to_string() } else { ph.clone() }, "nonstream {name} {val}");
            let a = stream_args(&v, name, &inp, 4);
            let a: Value = serde_json::from_str(&a).unwrap();
            assert_eq!(a["a"].as_str().unwrap(), if restored { val } else { ph.as_str() }, "stream {name} {val}");
        }
    }
}
