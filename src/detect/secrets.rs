// SPDX-License-Identifier: Apache-2.0
//! Secret adaylari (SPEC §3.4 AC-A, §3.5): prefix kurallari + PEM + JWT + DB-URL parolasi + Bearer/Basic.
//! Semantik `experiments/ref.py` `scan_prefixed_rules` ile ayni (diferansiyel test); SPEC'ten sapmalar kodda `ponytail:` / VARSAYIM.
use super::{Budget, Span, P_DBURL, P_JWT, P_PEM, P_PREFIX};
use crate::{error::Error, vault::Type};
use aho_corasick::{AhoCorasick, AhoCorasickKind, MatchKind};
use memchr::memmem;

type Cs = [bool; 256];
const fn cs(extra: &[u8], an: bool) -> Cs {
    let mut t = [false; 256];
    if an {
        let mut c = 0;
        while c < 256 {
            let b = c as u8;
            t[c] = b.is_ascii_alphanumeric();
            c += 1;
        }
    }
    let mut i = 0;
    while i < extra.len() {
        t[extra[i] as usize] = true;
        i += 1;
    }
    t
}
static AN: Cs = cs(b"", true);
static ID: Cs = cs(b"-_", true);
static AN_U: Cs = cs(b"_", true);
static AN_DASH: Cs = cs(b"-", true);
static AN_SLASH: Cs = cs(b"+/", true);
static ID_DOT: Cs = cs(b"-_.", true);
static ID_SLASH: Cs = cs(b"-_/", true);
static BEARER: Cs = cs(b"-_._~+/=", true);
static HEXL: Cs = {
    let mut t = [false; 256];
    let mut c = 0;
    while c < 256 {
        let b = c as u8;
        t[c] = b.is_ascii_digit() || (b >= b'a' && b <= b'f');
        c += 1;
    }
    t
};
static UPDIG: Cs = {
    let mut t = [false; 256];
    let mut c = 0;
    while c < 256 {
        let b = c as u8;
        t[c] = b.is_ascii_uppercase() || b.is_ascii_digit();
        c += 1;
    }
    t
};

struct Pfx {
    lit: &'static str,
    cs: &'static Cs,
    min: u16,
    /// > 0: govde uzunlugu tam bu olmali ve sagda alnum/_ olmamali (kisa onekler).
    exact: u16,
    /// Shannon tabani (govde).
    floor: f64,
}
const fn p(lit: &'static str, cs: &'static Cs, min: u16, exact: u16) -> Pfx {
    Pfx { lit, cs, min, exact, floor: 2.5 }
}
const fn pf(lit: &'static str, cs: &'static Cs, min: u16, exact: u16, floor: f64) -> Pfx {
    Pfx { lit, cs, min, exact, floor }
}

/// Yuruyus cap'leri (SPEC §3.5; her biri birim testli): onek 512 B, DB-URL yetki alani 256 B, JWT 8 KB, PEM 16 KB.
pub const PREFIX_CAP: usize = 512;
pub const URL_CAP: usize = 256;
pub const JWT_CAP: usize = 8192;
pub const PEM_CAP: usize = 16384;

/// 43 onek kurali = experiments/ref.py PFX (ayni sira, literal, alfabe, min/tam uzunluk, Shannon tabani). Tablo ref'ten tureyen tek kaynak:
/// tests/detect.rs `prefix_table_is_ref_43` kural sayisini ve her kuralin pozitif/negatifini sabitler.
static PFX: &[Pfx] = &[
    p("sk-ant-api03-", &ID, 20, 0),
    p("sk-ant-admin01-", &ID, 20, 0),
    p("sk-ant-oat01-", &ID, 20, 0),
    p("sk-proj-", &ID, 20, 0),
    p("sk-svcacct-", &ID, 20, 0),
    p("sk-admin-", &ID, 20, 0),
    p("sk-", &AN, 32, 0),
    p("ghp_", &AN, 30, 0),
    p("gho_", &AN, 30, 0),
    p("ghu_", &AN, 30, 0),
    p("ghs_", &AN, 30, 0),
    p("ghr_", &AN, 30, 0),
    p("github_pat_", &AN_U, 20, 0),
    p("AKIA", &UPDIG, 16, 16),
    p("ASIA", &UPDIG, 16, 16),
    p("ABIA", &UPDIG, 16, 16),
    p("ACCA", &UPDIG, 16, 16),
    p("A3T", &UPDIG, 17, 17),
    p("xoxb-", &AN_DASH, 10, 0),
    p("xoxp-", &AN_DASH, 10, 0),
    p("xoxa-", &AN_DASH, 10, 0),
    p("xoxr-", &AN_DASH, 10, 0),
    p("xoxs-", &AN_DASH, 10, 0),
    p("xapp-", &AN_DASH, 10, 0),
    p("hooks.slack.com/services/", &AN_SLASH, 20, 0),
    p("hooks.slack.com/workflows/", &AN_SLASH, 20, 0),
    p("hooks.slack.com/triggers/", &AN_SLASH, 20, 0),
    p("AIza", &ID, 35, 35),
    p("glpat-", &ID, 20, 0),
    p("glrt-", &ID, 20, 0),
    p("npm_", &AN, 36, 0),
    p("hf_", &AN, 30, 0),
    p("sk_live_", &AN, 20, 0),
    p("rk_live_", &AN, 20, 0),
    p("sk_test_", &AN, 20, 0),
    p("rk_test_", &AN, 20, 0),
    p("whsec_", &AN, 20, 0),
    p("sq0atp-", &ID, 22, 0),
    p("SG.", &ID_DOT, 60, 0),
    pf("dop_v1_", &HEXL, 64, 64, 2.0),
    pf("shpat_", &HEXL, 32, 32, 2.0),
    p("pypi-AgEIcHlwaS5vcmc", &ID, 50, 0),
    p("discord.com/api/webhooks/", &ID_SLASH, 40, 0),
];

