// SPDX-License-Identifier: Apache-2.0
//! Tier-0 tespit (M1: prefix secret + PEM/JWT/DB-URL + email). Decoded leaf uzerinde lineer, backtracking yok.
pub mod email;
pub mod scan;
pub mod secrets;

use crate::{error::Error, restore, vault::Type};
use std::sync::OnceLock;

/// Oncelik (kucuk = yuksek): PEM > DB-URL parolasi > prefix secret > JWT > keyword-assign > checksum ID > email > context > vault (SPEC §3.9).
pub const P_PEM: u8 = 0;
pub const P_DBURL: u8 = 1;
pub const P_PREFIX: u8 = 2;
pub const P_JWT: u8 = 3;
pub const P_EMAIL: u8 = 6;

/// Decoded leaf'e gore span `[start, end)`.
#[derive(Clone, Copy)]
pub struct Span {
    pub start: u32,
    pub end: u32,
    pub ty: Type,
    pub prio: u8,
    pub rule: u8,
}

/// Validator is butcesi: <= 8 x govde bayti (SPEC §3.5). VARSAYIM: kucuk govdeler icin +4 KB taban.
pub struct Budget {
    left: u64,
}
impl Budget {
    pub fn new(body_len: usize) -> Self {
        Self { left: 8 * body_len as u64 + 4096 }
    }
    #[inline]
    pub fn spend(&mut self, n: usize) -> Result<(), Error> {
        match self.left.checked_sub(n as u64) {
            Some(l) => {
                self.left = l;
                Ok(())
            }
            None => Err(Error::WorkBudget),
        }
    }
}

pub struct Detector {
    sec: secrets::Secrets,
}

impl Default for Detector {
    fn default() -> Self {
        Self::new()
    }
}

impl Detector {
    pub fn new() -> Self {
        Self { sec: secrets::Secrets::new() }
    }

    /// `t` = decoded (fold'lu) metin. `out` bos gelir; cozulmus (birlesmis) span'ler `start` sirasiyla doner.
    pub fn scan(&self, t: &[u8], out: &mut Vec<Span>, bud: &mut Budget) -> Result<(), Error> {
        self.sec.scan(t, out, bud)?;
        email::scan(t, out, bud)?;
        drop_open_material(t, out);
        resolve(out);
        drop_placeholder_overlaps(t, out);
        Ok(())
    }
}

/// SPEC §3.5 acik materyal (ref.py `_open_spans`): `ssh-rsa `/`ssh-ed25519 `/`pk_live_`/`pk_test_` + b64 run, PUBLIC KEY / CERTIFICATE
/// bloklari. Bunlarla kesisen aday atilir (maskelenmez). Literal yoksa tahsis yok (sicak yol).
fn drop_open_material(t: &[u8], sp: &mut Vec<Span>) {
    const RUN: [&[u8]; 4] = [b"ssh-rsa ", b"ssh-ed25519 ", b"pk_live_", b"pk_test_"];
    const BLK: [(&[u8], &[u8]); 2] = [(b"-----BEGIN PUBLIC KEY-----", b"-----END PUBLIC KEY-----"), (b"-----BEGIN CERTIFICATE-----", b"-----END CERTIFICATE-----")];
    if sp.is_empty() || !(RUN.iter().any(|l| memchr::memmem::find(t, l).is_some()) || BLK.iter().any(|b| memchr::memmem::find(t, b.0).is_some())) {
        return;
    }
    let n = t.len();
    let mut om: Vec<(usize, usize)> = Vec::new();
    for lit in RUN {
        let mut i = memchr::memmem::find(t, lit);
        while let Some(a) = i {
            let mut j = a + lit.len();
            let pk = lit.starts_with(b"pk_"); // pk_ anahtari alnum: `/`,`_` komsu secret'a gecit olmasin
            while j < n && (t[j].is_ascii_alphanumeric() || (!pk && matches!(t[j], b'+' | b'/' | b'=' | b'_'))) {
                j += 1;
            }
            om.push((a, j));
            i = memchr::memmem::find(&t[j..], lit).map(|x| x + j);
        }
    }
    for (begin, end) in BLK {
        let mut from = 0;
        while let Some(x) = memchr::memmem::find(&t[from..], begin) {
            let a = from + x;
            let hdr = a + begin.len();
            // Gercek blok: PEM_CAP icinde END + arada yalniz base64/bosluk/`-`/`\` (literal `\n`); degilse yalniz BEGIN literal'i muaf.
            let lim = (a + secrets::PEM_CAP).min(n);
            let j = memchr::memmem::find(&t[hdr..lim], end)
                .filter(|&y| t[hdr..hdr + y].iter().all(|&c| c.is_ascii_alphanumeric() || c.is_ascii_whitespace() || matches!(c, b'+' | b'/' | b'=' | b'_' | b'-' | b'\\')))
                .map_or(hdr, |y| hdr + y + end.len());
            om.push((a, j));
            from = j;
        }
    }
    om.sort_unstable();
    for k in 1..om.len() {
        om[k].1 = om[k].1.max(om[k - 1].1); // kosan maksimum bitis: kesisim sorgusu O(log)
    }
    sp.retain(|s| {
        let k = om.partition_point(|&(a, _)| a < s.end as usize);
        !(k > 0 && om[k - 1].1 > s.start as usize)
    });
}

