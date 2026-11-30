// SPDX-License-Identifier: Apache-2.0
//! Byte-preserving JSON walker (SPEC §3.1, geçiş 1). Tam parse ve yeniden serilestirme yok: yalniz string *value*
//! konumlari (leaf) ve nesne basina `type`/`role`/`name` kaydi cikarilir; taranmayan her bayt aynen kalir.
//! Yapi ve sayi/literal dilbilgisi serde_json ile ayni siki kuralla dogrulanir; sapmalar yalniz SPEC'in bilerek
//! izin verdikleri: lone surrogate ve gecersiz UTF-8 hata degildir (sinir karakteri).
use crate::error::Error;
use memchr::memchr2;

pub const MAX_DEPTH: usize = 128;
pub const MAX_BODY: usize = 64 << 20;
/// ponytail: leaf tablosu 16 B/leaf; 4M leaf = 64 MB tavan. Gercek govdeler binlerce leaf'tir.
pub const MAX_LEAVES: usize = 1 << 22;
pub const NONE: u32 = u32::MAX;

// Taninan key kimlikleri (u8). OTHER = tanimsiz. Yinelenen-key reddi yalniz taninan key'ler icin (id < 64).
pub const OTHER: u8 = 0;
pub const ARGS: u8 = 1;
pub const ARGUMENTS: u8 = 2;
pub const AUTHORIZATION_TOKEN: u8 = 3;
pub const CACHE_CONTROL: u8 = 4;
pub const CONTENT: u8 = 5;
pub const CONTENT_BLOCK: u8 = 6;
pub const DATA: u8 = 7;
pub const DELTA: u8 = 8;
pub const DESCRIPTION: u8 = 9;
pub const ENCRYPTED_CONTENT: u8 = 10;
pub const ID: u8 = 11;
pub const INDEX: u8 = 12;
pub const INPUT: u8 = 13;
pub const MCP_SERVERS: u8 = 14;
pub const MESSAGES: u8 = 15;
pub const METADATA: u8 = 16;
pub const MODEL: u8 = 17;
pub const NAME: u8 = 18;
pub const OUTPUT: u8 = 19;
pub const PARTIAL_JSON: u8 = 20;
pub const PARTS: u8 = 21;
pub const ROLE: u8 = 22;
pub const SIGNATURE: u8 = 23;
pub const SOURCE: u8 = 24;
pub const SYSTEM: u8 = 25;
pub const TEXT: u8 = 26;
pub const THINKING: u8 = 27;
pub const TOOLS: u8 = 28;
pub const TOOL_USE_ID: u8 = 29;
pub const TYPE: u8 = 30;

fn key_id(k: &[u8]) -> u8 {
    match k {
        b"args" => ARGS,
        b"arguments" => ARGUMENTS,
        b"authorization_token" => AUTHORIZATION_TOKEN,
        b"cache_control" => CACHE_CONTROL,
        b"content" => CONTENT,
        b"content_block" => CONTENT_BLOCK,
        b"data" => DATA,
        b"delta" => DELTA,
        b"description" => DESCRIPTION,
        b"encrypted_content" => ENCRYPTED_CONTENT,
        b"id" => ID,
        b"index" => INDEX,
        b"input" => INPUT,
        b"mcp_servers" => MCP_SERVERS,
        b"messages" => MESSAGES,
        b"metadata" => METADATA,
        b"model" => MODEL,
        b"name" => NAME,
        b"output" => OUTPUT,
        b"partial_json" => PARTIAL_JSON,
        b"parts" => PARTS,
        b"role" => ROLE,
        b"signature" => SIGNATURE,
        b"source" => SOURCE,
        b"system" => SYSTEM,
        b"text" => TEXT,
        b"thinking" => THINKING,
        b"tools" => TOOLS,
        b"tool_use_id" => TOOL_USE_ID,
        b"type" => TYPE,
        _ => OTHER,
    }
}

/// Leaf bayraklari.
pub const F_BS: u8 = 1; // `\` iceriyor (decode gerekir)
pub const F_BAD: u8 = 2; // gecersiz escape
pub const F_ARR: u8 = 4; // dogrudan dizi elemani (key = dizinin tutucu key'i)

/// String value konumu: `[start, start+len)` tirnaklar haric ham bayt araligi.
#[derive(Clone, Copy)]
pub struct Leaf {
    pub start: u32,
    pub len: u32,
    /// En yakin kapsayan nesnenin sirasi (0 = sanal kok).
    pub obj: u32,
    pub key: u8,
    pub flags: u8,
}
impl Leaf {
    #[inline]
    pub fn range(&self) -> core::ops::Range<usize> {
        self.start as usize..(self.start + self.len) as usize
    }
}