// Ozel kalip indeksleri (PFX'ten sonra)
const N: usize = PFX.len();
const JWT: usize = N;
const PEM: usize = N + 1;
const URL: usize = N + 2;
// N+3.. = "Bearer ", "bearer ", "Basic ", "basic "
const SPECIAL: [&str; 7] = ["eyJ", "-----BEGIN ", "://", "Bearer ", "bearer ", "Basic ", "basic "];

pub struct Secrets {
    ac: AhoCorasick,
}

#[inline]
fn is_w(c: u8) -> bool {
    c.is_ascii_alphanumeric() || c == b'_'
}

/// c * log2(c), c < 1024 (isabet basina f64 log2 maliyetinden kacinmak icin; ilk kullanimda bir kez kurulur).
fn clog2() -> &'static [f64; 1024] {
    static T: std::sync::OnceLock<Box<[f64; 1024]>> = std::sync::OnceLock::new();
    T.get_or_init(|| {
        let mut t = Box::new([0.0f64; 1024]);
        for (c, v) in t.iter_mut().enumerate().skip(1) {
            *v = c as f64 * (c as f64).log2();
        }
        t
    })
}

pub(crate) fn shannon(b: &[u8]) -> f64 {
    if b.is_empty() {
        return 0.0;
    }
    let mut cnt = [0u32; 256];
    for &c in b {
        cnt[c as usize] += 1;
    }
    // H = log2(n) - (sum c*log2(c)) / n
    let t = clog2();
    let s: f64 = cnt.iter().filter(|&&k| k > 0).map(|&k| if (k as usize) < t.len() { t[k as usize] } else { k as f64 * (k as f64).log2() }).sum();
    let n = b.len() as f64;
    n.log2() - s / n
}

fn hexhash(v: &[u8]) -> bool {
    (v.len() == 40 || v.len() == 64) && v.iter().all(u8::is_ascii_hexdigit)
}

/// ref.py `placeholder_like` (DB-URL parolasi sablon reddi).
pub(crate) fn placeholder_like(v: &[u8]) -> bool {
    let l = v.to_ascii_lowercase();
    let l = l.trim_ascii();
    let w = |c: &u8| c.is_ascii_alphanumeric() || *c == b'_';
    if (v.first() == Some(&b'<') && v.last() == Some(&b'>')) || v.starts_with(b"${") || v.starts_with(b"{{") {
        return true;
    }
    if v.first() == Some(&b'$') && v.len() > 1 && v[1..].iter().all(w) {
        return true;
    }
    if v == b"%s" || (v.len() > 2 && v[0] == b'%' && v[v.len() - 1] == b'%' && v[1..v.len() - 1].iter().all(w)) {
        return true;
    }
    if l.first().is_some_and(|&f| l.iter().all(|&c| c == f)) {
        return true;
    }
    for pre in [&b"xxx"[..], b"***", b"your_", b"your-", b"changeme", b"change_me", b"example"] {
        if l.starts_with(pre) {
            return true;
        }
    }
    for exact in [&b"password"[..], b"null", b"none", b"undefined", b"true", b"false", b"redacted", b"secret"] {
        if l == exact {
            return true;
        }
    }
    [&b"process.env"[..], b"os.environ", b"getenv"].iter().any(|n| memmem::find(l, n).is_some())
}

