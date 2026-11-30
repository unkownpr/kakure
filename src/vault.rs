// SPDX-License-Identifier: Apache-2.0
//! Vault (SPEC §3.10-§3.11): HMAC-SHA256 id, `Zeroizing` deger arenasi, `Debug`/`Display` YOK.
//! Id = base32lower(HMAC(k, TYPE || 0x00 || orijinal baytlar))[:10] (50 bit). Ayni deger -> ayni placeholder.
//! Girdi tek anahtar: id. Deger -> id icin HMAC hesaplanir; restore id'den arar. Ayni id + farkli (tip, deger) -> hata.
use crate::error::Error;
use ring::{
    hmac,
    rand::{SecureRandom, SystemRandom},
};
use std::{cell::RefCell, collections::HashMap, hash::BuildHasherDefault, rc::Rc};
use zeroize::{Zeroize, Zeroizing};

/// Placeholder TYPE kumesi (SPEC §3.11). PERSON/ADDRESS rezerve, uretilmez.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
#[repr(u8)]
pub enum Type {
    Secret = 0,
    Email,
    Phone,
    Iban,
    Card,
    Natid,
    Term,
}
pub const TYPES: [Type; 7] = [Type::Secret, Type::Email, Type::Phone, Type::Iban, Type::Card, Type::Natid, Type::Term];
pub const TYPE_NAMES: [&str; 7] = ["SECRET", "EMAIL", "PHONE", "IBAN", "CARD", "NATID", "TERM"];

impl Type {
    #[inline]
    pub const fn name(self) -> &'static str {
        TYPE_NAMES[self as usize]
    }
}

const fn type_max() -> usize {
    let mut m = 0;
    let mut i = 0;
    while i < TYPE_NAMES.len() {
        let b = TYPE_NAMES[i].as_bytes();
        if b.len() > m {
            m = b.len();
        }
        let mut k = 0;
        while k < b.len() {
            assert!(b[k].is_ascii_uppercase());
            k += 1;
        }
        assert!(b.len() >= 2);
        i += 1;
    }
    m
}
/// En uzun TYPE adi (tablodan turetilir; elle sayi yok).
pub const TYPE_MAX: usize = type_max();
/// `[[` TYPE `_` id(10) `]]` (SPEC §3.11). v0.1'de 21.
pub const L_MAX: usize = 2 + TYPE_MAX + 1 + 10 + 2;
const _: () = assert!(TYPE_MAX <= 10 && L_MAX <= 25);

const B32: &[u8; 32] = b"abcdefghijklmnopqrstuvwxyz234567";

#[inline]
pub(crate) fn b32_val(c: u8) -> Option<u8> {
    match c {
        b'a'..=b'z' => Some(c - b'a'),
        b'2'..=b'7' => Some(c - b'2' + 26),
        _ => None,
    }
}

/// `serve` vault siniri (SPEC §3.11).
pub const MAX_ENTRIES: usize = 65_536;
const MAX_ARENA: usize = 256 << 20;

#[derive(Default)]
struct IdHasher(u64);
impl std::hash::Hasher for IdHasher {
    fn write(&mut self, b: &[u8]) {
        for &c in b {
            self.0 = self.0.rotate_left(8) ^ c as u64;
        }
    }
    fn write_u64(&mut self, v: u64) {
        self.0 = v; // id zaten HMAC ciktisi
    }
    fn finish(&self) -> u64 {
        self.0
    }
}

struct Entry {
    id: u64,
    /// Bu girisi en son goren request'in sayaci (u64: tasma yok).
    gen: u64,
    off: u32,
    len: u32,
    unit: u32,
    /// Yaniti hala akan (ucusta) kac request bu girisi gordu.
    pins: u32,
    ty: Type,
    inert: bool,
    /// Atilmis, yuva `free`de.
    dead: bool,
}

