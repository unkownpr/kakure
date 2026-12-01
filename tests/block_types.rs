// SPDX-License-Identifier: Apache-2.0
//! SPEC §3.2 block tipi kurali: tablo / bilinmeyen-opak liste / bilinmeyen tip (STRONG tara, gec; `--strict` = 400).
mod common;
use common::*;
use kakure::{report::Report, Error, Redactor};
use serde_json::Value;
use std::time::Duration;

fn body(content: &str) -> String {
    format!(r#"{{"model":"m","messages":[{{"role":"user","content":[{content}]}}]}}"#)
}
fn run(strict: bool, b: &str) -> Result<Option<Vec<u8>>, Error> {
    let mut r = Redactor::new(KEY);
    r.set_strict(strict);
    r.redact(b.as_bytes()).map(|o| o.map(<[u8]>::to_vec))
}
fn block0(v: &[u8]) -> Value {
    serde_json::from_slice::<Value>(v).unwrap()["messages"][0]["content"][0].clone()
}

const UNKNOWN: [&str; 4] = ["tool_reference", "tool_search_tool_result", "hologram", "x"];

#[test]
fn unknown_type_is_scanned_passes_and_keeps_excluded_keys_byte_identical() {
    let mut rng = Rng::new(7);
    for ty in UNKNOWN {
        let (e, s1, s2, s3, s4) = (email(&mut rng), secret(&mut rng, 2), secret(&mut rng, 2), secret(&mut rng, 2), secret(&mut rng, 2));
        let blk = format!(
            r#"{{"type":"{ty}","tool_name":"mail {e} key {s1}","id":"{s2}","tool_use_id":"{s2}","signature":"{s3}","data":"{s3}","container_id":"{s4}","nested":{{"deep":["{s1}",{{"k":"{e}"}}]}}}}"#
        );
        let out = run(false, &body(&blk)).unwrap().unwrap_or_else(|| panic!("{ty}: maske bekleniyordu"));
        let b = block0(&out);
        let o = serde_json::from_slice::<Value>(blk.as_bytes()).unwrap();
        for k in ["type", "id", "tool_use_id", "signature", "data", "container_id"] {
            assert_eq!(b[k], o[k], "{ty}: {k} degismemeli");
        }
        let s = b["tool_name"].as_str().unwrap();
        assert!(!s.contains(&e) && !s.contains(&s1) && s.contains("[[EMAIL_") && s.contains("[[SECRET_"), "{ty}: {s}");
        assert!(b["nested"]["deep"][0].as_str().unwrap().starts_with("[[SECRET_"), "ic ice dizi");
        assert!(b["nested"]["deep"][1]["k"].as_str().unwrap().starts_with("[[EMAIL_"), "ic ice nesne");
        // `data`/`id` degerleri bayt-ozdes: ham ciktida hala duruyor
        assert_eq!(count(&out, s2.as_bytes()), 2);
        assert_eq!(count(&out, s3.as_bytes()), 2);
        assert_eq!(count(&out, s4.as_bytes()), 1);
    }
}

#[test]
fn unknown_type_inside_tool_result_and_system() {
    let mut rng = Rng::new(8);
    let s = secret(&mut rng, 2);
    let inner = format!(r#"{{"type":"tool_reference","tool_name":"{s}"}}"#);
    let blk = format!(r#"{{"type":"tool_result","tool_use_id":"toolu_1","content":[{inner}]}}"#);
    let out = run(false, &body(&blk)).unwrap().unwrap();
    assert_eq!(count(&out, s.as_bytes()), 0);
    let sys = format!(r#"{{"model":"m","system":[{{"type":"hologram","text":"{s}"}}],"messages":[]}}"#);
    let out = run(false, &sys).unwrap().unwrap();
    assert_eq!(count(&out, s.as_bytes()), 0);
    assert_eq!(run(true, &sys).err(), Some(Error::UnknownBlockType));
}

#[test]
fn previously_rejected_types_and_compaction_no_longer_400() {
    for ty in ["tool_reference", "tool_search_tool_result", "compaction"] {
        let b = body(&format!(r#"{{"type":"{ty}","content":"hello there"}}"#));
        assert_eq!(run(false, &b), Ok(None), "{ty}");
    }
}

#[test]
fn strict_rejects_unknown_only() {
    for ty in UNKNOWN {
        let b = body(&format!(r#"{{"type":"{ty}","text":"hello there"}}"#));
        assert_eq!(run(true, &b).err(), Some(Error::UnknownBlockType), "{ty}");
        assert_eq!(run(false, &b), Ok(None), "{ty}");
    }
    // bilinmeyen tip tool_result icinde de
    let b = body(r#"{"type":"tool_result","tool_use_id":"t","content":[{"type":"tool_reference","tool_name":"abc"}]}"#);
    assert_eq!(run(true, &b).err(), Some(Error::UnknownBlockType));
    // bilinen / opak tipler strict'te gecer
    for ty in ["text", "thinking", "compaction", "server_tool_use", "mcp_tool_result"] {
        let b = body(&format!(r#"{{"type":"{ty}","text":"hello there"}}"#));
        assert_eq!(run(true, &b), Ok(None), "{ty}");
    }
}

#[test]
fn malformed_type_is_400_in_every_mode() {
    let cases = [
        r#"{"text":"hello there"}"#,
        r#"{"type":123,"text":"hello there"}"#,
        r#"{"type":null,"text":"hello there"}"#,
        r#"{"type":"te\u0078t","text":"hello there"}"#,
        r#"{"type":"tool\u005freference","text":"hello there"}"#,
    ];
    for c in cases {
        for strict in [false, true] {
            assert_eq!(run(strict, &body(c)).err(), Some(Error::UnknownBlockType), "strict={strict} {c}");
        }
    }
    // bilinmeyen rol 400 kalir
    for strict in [false, true] {
        for role in ["robot", "tool", "System", "sy\\u0073tem"] {
            let b = format!(r#"{{"model":"m","messages":[{{"role":"{role}","content":"x"}}]}}"#);
            assert_eq!(run(strict, &b).err(), Some(Error::UnknownRole), "{role}");
        }
    }
}

// messages icindeki role:"system" (Claude Code 2.1.332): assistant-disi mesaj; user ile ayni kural (SPEC §3.2, §3.10).
#[test]
fn system_role_message_is_scanned_as_text() {
    let mut rng = Rng::new(21);
    for strict in [false, true] {
        let (s, e) = (secret(&mut rng, 2), email(&mut rng));
        for content in [format!(r#""key {s} mail {e}""#), format!(r#"[{{"type":"text","text":"key {s} mail {e}"}}]"#)] {
            let b = format!(r#"{{"model":"m","messages":[{{"role":"user","content":"hi"}},{{"role":"system","content":{content}}}]}}"#);
            let out = run(strict, &b).unwrap_or_else(|e| panic!("{e:?}: {content}")).expect("maske bekleniyordu");
            assert_eq!(count(&out, s.as_bytes()) + count(&out, e.as_bytes()), 0, "{content}");
            assert_eq!(placeholders(&out).len(), 2, "{content}");
        }
    }
}

#[test]
fn system_role_message_units_and_classes() {
    use kakure::dialect::{anthropic, Class::*};
    let body = r#"{"model":"m","messages":[
  {"role":"user","content":"U1-STR"},
  {"role":"system","content":"S1-STR"},
  {"role":"assistant","content":[{"type":"text","text":"A-TEXT"}]},
  {"role":"system","content":[{"type":"text","text":"S2-TEXT"},{"type":"tool_use","id":"t","name":"Write","input":{"p":"S2-ARG"}}]},
  {"role":"user","content":"U2-STR"}]}"#;
    let mut w = kakure::walk::Walker::new();
    w.walk(body.as_bytes()).unwrap();
    let mut cls = Vec::new();
    anthropic::classify(&w, body.as_bytes(), &mut cls).unwrap();
    // S2-ARG Strong: system mesaji assistant degil -> Class::Assistant (gecis B / restore hedefi) acilmaz
    for (n, c, u) in [("U1-STR", Text, 1), ("S1-STR", Text, 1), ("A-TEXT", Assistant, 2), ("S2-TEXT", Text, 3), ("S2-ARG", Strong, 3), ("U2-STR", Text, 3)] {
        let i = w.leaves.iter().position(|l| &body.as_bytes()[l.range()] == n.as_bytes()).unwrap_or_else(|| panic!("leaf yok: {n}"));
        assert_eq!((cls[i].class, cls[i].unit), (c, u), "{n}");
    }
}

// Gec tespit: system mesajinda (birim 3) ILK kez gorulen deger onceki assistant'taki (birim 2) kopyayi maskelemez, sonrakini (birim 4) maskeler.
#[test]
fn system_role_message_first_unit_is_not_pulled_to_zero() {
    let mut rng = Rng::new(22);
    let s = secret(&mut rng, 2);
    let sys = |t: &str| format!(r#"{{"role":"system","content":{}}}"#, js(t));
    let b = request(&[user_msg("hi"), asst_msg(&format!("early {s}")), sys(&format!("key {s}")), asst_msg(&format!("echo {s}"))]);
    let mut r = Redactor::new(KEY);
    let out = r.redact(b.as_bytes()).unwrap().expect("maske bekleniyordu").to_vec();
    let m = &serde_json::from_slice::<Value>(&out).unwrap()["messages"];
    assert_eq!(m[1]["content"][0]["text"], format!("early {s}"), "birim 2: maskelenmez (LATE-DETECT)");
    assert!(!m[2]["content"].as_str().unwrap().contains(&s), "system mesaji maskeli");
    assert!(!m[3]["content"][0]["text"].as_str().unwrap().contains(&s), "birim 4: maskeli");
    assert_eq!(count(&out, s.as_bytes()), 1);
    assert!(r.stats().late_detect >= 1);
}

// role:"system" mesajina konan saldiri girdileri: user mesajindaki ile ayni maskeleme (hicbiri upstream'e ham gitmez).
#[test]
fn system_role_message_attack_inputs_are_masked() {
    let mut rng = Rng::new(23);
    let sys = |content: &str, extra: &str| {
        format!(r#"{{"model":"m","messages":[{{"role":"user","content":"hi"}},{{"role":"system","content":[{content}]{extra}}}]}}"#)
    };
    type Mk = fn(&str) -> (String, String);
    let cases: [(&str, Mk); 5] = [
        ("tool_result string", |s| (format!(r#"{{"type":"tool_result","tool_use_id":"toolu_1","content":"key {s}"}}"#), String::new())),
        ("tool_result text dizisi", |s| {
            (format!(r#"{{"type":"tool_result","tool_use_id":"toolu_1","content":[{{"type":"text","text":"{s}"}}]}}"#), String::new())
        }),
        ("document text source", |s| {
            (format!(r#"{{"type":"document","source":{{"type":"text","media_type":"text/plain","data":"{s}"}}}}"#), String::new())
        }),
        ("mesaj seviyesi output_config", |s| {
            (r#"{"type":"text","text":"hello there"}"#.into(), format!(r#","output_config":{{"format":{{"schema":{{"description":"{s}"}}}}}}"#))
        }),
        ("tool_use input", |s| (format!(r#"{{"type":"tool_use","id":"toolu_1","name":"Write","input":{{"p":"{s}"}}}}"#), String::new())),
    ];
    for strict in [false, true] {
        for (name, mk) in cases {
            let s = secret(&mut rng, 2);
            let (content, extra) = mk(&s);
            let out = run(strict, &sys(&content, &extra)).unwrap_or_else(|e| panic!("{e:?}: strict={strict} {name}")).unwrap_or_else(|| panic!("maske bekleniyordu: strict={strict} {name}"));
            assert_eq!(count(&out, s.as_bytes()), 0, "strict={strict} {name}");
        }
    }
    // bilinmeyen tipli blok: strict=false'ta maskeli, strict=true'da 400
    let s = secret(&mut rng, 2);
    let b = sys(&format!(r#"{{"type":"zzz","x":{{"y":"{s}"}}}}"#), "");
    let out = run(false, &b).unwrap().expect("maske bekleniyordu: bilinmeyen blok");
    assert_eq!(count(&out, s.as_bytes()), 0, "bilinmeyen blok");
    assert_eq!(run(true, &b).err(), Some(Error::UnknownBlockType));
    // negatif: cache_control altindaki string'e dokunulmaz (ayni mesajdaki text maskelenirken)
    let (s, cc) = (secret(&mut rng, 2), secret(&mut rng, 2));
    let b = sys(&format!(r#"{{"type":"text","text":"key {s}"}}"#), &format!(r#","cache_control":{{"type":"ephemeral","note":"{cc}"}}"#));
    for strict in [false, true] {
        let out = run(strict, &b).unwrap().expect("maske bekleniyordu: cache_control");
        assert_eq!((count(&out, s.as_bytes()), count(&out, cc.as_bytes())), (0, 1), "strict={strict} cache_control");
    }
}

#[test]
fn known_opaque_blocks_write_nothing() {
    let mut rng = Rng::new(9);
    let s = secret(&mut rng, 2);
    for ty in [
        "server_tool_use",
        "web_search_tool_result",
        "web_fetch_tool_result",
        "mcp_tool_use",
        "mcp_tool_result",
        "code_execution_tool_result",
        "bash_code_execution_tool_result",
        "text_editor_code_execution_tool_result",
        "container_upload",
        "compaction",
    ] {
        let b = body(&format!(r#"{{"type":"{ty}","content":"key {s}","input":{{"q":"{s}"}}}}"#));
        assert_eq!(run(false, &b), Ok(None), "{ty}: 0 yazma");
        assert_eq!(run(true, &b), Ok(None), "{ty}: strict");
    }
}

#[test]
fn unknown_blocks_are_counted_by_type_name_and_reported() {
    let mut r = Redactor::new(KEY);
    let b = body(r#"{"type":"tool_reference","tool_name":"abc"},{"type":"tool_reference","tool_name":"abd"},{"type":"hologram","text":"zzz"}"#);
    r.redact(b.as_bytes()).unwrap();
    let st = r.stats();
    assert_eq!(st.unknown_blocks, 3);
    let mut rep = Report::new(None);
    rep.scanned = 1;
    let t = rep.summary("x", Duration::from_secs(1), st, None);
    assert!(t.contains("bilinmeyen block tipi: 3 (tool_reference, hologram)"), "{t}");
    // hata yolunda (escape'li tip = 400) sayac artmaz
    let mut r = Redactor::new(KEY);
    let e = r.redact(body(r#"{"type":"holo\u0067ram","text":"zzz"}"#).as_bytes()).err();
    assert_eq!(e, Some(Error::UnknownBlockType));
    assert_eq!(r.stats().unknown_blocks, 0);
}

#[test]
fn unknown_type_name_is_bounded_and_printable_in_summary() {
    let long = "a".repeat(500);
    let b = body(&format!("{{\"type\":\"{long}\",\"text\":\"zzz\"}},{{\"type\":\"ab[31mc\u{e9}\",\"x\":\"1\"}}"));
    let mut r = Redactor::new(KEY);
    r.redact(b.as_bytes()).unwrap();
    let mut rep = Report::new(None);
    rep.scanned = 1;
    let t = rep.summary("x", Duration::from_secs(1), r.stats(), None);
    assert!(t.contains("bilinmeyen block tipi: 2 ("), "{t}");
    assert!(t.chars().all(|c| !c.is_control() || c == '\n'), "kontrol karakteri basildi: {t:?}");
    assert!(t.contains("ab[31mc??"), "ASCII-disi bayt `?` olmali: {t}");
    // ham kontrol karakteri (ESC) zaten gecersiz JSON: walker reddeder, ozete girmez
    let esc = body("{\"type\":\"a\u{1b}b\"}");
    assert_eq!(Redactor::new(KEY).redact(esc.as_bytes()).err(), Some(Error::InvalidJson));
    assert!(!t.contains(&"a".repeat(40)), "tip adi sinirsiz");
}

#[test]
fn unknown_type_exclusions_apply_only_at_own_level() {
    let mut rng = Rng::new(9);
    let (own, inner) = (secret(&mut rng, 2), secret(&mut rng, 2));
    let blk = format!(
        r#"{{"type":"file","data":"{own}","id":"{own}","tool_use_id":"{own}","signature":"{own}","source":{{"type":"text","data":"tok {inner}","id":"{inner}","foo_id":"{inner}","signature":"{inner}"}}}}"#
    );
    let out = run(false, &body(&blk)).unwrap().unwrap();
    let b = block0(&out);
    for k in ["type", "data", "id", "tool_use_id", "signature"] {
        assert_eq!(b[k], serde_json::from_str::<Value>(&blk).unwrap()[k], "kendi seviye {k} bayt-ozdes");
    }
    assert_eq!(count(&out, inner.as_bytes()), 0, "ic seviye sizdi");
    assert_eq!(count(&out, own.as_bytes()), 4);
    for k in ["data", "id", "foo_id", "signature"] {
        assert!(b["source"][k].as_str().unwrap().contains("[[SECRET_"), "ic {k}");
    }
}
