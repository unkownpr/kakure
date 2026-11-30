// SPDX-License-Identifier: Apache-2.0
//! Tespit: kural basina 1 pozitif + 1 negatif, escape esitligi (ham / ensure_ascii / dusmanca kacis), ofset haritasi, fold, birlesim, is butcesi.
mod common;
use common::*;
use kakure::detect::{detect_text, scan::scan_leaf, scan::Scratch, Budget, Detector};
use kakure::walk::unescape_into;
use kakure::{Error, Redactor, Type};

fn spans(t: &str) -> Vec<(usize, usize, Type)> {
    detect_text(t.as_bytes()).unwrap().into_iter().map(|s| (s.start as usize, s.end as usize, s.ty)).collect()
}

#[test]
fn every_secret_rule_positive() {
    let mut rng = Rng::new(10);
    for kind in 0..SECRET_KINDS {
        for _ in 0..20 {
            let s = secret(&mut rng, kind);
            let sp = spans(&format!("token: {s} end"));
            assert_eq!(sp, vec![(7, 7 + s.len(), Type::Secret)], "kural {kind}: {s}");
        }
    }
    // PEM: govdede literal `\n` (JSON-in-string / log) da kabul
    let pem = secret(&mut rng, 12).replace('\n', "\\n");
    assert_eq!(spans(&format!("k={pem}")).len(), 1);
}