pub const O_TY_NS: u8 = 1; // `type` string degil
pub const O_ROLE_NS: u8 = 2; // `role` string degil

/// Nesne kaydi. Sira = belge sirasi; `parent < kendi sirasi`.
#[derive(Clone, Copy)]
pub struct Obj {
    pub parent: u32,
    /// Bu nesneyi (ya da onu tutan dizi zincirini) tutan key.
    pub holder: u8,
    pub depth: u8,
    pub flags: u8,
    /// `type`/`role`/`name` string value'larinin leaf indeksi (NONE = yok).
    pub ty: u32,
    pub role: u32,
    pub name: u32,
}

struct Frame {
    is_obj: bool,
    obj: u32,
    holder: u8,
    key: u8,
    seen: u64,
}

#[derive(Default)]
pub struct Walker {
    pub leaves: Vec<Leaf>,
    pub objs: Vec<Obj>,
    /// Ust duzey nesnenin `index` sayisi (SSE olaylari icin).
    pub index: Option<u32>,
    /// Ust duzey deger bir nesne mi.
    pub top_obj: bool,
    stack: Vec<Frame>,
}

#[inline]
fn skip_ws(b: &[u8], mut i: usize) -> usize {
    while i < b.len() && matches!(b[i], b' ' | b'\t' | b'\n' | b'\r') {
        i += 1;
    }
    i
}

#[inline]
fn is_hex(c: u8) -> bool {
    c.is_ascii_hexdigit()
}

/// `b[i]` ilk icerik baytindan baslayip kapanis tirnagina kadar tarar; (kapanis indeksi, bayraklar).
fn scan_string(b: &[u8], start: usize) -> Result<(usize, u8), Error> {
    let mut i = start;
    let mut fl = 0u8;
    loop {
        let Some(p) = memchr2(b'"', b'\\', &b[i..]) else { return Err(Error::InvalidJson) };
        let j = i + p;
        if b[j] == b'"' {
            // ham kontrol karakteri gecersiz JSON (tek gecis, vektorlesir)
            if b[start..j].iter().fold(0u8, |a, &c| a | (c < 0x20) as u8) != 0 {
                return Err(Error::InvalidJson);
            }
            return Ok((j, fl));
        }
        fl |= F_BS;
        match b.get(j + 1) {
            None => return Err(Error::InvalidJson),
            Some(b'"' | b'\\' | b'/' | b'b' | b'f' | b'n' | b'r' | b't') => i = j + 2,
            Some(b'u') => {
                if b.len() >= j + 6 && b[j + 2..j + 6].iter().all(|&c| is_hex(c)) {
                    i = j + 6;
                } else {
                    fl |= F_BAD;
                    i = j + 2;
                }
            }
            Some(_) => {
                fl |= F_BAD;
                i = j + 2;
            }
        }
    }
}

fn scan_number(b: &[u8], mut i: usize) -> Result<usize, Error> {
    let n = b.len();
    if b[i] == b'-' {
        i += 1;
    }
    match b.get(i) {
        Some(b'0') => i += 1,
        Some(b'1'..=b'9') => {
            while i < n && b[i].is_ascii_digit() {
                i += 1;
            }
        }
        _ => return Err(Error::InvalidJson),
    }
    if i < n && b[i] == b'.' {
        i += 1;
        let s = i;
        while i < n && b[i].is_ascii_digit() {
            i += 1;
        }
        if i == s {
            return Err(Error::InvalidJson);
        }
    }
    if i < n && matches!(b[i], b'e' | b'E') {
        i += 1;
        if i < n && matches!(b[i], b'+' | b'-') {
            i += 1;
        }
        let s = i;
        while i < n && b[i].is_ascii_digit() {
            i += 1;
        }
        if i == s {
            return Err(Error::InvalidJson);
        }
    }
    Ok(i)
}

impl Walker {
    pub fn new() -> Self {
        Self::default()
    }

    fn push_leaf(&mut self, start: usize, len: usize, obj: u32, key: u8, flags: u8) -> Result<u32, Error> {
        if self.leaves.len() >= MAX_LEAVES {
            return Err(Error::TooManyLeaves);
        }
        self.leaves.push(Leaf { start: start as u32, len: len as u32, obj, key, flags });
        Ok((self.leaves.len() - 1) as u32)
    }

