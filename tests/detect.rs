// SPDX-License-Identifier: Apache-2.0
//! Tespit: kural basina 1 pozitif + 1 negatif, escape esitligi (ham / ensure_ascii / dusmanca kacis), ofset haritasi, fold, birlesim, is butcesi.
mod common;
use common::*;
use kakure::detect::secrets::{JWT_CAP, PEM_CAP, PREFIX_CAP, URL_CAP};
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
    // SPEC §3.9 URL userinfo kurali: userinfo'yu host'tan ayiran `@` email adayi uretmez; noktali ve noktasiz host'ta yalniz parola
    let (a, b) = ("postgres://app:s3cretPw9@db.internal/x", "postgres://app:s3cretPw9@host.example.io/x");
    assert_eq!(spans(a), vec![(15, 24, Type::Secret)]);
    assert_eq!(spans(b), vec![(15, 24, Type::Secret)]);
    assert_eq!(spans("postgres://app:s3cretPw9@db/x"), spans(a));
    // parolasiz userinfo / baska sema: email yok; yetki alani disindaki '@' hala email
    assert_eq!(spans("https://user@host.example.io/x"), vec![]);
    assert_eq!(spans("see http://a.io/ then bob@corp.io"), vec![(22, 33, Type::Email)]);
    assert_eq!(spans("ssh://git@corp.io:22/x bob@corp.io"), vec![(23, 34, Type::Email)]);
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
    let evil = "sk-proj-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa".repeat(3000); // entropi tabaninda duser, her olusum 512 B yurur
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
    let body = "x \u{1f600} ghp_\u{ff21}B3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5 tail sk-ant-api03-abcdefghij\u{2010}klmnopqrstuvwxyz \\ud83d\\ude00 a@b.co";
    let raw = body.as_bytes();
    scan_leaf(&det, raw, true, &mut sc, &mut Budget::new(raw.len())).unwrap();
    let got: Vec<&str> = sc.spans.iter().map(|s| &body[s.start as usize..s.end as usize]).collect();
    assert_eq!(got, vec!["ghp_\u{ff21}B3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5", "sk-ant-api03-abcdefghij\u{2010}klmnopqrstuvwxyz", "a@b.co"]);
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

// ---- SPEC §3.4/§3.5 hizalama (m1-detect): 43 onek kurali, cap'ler, userinfo, belge allowlist'i ----

const HEXL: &[u8] = b"0123456789abcdef";
const UPDIG: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
const AN_DASH: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-";
const AN_U: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_";
const AN_SLASH: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
const ID_DOT: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.";
const ID_SLASH: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_/";

/// (literal, govde alfabesi, min govde, tam govde (0 = yok)): ref.py PFX'ten ELLE yazildi; tabloyu koddan turetmez.
const RULES: [(&str, &[u8], usize, usize); 43] = [
    ("sk-ant-api03-", B64U, 20, 0),
    ("sk-ant-admin01-", B64U, 20, 0),
    ("sk-ant-oat01-", B64U, 20, 0),
    ("sk-proj-", B64U, 20, 0),
    ("sk-svcacct-", B64U, 20, 0),
    ("sk-admin-", B64U, 20, 0),
    ("sk-", ALN, 32, 0),
    ("ghp_", ALN, 30, 0),
    ("gho_", ALN, 30, 0),
    ("ghu_", ALN, 30, 0),
    ("ghs_", ALN, 30, 0),
    ("ghr_", ALN, 30, 0),
    ("github_pat_", AN_U, 20, 0),
    ("AKIA", UPDIG, 16, 16),
    ("ASIA", UPDIG, 16, 16),
    ("ABIA", UPDIG, 16, 16),
    ("ACCA", UPDIG, 16, 16),
    ("A3T", UPDIG, 17, 17),
    ("xoxb-", AN_DASH, 10, 0),
    ("xoxp-", AN_DASH, 10, 0),
    ("xoxa-", AN_DASH, 10, 0),
    ("xoxr-", AN_DASH, 10, 0),
    ("xoxs-", AN_DASH, 10, 0),
    ("xapp-", AN_DASH, 10, 0),
    ("hooks.slack.com/services/", AN_SLASH, 20, 0),
    ("hooks.slack.com/workflows/", AN_SLASH, 20, 0),
    ("hooks.slack.com/triggers/", AN_SLASH, 20, 0),
    ("AIza", B64U, 35, 35),
    ("glpat-", B64U, 20, 0),
    ("glrt-", B64U, 20, 0),
    ("npm_", ALN, 36, 0),
    ("hf_", ALN, 30, 0),
    ("sk_live_", ALN, 20, 0),
    ("rk_live_", ALN, 20, 0),
    ("sk_test_", ALN, 20, 0),
    ("rk_test_", ALN, 20, 0),
    ("whsec_", ALN, 20, 0),
    ("sq0atp-", B64U, 22, 0),
    ("SG.", ID_DOT, 60, 0),
    ("dop_v1_", HEXL, 64, 64),
    ("shpat_", HEXL, 32, 32),
    ("pypi-AgEIcHlwaS5vcmc", B64U, 50, 0),
    ("discord.com/api/webhooks/", ID_SLASH, 40, 0),
];