/// Bir request'in gordugu girisler: yaniti bitene (ya da `Drop`) kadar atilmazlar. `Redactor::hold` uretir.
/// Birakilinca yuva listesi vault'un kuyruguna girer; vault sonraki `begin_request`/atmada isler (Drop vault'a dokunmaz).
pub struct Flight {
    slots: Vec<u32>,
    q: Rc<RefCell<Vec<Vec<u32>>>>,
}
impl Drop for Flight {
    fn drop(&mut self) {
        self.q.borrow_mut().push(std::mem::take(&mut self.slots));
    }
}

/// Tablo doluyken bir seferde atilan en eski kayit sayisi (amortize: her atma O(n log n) bir kez).
const EVICT_BATCH: usize = MAX_ENTRIES / 8;

pub struct Vault {
    key: hmac::Key,
    // ponytail: ring::hmac::Key ic durumu zeroize edilemez (ring API'si yok); ham anahtar Zeroizing.
    _raw: Zeroizing<[u8; 32]>,
    arena: Zeroizing<Vec<u8>>,
    ents: Vec<Entry>,
    map: HashMap<u64, u32, BuildHasherDefault<IdHasher>>,
    gen: u64,
    /// Atilmis yuvalar (yeniden kullanilir: canli girislerin indeksi hic kaymaz).
    free: Vec<u32>,
    /// Arenada atilmis (sifirlanmis) bayt; sikistirma `off`'lari degistirir, yuva indekslerini degil.
    dead_bytes: usize,
    /// Mevcut request'in ilk kez gordugu yuvalar (`hold` bunlari sabitler).
    touched: Vec<u32>,
    released: Rc<RefCell<Vec<Vec<u32>>>>,
    scratch: Vec<u32>,
}

/// SPEC §3.13 "inert": yalniz `[A-Za-z0-9_.@:/+=,%-]`, bosluk ve ASCII-disi harf; ilk bayt `-` degil; SECRET ise bosluk yok.
fn is_inert(ty: Type, v: &[u8]) -> bool {
    if v.is_empty() || v[0] == b'-' {
        return false;
    }
    let Ok(s) = std::str::from_utf8(v) else { return false };
    s.chars().all(|c| match c {
        'A'..='Z' | 'a'..='z' | '0'..='9' | '_' | '.' | '@' | ':' | '/' | '+' | '=' | ',' | '%' | '-' => true,
        ' ' => ty != Type::Secret,
        c => !c.is_ascii() && c.is_alphabetic(),
    })
}

impl Vault {
    pub fn new(key: [u8; 32]) -> Self {
        let raw = Zeroizing::new(key);
        Self { key: hmac::Key::new(hmac::HMAC_SHA256, &raw[..]), _raw: raw, arena: Zeroizing::new(Vec::new()),
            ents: Vec::new(),
            map: HashMap::default(),
            gen: 1,
            free: Vec::new(),
            dead_bytes: 0,
            touched: Vec::new(),
            released: Rc::default(),
            scratch: Vec::new(),
        }
    }

    /// OS CSPRNG'den 256-bit anahtar; process omurlu, diske yazilmaz.
    pub fn random() -> Result<Self, Error> {
        let mut k = Zeroizing::new([0u8; 32]);
        SystemRandom::new().fill(&mut k[..]).map_err(|_| Error::Rng)?;
        Ok(Self::new(*k))
    }

    /// Yeni request: vault-pass'in `first_unit` bilgisi bu request'e ozgudur (kayitlar restore icin kalir).
    pub fn begin_request(&mut self) {
        self.apply_released();
        self.touched.clear();
        self.gen += 1;
        if self.dead_bytes >= 1 << 20 && self.dead_bytes * 2 > self.arena.len() {
            self.compact();
        }
    }

    /// Bu request'in gordugu girisleri, donen `Flight` birakilana kadar atilmaz. `redact`ten sonra (yanit akarken tutulacaksa) cagrilir.
    pub fn hold(&mut self) -> Flight {
        let slots = std::mem::take(&mut self.touched);
        for &ix in &slots {
            self.ents[ix as usize].pins += 1;
        }
        Flight { slots, q: self.released.clone() }
    }

