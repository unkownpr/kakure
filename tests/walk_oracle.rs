// SPDX-License-Identifier: Apache-2.0
//! Walker oracle testi (SPEC §9 M1, §10-3): serde_json (yalniz dev-dependency) ile >= 20 000 tohumlu rastgele belge ve >= 20 000 tek-bayt mutasyonlu belge.
mod common;
use common::*;
use kakure::walk::{unescape_into, Walker};
use kakure::{Error, Redactor};
use serde_json::Value;

struct Gen<'a> {
    rng: &'a mut Rng,
    out: Vec<u8>,
    leaves: Vec<Vec<u8>>, // beklenen decoded string value'lar (belge sirasi)
}

const KEYS: &[&str] = &["type", "role", "name", "content", "text", "id", "input", "signature", "a", "b", "k", "h\u{e9}llo", "\u{65e5}\u{672c}", "x y", "", "messages", "system"];

impl Gen<'_> {
    fn ws(&mut self) {
        if self.rng.chance(1, 3) {
            for _ in 0..self.rng.range(1, 3) {
                let c = *self.rng.pick(b" \t\n\r");
                self.out.push(c);
            }
        }
    }
    /// (ham, decoded)
    fn string_body(&mut self) -> (String, Vec<u8>) {
        let (mut raw, mut dec) = (String::new(), String::new());
        for _ in 0..self.rng.below(8) {
            match self.rng.below(9) {
                0..=2 => {
                    let w = *self.rng.pick(&["abc", "Hello", "ghp_x", "a@b.co", " ", "123", "[[", "\u{e9}"]);
                    raw.push_str(w);
                    dec.push_str(w);
                }
                3 => {
                    let (r, d) = *self.rng.pick(&[("\\\"", "\""), ("\\\\", "\\"), ("\\/", "/"), ("\\b", "\u{8}"), ("\\f", "\u{c}"), ("\\n", "\n"), ("\\r", "\r"), ("\\t", "\t")]);
                    raw.push_str(r);
                    dec.push_str(d);
                }
                4 | 5 => {
                    let mut u = self.rng.range(0x20, 0xFFFF) as u32;
                    if (0xD800..0xE000).contains(&u) {
                        u = 0x41;
                    }
                    let h = if self.rng.chance(1, 2) { format!("{u:04x}") } else { format!("{u:04X}") };
                    raw.push_str(&format!("\\u{h}"));
                    dec.push(char::from_u32(u).unwrap());
                }
                6 => {
                    let cp = self.rng.range(0x10000, 0x10FFFF) as u32;
                    let v = cp - 0x10000;
                    raw.push_str(&format!("\\u{:04x}\\u{:04X}", 0xD800 + (v >> 10), 0xDC00 + (v & 0x3FF)));
                    dec.push(char::from_u32(cp).unwrap());
                }
                7 => {
                    let c = *self.rng.pick(&['\u{e9}', '\u{65e5}', '\u{1f600}', '\u{20ac}', '\u{2028}', '\u{ff21}']);
                    raw.push(c);
                    dec.push(c);
                }
                _ => {
                    let n = self.rng.range(1, 40);
                    let s = pick(self.rng, ALN, n);
                    raw.push_str(&s);
                    dec.push_str(&s);
                }
            }
        }
        (raw, dec.into_bytes())
    }
    fn string(&mut self, is_value: bool) -> String {
        let (raw, dec) = self.string_body();
        self.out.push(b'"');
        self.out.extend_from_slice(raw.as_bytes());
        self.out.push(b'"');
        if is_value {
            self.leaves.push(dec);
        }
        String::new()
    }
    fn key(&mut self, used: &mut Vec<String>) {
        loop {
            let k = if self.rng.chance(1, 6) { String::from_utf8(self.string_body().1).unwrap() } else { self.rng.pick(KEYS).to_string() };
            if used.contains(&k) {
                if self.rng.chance(1, 4) {
                    return self.key_fallback(used);
                }
                continue;
            }
            // bazen taninan key'i escape'li yaz: decode edilince ayni key
            let raw = if k == "type" && self.rng.chance(1, 4) { "t\\u0079pe".to_string() } else if k == "role" && self.rng.chance(1, 4) { "\\u0072ole".to_string() } else { js_ascii(&k)[1..js_ascii(&k).len() - 1].to_string() };
            self.out.extend_from_slice(format!("\"{raw}\"").as_bytes());
            used.push(k);
            return;
        }
    }
    fn key_fallback(&mut self, used: &mut Vec<String>) {
        let k = format!("k{}", used.len());
        self.out.extend_from_slice(format!("\"{k}\"").as_bytes());
        used.push(k);
    }
    fn value(&mut self, depth: usize, maxd: usize) {
        self.ws();
        let t = if depth >= maxd { 2 + self.rng.below(3) } else if depth == 0 && self.rng.chance(9, 10) { self.rng.below(2) } else { self.rng.below(8) };
        match t {
            0 | 1 => {
                let deep = depth + 1 >= maxd;
                let (open, close, obj) = if t == 0 { (b'{', b'}', true) } else { (b'[', b']', false) };
                self.out.push(open);
                let n = if deep || (depth > 0 && self.rng.chance(1, 4)) { 0 } else { self.rng.range(1, 6) };
                let mut used = Vec::new();
                for i in 0..n {
                    if i > 0 {
                        self.ws();
                        self.out.push(b',');
                    }
                    self.ws();
                    if obj {
                        self.key(&mut used);
                        self.ws();
                        self.out.push(b':');
                    }
                    self.value(depth + 1, maxd);
                }
                self.ws();
                self.out.push(close);
            }
            2..=4 => {
                self.string(true);
            }
            5 => {
                let n = *self.rng.pick(&["0", "-0", "1", "-1", "123456789012345678901234567890", "1.5", "-1.5e10", "2E-5", "0.0001", "10e+2", "9007199254740993"]);
                self.out.extend_from_slice(n.as_bytes());
            }
            6 => self.out.extend_from_slice(self.rng.pick(&["true", "false", "null"]).as_bytes()),
            _ => self.out.extend_from_slice(b"\"\""),
        }
        if t == 7 {
            self.leaves.push(Vec::new());
        }
        self.ws();
    }
}

