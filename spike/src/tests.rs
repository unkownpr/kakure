use crate::scan::*;

fn rt(v: &mut Vault, x: &[u8]) -> Vec<u8> {
    let r = v.redact(x);
    v.restore(&r)
}
// Bağımsız TCKN üretici (impl'in doğrulayıcısını paylaşmaz).
fn mk_tckn(d: [i32; 9]) -> String {
    let a = d[0] + d[2] + d[4] + d[6] + d[8];
    let b = d[1] + d[3] + d[5] + d[7];
    let d10 = (a * 7 - b).rem_euclid(10);
    let d11 = (d.iter().sum::<i32>() + d10).rem_euclid(10);
    format!("{}{}{}", d.iter().map(|x| x.to_string()).collect::<String>(), d10, d11)
}
const TOK: &str = "ghp_aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bD1fH3jL5";

fn samples() -> Vec<String> {
    let t = mk_tckn([1, 2, 3, 4, 5, 6, 7, 8, 9]);
    let mut s: Vec<String> = [
        "", "plain text", "[", "[[", "[[SECRET_", "[[SECRET_abcdefghij]]", "a[[b]]c", "[[[x", "x@", "@", "a@b", "1234",
        "İstanbul ğüşi 日本語 ünïcode", "{\"a\":\"b\",\"n\":12345678}", "12345678901234567890",
        "kart 4111 1111 1111 1111 ve 4111-1111-1111-1111 ve 4111111111111111.",
        "mail ali.veli@firma.com.tr, veli@y.org. son", "AKIAQYLPMN5HHABCDEFG kullan", "Bearer abcdEFGH1234abcdEFGH1234abcd",
        "-----BEGIN PRIVATE KEY-----\nMIIabc\n-----END PRIVATE KEY-----\n", "-----BEGIN PUBLIC KEY-----\nMII\n-----END PUBLIC KEY-----",
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijklmnop", "sk-ant-api03-abcdefghijklmnopqrstuvwxyz0123",
        "tek satır: a@b.co ve 5 3 1 2", "1.2.3.4 versiyon 3.14159265358979",
    ]
    .iter()
    .map(|x| x.to_string())
    .collect();
    s.push(format!("tc {t} ve token {TOK}!"));
    s.push(format!("{TOK}{TOK} [[EMAIL_{}]]", "a".repeat(10)));
    s.push(format!("[[{TOK} {t}]]"));
    s
}

#[test]
fn roundtrip_samples() {
    let mut v = Vault::new();
    let ss = samples();
    assert!(ss.len() >= 20);
    for s in &ss {
        assert_eq!(rt(&mut v, s.as_bytes()), s.as_bytes(), "{s}");
    }
}

#[test]
fn masks_known() {
    let t = mk_tckn([2, 7, 1, 8, 2, 8, 1, 8, 2]);
    let mut v = Vault::new();
    for (inp, secret, ty) in [
        (format!("x {TOK} y"), TOK.to_string(), "SECRET"),
        (format!("kimlik {t}."), t.clone(), "NATID"),
        ("k 4111 1111 1111 1111 z".into(), "4111 1111 1111 1111".into(), "CARD"),
        ("m ali.veli@firma.com.tr z".into(), "ali.veli@firma.com.tr".into(), "EMAIL"),
        ("AKIAQYLPMN5HHABCDEFG".into(), "AKIAQYLPMN5HHABCDEFG".into(), "SECRET"),
    ] {
        let r = String::from_utf8(v.redact(inp.as_bytes())).unwrap();
        assert!(!r.contains(&secret) && r.contains(&format!("[[{ty}_")), "{inp} -> {r}");
    }
    // negatifler: maskelenmez
    for s in ["1234567890123456", "ver 1.2.3", "task-abcdefghijklmnopqrstuvwxyz0123456789ab", "a@b"] {
        assert_eq!(v.redact(s.as_bytes()), s.as_bytes(), "{s}");
    }
}

#[test]
fn vault_pass_catches_bare_value() {
    let mut v = Vault::new();
    v.redact(format!("a {TOK} b").as_bytes());
    let x = format!("xx{TOK}yy"); // sol sınır yüzünden aday geçişi kaçırır; vault geçişi yakalar
    let r = v.redact(x.as_bytes());
    assert!(!String::from_utf8_lossy(&r).contains(TOK), "{}", String::from_utf8_lossy(&r));
    assert_eq!(v.restore(&r), x.as_bytes());
}

#[test]
fn split_restore_every_offset() {
    let mut v = Vault::new();
    for s in samples() {
        let r = v.redact(s.as_bytes());
        for cut in 0..=r.len() {
            let (mut rs, mut out) = (Restorer::default(), Vec::new());
            rs.push(&v, &r[..cut], &mut out);
            rs.push(&v, &r[cut..], &mut out);
            rs.finish(&mut out);
            assert_eq!(out, s.as_bytes(), "{s} @ {cut}");
        }
    }
}

#[test]
fn roundtrip_corpus500() {
    let raw = std::fs::read(concat!(env!("CARGO_MANIFEST_DIR"), "/data/corpus2000.bin")).unwrap();
    let mut v = Vault::new();
    let (mut n, mut masked) = (0, 0);
    for d in raw.split(|&b| b == 0).take(500) {
        let r = v.redact(d);
        masked += r.windows(2).filter(|w| w == b"[[").count();
        assert_eq!(v.restore(&r), d);
        n += 1;
    }
    assert_eq!(n, 500);
    assert!(masked > 100, "corpus'ta maske yok: {masked}");
}
