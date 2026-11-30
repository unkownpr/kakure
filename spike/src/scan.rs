//! Spike tarama çekirdeği. Sınır: gövde TEK metin yaprağı (JSON walker, decode/fold, context gate yok).
use aho_corasick::{AhoCorasick, MatchKind};
use memchr::{memchr_iter, memmem};
use ring::{hmac, rand::{SecureRandom, SystemRandom}};
use std::{cmp::Reverse, collections::HashMap};

pub type Span = (usize, usize, &'static str);

// (önek, min gövde, max gövde, geniş charset). min == max → tam uzunluk (kısa önekler: sol sınır şart).
const PFX: &[(&str, usize, usize, bool)] = &[
    ("sk-ant-", 20, 512, false), ("sk-proj-", 20, 512, false), ("sk-", 32, 512, false), ("sk_live_", 20, 512, false),
    ("sk_test_", 20, 512, false), ("rk_live_", 20, 512, false), ("rk_test_", 20, 512, false), ("ghp_", 36, 512, false),
    ("gho_", 36, 512, false), ("ghu_", 36, 512, false), ("ghs_", 36, 512, false), ("ghr_", 36, 512, false),
    ("github_pat_", 40, 512, false), ("glpat-", 20, 512, false), ("AKIA", 16, 16, false), ("ASIA", 16, 16, false),
    ("AIza", 35, 35, false), ("xoxb-", 20, 512, false), ("xoxp-", 20, 512, false), ("xoxa-", 20, 512, false),
    ("xoxs-", 20, 512, false), ("xapp-", 20, 512, false), ("npm_", 36, 36, false), ("hf_", 34, 40, false),
    ("SG.", 40, 512, true), ("shpat_", 32, 512, false), ("shpss_", 32, 512, false), ("dop_v1_", 40, 512, false),
    ("pypi-", 40, 512, false), ("sq0atp-", 22, 512, false), ("sq0csp-", 43, 512, false), ("whsec_", 24, 512, false),
    ("AGE-SECRET-KEY-", 20, 512, false), ("LTAI", 16, 24, false), ("rzp_live_", 14, 512, false), ("eyJ", 20, 8192, true),
    ("Bearer ", 24, 512, true), ("Basic ", 16, 512, true), ("-----BEGIN", 0, 0, false), ("xoxe-", 20, 512, false),
    ("glptt-", 20, 512, false), ("twilio_", 32, 512, false),
];
const PEM: usize = 38;

const B32: &[u8; 32] = b"abcdefghijklmnopqrstuvwxyz234567";
fn is_an(c: u8) -> bool { c.is_ascii_alphanumeric() }
fn is_w(c: u8) -> bool { is_an(c) || c == b'_' }

pub struct Scanner(AhoCorasick);
impl Scanner {
    pub fn new() -> Self {
        assert_eq!(PFX[PEM].0, "-----BEGIN");
        Self(AhoCorasick::builder().match_kind(MatchKind::LeftmostLongest).build(PFX.iter().map(|p| p.0)).unwrap())
    }
    /// Tüm aday geçişleri; (start, end) sıralı, çakışmayı çağıran çözer.
    pub fn spans(&self, t: &[u8], out: &mut Vec<Span>) {
        self.secrets(t, out);
        digits(t, out);
        emails(t, out);
        out.sort_by_key(|s| (s.0, Reverse(s.1)));
    }
    fn secrets(&self, t: &[u8], out: &mut Vec<Span>) {
        let mut prev_end = 0;
        for m in self.0.find_iter(t) {
            let (s, b) = (m.start(), m.end());
            if s < prev_end || (s > 0 && is_an(t[s - 1])) {
                continue;
            }
            let (_, min, max, wide) = PFX[m.pattern().as_usize()];
            let e = if m.pattern().as_usize() == PEM {
                let tail = &t[b..t.len().min(b + 16384)];
                if tail.starts_with(b" PUBLIC KEY") || tail.starts_with(b" CERTIFICATE") { continue }
                match memmem::find(tail, b"-----END").and_then(|i| memmem::find(&tail[i + 8..], b"-----").map(|j| b + i + 8 + j + 5)) {
                    Some(e) => e,
                    None => continue,
                }
            } else {
                let ok = |c: u8| is_an(c) || c == b'-' || c == b'_' || (wide && b".=/+~".contains(&c));
                let run = t[b..].iter().take(max + 1).take_while(|&&c| ok(c)).count();
                if run < min || (run > max && min == max) {
                    continue;
                }
                b + run.min(max)
            };
            out.push((s, e, "SECRET"));
            prev_end = e;
        }
    }
}

fn luhn(d: &[u8]) -> bool {
    let s: u32 = d.iter().rev().enumerate().map(|(i, &c)| { let n = (c as u32) * if i % 2 == 1 { 2 } else { 1 }; if n > 9 { n - 9 } else { n } }).sum();
    s % 10 == 0
}
fn tckn(d: &[u8]) -> bool {
    let v: Vec<i32> = d.iter().map(|&c| c as i32).collect();
    let a = (v[0] + v[2] + v[4] + v[6] + v[8]) * 7 - (v[1] + v[3] + v[5] + v[7]);
    d[0] != 0 && a.rem_euclid(10) == v[9] && v[..10].iter().sum::<i32>() % 10 == v[10]
}

/// Rakam dizisi: solunda alnum/_ yok, ayraç ' ', '-', '.'; 8–19 hane; TCKN (11) / Luhn (13–19).
fn digits(t: &[u8], out: &mut Vec<Span>) {
    let n = t.len();
    let mut i = 0;
    while i < n {
        if !t[i].is_ascii_digit() {
            i += 1;
            continue;
        }
        if i > 0 && is_w(t[i - 1]) {
            while i < n && is_w(t[i]) { i += 1 }
            continue;
        }
        let (s, mut j, mut k, mut last) = (i, i, 0usize, i);
        let mut d = [0u8; 24];
        loop {
            while j < n && t[j].is_ascii_digit() {
                if k < 24 { d[k] = t[j] - b'0' }
                k += 1;
                j += 1;
                last = j;
            }
            if j + 1 < n && matches!(t[j], b' ' | b'-' | b'.') && t[j + 1].is_ascii_digit() { j += 1 } else { break }
        }
        if (last >= n || !is_w(t[last])) && (8..=19).contains(&k) {
            let ty = if k == 11 && tckn(&d[..k]) { "NATID" } else if k >= 13 && luhn(&d[..k]) { "CARD" } else { "" };
            if !ty.is_empty() { out.push((s, last, ty)) }
        }
        i = last.max(s + 1);
        while i < n && is_w(t[i]) { i += 1 }
    }
}

fn emails(t: &[u8], out: &mut Vec<Span>) {
    let loc = |c: u8| is_an(c) || b"._%+-".contains(&c);
    for p in memchr_iter(b'@', t) {
        let mut s = p;
        while s > 0 && loc(t[s - 1]) { s -= 1 }
        let mut e = p + 1;
        while e < t.len() && (is_an(t[e]) || t[e] == b'.' || t[e] == b'-') { e += 1 }
        while e > p + 1 && matches!(t[e - 1], b'.' | b'-') { e -= 1 }
        let d = &t[p + 1..e];
        let tld = d.rsplit(|&c| c == b'.').next().unwrap_or(&[]);
        if s < p && d.contains(&b'.') && tld.len() >= 2 && tld.iter().all(u8::is_ascii_alphabetic) && !matches!(d[0], b'.' | b'-') {
            out.push((s, e, "EMAIL"));
        }
    }
}

pub struct Vault {
    key: hmac::Key,
    sc: Scanner,
    ents: Vec<(Vec<u8>, Vec<u8>)>, // (değer, placeholder)
    by_val: HashMap<Vec<u8>, usize>,
    by_ph: HashMap<Vec<u8>, usize>,
    ac: Option<AhoCorasick>,
    ac_map: Vec<usize>,
    dirty: bool,
}
const CAP: usize = 1024; // SPEC §3.10 yayılan değer cap'i

impl Vault {
    pub fn new() -> Self {
        let mut k = [0u8; 32];
        SystemRandom::new().fill(&mut k).unwrap();
        Self { key: hmac::Key::new(hmac::HMAC_SHA256, &k), sc: Scanner::new(), ents: vec![], by_val: HashMap::new(), by_ph: HashMap::new(), ac: None, ac_map: vec![], dirty: false }
    }
    pub fn clear(&mut self) {
        self.ents.clear();
        self.by_val.clear();
        self.by_ph.clear();
        self.ac = None;
        self.dirty = false;
    }
    pub fn len(&self) -> usize { self.ents.len() }

    fn intern(&mut self, ty: &str, val: &[u8]) -> usize {
        if let Some(&i) = self.by_val.get(val) { return i }
        let tag = hmac::sign(&self.key, &[ty.as_bytes(), &[0], val].concat());
        let mut acc = 0u64;
        for &b in &tag.as_ref()[..7] { acc = acc << 8 | b as u64 }
        let mut ph = format!("[[{ty}_").into_bytes();
        ph.extend((0..10).map(|i| B32[((acc >> (51 - 5 * i)) & 31) as usize]));
        ph.extend(b"]]");
        let i = self.ents.len();
        self.by_val.insert(val.to_vec(), i);
        self.by_ph.insert(ph.clone(), i);
        self.ents.push((val.to_vec(), ph));
        self.dirty = true;
        i
    }
    /// Vault/terms AC'sini (yeniden) kurar: değer ≥ 8 bayt, ilk CAP değer.
    pub fn rebuild(&mut self) {
        self.ac_map = (0..self.ents.len().min(CAP)).filter(|&i| self.ents[i].0.len() >= 8).collect();
        self.ac = if self.ac_map.is_empty() { None } else {
            Some(AhoCorasick::builder().match_kind(MatchKind::LeftmostLongest).build(self.ac_map.iter().map(|&i| &self.ents[i].0)).unwrap())
        };
        self.dirty = false;
    }
    /// Geçiş A (aday) + geçiş B (vault AC) → yer değiştirme.
    pub fn redact(&mut self, t: &[u8]) -> Vec<u8> {
        if self.dirty { self.rebuild() }
        let mut sp = Vec::new();
        self.sc.spans(t, &mut sp);
        let mut hits: Vec<(usize, usize, usize)> = sp.iter().map(|&(s, e, ty)| (s, e, self.intern(ty, &t[s..e]))).collect();
        if let Some(ac) = &self.ac {
            hits.extend(ac.find_iter(t).map(|m| (m.start(), m.end(), self.ac_map[m.pattern().as_usize()])));
        }
        hits.sort_by_key(|h| (h.0, Reverse(h.1)));
        let (mut out, mut pos) = (Vec::with_capacity(t.len()), 0);
        for (s, e, i) in hits {
            if s < pos { continue }
            out.extend_from_slice(&t[pos..s]);
            out.extend_from_slice(&self.ents[i].1);
            pos = e;
        }
        out.extend_from_slice(&t[pos..]);
        out
    }
    #[cfg_attr(not(test), allow(dead_code))]
    pub fn restore(&self, t: &[u8]) -> Vec<u8> {
        let (mut rs, mut out) = (Restorer::default(), Vec::with_capacity(t.len()));
        rs.push(self, t, &mut out);
        rs.finish(&mut out);
        out
    }
}

enum P { Full(usize), Prefix, No }
/// `[[TYPE_id]]` gramerine göre s (s[0]=='[') başında ayrıştırma. Prefix = tampon sonuna kadar geçerli.
fn parse(s: &[u8]) -> P {
    let at = |i: usize| s.get(i).copied();
    for i in 0..2 {
        match at(i) { Some(b'[') => {} None => return P::Prefix, _ => return P::No }
    }
    let mut i = 2;
    while at(i).is_some_and(|c| c.is_ascii_uppercase()) { i += 1 }
    match at(i) { None => return if i - 2 <= 10 { P::Prefix } else { P::No }, Some(b'_') if (2..=10).contains(&(i - 2)) => {} _ => return P::No }
    for j in i + 1..i + 11 {
        match at(j) { Some(c) if B32.contains(&c) => {} None => return P::Prefix, _ => return P::No }
    }
    match (at(i + 11), at(i + 12)) {
        (Some(b']'), Some(b']')) => P::Full(i + 13),
        (None, _) | (Some(b']'), None) => P::Prefix,
        _ => P::No,
    }
}

/// Akış restore: carry ≤ 24 bayt; yalnız tam eşleşme + bu vault'ta issue edilmiş placeholder.
#[derive(Default)]
pub struct Restorer { carry: Vec<u8> }
impl Restorer {
    pub fn push(&mut self, v: &Vault, chunk: &[u8], out: &mut Vec<u8>) {
        if self.carry.is_empty() && memchr::memchr(b'[', chunk).is_none() {
            return out.extend_from_slice(chunk); // hızlı yol
        }
        let mut buf = std::mem::take(&mut self.carry);
        buf.extend_from_slice(chunk);
        let mut i = 0;
        while i < buf.len() {
            let Some(p) = memchr::memchr(b'[', &buf[i..]) else { break };
            out.extend_from_slice(&buf[i..i + p]);
            i += p;
            match parse(&buf[i..]) {
                P::Full(n) => {
                    match v.by_ph.get(&buf[i..i + n]) { Some(&k) => out.extend_from_slice(&v.ents[k].0), None => out.extend_from_slice(&buf[i..i + n]) }
                    i += n;
                }
                P::Prefix => { self.carry = buf[i..].to_vec(); return }
                P::No => { out.push(b'['); i += 1 }
            }
        }
        out.extend_from_slice(&buf[i..]);
    }
    pub fn finish(&mut self, out: &mut Vec<u8>) { out.append(&mut self.carry) }
}