    /// Govdeyi yuruyup leaf/nesne tablolarini doldurur. Govdeyi degistirmez.
    pub fn walk(&mut self, b: &[u8]) -> Result<(), Error> {
        self.leaves.clear();
        self.objs.clear();
        self.stack.clear();
        self.index = None;
        self.top_obj = false;
        if b.len() > MAX_BODY {
            return Err(Error::TooLarge);
        }
        let n = b.len();
        self.objs.push(Obj { parent: NONE, holder: OTHER, depth: 0, flags: 0, ty: NONE, role: NONE, name: NONE });
        #[derive(Clone, Copy, PartialEq)]
        enum St {
            Value,
            After,
            KeyFirst,
            Key,
        }
        let mut st = St::Value;
        let mut i = 0usize;
        loop {
            i = skip_ws(b, i);
            match st {
                St::Value => {
                    let Some(&c) = b.get(i) else { return Err(Error::InvalidJson) };
                    // baglam: bu degerin sahibi
                    let (in_obj, f_obj, f_key, f_holder) = match self.stack.last() {
                        Some(f) => (f.is_obj, f.obj, f.key, f.holder),
                        None => (false, 0, OTHER, OTHER),
                    };
                    match c {
                        b'"' => {
                            let (e, mut fl) = scan_string(b, i + 1)?;
                            if !in_obj && !self.stack.is_empty() {
                                fl |= F_ARR;
                            }
                            let key = if in_obj { f_key } else { f_holder };
                            let li = self.push_leaf(i + 1, e - (i + 1), f_obj, key, fl)?;
                            if in_obj {
                                let o = &mut self.objs[f_obj as usize];
                                match f_key {
                                    TYPE => o.ty = li,
                                    ROLE => o.role = li,
                                    NAME => o.name = li,
                                    _ => {}
                                }
                            }
                            i = e + 1;
                            st = St::After;
                        }
                        b'{' | b'[' => {
                            if self.stack.len() >= MAX_DEPTH {
                                return Err(Error::TooDeep);
                            }
                            let (parent_obj, holder) = match self.stack.last() {
                                Some(f) if f.is_obj => (f.obj, f.key),
                                Some(f) => (f.obj, f.holder),
                                None => (0, OTHER),
                            };
                            if in_obj {
                                let o = &mut self.objs[f_obj as usize];
                                match f_key {
                                    TYPE => o.flags |= O_TY_NS,
                                    ROLE => o.flags |= O_ROLE_NS,
                                    _ => {}
                                }
                            }
                            if c == b'{' {
                                let ord = self.objs.len() as u32;
                                self.objs.push(Obj { parent: parent_obj, holder, depth: (self.stack.len() + 1) as u8, flags: 0, ty: NONE, role: NONE, name: NONE });
                                if self.stack.is_empty() {
                                    self.top_obj = true;
                                }
                                self.stack.push(Frame { is_obj: true, obj: ord, holder, key: OTHER, seen: 0 });
                                st = St::KeyFirst;
                            } else {
                                self.stack.push(Frame { is_obj: false, obj: parent_obj, holder, key: OTHER, seen: 0 });
                                // bos dizi ya da ilk eleman
                                let j = skip_ws(b, i + 1);
                                if b.get(j) == Some(&b']') {
                                    self.stack.pop();
                                    i = j + 1;
                                    st = St::After;
                                    continue;
                                }
                                st = St::Value;
                            }
                            i += 1;
                        }
                        b'-' | b'0'..=b'9' => {
                            let e = scan_number(b, i)?;
                            if in_obj {
                                let o = &mut self.objs[f_obj as usize];
                                match f_key {
                                    TYPE => o.flags |= O_TY_NS,
                                    ROLE => o.flags |= O_ROLE_NS,
                                    INDEX if self.stack.len() == 1 && e - i <= 9 && b[i..e].iter().all(u8::is_ascii_digit) => {
                                        self.index = Some(b[i..e].iter().fold(0u32, |a, &d| a * 10 + (d - b'0') as u32));
                                    }
                                    _ => {}
                                }
                            }
                            i = e;
                            st = St::After;
                        }
                        b't' | b'f' | b'n' => {
                            let lit: &[u8] = match c {
                                b't' => b"true",
                                b'f' => b"false",
                                _ => b"null",
                            };
                            if !b[i..].starts_with(lit) {
                                return Err(Error::InvalidJson);
                            }
                            if in_obj {
                                let o = &mut self.objs[f_obj as usize];
                                match f_key {
                                    TYPE => o.flags |= O_TY_NS,
                                    ROLE => o.flags |= O_ROLE_NS,
                                    _ => {}
                                }
                            }
                            i += lit.len();
                            st = St::After;
                        }
                        _ => return Err(Error::InvalidJson),
                    }
                }
                St::After => {
                    let Some(is_obj) = self.stack.last().map(|f| f.is_obj) else {
                        return if i == n { Ok(()) } else { Err(Error::InvalidJson) };
                    };
                    let Some(&c) = b.get(i) else { return Err(Error::InvalidJson) };
                    match (is_obj, c) {
                        (true, b',') => {
                            st = St::Key;
                            i += 1;
                        }
                        (false, b',') => {
                            st = St::Value;
                            i += 1;
                        }
                        (true, b'}') | (false, b']') => {
                            self.stack.pop();
                            i += 1;
                        }
                        _ => return Err(Error::InvalidJson),
                    }
                }
                St::KeyFirst | St::Key => {
                    let Some(&c) = b.get(i) else { return Err(Error::InvalidJson) };
                    if st == St::KeyFirst && c == b'}' {
                        self.stack.pop();
                        i += 1;
                        st = St::After;
                        continue;
                    }
                    if c != b'"' {
                        return Err(Error::InvalidJson);
                    }
                    let (e, fl) = scan_string(b, i + 1)?;
                    let raw = &b[i + 1..e];
                    let id = if fl & F_BS == 0 {
                        key_id(raw)
                    } else {
                        if fl & F_BAD != 0 {
                            return Err(Error::BadEscape);
                        }
                        // kisa key'i yigin disi tahsis etmeden decode et; uzun / ASCII-disi = OTHER
                        let mut tmp = [0u8; 40];
                        match unescape_key(raw, &mut tmp) {
                            Some(n) => key_id(&tmp[..n]),
                            None => OTHER,
                        }
                    };
                    let Some(f) = self.stack.last_mut() else { return Err(Error::InvalidJson) };
                    if id != OTHER {
                        let bit = 1u64 << id;
                        if f.seen & bit != 0 {
                            return Err(Error::DuplicateKey);
                        }
                        f.seen |= bit;
                    }
                    f.key = id;
                    i = skip_ws(b, e + 1);
                    if b.get(i) != Some(&b':') {
                        return Err(Error::InvalidJson);
                    }
                    i += 1;
                    st = St::Value;
                }
            }
        }
    }
}