#[test]
fn every_prefix_rule_has_positive_and_negative() {
    for (k, &(lit, alpha, min, exact)) in RULES.iter().enumerate() {
        let mut rng = Rng::new(100 + k as u64);
        let blen = if exact > 0 { exact } else { min + 6 };
        let body = pick(&mut rng, alpha, blen);
        let t = format!("x {lit}{body} end");
        assert_eq!(spans(&t), vec![(2, 2 + lit.len() + blen, Type::Secret)], "pozitif: {lit}");
        let short = pick(&mut rng, alpha, min - 1);
        assert_eq!(spans(&format!("x {lit}{short} end")), vec![], "negatif (min alti): {lit}");
        if exact > 0 {
            let long = pick(&mut rng, alpha, exact + 1);
            assert_eq!(spans(&format!("x {lit}{long} end")), vec![], "negatif (tam uzunluk asimi): {lit}");
        }
        if lit.len() < 6 {
            assert_eq!(spans(&format!("x{lit}{body} end")), vec![], "negatif (kisa onek sol sinir): {lit}");
        } else {
            assert_eq!(spans(&format!("x{lit}{body} end")).len(), 1, "uzun onekte sol sinir yok: {lit}");
        }
    }
    assert_eq!(RULES.len(), 43);
}

#[test]
fn walk_caps_are_enforced() {
    assert_eq!((PREFIX_CAP, URL_CAP, JWT_CAP, PEM_CAP), (512, 256, 8192, 16384));
    let mut rng = Rng::new(200);
    // onek: govde 512'de kesilir (ref.py ile ayni: kesik span, span yok degil); tam uzunluklu kuralda cap asimi = span yok
    let body = pick(&mut rng, ALN, 600);
    assert_eq!(spans(&format!("ghp_{body}")), vec![(0, 4 + PREFIX_CAP, Type::Secret)]);
    assert_eq!(spans(&format!("AKIA{}", pick(&mut rng, UPDIG, 600))), vec![]);
    assert_eq!(spans(&format!("Bearer {}1", pick(&mut rng, ALN, 600))), vec![(7, 7 + PREFIX_CAP, Type::Secret)]);
    // DB-URL: yetki alani 256 B; '@' cap'in icindeyse parola maskelenir, disindaysa span yok
    let pw = |n| pick(&mut Rng::new(201), ALN, n);
    let url = |n| format!("postgres://u:{}@h/x", pw(n));
    assert_eq!(spans(&url(URL_CAP - 3)), vec![(13, 13 + URL_CAP - 3, Type::Secret)]); // '@' = yetki alani indeksi 255
    assert_eq!(spans(&url(URL_CAP - 2)), vec![]); // '@' = indeks 256
    assert_eq!(spans(&url(300)), vec![]);
    // JWT: run 8 KB'ta kesilir (ref.py ile ayni)
    let h = b64url(br#"{"alg":"HS256","typ":"JWT"}"#);
    let jwt = |n| format!("{h}.{}.{}", b64url(br#"{"sub":"1234567890"}"#), pick(&mut Rng::new(202), B64U, n));
    let ok = format!("t {}", jwt(100));
    assert_eq!(spans(&ok).len(), 1);
    let long = format!("t {}", jwt(JWT_CAP + 900));
    assert_eq!(spans(&long), vec![(2, 2 + JWT_CAP, Type::Secret)]);
    // PEM: END <= 16 KB
    let pem = |n| format!("-----BEGIN RSA PRIVATE KEY-----{}-----END RSA PRIVATE KEY-----", "A".repeat(n));
    assert_eq!(spans(&pem(9000)).len(), 1);
    assert_eq!(spans(&pem(PEM_CAP + 1000)), vec![]);
}

#[test]
fn prefix_success_advances_cursor_and_spends_budget() {
    // basarili eslesme cursor'i govdenin sonuna tasir (SPEC §3.5, ref.py `find(lit, j)`): govde `ghp` ile biter ve run'a katilir (`_` alfabe disi);
    // run icinde baslayan ikinci `ghp_` atlanir -> tek span (0, 47)
    let b = pick(&mut Rng::new(300), ALN, 40);
    assert_eq!(spans(&format!("ghp_{b}ghp_{b}")), vec![(0, 47, Type::Secret)]);
    // her yeni yuruyus butceden harcanir: kucuk butce asilinca WorkBudget
    let det = Detector::new();
    let mut out = Vec::new();
    let mut bud = Budget::new(0); // 4096 taban
    let evil = "sk-proj-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa".repeat(40);
    assert_eq!(det.scan(evil.as_bytes(), &mut out, &mut bud).err(), Some(Error::WorkBudget));
}

#[test]
fn documented_values_are_allowlisted_by_exact_match() {
    let mut rng = Rng::new(400);
    let aws = "AKIAIOSFODNN7EXAMPLE";
    let jwt_io = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c";
    let gh = format!("ghp_{}", pick(&mut rng, ALN, 36));
    let b = pick(&mut rng, ALN, 24);
    let neg = [
        format!("AWS {aws}"),
        "AWS ASIAIOSFODNN7EXAMPLE".to_string(),
        format!("jwt {jwt_io}"),
        "a@example.com a@example.org a@example.net x@foo.test x@foo.example x@foo.invalid x@foo.localhost".to_string(),
        "noreply@corp.io no-reply@corp.io git@corp.io 123+bot@users.noreply.github.com".to_string(),
        format!("key=pk_live_{b} pk_test_{b}"),
        format!("ssh-rsa AAAAB3NzaC1yc2E{gh} ali"),
        format!("ssh-ed25519 AAAAC3NzaC1lZDI1NTE5{gh} ali"),
        format!("ssh-rsa {gh}"), // aday acik-materyal run'inin icinde
        format!("-----BEGIN PUBLIC KEY-----\n{gh}\n-----END PUBLIC KEY-----"),
        format!("-----BEGIN CERTIFICATE-----\n{gh}\n-----END CERTIFICATE-----"),
    ];
    for t in &neg {
        assert_eq!(spans(t), vec![], "maskelenmemeli: {t}");
    }
    // tam eslesme: belge degeri degil -> maskelenir; sk_test_/rk_test_ maskelenir; alt alan maskelenir; acik materyal disindaki aday maskelenir
    assert_eq!(spans("AKIAIOSFODNN7EXAMPLF").len(), 1);
    assert_eq!(spans(&format!("{jwt_io}AA")).len(), 1);
    assert_eq!(spans(&format!("sk_test_{b}")).len(), 1);
    assert_eq!(spans(&format!("rk_test_{b}")).len(), 1);
    assert_eq!(spans("a@sub.example.org"), vec![(0, 17, Type::Email)]);
    assert_eq!(spans("ali@corp.io"), vec![(0, 11, Type::Email)]);
    assert_eq!(spans("ssh-rsa AAAA ali@corp.io"), vec![(13, 24, Type::Email)]);
    assert_eq!(spans(&format!("-----BEGIN PUBLIC KEY-----\nMFww\n-----END PUBLIC KEY-----\n{gh}")).len(), 1);
}

#[test]
fn url_userinfo_exemption_is_narrow() {
    // `@` yalniz gercek userinfo ayraci ise email degil; aksi halde email maskelenir
    let e = |t: &str, m: &str| {
        let s = t.find(m).unwrap();
        assert!(spans(t).contains(&(s, s + m.len(), Type::Email)), "{t}: {:?}", spans(t));
    };
    e("仓库https://git.corp.cn，联系zhang.san@corp.cn", "zhang.san@corp.cn");
    e("|http://x|bob@corp.com|", "bob@corp.com");
    e("see http://a.io,bob@corp.io", "bob@corp.io");
    // ozel karakterli parola: yalniz parola
    let t = "postgres://app:p,w!d$x@db.example.io/x";
    assert_eq!(spans(t), vec![(15, 22, Type::Secret)]);
    // parolada `@`: ayrac son `@`, host maskelenmez (noktali ve noktasiz ayni)
    assert_eq!(spans("postgres://u:p@ss:w0rd9X@db.example.io/x"), vec![(13, 24, Type::Secret)]);
    assert_eq!(spans("postgres://u:p@ss:w0rd9X@db/x"), vec![(13, 24, Type::Secret)]);
}

#[test]
fn open_material_regions_are_tight() {
    let key = "sk-ant-api03-aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5xR8";
    // END'siz BEGIN baslik: yalniz literal muaf, devami maskelenir
    let t = format!("if pem.startswith(\"-----BEGIN PUBLIC KEY-----\")\nAPI_KEY=\"{key}\" bob@corp.io");
    let sp = spans(&t);
    assert!(sp.iter().any(|s| s.2 == Type::Secret) && sp.iter().any(|s| s.2 == Type::Email), "{sp:?}");
    // gercek blok hala muaf
    assert_eq!(spans("-----BEGIN CERTIFICATE-----\nMIIBkTCB+wIJAL\nabc=\n-----END CERTIFICATE-----"), vec![]);
    // bitisik: sertifika maskelenmez, private key maskelenir
    let pk = "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASC\n-----END PRIVATE KEY-----";
    let joined = format!("-----BEGIN CERTIFICATE-----\nMIIBkTCB\n-----END CERTIFICATE-----{pk}");
    let sp = spans(&joined);
    let s = joined.find("-----BEGIN PRIVATE").unwrap();
    assert_eq!(sp, vec![(s, joined.len(), Type::Secret)]);
    // literal muafiyetleri komsu secret'i yutmaz
    let sk = "sk_live_aB3dE5gH7jK9mN1pQ3sT5vW7";
    let t = format!("pk_test_abc/{sk}");
    assert!(spans(&t).iter().any(|s| s.2 == Type::Secret && s.1 == t.len()), "{:?}", spans(&t));
    let gh = "ghp_aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5";
    let t = format!("ssh-rsa AAAAB3Nza {gh}");
    assert_eq!(spans(&t).len(), 1, "{:?}", spans(&t));
}
