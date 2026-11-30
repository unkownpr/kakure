// SPDX-License-Identifier: Apache-2.0
//! kakure cekirdegi (M1a, agsiz): walker, Anthropic dialect tablosu, secret+email tespiti, vault, restore.
//! Public API ozeti icin `Redactor` ve `restore::{StreamRestorer, restore_body, restore_text}`.
#![forbid(unsafe_code)]

pub mod decode;
pub mod detect;
pub mod dialect;
pub mod error;
pub mod listener;
pub mod proxy;
pub mod report;
pub mod restore;
pub mod upstream;
pub mod vault;
pub mod walk;

use detect::{scan::Scratch, Budget, Detector, Span};
use dialect::{anthropic, Class, LeafInfo};
pub use error::Error;
pub use vault::{Flight, Type, Vault};
use walk::{unescape_into, Walker};
use zeroize::Zeroize;

/// Istek basina sayaclar (deger ve id icermez).
#[derive(Default, Clone, Copy, Debug)]
pub struct Stats {
    pub requests: u64,
    pub leaves_scanned: u64,
    /// Maskelenen span sayisi, `Type` sirasiyla.
    pub masked: [u64; 7],
    /// Assistant leaf'inde gorulen ama daha sonraki bir birimde ilk tespit edilen deger (maskelenmedi; SPEC §3.10 LATE-DETECT).
    pub late_detect: u64,
    /// Bilinmeyen tipli block sayisi (SPEC §3.2 (3)); tip adlari `unknown_types`ta (ilk `UNK_TYPES` farkli ad).
    pub unknown_blocks: u64,
    pub unknown_types: [UnkType; UNK_TYPES],
}

pub const UNK_TYPES: usize = 4;
const UNK_NAME: usize = 32;

/// Bilinmeyen block tip adi (upstream verisi: sinirli, yalniz yazdirilabilir ASCII; digerleri `?`).
#[derive(Default, Clone, Copy, Debug)]
pub struct UnkType {
    name: [u8; UNK_NAME],
    len: u8,
    pub n: u64,
}
impl UnkType {
    pub fn name(&self) -> &str {
        std::str::from_utf8(&self.name[..self.len as usize]).unwrap_or("?") // yalniz ASCII yazilir
    }
}

impl Stats {
    fn note_unknown(&mut self, raw: &[u8]) {
        self.unknown_blocks += 1;
        let mut name = [0u8; UNK_NAME];
        let len = raw.len().min(UNK_NAME);
        for (d, &c) in name.iter_mut().zip(raw) {
            *d = if c.is_ascii_graphic() { c } else { b'?' };
        }
        for t in self.unknown_types.iter_mut() {
            if t.n == 0 {
                *t = UnkType { name, len: len as u8, n: 1 };
                return;
            }
            if t.len as usize == len && t.name == name {
                t.n += 1;
                return;
            }
        }
    }
}

struct Hit {
    start: u32,
    end: u32,
    ix: u32,
}

/// Istek yonu: walker -> dialect -> tespit -> vault -> parca listesi. Tum tamponlar yeniden kullanilir.
pub struct Redactor {
    det: Detector,
    vault: Vault,
    walker: Walker,
    cls: Vec<LeafInfo>,
    classifier: anthropic::Classifier,
    scratch: Scratch,
    hits: Vec<Hit>,
    deferred: Vec<u32>,
    vbuf: Vec<u8>,
    out: Vec<u8>,
    stats: Stats,
    strict: bool,
}

impl Redactor {
    pub fn new(key: [u8; 32]) -> Self {
        Self::with_vault(Vault::new(key))
    }
    /// OS CSPRNG'li rastgele anahtar.
    pub fn with_random_key() -> Result<Self, Error> {
        Ok(Self::with_vault(Vault::random()?))
    }
    fn with_vault(vault: Vault) -> Self {
        Self {
            det: Detector::new(),
            vault,
            walker: Walker::new(),
            cls: Vec::new(),
            classifier: anthropic::Classifier::new(),
            scratch: Scratch::default(),
            hits: Vec::new(),
            deferred: Vec::new(),
            vbuf: Vec::new(),
            out: Vec::new(),
            stats: Stats::default(),
            strict: false,
        }
    }
    pub fn vault(&self) -> &Vault {
        &self.vault
    }
    pub fn vault_mut(&mut self) -> &mut Vault {
        &mut self.vault
    }
    pub fn stats(&self) -> Stats {
        self.stats
    }
    /// `--strict` (M1: yalniz bilinmeyen block tipi -> 400, SPEC §3.2).
    pub fn set_strict(&mut self, on: bool) {
        self.strict = on;
    }
    /// Son `redact`in gordugu vault girislerini yanit bitene kadar sabitler (atma bunlara dokunmaz); donen `Flight` birakilinca serbest.
    pub fn hold(&mut self) -> Flight {
        self.vault.hold()
    }
    /// Orijinal duz metin tasiyabilen tamponlari (decode scratch, deger tamponu, maskeli govde) sifirlar. `redact` sonucu kopyalandiktan sonra cagir.
    // ponytail: yalniz bu yapinin tamponlari; hyper `Bytes` kopyalari, `Vec` buyurken kalan eski blok ve kernel/soket tamponlari kapsam disi.
    pub fn wipe(&mut self) {
        self.out.as_mut_slice().zeroize();
        self.out.clear();
        self.vbuf.zeroize();
        self.scratch.dec.zeroize();
    }