    fn apply_released(&mut self) {
        let mut q = std::mem::take(&mut *self.released.borrow_mut());
        for v in q.drain(..) {
            for ix in v {
                let e = &mut self.ents[ix as usize];
                e.pins = e.pins.saturating_sub(1);
            }
        }
        *self.released.borrow_mut() = q;
    }

    /// Kayitlari ve degerleri siler (arena zeroize edilir); anahtar kalir. Ucustaki `Flight`lar etkisiz kalir (eski kuyruga yazar).
    pub fn clear(&mut self) {
        self.ents.clear();
        self.map.clear();
        self.free.clear();
        self.touched.clear();
        self.released = Rc::new(RefCell::new(Vec::new())); // eski Flight'lar eski kuyruga yazar: bos birakilir
        self.dead_bytes = 0;
        self.arena = Zeroizing::new(Vec::new());
    }

    /// Canli kayit sayisi.
    pub fn len(&self) -> usize {
        self.ents.len() - self.free.len()
    }
    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// Atilabilir (bu request'in gormedigi, ucusta olmayan) en eski <= `EVICT_BATCH` girisi atar; degerleri yerinde sifirlanir.
    /// Doner: atilan sayi. Mevcut request'in girisleri (`gen`) ve sabitlenmisler (`pins`) asla atilmaz.
    fn evict(&mut self) -> usize {
        self.apply_released();
        let mut c = std::mem::take(&mut self.scratch);
        c.clear();
        c.extend((0..self.ents.len() as u32).filter(|&i| {
            let e = &self.ents[i as usize];
            !e.dead && e.pins == 0 && e.gen != self.gen
        }));
        let n = c.len().min(EVICT_BATCH);
        if n > 0 {
            let key = |&i: &u32| (self.ents[i as usize].gen, i);
            if n < c.len() {
                c.select_nth_unstable_by_key(n - 1, key);
            }
            for &i in &c[..n] {
                let (id, off, len) = {
                    let e = &mut self.ents[i as usize];
                    e.dead = true;
                    (e.id, e.off as usize, e.len as usize)
                };
                self.arena[off..off + len].zeroize();
                self.dead_bytes += len;
                self.map.remove(&id);
                self.free.push(i);
            }
        }
        self.scratch = c;
        n
    }

    /// Canli degerleri yeni (sifirlanan eskisi birakilan) arenaya tasir.
    fn compact(&mut self) {
        let live = self.arena.len() - self.dead_bytes;
        let mut n = Zeroizing::new(Vec::with_capacity(live.max(4096)));
        for e in self.ents.iter_mut().filter(|e| !e.dead) {
            let off = n.len() as u32;
            n.extend_from_slice(&self.arena[e.off as usize..(e.off + e.len) as usize]);
            e.off = off;
        }
        self.arena = n;
        self.dead_bytes = 0;
    }

    fn id_of(&self, ty: Type, value: &[u8]) -> u64 {
        let mut c = hmac::Context::with_key(&self.key);
        c.update(ty.name().as_bytes());
        c.update(&[0]);
        c.update(value);
        let t = c.sign();
        let b = t.as_ref();
        let mut a = 0u64;
        for &x in &b[..7] {
            a = a << 8 | x as u64;
        }
        a >> 6
    }

    #[inline]
    fn val(&self, e: &Entry) -> &[u8] {
        &self.arena[e.off as usize..(e.off + e.len) as usize]
    }

    fn push_value(&mut self, v: &[u8]) -> Result<u32, Error> {
        while self.arena.len() + v.len() > MAX_ARENA {
            // birikim kalici 400 uretemez: eskiyi at, sikistir; atilacak kalmadiysa bu request tek basina sigmiyor
            if self.evict() == 0 && self.dead_bytes == 0 {
                return Err(Error::VaultFull);
            }
            self.compact();
        }
        let len = self.arena.len();
        if self.arena.capacity() - len < v.len() {
            // buyurken eski tampon zeroize edilsin: yeni Zeroizing'e tasi, eskisi dusunce sifirlanir
            let cap = (self.arena.capacity() * 2).max(len + v.len()).clamp(4096, MAX_ARENA);
            let mut n = Zeroizing::new(Vec::with_capacity(cap));
            n.extend_from_slice(&self.arena);
            self.arena = n;
        }
        self.arena.extend_from_slice(v);
        Ok(len as u32)
    }