fn header_has_alg(p: &[u8]) -> bool {
    if p.len() % 4 == 1 {
        return false; // base64: gecersiz dolgu (Python binascii hatasi)
    }
    const ALG: u64 = 0x22_61_6C_67_22;
    let (mut acc, mut nb, mut win) = (0u32, 0u32, 0u64);
    for &c in p {
        let v = match c {
            b'A'..=b'Z' => c - b'A',
            b'a'..=b'z' => c - b'a' + 26,
            b'0'..=b'9' => c - b'0' + 52,
            b'-' => 62,
            b'_' => 63,
            _ => return false,
        } as u32;
        acc = (acc << 6 | v) & 0xFFFF;
        nb += 6;
        if nb >= 8 {
            nb -= 8;
            win = (win << 8 | ((acc >> nb) & 0xFF) as u64) & 0xFF_FFFF_FFFF;
            if win == ALG {
                return true;
            }
        }
    }
    false
}

impl Secrets {
    pub fn new() -> Self {
        let pats = PFX.iter().map(|r| r.lit).chain(SPECIAL);
        // Standard + overlapping: ref.py her literal'in ust uste binen tum olusumlarini dener.
        let ac = AhoCorasick::builder()
            .match_kind(MatchKind::Standard)
            .kind(Some(AhoCorasickKind::DFA))
            .build(pats)
            .expect("static pattern set"); // sabit tablo: derleme zamani kararli, calisma zamaninda girdiye bagli degil
        Self { ac }
    }

    pub fn scan(&self, t: &[u8], out: &mut Vec<Span>, bud: &mut Budget) -> Result<(), Error> {
        let from = out.len();
        // SPEC §3.5: basarili eslesme cursor'i ilerletir (ref.py `find(lit, j)`); basarisizda her olusum denenir (overlapping iter).
        let mut next = [0usize; N + 1];
        for m in self.ac.find_overlapping_iter(t) {
            let (s, e, pi) = (m.start(), m.end(), m.pattern().as_usize());
            if pi < N {
                if s >= next[pi] {
                    if let Some(j) = prefix(t, s, e, &PFX[pi], pi, out, bud)? {
                        next[pi] = j;
                    }
                }
            } else {
                match pi {
                    JWT => {
                        if s >= next[N] {
                            if let Some(j) = jwt(t, s, out, bud)? {
                                next[N] = j;
                            }
                        }
                    }
                    PEM => pem(t, s, e, out, bud)?,
                    URL => url(t, e, out, bud)?,
                    _ => bearer(t, s, e, out, bud)?,
                }
            }
        }
        let mut w = from;
        for r in from..out.len() {
            let s = out[r];
            if DOCUMENTED.contains(&&t[s.start as usize..s.end as usize]) {
                continue;
            }
            out[w] = s;
            w += 1;
        }
        out.truncate(w);
        Ok(())
    }
}

impl Default for Secrets {
    fn default() -> Self {
        Self::new()
    }
}

fn prefix(t: &[u8], s: usize, e: usize, r: &Pfx, rule: usize, out: &mut Vec<Span>, bud: &mut Budget) -> Result<Option<usize>, Error> {
    let n = t.len();
    if e - s < 6 && s > 0 && is_w(t[s - 1]) {
        return Ok(None); // kisa onek: sol sinir sart (SPEC §3.5)
    }
    let limit = (e + PREFIX_CAP).min(n); // SPEC §3.5: onek yuruyusu <= 512 B; asimda govde 512'de kesilir (ref.py ile ayni)
    let mut j = e;
    while j < limit && r.cs[t[j] as usize] {
        j += 1;
    }
    bud.spend(j - e + 1)?;
    let blen = j - e;
    if blen < r.min as usize {
        return Ok(None);
    }
    if r.exact > 0 && (blen != r.exact as usize || (j < n && is_w(t[j]))) {
        return Ok(None);
    }
    if shannon(&t[e..j]) < r.floor {
        return Ok(None);
    }
    out.push(Span { start: s as u32, end: j as u32, ty: Type::Secret, prio: P_PREFIX, rule: rule as u8 });
    Ok(Some(j))
}