fn gen_doc(rng: &mut Rng) -> (Vec<u8>, Vec<Vec<u8>>) {
    let maxd = if rng.chance(1, 40) { rng.range(60, 100) } else { rng.range(1, 7) };
    let mut g = Gen { rng, out: Vec::new(), leaves: Vec::new() };
    if maxd >= 60 {
        // derin ic ice zincir
        let n = maxd;
        for i in 0..n {
            g.out.extend_from_slice(if i % 2 == 0 { b"[" } else { b"{\"k\":" });
        }
        g.string(true);
        for i in (0..n).rev() {
            g.out.extend_from_slice(if i % 2 == 0 { b"]" } else { b"}" });
        }
    } else {
        g.value(0, maxd);
    }
    (g.out, g.leaves)
}

fn serde_strings(v: &Value, out: &mut Vec<Vec<u8>>) {
    match v {
        Value::String(s) => out.push(s.as_bytes().to_vec()),
        Value::Array(a) => a.iter().for_each(|x| serde_strings(x, out)),
        Value::Object(m) => m.values().for_each(|x| serde_strings(x, out)),
        _ => {}
    }
}

fn walker_leaves(w: &Walker, d: &[u8]) -> Vec<Vec<u8>> {
    w.leaves
        .iter()
        .map(|l| {
            let mut v = Vec::new();
            unescape_into(&d[l.range()], &mut v);
            v
        })
        .collect()
}