/// SPEC §3.9: tam kapsanan dusuk oncelikli atilir; kismi kesisimde BIRLESIM, tip = yuksek oncelikli; esitlikte sabit `rule` sirasi.
fn resolve(sp: &mut Vec<Span>) {
    if sp.len() < 2 {
        return;
    }
    sp.sort_unstable_by_key(|s| (s.start, core::cmp::Reverse(s.end), s.prio, s.rule));
    let mut w = 0;
    for r in 1..sp.len() {
        let cur = sp[r];
        let last = &mut sp[w];
        if cur.start < last.end {
            last.end = last.end.max(cur.end);
            if (cur.prio, cur.rule) < (last.prio, last.rule) {
                last.ty = cur.ty;
                last.prio = cur.prio;
                last.rule = cur.rule;
            }
        } else {
            w += 1;
            sp[w] = cur;
        }
    }
    sp.truncate(w + 1);
}

/// Girdide zaten bulunan `[[TYPE_id]]` ile (tamamen kapsamadan) kesisen span reddedilir (SPEC §3.9). VARSAYIM: placeholder'i tamamen
/// kapsayan span kalir; yalniz kesisip kapsamayanlar atilir.
fn drop_placeholder_overlaps(t: &[u8], sp: &mut Vec<Span>) {
    if sp.is_empty() || memchr::memmem::find(t, b"[[").is_none() {
        return;
    }
    sp.retain(|s| {
        let (a, b) = (s.start as usize, s.end as usize);
        let lo = a.saturating_sub(crate::vault::L_MAX);
        let hi = (b + crate::vault::L_MAX).min(t.len());
        let mut i = lo;
        while let Some(p) = memchr::memmem::find(&t[i..hi], b"[[") {
            let ps = i + p;
            if let restore::Parsed::Full { len, .. } = restore::parse_placeholder(&t[ps..]) {
                let pe = ps + len;
                let inter = ps < b && a < pe;
                if inter && !(a <= ps && pe <= b) {
                    return false;
                }
            }
            i = ps + 1;
        }
        true
    });
}

/// Test/diferansiyel kolayligi: decoded metin uzerinde tek seferlik tarama (paylasimli Detector).
pub fn detect_text(t: &[u8]) -> Result<Vec<Span>, Error> {
    static D: OnceLock<Detector> = OnceLock::new();
    let d = D.get_or_init(Detector::new);
    let mut out = Vec::new();
    d.scan(t, &mut out, &mut Budget::new(t.len()))?;
    Ok(out)
}