// ---------------------------------------------------------------- escape yardimcilari

#[inline]
fn hex4(b: &[u8]) -> Option<u32> {
    if b.len() < 4 {
        return None;
    }
    let mut v = 0u32;
    for &c in &b[..4] {
        v = v << 4 | (c as char).to_digit(16)?;
    }
    Some(v)
}

#[inline]
pub(crate) fn push_utf8(cp: u32, out: &mut [u8; 4]) -> usize {
    match cp {
        0..=0x7F => {
            out[0] = cp as u8;
            1
        }
        0x80..=0x7FF => {
            out[0] = 0xC0 | (cp >> 6) as u8;
            out[1] = 0x80 | (cp & 0x3F) as u8;
            2
        }
        0x800..=0xFFFF => {
            out[0] = 0xE0 | (cp >> 12) as u8;
            out[1] = 0x80 | ((cp >> 6) & 0x3F) as u8;
            out[2] = 0x80 | (cp & 0x3F) as u8;
            3
        }
        _ => {
            out[0] = 0xF0 | (cp >> 18) as u8;
            out[1] = 0x80 | ((cp >> 12) & 0x3F) as u8;
            out[2] = 0x80 | ((cp >> 6) & 0x3F) as u8;
            out[3] = 0x80 | (cp & 0x3F) as u8;
            4
        }
    }
}