#[test]
fn oracle_20000_random_documents() {
    let mut rng = Rng::new(20261130);
    let mut w = Walker::new();
    let (mut deep, mut total_leaves) = (0, 0);
    for n in 0..scale(20_000) {
        let (doc, want) = gen_doc(&mut rng);
        let v: Value = serde_json::from_slice(&doc).unwrap_or_else(|e| panic!("uretec gecersiz JSON uretti ({e}): {}", String::from_utf8_lossy(&doc)));
        w.walk(&doc).unwrap_or_else(|e| panic!("walker gecerli belgeyi reddetti ({e:?}) #{n}: {}", String::from_utf8_lossy(&doc)));
        let got = walker_leaves(&w, &doc);
        assert_eq!(got, want, "leaf dizisi (belge sirasi) #{n}: {}", String::from_utf8_lossy(&doc));
        let (mut a, mut b) = (got, Vec::new());
        serde_strings(&v, &mut b);
        a.sort();
        b.sort();
        assert_eq!(a, b, "walker leaf'leri != serde_json string value'lari #{n}: {}", String::from_utf8_lossy(&doc));
        assert!(w.leaves.windows(2).all(|p| p[0].start < p[1].start));
        deep += (doc.iter().filter(|&&c| c == b'[' || c == b'{').count() > 50) as usize;
        total_leaves += w.leaves.len();
    }
    eprintln!("oracle: {} belge, {total_leaves} leaf, {deep} derin belge", scale(20_000));
    assert!(deep > scale(100));
}

fn lone_surrogate_escape(d: &[u8]) -> bool {
    let hex = |i: usize| -> Option<u32> { d.get(i..i + 4).and_then(|h| u32::from_str_radix(std::str::from_utf8(h).ok()?, 16).ok()) };
    let (mut i, mut in_str) = (0, false);
    while i < d.len() {
        let c = d[i];
        if c == b'"' {
            in_str = !in_str;
            i += 1;
        } else if !in_str {
            i += 1;
        } else if c == b'\\' && d.get(i + 1) == Some(&b'u') {
            match hex(i + 2) {
                Some(u) if (0xD800..0xDC00).contains(&u) => {
                    if d.get(i + 6..i + 8) == Some(b"\\u") && hex(i + 8).is_some_and(|l| (0xDC00..0xE000).contains(&l)) {
                        i += 12;
                        continue;
                    }
                    return true;
                }
                Some(u) if (0xDC00..0xE000).contains(&u) => return true,
                _ => {}
            }
            i += 6;
        } else if c == b'\\' {
            i += 2;
        } else {
            i += 1;
        }
    }
    false
}

/// serde_json f64 araligini asan ussu (`1E740993`) reddeder; walker sayi degerini yorumlamaz (SPEC §3.1 "sayi dogrulanmaz").
fn huge_exponent(d: &[u8]) -> bool {
    d.windows(5).any(|w| matches!(w[0], b'e' | b'E') && { let t = if matches!(w[1], b'+' | b'-') { &w[2..] } else { &w[1..4] }; t.len() >= 3 && t[..3].iter().all(u8::is_ascii_digit) })
}

