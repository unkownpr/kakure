// SPDX-License-Identifier: Apache-2.0
//! Ortak test yardimcilari: tohumlu PRNG, sentetik secret/email uretimi (gercek anahtar yok; degerler test aninda uretilir), govde kurucular.
#![allow(dead_code)]

pub struct Rng(pub u64);
impl Rng {
    pub fn new(seed: u64) -> Self {
        Rng(seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) | 1)
    }
    pub fn next(&mut self) -> u64 {
        let mut x = self.0;
        x ^= x >> 12;
        x ^= x << 25;
        x ^= x >> 27;
        self.0 = x;
        x.wrapping_mul(0x2545_F491_4F6C_DD1D)
    }
    pub fn below(&mut self, n: usize) -> usize {
        ((self.next() >> 11) % n as u64) as usize
    }
    pub fn range(&mut self, lo: usize, hi: usize) -> usize {
        lo + self.below(hi - lo + 1)
    }
    pub fn chance(&mut self, num: usize, den: usize) -> bool {
        self.below(den) < num
    }
    pub fn pick<'a, T>(&mut self, v: &'a [T]) -> &'a T {
        &v[self.below(v.len())]
    }
}

pub const ALN: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
pub const B64U: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
pub const LOW: &[u8] = b"abcdefghijklmnopqrstuvwxyz";
pub const KEY: [u8; 32] = *b"kakure-test-key-0123456789abcdef";

pub fn pick(rng: &mut Rng, alpha: &[u8], n: usize) -> String {
    (0..n).map(|_| alpha[rng.below(alpha.len())] as char).collect()
}

pub fn b64url(b: &[u8]) -> String {
    const T: &[u8; 64] = B64U_T;
    let mut o = String::new();
    for c in b.chunks(3) {
        let n = (c[0] as u32) << 16 | (*c.get(1).unwrap_or(&0) as u32) << 8 | *c.get(2).unwrap_or(&0) as u32;
        for k in 0..=c.len() {
            o.push(T[((n >> (18 - 6 * k)) & 63) as usize] as char);
        }
    }
    o
}
const B64U_T: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";

pub const SECRET_KINDS: usize = 13;
/// Sentetik secret degerleri (SPEC §4 kurallari); PEM gercek satir sonu icerir.
pub fn secret(rng: &mut Rng, kind: usize) -> String {
    match kind % SECRET_KINDS {
        0 => format!("sk-ant-api03-{}AA", pick(rng, B64U, 93)),
        1 => format!("sk-proj-{}T3BlbkFJ{}", pick(rng, ALN, 74), pick(rng, ALN, 74)),
        2 => format!("ghp_{}", pick(rng, ALN, 36)),
        3 => format!("github_pat_{}_{}", pick(rng, ALN, 22), pick(rng, ALN, 59)),
        4 => format!("AKIA{}", pick(rng, b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567", 16)),
        5 => format!("xoxb-{}-{}-{}", pick(rng, b"0123456789", 12), pick(rng, b"0123456789", 12), pick(rng, ALN, 24)),
        6 => format!("AIza{}", pick(rng, B64U, 35)),
        7 => format!("glpat-{}", pick(rng, B64U, 20)),
        8 => format!("npm_{}", pick(rng, b"abcdefghijklmnopqrstuvwxyz0123456789", 36)),
        9 => format!("hf_{}", pick(rng, b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ", 34)),
        10 => format!("sk_live_{}", pick(rng, ALN, 24)),
        11 => {
            let h = b64url(br#"{"alg":"HS256","typ":"JWT"}"#);
            let p = b64url(format!(r#"{{"sub":"{}","iat":1700000000}}"#, pick(rng, b"0123456789", 10)).as_bytes());
            let s: Vec<u8> = (0..32).map(|_| rng.below(256) as u8).collect();
            format!("{h}.{p}.{}", b64url(&s))
        }
        _ => {
            let nb = rng.range(120, 700);
            let b = pick(rng, ALN, nb);
            let body: Vec<&str> = b.as_bytes().chunks(64).map(|c| std::str::from_utf8(c).unwrap()).collect();
            format!("-----BEGIN RSA PRIVATE KEY-----\n{}\n-----END RSA PRIVATE KEY-----", body.join("\n"))
        }
    }
}

pub fn email(rng: &mut Rng) -> String {
    let n = rng.range(3, 8);
    let d = rng.range(6, 10);
    let k = rng.range(2, 5);
    let sep = *rng.pick(&[".", "_", ""]);
    let tld = *rng.pick(&["com", "org", "net", "de", "io"]);
    format!("{}{}{}@{}.{}", pick(rng, LOW, n), sep, pick(rng, b"abcdefghijklmnopqrstuvwxyz0123456789", k), pick(rng, LOW, d), tld)
}

/// Canonical JSON string (tirnaklar dahil); ASCII-disi ham UTF-8.
pub fn js(s: &str) -> String {
    serde_json::to_string(s).unwrap()
}

/// `ensure_ascii` biçimi: ASCII-disi her sey `\uXXXX` (yedek ciftle).
pub fn js_ascii(s: &str) -> String {
    let mut o = String::from("\"");
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            '\r' => o.push_str("\\r"),
            '\t' => o.push_str("\\t"),
            c if (c as u32) < 0x20 => o.push_str(&format!("\\u{:04x}", c as u32)),
            c if c.is_ascii() => o.push(c),
            c => {
                let mut b = [0u16; 2];
                for u in c.encode_utf16(&mut b) {
                    o.push_str(&format!("\\u{:04x}", u));
                }
            }
        }
    }
    o.push('"');
    o
}

pub fn user_msg(text: &str) -> String {
    format!(r#"{{"role":"user","content":[{{"type":"text","text":{}}}]}}"#, js(text))
}
pub fn asst_msg(text: &str) -> String {
    format!(r#"{{"role":"assistant","content":[{{"type":"text","text":{}}}]}}"#, js(text))
}
pub fn request(msgs: &[String]) -> String {
    format!(r#"{{"model":"claude-test","max_tokens":64,"messages":[{}]}}"#, msgs.join(","))
}

pub fn count(hay: &[u8], needle: &[u8]) -> usize {
    hay.windows(needle.len()).filter(|w| *w == needle).count()
}

/// Tum `[[TYPE_id]]` placeholder'larini (grammar'a uyan) cikarir.
pub fn placeholders(b: &[u8]) -> Vec<Vec<u8>> {
    let mut v = Vec::new();
    let mut i = 0;
    while i + 1 < b.len() {
        if b[i] == b'[' && b[i + 1] == b'[' {
            if let kakure::restore::Parsed::Full { len, .. } = kakure::restore::parse_placeholder(&b[i..]) {
                v.push(b[i..i + len].to_vec());
                i += len;
                continue;
            }
        }
        i += 1;
    }
    v
}

/// `KAKURE_QUICK=1` (make olc): yineleme sayilarini /20 yapar (esikler ayni oranda kuculur); tam kosu `make qa` / `cargo test --release`.
pub fn quick() -> bool {
    std::env::var_os("KAKURE_QUICK").is_some()
}
pub fn scale(full: usize) -> usize {
    if quick() {
        (full / 20).max(5)
    } else {
        full
    }
}
