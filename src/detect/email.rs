// SPDX-License-Identifier: Apache-2.0
//! Email adaylari (SPEC §3.4 `memchr('@')`, §3.5 belge degerleri). Semantik ref.py `_cands` email dongusu + SPEC allowlist.
use super::{Budget, Span, P_EMAIL};
use crate::{error::Error, vault::Type};
use memchr::{memchr_iter, memmem};

const fn tbl(extra: &[u8]) -> [bool; 256] {
    let mut t = [false; 256];
    let mut c = 0;
    while c < 256 {
        t[c] = (c as u8).is_ascii_alphanumeric();
        c += 1;
    }
    let mut i = 0;
    while i < extra.len() {
        t[extra[i] as usize] = true;
        i += 1;
    }
    t
}
static LOC: [bool; 256] = tbl(b"._%+-");
static DOM: [bool; 256] = tbl(b".-");

/// SPEC §3.5 belge degerleri (maskelenmez). VARSAYIM: `example.com/.org/.net` tam etki alani eslesmesi.
fn documented(local: &[u8], dom: &[u8]) -> bool {
    let eq = |a: &[u8], b: &str| a.eq_ignore_ascii_case(b.as_bytes());
    if eq(local, "noreply") || eq(local, "no-reply") || eq(local, "git") {
        return true;
    }
    if eq(dom, "example.com") || eq(dom, "example.org") || eq(dom, "example.net") || eq(dom, "users.noreply.github.com") {
        return true;
    }
    let tld = dom.rsplit(|&c| c == b'.').next().unwrap_or(&[]);
    ["test", "example", "invalid", "localhost"].iter().any(|t| eq(tld, t))
}

/// Yetki alani basindan son `@`'e kadar olan kisim gercek userinfo mu? (a) `:` var + hepsi RFC 3986 userinfo (parolayi `url()` uretir);
/// (b) `:` yok, bos degil, hepsi `A-Za-z0-9-._~%`. Aksi halde (ASCII disi, `|`, `:`'siz virgul...) `@` email adayidir (guvenli yon: maskele).
fn userinfo(u: &[u8]) -> bool {
    let base = |c: u8| c.is_ascii_alphanumeric() || matches!(c, b'-' | b'.' | b'_' | b'~' | b'%');
    if u.contains(&b':') {
        u.iter().all(|&c| base(c) || matches!(c, b'!' | b'$' | b'&' | b'\'' | b'(' | b')' | b'*' | b'+' | b',' | b';' | b'=' | b':' | b'@')) // '@': parolada gecebilir, ayrac SON '@'
    } else {
        !u.is_empty() && u.iter().all(|&c| base(c))
    }
}

pub fn scan(t: &[u8], out: &mut Vec<Span>, bud: &mut Budget) -> Result<(), Error> {
    let n = t.len();
    // SPEC §3.9 URL userinfo kurali: `scheme://` yetki alaninda userinfo'yu host'tan ayiran (SON) `@` email adayi uretmez.
    // `://` olusumlari ve '@'lar soldan saga tek gecis (lineer): (ucur = `://` arama cursor'i, aend = guncel yetki alani sonu, at = onun son '@'i).
    let (mut ucur, mut aend, mut at, mut au) = (0usize, 0usize, usize::MAX, 0usize);
    for p in memchr_iter(b'@', t) {
        while aend <= p && ucur < n {
            match memmem::find(&t[ucur..], b"://") {
                None => {
                    ucur = n;
                    break;
                }
                Some(x) => {
                    let a0 = ucur + x + 3;
                    aend = super::secrets::authority_end(t, a0);
                    bud.spend(aend - a0 + 1)?;
                    at = t[a0..aend].iter().rposition(|&c| c == b'@').map_or(usize::MAX, |r| a0 + r);
                    au = a0;
                    ucur = a0;
                }
            }
        }
        if p == at && userinfo(&t[au..at]) {
            continue;
        }
        let mut a = p;
        while a > 0 && LOC[t[a - 1] as usize] {
            a -= 1;
        }
        let mut b = p + 1;
        while b < n && DOM[t[b] as usize] {
            b += 1;
        }
        bud.spend(b - a)?;
        while b > p + 1 && matches!(t[b - 1], b'.' | b'-') {
            b -= 1;
        }
        let (local, dom) = (&t[a..p], &t[p + 1..b]);
        if local.is_empty() || dom.is_empty() || !dom.contains(&b'.') || matches!(dom[0], b'.' | b'-') || dom.windows(2).any(|w| w == b"..") {
            continue;
        }
        let tld = dom.rsplit(|&c| c == b'.').next().unwrap_or(&[]);
        if tld.len() < 2 || !tld.iter().all(u8::is_ascii_alphabetic) || documented(local, dom) {
            continue;
        }
        out.push(Span { start: a as u32, end: b as u32, ty: Type::Email, prio: P_EMAIL, rule: 0 });
    }
    Ok(())
}
