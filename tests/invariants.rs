// SPDX-License-Identifier: Apache-2.0
//! SPEC §1 invariant'lari I1-I7 (brief). Degerler test aninda uretilir; gercek anahtar/PII yok.
mod common;
use common::*;
use kakure::restore::{restore_body, restore_text};
use kakure::{Error, Redactor};
use serde_json::Value;

fn red(r: &mut Redactor, body: &str) -> Vec<u8> {
    match r.redact(body.as_bytes()).unwrap() {
        Some(b) => b.to_vec(),
        None => body.as_bytes().to_vec(),
    }
}

/// Rastgele konusma: degerler (secret/email) user/system/tool_result'ta dogar, assistant'ta aynen yanki olarak geri gelir.
fn conv(rng: &mut Rng, with_pem: bool) -> (String, Vec<String>) {
    let mut vals: Vec<String> = Vec::new();
    let words = ["alpha", "beta", "deploy", "config", "the", "build", "error:", "see", "file.rs", "line", "42", "ok"];
    let text = |rng: &mut Rng, vals: &mut Vec<String>| {
        let mut t = String::new();
        for _ in 0..rng.range(2, 12) {
            if rng.chance(1, 5) {
                let v = if rng.chance(1, 3) {
                    email(rng)
                } else {
                    let mut k = rng.below(SECRET_KINDS);
                    if !with_pem && k == 12 {
                        k = 2;
                    }
                    secret(rng, k)
                };
                t.push_str(&v);
                vals.push(v);
            } else {
                t.push_str(rng.pick(&words));
            }
            t.push(' ');
        }
        t
    };
    let mut msgs = Vec::new();
    let n = rng.range(1, 3);
    for k in 0..n {
        let t = text(rng, &mut vals);
        msgs.push(match rng.below(3) {
            0 => user_msg(&t),
            1 => format!(r#"{{"role":"user","content":[{{"type":"tool_result","tool_use_id":"toolu_{k}","content":{}}}]}}"#, js(&t)),
            _ => format!(
                r#"{{"role":"user","content":[{{"type":"tool_result","tool_use_id":"toolu_{k}","content":[{{"type":"text","text":{}}}]}}]}}"#,
                js(&t)
            ),
        });
        if !vals.is_empty() && rng.chance(2, 3) {
            let echo = rng.pick(&vals).clone();
            msgs.push(if rng.chance(1, 2) {
                asst_msg(&format!("I saw {echo} there"))
            } else {
                format!(r#"{{"role":"assistant","content":[{{"type":"tool_use","id":"toolu_{k}","name":"Bash","input":{{"cmd":{},"n":3}}}}]}}"#, js(&format!("echo {echo}")))
            });
        }
    }
    if msgs.last().is_some_and(|m| m.contains(r#""assistant""#)) {
        msgs.push(user_msg("thanks"));
    }
    let sys = if rng.chance(1, 2) { format!(r#""system":{},"#, js(&text(rng, &mut vals))) } else { String::new() };
    (format!(r#"{{{sys}"model":"claude-test","max_tokens":64,"messages":[{}]}}"#, msgs.join(",")), vals)
}

// ---------------------------------------------------------------- I1
#[test]
fn i1_passthrough_is_byte_identical() {
    let mut r = Redactor::new(KEY);
    let bodies = [
        // bosluk, anahtar sirasi, kacis bicimi, sayi yazimi
        "{\n\t\"model\" : \"m\",\r\n  \"max_tokens\":1E+2 , \"temperature\": -0.0,\n \"messages\":[ { \"content\" : [ {\"text\":\"h\\u00e9llo \\/ \\ud83d\\ude00 \\u0041 caf\\u00e9\", \"type\":\"text\"} ] , \"role\":\"user\"} ] }\n",
        r#"{"messages":[{"role":"user","content":"ghp_short AKIAIOSFODNN7EXAMPLE user@example.com noreply@corp.io a@b [[ -n x ]] arr[[1,2]] eyJ.bad.tok"}],"model":"m"}"#,
        r#"{"model":"m","messages":[{"role":"user","content":[{"type":"image","source":{"type":"base64","media_type":"image/png","data":"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="}}]}],"stop_sequences":["\n\n"],"metadata":{"user_id":"ghp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}"#,
        r#"{"model":"m","tools":[{"name":"ghp_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz","input_schema":{"type":"object","properties":{"type":{"type":"string"},"name":{"enum":["a","b"]}}}}],"messages":[]}"#,
        r#"{"model":"m","messages":[{"role":"user","content":"x"}],"n":123456789012345678901234567890,"f":1.5e-10,"z":null,"t":true,"e":[],"o":{}}"#,
    ];
    for b in bodies {
        assert!(r.redact(b.as_bytes()).unwrap().is_none(), "eslesmemeli: {b}");
    }
    // rastgele iyi huylu govdeler (near-miss'ler dahil)
    let mut rng = Rng::new(1);
    let near = ["ghp_", "AKIA", "sk-ant-", "hf_abc", "eyJhbGci", "-----BEGIN", "user@localhost", "x@y.", "@", "[[", "[[SECRET_", "[[SECRET_abcdefghi", "://", "Bearer ", "password"];
    for _ in 0..scale(500) {
        let mut t = String::new();
        for _ in 0..rng.range(1, 30) {
            t.push_str(match rng.below(4) {
                0 => rng.pick(&near),
                1 => "lorem",
                2 => "12345",
                _ => "\u{e9}\u{65e5}\u{672c}",
            });
            t.push(if rng.chance(1, 4) { '\n' } else { ' ' });
        }
        let b = request(&[user_msg(&t), asst_msg(&t), user_msg(&t)]);
        assert!(r.redact(b.as_bytes()).unwrap().is_none(), "near-miss maskelendi: {t:?}");
    }
}

#[test]
fn i1_bytes_outside_spans_untouched() {
    let mut rng = Rng::new(2);
    let mut r = Redactor::new(KEY);
    for _ in 0..scale(200) {
        let (body, vals) = conv(&mut rng, false);
        let out = red(&mut r, &body);
        // her deger yerine placeholder: placeholder'lari geri koyunca govde bayt-bayt ayni olmali
        let mut back = Vec::new();
        restore_text(r.vault(), &out, &mut back);
        assert_eq!(back, body.as_bytes());
        for v in &vals {
            assert_eq!(count(&out, v.as_bytes()), 0, "deger sizdi");
        }
    }
}

// ---------------------------------------------------------------- I2
#[test]
fn i2_round_trip_text_and_tool_args() {
    let mut rng = Rng::new(3);
    let mut r = Redactor::new(KEY);
    for _ in 0..scale(300) {
        let (body, vals) = conv(&mut rng, false);
        let out = red(&mut r, &body);
        assert_eq!(vals.is_empty(), out == body.as_bytes());
        let mut back = Vec::new();
        restore_text(r.vault(), &out, &mut back);
        assert_eq!(back, body.as_bytes());
    }
}

fn text_leaf_raw(body: &[u8]) -> Vec<u8> {
    let mut w = kakure::walk::Walker::new();
    w.walk(body).unwrap();
    let l = w.leaves.iter().find(|l| l.key == kakure::walk::TEXT).unwrap();
    body[l.range()].to_vec()
}

#[test]
fn i2_round_trip_json_escaping() {
    let mut rng = Rng::new(4);
    let mut r = Redactor::new(KEY);
    let pem = secret(&mut rng, 12);
    let mail = email(&mut rng);
    let text = format!("k \"q\" \\ \u{e9}\u{1f600}\n{pem}\nmail {mail}\ttab");
    for enc in [js(&text), js_ascii(&text)] {
        let body = format!(r#"{{"model":"m","messages":[{{"role":"user","content":[{{"type":"text","text":{enc}}}]}}]}}"#);
        let out = red(&mut r, &body);
        assert_ne!(out, body.as_bytes());
        assert_eq!(count(&out, mail.as_bytes()), 0);
        assert_eq!(count(&out, b"PRIVATE KEY"), 0);
        // yanit: ayni (kacisli) metin text blogunda geri gelir
        let resp = format!(r#"{{"id":"m","type":"message","role":"assistant","content":[{{"type":"text","text":"{}"}}]}}"#, String::from_utf8(text_leaf_raw(&out)).unwrap());
        let mut o = Vec::new();
        assert!(restore_body(r.vault(), resp.as_bytes(), &mut o, &mut Default::default()).unwrap());
        let v: Value = serde_json::from_slice(&o).expect("restore sonrasi gecerli JSON");
        assert_eq!(v["content"][0]["text"].as_str().unwrap(), text);
    }
}

#[test]
fn i2_tool_args_sink_rules() {
    let mut rng = Rng::new(5);
    let mut r = Redactor::new(KEY);
    let (pem, mail, tok) = (secret(&mut rng, 12), email(&mut rng), secret(&mut rng, 2));
    let out = red(&mut r, &request(&[user_msg(&format!("{pem}\n{mail}\n{tok}"))]));
    let ph = placeholders(&out);
    assert_eq!(ph.len(), 3);
    let s = |i: usize| String::from_utf8(ph[i].clone()).unwrap();
    let vals = [pem.as_str(), mail.as_str(), tok.as_str()];
    // LOCAL (Write): hepsi geri gelir (PEM dahil); LOCAL olmayan (Bash/WebFetch/mcp): PII (email, inert) gelir, SECRET placeholder olarak kalir (M1: B = tut)
    for (name, local) in [("Write", true), ("Bash", false), ("WebFetch", false), ("mcp__a__b", false), ("Mystery", false)] {
        let resp = format!(r#"{{"type":"message","content":[{{"type":"tool_use","id":"t","name":"{name}","input":{{"a":"x {} y","b":"{}","c":{{"d":["{}"]}},"{}":"k"}}}}]}}"#, s(0), s(1), s(2), s(0));
        let mut o = Vec::new();
        let mut c = kakure::restore::Counts::default();
        assert!(restore_body(r.vault(), resp.as_bytes(), &mut o, &mut c).unwrap());
        let v: Value = serde_json::from_slice(&o).unwrap();
        let inp = &v["content"][0]["input"];
        let (a, b, d) = (inp["a"].as_str().unwrap(), inp["b"].as_str().unwrap(), inp["c"]["d"][0].as_str().unwrap());
        assert_eq!(b, vals[1], "{name}: email her sink'te geri gelir");
        if local {
            assert_eq!((a, d), (format!("x {} y", vals[0]).as_str(), vals[2]), "{name}");
            assert_eq!(c.held, 0);
        } else {
            assert_eq!((a, d), (format!("x {} y", s(0)).as_str(), s(2).as_str()), "{name}: secret tutulmali");
            assert_eq!(c.held, 2, "{name}");
        }
        // key konumunda placeholder asla restore edilmez
        assert!(inp.as_object().unwrap().keys().any(|k| k == &s(0)), "{name}");
    }
}

// ---------------------------------------------------------------- I3
#[test]
fn i3_determinism_and_prefix_stability() {
    let mut rng = Rng::new(6);
    let (e1, e2, s1, s2) = (email(&mut rng), email(&mut rng), secret(&mut rng, 2), secret(&mut rng, 0));
    let msgs = [
        user_msg(&format!("start {e1}")),
        asst_msg("hello"),
        user_msg(&format!("tok {s1}")),
        asst_msg(&format!("you said {e1} and {s1} and later {e2}")), // e2 henuz gorulmedi: maskelenmez (LATE-DETECT)
        user_msg(&format!("now {e2} {s2}")),
        asst_msg(&format!("{e2} {s2} {e1}")),
        user_msg("end"),
    ];
    let mut r1 = Redactor::new(KEY);
    let mut r2 = Redactor::new(KEY);
    let mut prev: Option<Vec<u8>> = None;
    for k in 1..=msgs.len() {
        let b = request(&msgs[..k]);
        let a = red(&mut r1, &b);
        assert_eq!(a, red(&mut r2, &b), "ayni anahtar + girdi -> bayt-ozdes");
        assert_eq!(a, red(&mut r1, &b), "ayni vault'ta tekrar");
        if let Some(p) = &prev {
            // onceki turun redakte govdesi (kapanis `]}` haric) yenisinin oneki: onceki turlar degismez
            assert!(a.starts_with(&p[..p.len() - 2]), "k={k}: onek degisti\nonceki: {}\nyeni:   {}", String::from_utf8_lossy(p), String::from_utf8_lossy(&a));
        }
        prev = Some(a);
    }
    // turun 4. mesaji: e2 henuz yok -> acik; 6. mesajda maskeli
    let full = prev.unwrap();
    assert_eq!(count(&full, e2.as_bytes()), 1, "yalniz LATE-DETECT edilen tek kopya acikta (4. mesaj)");
    assert!(r1.stats().late_detect >= 1);
    // farkli anahtar -> farkli id
    let b = request(&msgs[..1]);
    assert_ne!(red(&mut Redactor::new([7u8; 32]), &b), red(&mut r1, &b));
}

// ---------------------------------------------------------------- I4
#[test]
fn i4_reasoning_zero_touch() {
    let mut rng = Rng::new(7);
    let mut r = Redactor::new(KEY);
    let (tok, mail) = (secret(&mut rng, 2), email(&mut rng));
    let think = format!(
        r#"{{"type":"thinking","thinking":"plan: mail {mail} key {tok}","signature":"Eq{}=="}},{{"type":"redacted_thinking","data":"{}{tok}"}}"#,
        pick(&mut rng, B64U, 60),
        pick(&mut rng, B64U, 80)
    );
    let mk = |tail: &str| format!(r#"{{"model":"m","messages":[{{"role":"user","content":"hi"}},{{"role":"assistant","content":[{think},{{"type":"text","text":"ok"}}]}},{{"role":"user","content":"{tail}"}}]}}"#);
    // yalniz reasoning'de hit: govde bayt-ozdes
    assert!(r.redact(mk("thanks").as_bytes()).unwrap().is_none());
    // baska yerde hit: reasoning blogu bayt-bayt ayni
    let b = mk(&format!("my mail {}", email(&mut rng)));
    let out = red(&mut r, &b);
    assert_ne!(out, b.as_bytes());
    assert_eq!(count(&out, think.as_bytes()), 1, "thinking/redacted_thinking/signature blogu degismemeli");
    // signature anahtari her yerde reasoning
    let sig = format!(r#"{{"model":"m","messages":[{{"role":"user","content":"x"}}],"signature":"{tok}"}}"#);
    assert!(r.redact(sig.as_bytes()).unwrap().is_none());
}

// ---------------------------------------------------------------- I6
#[test]
fn i6_fail_closed_with_anthropic_400() {
    let mut r = Redactor::new(KEY);
    let deep = format!(r#"{{"model":"m","messages":[],"x":{}{}}}"#, "[".repeat(129), "]".repeat(129));
    let cases: Vec<(String, Error)> = vec![
        ("".into(), Error::InvalidJson),
        (r#"{"model":"m","messages":["#.into(), Error::InvalidJson),
        (r#"{"model":"m"} trailing"#.into(), Error::InvalidJson),
        (r#"{"model":"m","messages":[],}"#.into(), Error::InvalidJson),
        (r#"{"model":"m","messages":[{"role":"user","role":"assistant","content":"x"}]}"#.into(), Error::DuplicateKey),
        (r#"{"model":"m","messages":[{"role":"user","content":[{"type":"text","type":"image","text":"x"}]}]}"#.into(), Error::DuplicateKey),
        (r#"{"model":"m","messages":[{"role":"user","content":[{"type":"text\u0021","text":"x"}]}]}"#.into(), Error::UnknownBlockType), // escape'li tip (bilinmeyen tip artik 400 degil: tests/block_types.rs)
        (r#"{"model":"m","messages":[{"role":"user","content":[{"text":"x"}]}]}"#.into(), Error::UnknownBlockType),
        (r#"{"model":"m","messages":[{"role":"tool","content":"x"}]}"#.into(), Error::UnknownRole), // role:"system" artik taninir: tests/block_types.rs
        (r#"{"model":"m","messages":[{"content":"x"}]}"#.into(), Error::UnknownRole),
        (r#"{"model":"m","system":[{"type":"image"}],"messages":[]}"#.into(), Error::UnknownBlockType), // system'de bilinen ama gecersiz tip
        (r#"[1,2]"#.into(), Error::BadShape),
        (r#""str""#.into(), Error::BadShape),
        (r#"{"model":"m","messages":[{"role":"user","content":"bad \q escape"}]}"#.into(), Error::BadEscape),
        (r#"{"model":"m","messages":[{"role":"user","content":"bad \u12G4"}]}"#.into(), Error::BadEscape),
        (deep, Error::TooDeep),
    ];
    for (b, want) in cases {
        assert_eq!(r.redact(b.as_bytes()).err(), Some(want), "govde: {b:.80}");
    }
    // boyut: > 64 MB
    let big = vec![b' '; kakure::walk::MAX_BODY + 1];
    assert_eq!(r.redact(&big).err(), Some(Error::TooLarge));
    // hata zarfi: Anthropic bicimi
    for e in [Error::InvalidJson, Error::DuplicateKey, Error::TooDeep, Error::TooLarge, Error::UnknownBlockType, Error::BadEscape, Error::WorkBudget] {
        assert_eq!(e.status(), 400);
        assert!(Error::HEADERS.contains(&("x-should-retry", "false")));
        let v: Value = serde_json::from_slice(&e.body()).unwrap();
        assert_eq!(v["type"], "error");
        assert_eq!(v["error"]["type"], "invalid_request_error");
        assert!(v["error"]["message"].as_str().unwrap().contains(e.message()));
    }
}

// ---------------------------------------------------------------- I7
trait NotTrait {
    fn has_debug(&self) -> bool {
        false
    }
    fn has_display(&self) -> bool {
        false
    }
}
struct Probe<T>(core::marker::PhantomData<T>);
impl<T> NotTrait for Probe<T> {}
impl<T: core::fmt::Debug> Probe<T> {
    fn has_debug(&self) -> bool {
        true
    }
}
impl<T: core::fmt::Display> Probe<T> {
    fn has_display(&self) -> bool {
        true
    }
}
macro_rules! probe {
    ($t:ty) => {
        Probe::<$t>(core::marker::PhantomData)
    };
}

#[test]
fn i7_no_value_leaks() {
    // Vault / Redactor / StreamRestorer / Detector: Debug ve Display yok
    assert!(!probe!(kakure::Vault).has_debug() && !probe!(kakure::Vault).has_display());
    assert!(!probe!(Redactor).has_debug() && !probe!(Redactor).has_display());
    assert!(!probe!(kakure::restore::StreamRestorer).has_debug());
    assert!(probe!(Error).has_debug() && probe!(Error).has_display()); // hata tipi sabit metin tasir
    let mut rng = Rng::new(9);
    let (tok, mail) = (secret(&mut rng, 2), email(&mut rng));
    let mut r = Redactor::new(KEY);
    let b = request(&[user_msg(&format!("{tok} {mail}"))]);
    let out = red(&mut r, &b);
    let ph: Vec<String> = placeholders(&out).into_iter().map(|p| String::from_utf8(p).unwrap()).collect();
    assert_eq!(ph.len(), 2);
    let mut texts = vec![format!("{:?}", r.stats())];
    // degerli govdelerle uretilen hatalar: mesajlarda deger/id yok
    let bad = [
        format!(r#"{{"model":"m","messages":[{{"role":"user","role":"user","content":"{tok} {mail}"}}]}}"#),
        format!(r#"{{"model":"m","messages":[{{"role":"{mail}","content":"{tok}"}}]}}"#),
        format!(r#"{{"model":"m","messages":[{{"role":"user","content":"{tok} \q {mail}"}}]}}"#),
        format!(r#"{{"model":"m","messages":[{{"role":"user","content":"{tok} {mail}"}}]"#),
    ];
    for b in &bad {
        let e = r.redact(b.as_bytes()).expect_err("hata beklenir");
        texts.push(format!("{e:?} {e} {}", String::from_utf8(e.body()).unwrap()));
    }
    // secret/e-posta `type` konumunda: bilinmeyen tip artik 400 degil; sayac/ozet adi basmaz
    let odd = format!(r#"{{"model":"m","messages":[{{"role":"user","content":[{{"type":"{tok}","text":"{mail}"}},{{"type":"{mail}","x":"1"}}]}}]}}"#);
    r.redact(odd.as_bytes()).expect("bilinmeyen tip 400 degil");
    let mut rep = kakure::report::Report::new(None);
    rep.scanned = 1;
    texts.push(format!("{:?}", r.stats()));
    texts.push(rep.summary("x", std::time::Duration::from_secs(1), r.stats(), None));
    for e in [Error::InvalidJson, Error::IdCollision, Error::VaultFull, Error::WorkBudget] {
        texts.push(format!("{e:?} {e}"));
    }
    for t in texts {
        assert!(!t.contains(&tok) && !t.contains(&mail), "hata/Debug metni degeri icerir");
        for p in &ph {
            assert!(!t.contains(p.as_str()) && !t.contains(&p[p.len() - 12..p.len() - 2]), "id sizdi");
        }
    }
}

// ---------------------------------------------------------------- dialect tablosu
#[test]
fn dialect_leaf_classes() {
    use kakure::dialect::{anthropic, Class};
    let body = r#"{"model":"claude-m","system":[{"type":"text","text":"x-anthropic-billing-header: cc_version=1;"},{"type":"text","text":"SYS-TEXT","cache_control":{"type":"ephemeral"}}],
 "tools":[{"name":"TOOL-NAME","description":"TOOL-DESC","input_schema":{"type":"object","properties":{"p":{"description":"PROP-DESC","enum":["ENUM-V"]}}}}],
 "metadata":{"user_id":"META-UID"},
 "messages":[
  {"role":"user","content":"USER-STR"},
  {"role":"assistant","content":[{"type":"thinking","thinking":"THINK","signature":"SIG"},{"type":"redacted_thinking","data":"RDATA"},{"type":"text","text":"ASST-TEXT"},{"type":"tool_use","id":"toolu_1","name":"Bash","input":{"cmd":"TOOL-ARG","o":{"n":["NESTED-ARG"]}}}]},
  {"role":"user","content":[{"type":"tool_result","tool_use_id":"toolu_1","content":"RESULT-STR"},
     {"type":"tool_result","tool_use_id":"toolu_2","content":[{"type":"text","text":"RESULT-TXT"},{"type":"image","source":{"type":"base64","media_type":"image/png","data":"B64IMG"}}]},
     {"type":"document","source":{"type":"text","media_type":"text/plain","data":"DOC-TEXT"}},
     {"type":"document","source":{"type":"base64","media_type":"application/pdf","data":"B64PDF"}},
     {"type":"web_search_tool_result","tool_use_id":"x","content":[{"type":"web_search_result","url":"SRV-URL"}]},
     {"type":"text","text":"USER-TEXT","cache_control":{"type":"ephemeral"}}]}]}"#;
    let mut w = kakure::walk::Walker::new();
    w.walk(body.as_bytes()).unwrap();
    let mut cls = Vec::new();
    anthropic::classify(&w, body.as_bytes(), &mut cls).unwrap();
    let of = |needle: &str| {
        let i = w.leaves.iter().position(|l| &body.as_bytes()[l.range()] == needle.as_bytes() || body.as_bytes()[l.range()].starts_with(needle.as_bytes())).unwrap_or_else(|| panic!("leaf yok: {needle}"));
        (cls[i].class, cls[i].unit)
    };
    use Class::*;
    let want = [
        ("x-anthropic-billing-header", Opaque, 0),
        ("SYS-TEXT", Text, 0),
        ("claude-m", Opaque, 0),
        ("TOOL-NAME", Opaque, 0),
        ("TOOL-DESC", Strong, 0),
        ("PROP-DESC", Strong, 0),
        ("ENUM-V", Opaque, 0),
        ("META-UID", Opaque, 0),
        ("USER-STR", Text, 1),
        ("THINK", Reasoning, 2),
        ("SIG", Reasoning, 2),
        ("RDATA", Reasoning, 2),
        ("ASST-TEXT", Assistant, 2),
        ("TOOL-ARG", Assistant, 2),
        ("NESTED-ARG", Assistant, 2),
        ("toolu_1", Opaque, 2),
        ("RESULT-STR", Text, 3),
        ("RESULT-TXT", Text, 3),
        ("B64IMG", Opaque, 3),
        ("DOC-TEXT", Text, 3),
        ("B64PDF", Opaque, 3),
        ("SRV-URL", Opaque, 3),
        ("USER-TEXT", Text, 3),
    ];
    for (n, c, u) in want {
        assert_eq!(of(n), (c, u), "{n}");
    }
}