#[test]
fn mutated_20000_documents_never_panic_and_agree_with_serde() {
    let mut rng = Rng::new(777);
    let mut w = Walker::new();
    let (mut both_ok, mut both_err, mut lenient, mut dup, mut deeper) = (0, 0, 0, 0, 0);
    let mut cats = [0usize; 5];
    for n in 0..scale(20_000) {
        let (mut doc, _) = gen_doc(&mut rng);
        let pos = rng.below(doc.len());
        doc[pos] = if rng.chance(1, 2) { *rng.pick(b"{}[]\",:\\ 0123456789tfnu-+.eE\n\t") } else { rng.below(256) as u8 };
        let s = serde_json::from_slice::<Value>(&doc);
        let r = w.walk(&doc); // panik yok
        match (&s, r) {
            (Ok(v), Ok(())) => {
                let mut a = walker_leaves(&w, &doc);
                let mut b = Vec::new();
                serde_strings(v, &mut b);
                a.sort();
                b.sort();
                assert_eq!(a, b, "mutasyon #{n}: {}", String::from_utf8_lossy(&doc));
                both_ok += 1;
            }
            (Ok(_), Err(e)) => {
                assert!(e == Error::DuplicateKey || e == Error::TooDeep, "serde kabul etti, walker {e:?} ile reddetti #{n}: {}", String::from_utf8_lossy(&doc));
                dup += (e == Error::DuplicateKey) as usize;
                deeper += (e == Error::TooDeep) as usize;
            }
            (Err(_), Ok(())) => {
                // izinli sapmalar: lone surrogate / gecersiz UTF-8 (SPEC §3.1: hata degil, sinir karakteri) ve F_BAD isaretli leaf (karari dialect verir: taranacak leaf = 400)
                let cat = if std::str::from_utf8(&doc).is_err() { 0 } else if lone_surrogate_escape(&doc) { 1 } else if w.leaves.iter().any(|l| l.flags & kakure::walk::F_BAD != 0) { 2 } else if huge_exponent(&doc) { 3 } else { 4 };
                cats[cat] += 1;
                assert!(cat < 4, "serde reddetti, walker kabul etti (izinli sapma degil) #{n}: {}", String::from_utf8_lossy(&doc));
                lenient += 1;
            }
            (Err(_), Err(_)) => both_err += 1,
        }
    }
    eprintln!("mutasyon: ikisi kabul {both_ok}, ikisi red {both_err}, SPEC-izinli sapma {lenient} (gecersiz UTF-8 {}, lone surrogate {}, F_BAD escape {}, f64-disi us {}), yinelenen-key reddi {dup}, derinlik {deeper}", cats[0], cats[1], cats[2], cats[3]);
    assert!(both_err > scale(5000) && both_ok > scale(100));
}

#[test]
fn leaf_limit_and_garbage_bytes() {
    let mut w = Walker::new();
    let mut b = Vec::with_capacity(13 << 20);
    b.push(b'[');
    for _ in 0..=kakure::walk::MAX_LEAVES {
        b.extend_from_slice(b"\"\",");
    }
    b.extend_from_slice(b"\"\"]");
    assert_eq!(w.walk(&b), Err(Error::TooManyLeaves));
    // rastgele cop baytlar: panik yok
    let mut rng = Rng::new(5);
    for _ in 0..scale(20_000) {
        let n = rng.range(0, 64);
        let g: Vec<u8> = (0..n).map(|_| *rng.pick(b"{}[]\",:\\ 0a-u9\xff\x80")).collect();
        let _ = w.walk(&g);
    }
}

/// Anthropic yolu: tek-bayt mutasyonlu govdelerde panik yok; gecerli JSON'a dokunduysa cikti da gecerli JSON; hata zarfi gecerli.
#[test]
fn mutated_requests_through_redactor_never_panic() {
    let mut rng = Rng::new(31337);
    let mut r = Redactor::new(KEY);
    let (mut some, mut err) = (0, 0);
    for _ in 0..scale(20_000) {
        let mut t = String::new();
        for _ in 0..rng.range(1, 6) {
            t.push_str(&match rng.below(4) {
                0 => {
                    let k = rng.below(SECRET_KINDS - 1);
                    secret(&mut rng, k)
                }
                1 => email(&mut rng),
                _ => "word ".to_string(),
            });
            t.push(' ');
        }
        let body = request(&[user_msg(&t), asst_msg(&t), user_msg(&t)]);
        let mut b = body.into_bytes();
        let pos = rng.below(b.len());
        b[pos] = if rng.chance(1, 2) { *rng.pick(b"{}[]\",:\\ 0123456789tfnu-") } else { rng.below(256) as u8 };
        match r.redact(&b) {
            Ok(Some(out)) => {
                some += 1;
                if serde_json::from_slice::<Value>(&b).is_ok() {
                    assert!(serde_json::from_slice::<Value>(out).is_ok(), "gecerli girdiden gecersiz cikti");
                }
            }
            Ok(None) => {}
            Err(e) => {
                err += 1;
                assert!(serde_json::from_slice::<Value>(&e.body()).is_ok());
            }
        }
    }
    eprintln!("redactor mutasyon: {some} maskeli, {err} hata");
    assert!(some > scale(1000) && err > scale(1000));
}