#[test]
fn secret_rules_negative() {
    let mut rng = Rng::new(11);
    let a = |n| pick(&mut Rng::new(n), ALN, 40);
    let neg = [
        format!("ghp_{}", pick(&mut rng, ALN, 29)),                // kisa
        format!("ghp_{}", "a".repeat(36)),                          // Shannon tabani (sahte)
        format!("AKIA{}", pick(&mut rng, b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567", 15)),
        format!("AKIA{}", pick(&mut rng, b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567", 17)),
        format!("xAKIA{}", pick(&mut rng, b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567", 16)), // kisa onek: sol sinir
        format!("sk_live_{}", pick(&mut rng, ALN, 10)),
        format!("npm_{}", pick(&mut rng, ALN, 35)),
        format!("hf_{}", pick(&mut rng, ALN, 29)),
        format!("AIza{}", pick(&mut rng, B64U, 34)),
        format!("pk_live_{}", pick(&mut rng, ALN, 30)),              // acik anahtar: maskelenmez
        "eyJ0eXAiOiJKV1QifQ.eyJzdWIiOiJ4In0.sig".to_string(),     // header'da "alg" yok
        "-----BEGIN PUBLIC KEY-----\nMIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8A\n-----END PUBLIC KEY-----".to_string(),
        "-----BEGIN CERTIFICATE-----\nMIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8A\n-----END CERTIFICATE-----".to_string(),
        "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQC7vbqajDhA user".to_string(),
        "postgres://user:${DB_PASS}@host/db postgres://a:changeme@h/x postgres://user@host/db http://host:8080/x".to_string(),
        "Bearer short".to_string(),
        format!("Bearer {}", "a".repeat(40)),                        // rakamsiz
        format!("AKIAIOSFODNN7EXAMPLE sk-{}", a(1).replace(|c: char| c.is_ascii_digit(), "x").chars().take(5).collect::<String>()),
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c".to_string(), // jwt.io belge degeri
    ];
    for t in neg {
        assert_eq!(spans(&t), vec![], "maskelenmemeli: {t}");
    }
}

#[test]
fn db_url_bearer_and_priority() {
    let t = "postgres://app:s3cretPw9@db.internal/x";
    let sp = spans(t);
    // parola span'i + email adayi ("s3cretPw9@db.internal") kismi kesisir -> birlesim, tip SECRET (SPEC §3.9)
    assert_eq!(sp.len(), 1);
    assert_eq!(sp[0].2, Type::Secret);
    assert_eq!((sp[0].0, sp[0].1), (15, 36));
    let tok = "Zk3pQ9rT5vXw8mLc2dNf7a";
    assert_eq!(spans(&format!("Authorization: Bearer {tok}\n")), vec![(22, 22 + tok.len(), Type::Secret)]);
    // prefix secret + yapisik email: tek birlesik span, tip SECRET
    let s = "ghp_aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5";
    let sp = spans(&format!("{s}@corp.io"));
    assert_eq!(sp, vec![(0, s.len() + 8, Type::Secret)]);
}

#[test]
fn email_rules() {
    assert_eq!(spans("mail ali.veli@corp.example.org!"), vec![(5, 30, Type::Email)]);
    assert_eq!(spans("a_b+tag@x-y.co a@b.co"), vec![(0, 14, Type::Email), (15, 21, Type::Email)]);
    for neg in ["npm i @scope/pkg", "user@localhost", "x@y", "a@b.c", "a@@b.com", "a@.com", "a@b..com", "@a.com", "noreply@corp.io", "no-reply@corp.io", "git@github.com", "me@example.com", "me@example.org", "me@example.net", "me@foo.test", "me@foo.example", "me@foo.invalid", "me@x.localhost", "123@users.noreply.github.com", "a@b.c0m"] {
        assert_eq!(spans(neg), vec![], "{neg}");
    }
}

#[test]
fn work_budget_is_enforced() {
    // her olusum run'in sonuna kadar yuruyup entropide dusen kalip: O(n^2) -> 8x butce asilir
    let evil = "sk-ant-aaaaaaaaaaaaaa".repeat(2000);
    assert_eq!(detect_text(evil.as_bytes()).err(), Some(Error::WorkBudget));
    let mut r = Redactor::new(KEY);
    assert_eq!(r.redact(request(&[user_msg(&evil)]).as_bytes()).err(), Some(Error::WorkBudget));
    // normal kod blogu butceyi tuketmez
    let code = "let x = foo(bar, baz); // sk-ant- ghp_ AKIA\n".repeat(2000);
    assert!(detect_text(code.as_bytes()).is_ok());
}

/// Dusmanca kodlama: ASCII karakterlerin bir kismi `\u00XX`.
fn js_hostile(rng: &mut Rng, s: &str) -> String {
    let mut o = String::from("\"");
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str(if rng.chance(1, 2) { "\\n" } else { "\\u000a" }),
            c if (c as u32) < 0x20 => o.push_str(&format!("\\u{:04x}", c as u32)),
            c if c.is_ascii() => {
                if rng.chance(1, 6) {
                    o.push_str(&format!("\\u{:04x}", c as u32));
                } else if c == '/' && rng.chance(1, 2) {
                    o.push_str("\\/");
                } else {
                    o.push(c);
                }
            }
            c => {
                if rng.chance(1, 2) {
                    let mut b = [0u16; 2];
                    for u in c.encode_utf16(&mut b) {
                        o.push_str(&format!("\\u{:04X}", u));
                    }
                } else {
                    o.push(c);
                }
            }
        }
    }
    o.push('"');
    o
}

#[test]
fn escape_equality_across_encodings() {
    let det = Detector::new();
    let mut rng = Rng::new(12);
    let fill = ["lorem", "\u{e9}", "\u{65e5}\u{672c}", "\u{1f600}", "caf\u{e9}", "\u{ff21}", "x/y", "[[", "\\"];
    let mut sc = Scratch::default();
    let mut n_spans = 0;
    for _ in 0..scale(1500) {
        let mut text = String::new();
        let mut want: Vec<Vec<u8>> = Vec::new();
        for _ in 0..rng.range(1, 6) {
            for _ in 0..rng.below(3) {
                text.push_str(rng.pick(&fill));
                text.push(' ');
            }
            let v = if rng.chance(1, 3) { email(&mut rng) } else { let k = rng.below(SECRET_KINDS); secret(&mut rng, k) };
            text.push_str(&v);
            want.push(v.into_bytes());
            text.push(' ');
        }
        let encs = [js(&text), js_ascii(&text), js_hostile(&mut rng, &text), js_hostile(&mut rng, &text)];
        for enc in encs {
            let raw = &enc.as_bytes()[1..enc.len() - 1];
            scan_leaf(&det, raw, raw.contains(&b'\\'), &mut sc, &mut Budget::new(raw.len())).unwrap();
            let got: Vec<Vec<u8>> = sc.spans.iter().map(|s| { let mut v = Vec::new(); unescape_into(&raw[s.start as usize..s.end as usize], &mut v); v }).collect();
            assert_eq!(got, want, "kodlama: {enc:.200}");
            n_spans += got.len();
        }
    }
    assert!(n_spans > scale(10_000));
}

#[test]
fn fold_and_offset_map() {
    let det = Detector::new();
    let mut sc = Scratch::default();
    // tam genislik harf ve U+2010 tire: fold sonrasi run uzar; span ham ofsetlerde, deger orijinal (fold'suz) baytlar
    let body = "x \u{1f600} ghp_\u{ff21}B3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5 tail sk-ant-abcdefghij\u{2010}klmnopqrstuvwxyz \\ud83d\\ude00 a@b.co";
    let raw = body.as_bytes();
    scan_leaf(&det, raw, true, &mut sc, &mut Budget::new(raw.len())).unwrap();
    let got: Vec<&str> = sc.spans.iter().map(|s| &body[s.start as usize..s.end as usize]).collect();
    assert_eq!(got, vec!["ghp_\u{ff21}B3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5", "sk-ant-abcdefghij\u{2010}klmnopqrstuvwxyz", "a@b.co"]);
    // ayni belge round trip: deger orijinal baytlarla geri gelir
    let b = request(&[user_msg(&body.replace("\\ud83d\\ude00", "\u{1f600}"))]);
    let mut r = Redactor::new(KEY);
    let out = r.redact(b.as_bytes()).unwrap().unwrap().to_vec();
    assert!(!out.windows(5).any(|w| w == "\u{ff21}B3dE".as_bytes()));
    let mut back = Vec::new();
    kakure::restore::restore_text(r.vault(), &out, &mut back);
    assert_eq!(back, b.as_bytes());
}

#[test]
fn existing_placeholder_partial_overlap_is_rejected() {
    // girdide zaten [[EMAIL_..]] var: onunla kesisen aday span reddedilir (SPEC §3.9)
    let t = "x [[EMAIL_abcdefghij]]@corp.io y";
    let sp = spans(t);
    assert!(sp.iter().all(|s| s.1 <= 2 || s.0 >= 22 || (s.0 <= 2 && s.1 >= 22)), "{sp:?}");
}
