// SPDX-License-Identifier: Apache-2.0
//! Leaf tarama: JSON-unescape + fold (tek yol) + seyrek ofset haritasi (SPEC §3.3). Kacis ve >= 0x80 yoksa ham bayt taranir.
use super::{Budget, Detector, Span};
use crate::{
    error::Error,
    walk::{decode_escape, push_utf8},
};

/// Ofset haritasi: `(decoded_off, raw_off)` demirleri, siralidir. Uzunlugu degisen her dizi (kacis / fold) bir "bitis" demiri
/// birakir; >= 2 bayt uretenler ayrica `INSIDE` bayrakli "baslangic" demiri (ic noktalari disa dogru snap'lemek icin).
const INSIDE: u32 = 1 << 31;
/// Saklanan tampon ust siniri (SPEC §3.3: retained cap 1 MB).
const RETAIN: usize = 1 << 20;

#[derive(Default)]
pub struct Scratch {
    pub dec: Vec<u8>,
    pub map: Vec<(u32, u32)>,
    pub spans: Vec<Span>,
}

/// SPEC §3.3 fold: U+FF01-FF5E -> ASCII, Devanagari rakam -> 0-9, `－ ー ‐ ‑ –` -> `-`.
#[inline]
fn fold_cp(cp: u32) -> Option<u8> {
    match cp {
        0xFF01..=0xFF5E => Some((cp - 0xFEE0) as u8),
        0x0966..=0x096F => Some(b'0' + (cp - 0x0966) as u8),
        0x30FC | 0x2010 | 0x2011 | 0x2013 => Some(b'-'),
        _ => None,
    }
}

// 0 = duz kopya, 1 = `\`, 2 = fold adayi onc bayti (U+0900..U+FFFF 3 baytlik diziler: E0, E2, E3, EF)
static CLS: [u8; 256] = {
    let mut t = [0u8; 256];
    t[b'\\' as usize] = 1;
    t[0xE0] = 2;
    t[0xE2] = 2;
    t[0xE3] = 2;
    t[0xEF] = 2;
    t
};

/// `raw`'i decode + fold eder. `dec`/`map` yeniden kullanilan tamponlardir.
pub fn decode(raw: &[u8], dec: &mut Vec<u8>, map: &mut Vec<(u32, u32)>) {
    dec.clear();
    map.clear();
    dec.reserve(raw.len());
    let n = raw.len();
    let mut i = 0;
    while i < n {
        let s = i;
        while i < n && CLS[raw[i] as usize] == 0 {
            i += 1;
        }
        dec.extend_from_slice(&raw[s..i]);
        if i >= n {
            break;
        }
        let (used, cp, lit) = if raw[i] == b'\\' {
            let (u, cp) = decode_escape(raw, i);
            (u, cp, u == 1) // gecersiz escape: `\` aynen
        } else if i + 2 < n && raw[i + 1] & 0xC0 == 0x80 && raw[i + 2] & 0xC0 == 0x80 {
            (3, ((raw[i] as u32 & 0x0F) << 12) | ((raw[i + 1] as u32 & 0x3F) << 6) | (raw[i + 2] as u32 & 0x3F), false)
        } else {
            dec.push(raw[i]);
            i += 1;
            continue;
        };
        if lit {
            dec.push(b'\\');
            i += 1;
            continue;
        }
        let d0 = dec.len() as u32;
        let mut buf = [0u8; 4];
        let m = match fold_cp(cp) {
            Some(b) => {
                buf[0] = b;
                1
            }
            None if used == 3 && raw[i] != b'\\' => {
                // fold'a girmeyen ham 3 baytlik dizi aynen kopyalanir (uzunluk degismez)
                dec.extend_from_slice(&raw[i..i + 3]);
                i += 3;
                continue;
            }
            None => push_utf8(cp, &mut buf),
        };
        dec.extend_from_slice(&buf[..m]);
        i += used;
        if m >= 2 {
            map.push((d0, (i - used) as u32 | INSIDE));
        }
        map.push((d0 + m as u32, i as u32));
    }
}

/// decoded ofset -> ham ofset. `end`: dislayici (exclusive) uc; ic noktalar dizinin disina snap'lenir.
fn raw_off(map: &[(u32, u32)], d: u32, end: bool) -> u32 {
    let k = map.partition_point(|a| a.0 <= d);
    if k == 0 {
        return d;
    }
    let (ad, ar) = map[k - 1];
    if ar & INSIDE != 0 {
        if d == ad || !end {
            return ar & !INSIDE;
        }
        return map.get(k).map_or(ar & !INSIDE, |e| e.1);
    }
    ar + (d - ad)
}

/// Bir leaf'i tarar; `sc.spans` ham (leaf'e gore) ofsetlerle dolar.
pub fn scan_leaf(det: &Detector, raw: &[u8], has_bs: bool, sc: &mut Scratch, bud: &mut Budget) -> Result<(), Error> {
    sc.spans.clear();
    if !has_bs && raw.is_ascii() {
        return det.scan(raw, &mut sc.spans, bud);
    }
    decode(raw, &mut sc.dec, &mut sc.map);
    let r = det.scan(&sc.dec, &mut sc.spans, bud);
    if r.is_ok() {
        for s in sc.spans.iter_mut() {
            s.start = raw_off(&sc.map, s.start, false);
            s.end = raw_off(&sc.map, s.end, true);
        }
    }
    if sc.dec.capacity() > RETAIN {
        zeroize::Zeroize::zeroize(&mut sc.dec); // duz metin birakilmaz
        sc.dec = Vec::new();
    }
    if sc.map.capacity() > RETAIN / 8 {
        sc.map = Vec::new();
    }
    r
}