/// `raw[i] == b'\\'` konumundaki escape'i cozer: (tuketilen ham bayt, kod noktasi). Gecersiz escape: `\\` tek bayt
/// olarak aynen kalir (tuketilen 1, cp = '\\'). Lone surrogate -> U+FFFD (sinir karakteri).
pub(crate) fn decode_escape(raw: &[u8], i: usize) -> (usize, u32) {
    let Some(&e) = raw.get(i + 1) else { return (1, b'\\' as u32) };
    let simple = match e {
        b'"' => b'"',
        b'\\' => b'\\',
        b'/' => b'/',
        b'b' => 8,
        b'f' => 12,
        b'n' => b'\n',
        b'r' => b'\r',
        b't' => b'\t',
        b'u' => {
            let Some(u) = raw.get(i + 2..).and_then(hex4) else { return (1, b'\\' as u32) };
            if (0xD800..0xDC00).contains(&u) {
                if raw.get(i + 6) == Some(&b'\\') && raw.get(i + 7) == Some(&b'u') {
                    if let Some(l) = raw.get(i + 8..).and_then(hex4) {
                        if (0xDC00..0xE000).contains(&l) {
                            return (12, 0x10000 + ((u - 0xD800) << 10) + (l - 0xDC00));
                        }
                    }
                }
                return (6, 0xFFFD);
            }
            if (0xDC00..0xE000).contains(&u) {
                return (6, 0xFFFD);
            }
            return (6, u);
        }
        _ => return (1, b'\\' as u32),
    };
    (2, simple as u32)
}

/// Escape'li key'i sabit tampona cozer (<= 40 bayt, yalniz ASCII); aksi `None` (tanimsiz key).
fn unescape_key(raw: &[u8], out: &mut [u8; 40]) -> Option<usize> {
    let (mut i, mut n) = (0, 0);
    while i < raw.len() {
        let (used, cp) = if raw[i] == b'\\' { decode_escape(raw, i) } else { (1, raw[i] as u32) };
        if cp > 0x7F || n >= out.len() {
            return None;
        }
        out[n] = cp as u8;
        n += 1;
        i += used;
    }
    Some(n)
}

/// JSON string iceriginin (ham, tirnaksiz) kod cozumu; fold YOK (vault/HMAC ve restore orijinal baytlari kullanir).
pub fn unescape_into(raw: &[u8], out: &mut Vec<u8>) {
    let mut i = 0;
    while i < raw.len() {
        match memchr::memchr(b'\\', &raw[i..]) {
            None => {
                out.extend_from_slice(&raw[i..]);
                return;
            }
            Some(p) => {
                out.extend_from_slice(&raw[i..i + p]);
                let j = i + p;
                let (used, cp) = decode_escape(raw, j);
                let mut buf = [0u8; 4];
                let n = push_utf8(cp, &mut buf);
                out.extend_from_slice(&buf[..n]);
                i = j + used;
            }
        }
    }
}

/// Deger baytlarini JSON string icerigi olarak yazar (bir kat escape).
pub fn escape_into(v: &[u8], out: &mut Vec<u8>) {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut s = 0;
    for (i, &c) in v.iter().enumerate() {
        let esc: &[u8] = match c {
            b'"' => b"\\\"",
            b'\\' => b"\\\\",
            b'\n' => b"\\n",
            b'\r' => b"\\r",
            b'\t' => b"\\t",
            0..=0x1F => {
                out.extend_from_slice(&v[s..i]);
                out.extend_from_slice(&[b'\\', b'u', b'0', b'0', HEX[(c >> 4) as usize], HEX[(c & 15) as usize]]);
                s = i + 1;
                continue;
            }
            _ => continue,
        };
        out.extend_from_slice(&v[s..i]);
        out.extend_from_slice(esc);
        s = i + 1;
    }
    out.extend_from_slice(&v[s..]);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn leaves_and_objs() {
        let mut w = Walker::new();
        w.walk(br#"{"role":"user","content":[{"type":"text","text":"a\nb"}],"n":1.5e3}"#).unwrap();
        assert_eq!(w.leaves.len(), 3);
        assert!(w.top_obj);
        assert_eq!(w.objs.len(), 3);
        assert_eq!(w.objs[2].holder, CONTENT);
    }

    #[test]
    fn dup_and_depth() {
        let mut w = Walker::new();
        assert_eq!(w.walk(br#"{"type":"a","type":"b"}"#), Err(Error::DuplicateKey));
        assert_eq!(w.walk(br#"{"type":"a","type":"b"}"#), Err(Error::DuplicateKey));
        let ok = format!("{}{}", "[".repeat(128), "]".repeat(128));
        assert!(w.walk(ok.as_bytes()).is_ok());
        let bad = format!("{}{}", "[".repeat(129), "]".repeat(129));
        assert_eq!(w.walk(bad.as_bytes()), Err(Error::TooDeep));
    }

    #[test]
    fn escape_roundtrip() {
        let v = b"a\"b\\c\n\x01\xc3\xa9";
        let mut e = Vec::new();
        escape_into(v, &mut e);
        let mut d = Vec::new();
        unescape_into(&e, &mut d);
        assert_eq!(d, v);
    }
}