    /// Degeri kaydeder (varsa ayni giris). `unit`: vault-pass'in `first_unit`'i (en kucuk gorulen).
    pub fn intern(&mut self, ty: Type, value: &[u8], unit: u32) -> Result<u32, Error> {
        let id = self.id_of(ty, value);
        if let Some(&ix) = self.map.get(&id) {
            let same = {
                let e = &self.ents[ix as usize];
                e.ty == ty && self.val(e) == value
            };
            if !same {
                return Err(Error::IdCollision);
            }
            let (g, e) = (self.gen, &mut self.ents[ix as usize]);
            if e.gen != g {
                e.gen = g;
                e.unit = unit;
                self.touched.push(ix);
            } else if unit < e.unit {
                e.unit = unit;
            }
            return Ok(ix);
        }
        if self.len() >= MAX_ENTRIES && self.evict() == 0 {
            return Err(Error::VaultFull); // yalniz bu request (ve ucustakiler) tabloyu dolduruyor
        }
        let off = self.push_value(value)?;
        let e = Entry { id, gen: self.gen, off, len: value.len() as u32, unit, pins: 0, ty, inert: is_inert(ty, value), dead: false };
        let ix = match self.free.pop() {
            Some(ix) => {
                self.ents[ix as usize] = e;
                ix
            }
            None => {
                self.ents.push(e);
                (self.ents.len() - 1) as u32
            }
        };
        self.map.insert(id, ix);
        self.touched.push(ix);
        Ok(ix)
    }

    /// Vault-pass (Yol 1): deger bu request'te `first_unit <= unit` ile gorulduyse giris indeksi.
    pub fn seen(&self, ty: Type, value: &[u8], unit: u32) -> Result<Option<u32>, Error> {
        let id = self.id_of(ty, value);
        let Some(&ix) = self.map.get(&id) else { return Ok(None) };
        let e = &self.ents[ix as usize];
        if e.ty != ty || self.val(e) != value {
            return Err(Error::IdCollision);
        }
        Ok((e.gen == self.gen && e.unit <= unit).then_some(ix))
    }

    /// Deger bu request'te gorulmus ama daha sonraki bir birimde mi (LATE-DETECT sayaci icin).
    pub fn seen_later(&self, ty: Type, value: &[u8]) -> bool {
        let id = self.id_of(ty, value);
        self.map.get(&id).is_some_and(|&ix| {
            let e = &self.ents[ix as usize];
            e.ty == ty && e.gen == self.gen
        })
    }

    /// `[[TYPE_id]]` yazar.
    pub fn write_placeholder(&self, ix: u32, out: &mut Vec<u8>) {
        let e = &self.ents[ix as usize];
        out.extend_from_slice(b"[[");
        out.extend_from_slice(e.ty.name().as_bytes());
        out.push(b'_');
        for k in 0..10 {
            out.push(B32[((e.id >> (45 - 5 * k)) & 31) as usize]);
        }
        out.extend_from_slice(b"]]");
    }

    #[inline]
    pub fn placeholder_len(&self, ix: u32) -> usize {
        2 + self.ents[ix as usize].ty.name().len() + 1 + 10 + 2
    }

    /// Restore aramasi: (tip, id) -> (orijinal bayt'lar, inert).
    pub fn lookup(&self, ty: Type, id: u64) -> Option<(&[u8], bool)> {
        let &ix = self.map.get(&id)?;
        let e = &self.ents[ix as usize];
        (e.ty == ty).then(|| (self.val(e), e.inert))
    }
}