fn jwt(t: &[u8], s: usize, out: &mut Vec<Span>, bud: &mut Budget) -> Result<Option<usize>, Error> {
    let n = t.len();
    if s > 0 && is_w(t[s - 1]) {
        return Ok(None);
    }
    let cap = (s + JWT_CAP).min(n); // SPEC §3.5: JWT <= 8 KB; asimda run kesilir (ref.py ile ayni)
    let mut j = s;
    while j < cap && (ID[t[j] as usize] || t[j] == b'.') {
        j += 1;
    }
    bud.spend(j - s + 1)?;
    let run = &t[s..j];
    if run.iter().filter(|&&c| c == b'.').count() != 2 {
        return Ok(None);
    }
    let mut it = run.split(|&c| c == b'.');
    let (h, p) = (it.next().unwrap_or(&[]), it.next().unwrap_or(&[]));
    if p.len() >= 6 && header_has_alg(h) {
        out.push(Span { start: s as u32, end: j as u32, ty: Type::Secret, prio: P_JWT, rule: JWT as u8 });
        return Ok(Some(j));
    }
    Ok(None)
}

fn pem(t: &[u8], s: usize, e: usize, out: &mut Vec<Span>, bud: &mut Budget) -> Result<(), Error> {
    let lim = (s + PEM_CAP).min(t.len()); // SPEC §3.5: PEM <= 16 KB
    let find = |from: usize, pat: &[u8]| memmem::find(&t[from.min(lim)..lim], pat).map(|x| x + from);
    let Some(h) = find(e, b"-----") else { return Ok(()) };
    if !t[e..h].ends_with(b"PRIVATE KEY") {
        return Ok(());
    }
    let Some(k) = find(h + 5, b"-----END ") else { return Ok(()) };
    let Some(m) = find(k + 9, b"-----") else { return Ok(()) };
    bud.spend(m + 5 - s)?;
    out.push(Span { start: s as u32, end: (m + 5) as u32, ty: Type::Secret, prio: P_PEM, rule: PEM as u8 });
    Ok(())
}

/// URL yetki alani sonu: `a0`'dan ilk bosluk / `/ ? # " \' ` < >` ya da `URL_CAP` bayta kadar (SPEC §3.5/§3.9). email.rs de kullanir.
pub(crate) fn authority_end(t: &[u8], a0: usize) -> usize {
    let cap = (a0 + URL_CAP).min(t.len());
    let end = |c: u8| matches!(c, b' ' | b'\t' | b'\n' | b'\r' | 0x0b | 0x0c | b'/' | b'?' | b'#' | b'"' | b'\'' | b'`' | b'<' | b'>');
    let mut j = a0;
    while j < cap && !end(t[j]) {
        j += 1;
    }
    j
}

fn url(t: &[u8], a0: usize, out: &mut Vec<Span>, bud: &mut Budget) -> Result<(), Error> {
    let j = authority_end(t, a0); // asimda yetki alani 256'da kesilir (ref.py ile ayni)
    bud.spend(j - a0 + 1)?;
    let a = &t[a0..j];
    let Some(at) = a.iter().rposition(|&c| c == b'@') else { return Ok(()) };
    if at == 0 {
        return Ok(());
    }
    let Some(c) = a[..at].iter().position(|&c| c == b':') else { return Ok(()) };
    if c + 1 >= at || placeholder_like(&a[c + 1..at]) {
        return Ok(());
    }
    out.push(Span { start: (a0 + c + 1) as u32, end: (a0 + at) as u32, ty: Type::Secret, prio: P_DBURL, rule: URL as u8 });
    Ok(())
}

fn bearer(t: &[u8], s: usize, e: usize, out: &mut Vec<Span>, bud: &mut Budget) -> Result<(), Error> {
    let n = t.len();
    if s > 0 && is_w(t[s - 1]) {
        return Ok(());
    }
    let mut j = e;
    let limit = (e + PREFIX_CAP).min(n); // ref.py: Bearer/Basic yuruyusu de 512 B
    while j < limit && BEARER[t[j] as usize] {
        j += 1;
    }
    bud.spend(j - e + 1)?;
    let tok = &t[e..j];
    if tok.len() >= 20 && !hexhash(tok) && tok.iter().any(u8::is_ascii_digit) && shannon(tok) >= 3.0 {
        out.push(Span { start: e as u32, end: j as u32, ty: Type::Secret, prio: P_PREFIX, rule: (N + 3) as u8 });
    }
    Ok(())
}

/// SPEC §3.5 belge degerleri (tam eslesme; maskelenmez) = ref.py `ALLOW` (rakam-tabanli `ALLOWD` M2).
static DOCUMENTED: &[&[u8]] = &[
    b"AKIAIOSFODNN7EXAMPLE",
    b"ASIAIOSFODNN7EXAMPLE",
    b"wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
    b"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c",
];

#[cfg(test)]
mod tests {
    #[test]
    fn table_is_ref_43() {
        assert_eq!(super::PFX.len(), 43);
    }
}