    /// Anthropic Messages / `count_tokens` govdesini maskeler. `Ok(None)` = hicbir sey eslesmedi: govde bayt-ozdes, cagiran
    /// orijinali aynen gonderir (kopya yok). `Ok(Some(b))` = yeni govde (`Content-Length` cagirana ait).
    pub fn redact(&mut self, body: &[u8]) -> Result<Option<&[u8]>, Error> {
        self.stats.requests += 1;
        self.vault.begin_request();
        self.walker.walk(body)?;
        self.classifier.set_strict(self.strict);
        self.classifier.classify(&self.walker, body, &mut self.cls)?;
        for &t in self.classifier.unknown() {
            // tip adi upstream/istemci verisi: secret gibi gorunen ad cikis ozetine girmez
            let (l, mut bud) = (self.walker.leaves[t as usize], Budget::new(body.len()));
            let raw = &body[l.range()];
            detect::scan::scan_leaf(&self.det, raw, false, &mut self.scratch, &mut bud)?;
            self.stats.note_unknown(if self.scratch.spans.is_empty() { raw } else { b"?" });
        }
        let mut bud = Budget::new(body.len());
        self.hits.clear();
        self.deferred.clear();
        for (i, l) in self.walker.leaves.iter().enumerate() {
            match self.cls[i].class {
                Class::Text | Class::Strong if l.len >= 6 => {
                    self.stats.leaves_scanned += 1;
                    detect::scan::scan_leaf(&self.det, &body[l.range()], l.flags & walk::F_BS != 0, &mut self.scratch, &mut bud)?;
                    for sp in &self.scratch.spans {
                        let ix = intern(&mut self.vault, &mut self.vbuf, &body[l.range()], sp, self.cls[i].unit)?;
                        self.hits.push(Hit { start: l.start + sp.start, end: l.start + sp.end, ix });
                        self.stats.masked[sp.ty as usize] += 1;
                    }
                }
                Class::Assistant if l.len >= 6 => self.deferred.push(i as u32),
                _ => {}
            }
        }
        // geçiş B (vault-pass, Yol 1): aday + sözlük; yalniz bu request'te first_unit <= birim olan degerler maskelenir
        for &i in &self.deferred {
            let (l, unit) = (self.walker.leaves[i as usize], self.cls[i as usize].unit);
            self.stats.leaves_scanned += 1;
            let raw = &body[l.range()];
            detect::scan::scan_leaf(&self.det, raw, l.flags & walk::F_BS != 0, &mut self.scratch, &mut bud)?;
            for sp in &self.scratch.spans {
                let rr = &raw[sp.start as usize..sp.end as usize];
                let val: &[u8] = if memchr::memchr(b'\\', rr).is_some() {
                    self.vbuf.clear();
                    unescape_into(rr, &mut self.vbuf);
                    &self.vbuf
                } else {
                    rr
                };
                match self.vault.seen(sp.ty, val, unit)? {
                    Some(ix) => {
                        self.hits.push(Hit { start: l.start + sp.start, end: l.start + sp.end, ix });
                        self.stats.masked[sp.ty as usize] += 1;
                    }
                    None => self.stats.late_detect += self.vault.seen_later(sp.ty, val) as u64,
                }
            }
        }
        if self.hits.is_empty() {
            return Ok(None);
        }
        self.hits.sort_unstable_by_key(|h| h.start);
        self.out.clear();
        self.out.reserve(body.len() + self.hits.len() * vault::L_MAX);
        let mut pos = 0usize;
        for h in &self.hits {
            self.out.extend_from_slice(&body[pos..h.start as usize]);
            self.vault.write_placeholder(h.ix, &mut self.out);
            pos = h.end as usize;
        }
        self.out.extend_from_slice(&body[pos..]);
        Ok(Some(&self.out))
    }
}

impl Drop for Redactor {
    fn drop(&mut self) {
        self.wipe();
    }
}

/// Span'in ham baytlarindan orijinal (decoded, fold'suz) degeri cikarip vault'a yazar.
fn intern(v: &mut Vault, vbuf: &mut Vec<u8>, raw: &[u8], sp: &Span, unit: u32) -> Result<u32, Error> {
    let rr = &raw[sp.start as usize..sp.end as usize];
    if memchr::memchr(b'\\', rr).is_some() {
        vbuf.clear();
        unescape_into(rr, vbuf);
        v.intern(sp.ty, vbuf, unit)
    } else {
        v.intern(sp.ty, rr, unit)
    }
}
