// SPDX-License-Identifier: Apache-2.0
//! Restore (SPEC §3.11-§3.13): placeholder gramer DFA'si, SSE framer, Anthropic akis olaylari, JSON govde yuruyusu.
//! M1: text_delta restore; tool_use bloklari stop'a kadar tutulur, argumanlar `Sink` tablosuna gore geri konur (SPEC §3.13:
//! SECRET yalniz LOCAL tool'a; digerleri "tut" = placeholder kalir); thinking_delta / signature_delta ve tum reasoning alanlari dokunulmaz.
//! Zeroize: restore edilmis duz metin tasiyan tamponlar (`Zeroizing`/`wipe`) birakilirken sifirlanir.
//! ponytail: (1) `Vec` buyurken eski blok sifirlanmadan serbest kalir; (2) hyper'a verilen `Bytes` sifirlanamaz;
//! (3) cagiranin `out` Vec'i cagiranin sorumlulugunda. Tavan: allocator'a geri giden eski bloklar; cozum = sabit arena (M3).
use crate::{
    error::Error,
    vault::{b32_val, Type, Vault, L_MAX, TYPES, TYPE_NAMES},
    walk::{self, escape_into, unescape_into, Walker, F_ARR, F_BS, NONE},
};
use zeroize::{Zeroize, Zeroizing};
use memchr::{memchr, memchr_iter, memmem};

/// Tam eslesme / gecerli onek / eslesmez.
#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Parsed {
    Full { len: usize, ty: Type, id: u64 },
    Prefix,
    No,
}
// `id` Debug ciktisina girmez (AGENTS.md: id/vault/deger basilmaz).
impl core::fmt::Debug for Parsed {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            Parsed::Full { len, ty, .. } => write!(f, "Full {{ len: {len}, ty: {ty:?}, id: .. }}"),
            Parsed::Prefix => f.write_str("Prefix"),
            Parsed::No => f.write_str("No"),
        }
    }
}

/// Tool argumaninin gidecegi yer (SPEC §3.13). Tool argumani restore eden her yol bunu zorunlu alir; varsayilan yok.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Sink {
    Local,
    Shell,
    Net,
    Mcp,
    Unknown,
}

impl Sink {
    /// Tam eslesme, buyuk/kucuk harf duyarli; tablo disi her ad `Unknown`.
    pub fn from_tool_name(n: &[u8]) -> Sink {
        const LOCAL: [&str; 16] = ["Edit", "Write", "MultiEdit", "NotebookEdit", "Read", "Grep", "Glob", "Task", "Agent", "TodoWrite", "apply_patch", "write_file", "replace", "read_file", "edit", "write"];
        const SHELL: [&str; 5] = ["Bash", "shell", "local_shell", "exec_command", "run_shell_command"];
        const NET: [&str; 5] = ["WebFetch", "WebSearch", "web_fetch", "google_web_search", "web_search"];
        let is = |l: &[&str]| l.iter().any(|x| x.as_bytes() == n);
        if is(&LOCAL) || n == b"patch" {
            Sink::Local
        } else if is(&SHELL) {
            Sink::Shell
        } else if is(&NET) {
            Sink::Net
        } else if n.starts_with(b"mcp__") {
            Sink::Mcp
        } else {
            Sink::Unknown
        }
    }
}

/// Restore hedefi: assistant metni ya da bir tool argumani.
#[derive(Clone, Copy)]
enum Dest {
    Text,
    Tool(Sink),
}

impl Dest {
    /// SPEC §3.13 tablosu, M1: B = tut, izin istemi hep kapali (SECRET -> SHELL tut). `inert`: vault girisindeki bit.
    fn allows(self, ty: Type, inert: bool) -> bool {
        match self {
            Dest::Text | Dest::Tool(Sink::Local) => true,
            Dest::Tool(_) if ty == Type::Secret => false,
            Dest::Tool(Sink::Net) => true,
            Dest::Tool(_) => inert,
        }
    }
}

/// Kullanilan kismi sifirla ve temizle (yalniz uzunluk kadar: bos kapasiteyi her seferinde sifirlamak O(kapasite) olur).
fn wipe(v: &mut Vec<u8>) {
    v.as_mut_slice().zeroize();
    v.clear();
}

/// `s[0] == '['` icin `[[TYPE_id]]` gramerine gore ayristirma. TYPE tablodan (SPEC §3.11); id = `[a-z2-7]{10}`.
/// `Prefix`: tampon sonuna kadar gecerli (en cok `L_MAX - 1` bayt).
pub fn parse_placeholder(s: &[u8]) -> Parsed {
    if s.first() != Some(&b'[') {
        return Parsed::No;
    }
    if s.len() == 1 {
        return Parsed::Prefix;
    }
    if s[1] != b'[' {
        return Parsed::No;
    }
    let r = &s[2..];
    let mut prefix = false;
    for (k, name) in TYPE_NAMES.iter().enumerate() {
        let nb = name.as_bytes();
        if r.len() <= nb.len() {
            prefix |= nb.starts_with(r);
            continue;
        }
        if !r.starts_with(nb) || r[nb.len()] != b'_' {
            continue;
        }
        let idp = &r[nb.len() + 1..];
        let mut id = 0u64;
        let mut ok = true;
        for j in 0..10 {
            match idp.get(j) {
                None => {
                    prefix = true;
                    ok = false;
                    break;
                }
                Some(&c) => match b32_val(c) {
                    Some(v) => id = id << 5 | v as u64,
                    None => {
                        ok = false;
                        break;
                    }
                },
            }
        }
        if !ok {
            continue;
        }
        match &idp[10..] {
            [b']', b']', ..] => return Parsed::Full { len: 2 + nb.len() + 1 + 10 + 2, ty: TYPES[k], id },
            [] | [b']'] => prefix = true,
            _ => {}
        }
    }
    if prefix {
        Parsed::Prefix
    } else {
        Parsed::No
    }
}

#[derive(Default, Clone, Copy)]
pub struct Counts {
    /// Geri konan placeholder.
    pub restored: u64,
    /// Gramere uyan ama bu vault'ta olmayan (bozuk/yabanci id).
    pub unknown: u64,
    /// Vault'ta var ama sink kurali (SPEC §3.13, M1: B = tut) yuzunden tool argumaninda birakilan.
    pub held: u64,
    /// `[`'siz, tutulan durum yokken oldugu gibi gecen event sayisi.
    pub zero_copy_events: u64,
}

/// `d` uzerinde DFA: tam, vault'ta bilinen placeholder'lar `out`'a deger olarak yazilir (`json`: bir kat JSON-escape);
/// donus = tasinacak onekin (carry) basladigi indeks (`d.len()` = yok). Carry'den once her sey `out`'a yazilmistir.
fn restore_run(v: &Vault, d: &[u8], out: &mut Vec<u8>, json: bool, dest: Dest, c: &mut Counts) -> usize {
    let mut i = 0;
    loop {
        let Some(p) = memchr(b'[', &d[i..]) else {
            out.extend_from_slice(&d[i..]);
            return d.len();
        };
        let j = i + p;
        out.extend_from_slice(&d[i..j]);
        match parse_placeholder(&d[j..]) {
            Parsed::Full { len, ty, id } => {
                match v.lookup(ty, id) {
                    Some((val, inert)) if dest.allows(ty, inert) => {
                        if json {
                            escape_into(val, out);
                        } else {
                            out.extend_from_slice(val);
                        }
                        c.restored += 1;
                    }
                    Some(_) => {
                        c.held += 1;
                        out.extend_from_slice(&d[j..j + len]);
                    }
                    None => {
                        c.unknown += 1;
                        out.extend_from_slice(&d[j..j + len]);
                    }
                }
                i = j + len;
            }
            Parsed::Prefix => return j,
            Parsed::No => {
                out.push(b'[');
                i = j + 1;
            }
        }
    }
}

/// Duz metin restore (tam girdi; sonda tamamlanmamis onek aynen kalir). `json = false`: deger ham baytlari.
pub fn restore_text(v: &Vault, input: &[u8], out: &mut Vec<u8>) -> Counts {
    let mut c = Counts::default();
    let k = restore_run(v, input, out, false, Dest::Text, &mut c);
    out.extend_from_slice(&input[k..]);
    c
}

// ---------------------------------------------------------------- SSE akis restorer'i

/// SSE event siniri (SPEC §6).
pub const MAX_EVENT: usize = 16 << 20;
/// Tool block tamponu siniri (SPEC §3.13; M1: asilirsa block yerine event'ler oldugu gibi akar).
pub const MAX_TOOL_HOLD: usize = 256 << 10;

struct TEv {
    start: usize,
    end: usize,
    pj: Option<(usize, usize)>,
}

#[derive(Default)]
pub struct StreamRestorer {
    buf: Zeroizing<Vec<u8>>,
    /// `buf`'ta event sonu aramasinin kaldigi yer (tamamlanmamis event her feed'de baştan taranmaz).
    scan: Scan,
    carry: [u8; L_MAX],
    clen: usize,
    has_pend: bool,
    pidx: u32,
    ph: Zeroizing<Vec<u8>>,
    pt: Zeroizing<Vec<u8>>,
    tool_idx: Option<u32>,
    tool_sink: Option<Sink>,
    th: Zeroizing<Vec<u8>>,
    tevs: Vec<TEv>,
    w: Walker,
    wj: Walker,
    tmp: Zeroizing<Vec<u8>>,
    tmp2: Zeroizing<Vec<u8>>,
    /// Gozlenen en buyuk carry (SPEC: <= L_MAX - 1).
    pub max_carry: usize,
    pub counts: Counts,
    /// Tarama + tampon kopyasi bayt sayaci (SPEC §7 lineerlik kapisi; ~ <= 3 x toplam girdi).
    pub work: u64,
}

/// Event sonu aramasinin durumu: `ls` = gecerli satirin basi, `from` = buraya kadar `\n` aranmis.
#[derive(Default, Clone, Copy)]
struct Scan {
    ls: usize,
    from: usize,
}

/// Event sonunu (bos satir dahil) bulur; `\n` ve `\r\n` satir sonlari. `s` ile kaldigi yerden surer;
/// `work` taranan bayt sayisina eklenir.
fn event_end(d: &[u8], s: &mut Scan, work: &mut u64) -> Option<usize> {
    *work += (d.len() - s.from) as u64;
    for p in memchr_iter(b'\n', &d[s.from..]) {
        let p = p + s.from;
        let mut e = p;
        if e > s.ls && d[e - 1] == b'\r' {
            e -= 1;
        }
        if e == s.ls {
            return Some(p + 1);
        }
        s.ls = p + 1;
    }
    s.from = d.len();
    None
}

/// Tek `data:` satirinin icerik araligi.
fn data_payload(ev: &[u8]) -> Option<(usize, usize)> {
    let mut found = None;
    let mut ls = 0;
    for p in memchr_iter(b'\n', ev).chain(core::iter::once(ev.len())) {
        let mut e = p;
        if e > ls && ev[e - 1] == b'\r' {
            e -= 1;
        }
        if ev[ls..e].starts_with(b"data:") {
            if found.is_some() {
                return None;
            }
            let mut s = ls + 5;
            if ev.get(s) == Some(&b' ') {
                s += 1;
            }
            found = Some((s, e));
        }
        ls = p + 1;
        if ls >= ev.len() {
            break;
        }
    }
    found
}

fn tag<'a>(w: &Walker, p: &'a [u8], o: usize) -> Option<&'a [u8]> {
    let l = w.objs[o].ty;
    (l != NONE).then(|| &p[w.leaves[l as usize].range()])
}

fn leaf_range(w: &Walker, d: usize, key: u8, ps: usize) -> Option<(usize, usize)> {
    w.leaves.iter().find(|l| l.obj as usize == d && l.key == key && l.flags & F_ARR == 0).map(|l| (ps + l.start as usize, ps + (l.start + l.len) as usize))
}

fn child_obj(w: &Walker, holder: u8) -> Option<usize> {
    (2..w.objs.len()).find(|&o| w.objs[o].parent == 1 && w.objs[o].holder == holder)
}

impl StreamRestorer {
    pub fn new() -> Self {
        Self::default()
    }

    /// Upstream'den gelen bir parcayi isler; cikti `out`'a eklenir. Bolme noktasindan bagimsiz: `concat(feed...) + finish == feed(tum) + finish`.
    pub fn feed(&mut self, v: &Vault, chunk: &[u8], out: &mut Vec<u8>) {
        self.work += chunk.len() as u64;
        if self.buf.is_empty() {
            let (used, sc) = self.process(v, chunk, out, Scan::default());
            self.buf.extend_from_slice(&chunk[used..]);
            self.scan = sc;
        } else {
            let mut data = core::mem::take(&mut self.buf);
            data.extend_from_slice(chunk);
            let (used, sc) = self.process(v, &data, out, self.scan);
            if used > 0 {
                // kalan (tamamlanmamis event) basa kayar; eski kuyruk sifirlanir
                let n = data.len();
                self.work += (n - used) as u64;
                data.copy_within(used.., 0);
                data[n - used..].zeroize();
                data.truncate(n - used);
            }
            self.buf = data;
            self.scan = sc;
        }
        if self.buf.len() > MAX_EVENT {
            // ponytail: listener (M1b) event siniri asimini keser; kutuphane yalniz restore'u birakip gecirir.
            self.flush_all(out);
            out.extend_from_slice(&self.buf);
            wipe(&mut self.buf);
            self.scan = Scan::default();
        }
    }

    /// Akis sonu / baglanti kopmasi: bekleyen her sey aynen (carry dahil) gonderilir.
    pub fn finish(&mut self, out: &mut Vec<u8>) {
        self.flush_all(out);
        out.extend_from_slice(&self.buf);
        wipe(&mut self.buf);
        self.scan = Scan::default();
    }

    /// `sc`: `data`'nin basindaki (tamamlanmamis) event icin onceki arama durumu. Doner: islenen bayt, kalan icin durum.
    fn process(&mut self, v: &Vault, data: &[u8], out: &mut Vec<u8>, mut sc: Scan) -> (usize, Scan) {
        let mut pos = 0;
        while let Some(n) = event_end(&data[pos..], &mut sc, &mut self.work) {
            self.event(v, &data[pos..pos + n], out);
            pos += n;
            sc = Scan::default();
        }
        (pos, sc)
    }

    fn flush_pending(&mut self, out: &mut Vec<u8>) {
        if self.has_pend {
            out.extend_from_slice(&self.ph);
            out.extend_from_slice(&self.carry[..self.clen]);
            out.extend_from_slice(&self.pt);
            wipe(&mut self.ph);
            wipe(&mut self.pt);
            self.has_pend = false;
        }
        self.clen = 0;
    }

    fn flush_tool(&mut self, out: &mut Vec<u8>) {
        if self.tool_idx.take().is_some() {
            out.extend_from_slice(&self.th);
            wipe(&mut self.th);
            self.tevs.clear();
            self.tool_sink = None;
        }
    }

    fn flush_all(&mut self, out: &mut Vec<u8>) {
        self.flush_pending(out);
        self.flush_tool(out);
    }

    fn event(&mut self, v: &Vault, ev: &[u8], out: &mut Vec<u8>) {
        let idle = self.clen == 0 && !self.has_pend && self.tool_idx.is_none();
        if idle && memchr(b'[', ev).is_none() && memmem::find(ev, b"tool_use\"").is_none() {
            out.extend_from_slice(ev); // zero-copy hizli yol: ayristirma yok
            self.counts.zero_copy_events += 1;
            return;
        }
        let Some((ps, pe)) = data_payload(ev) else {
            self.flush_all(out);
            out.extend_from_slice(ev);
            return;
        };
        let payload = &ev[ps..pe];
        if self.w.walk(payload).is_err() || !self.w.top_obj {
            self.flush_all(out);
            out.extend_from_slice(ev);
            return;
        }
        match tag(&self.w, payload, 1) {
            Some(b"ping") => out.extend_from_slice(ev), // bekleyeni atlayip aninda gecer
            Some(b"content_block_delta") => {
                let Some(d) = child_obj(&self.w, walk::DELTA) else { return self.passthrough(ev, out) };
                let (dty, index) = (tag(&self.w, payload, d), self.w.index);
                let (tr, jr) = (leaf_range(&self.w, d, walk::TEXT, ps), leaf_range(&self.w, d, walk::PARTIAL_JSON, ps));
                match (dty, index) {
                    (Some(b"text_delta"), Some(ix)) => {
                        if let Some((cs, ce)) = tr {
                            return self.text_delta(v, ev, cs, ce, ix, out);
                        }
                        self.passthrough(ev, out)
                    }
                    (Some(b"input_json_delta"), Some(ix)) => {
                        if let Some((a, b)) = jr {
                            return self.tool_delta(ev, a, b, ix, out);
                        }
                        self.passthrough(ev, out)
                    }
                    _ => self.passthrough(ev, out), // thinking_delta / signature_delta / citations ... dokunulmaz
                }
            }
            Some(b"content_block_start") => {
                let is_tool = child_obj(&self.w, walk::CONTENT_BLOCK).and_then(|o| tag(&self.w, payload, o)) == Some(b"tool_use");
                match (is_tool, self.w.index) {
                    (true, Some(ix)) => {
                        self.flush_all(out);
                        let name = child_obj(&self.w, walk::CONTENT_BLOCK).map(|o| self.w.objs[o].name).filter(|&n| n != NONE);
                        let sink = name.map_or(Sink::Unknown, |n| {
                            let l = &self.w.leaves[n as usize];
                            let raw = &payload[l.range()];
                            if l.flags & F_BS != 0 {
                                let mut t = Vec::new();
                                unescape_into(raw, &mut t);
                                Sink::from_tool_name(&t)
                            } else {
                                Sink::from_tool_name(raw)
                            }
                        });
                        self.tool_sink = Some(sink);
                        self.th.extend_from_slice(ev);
                        self.tevs.clear();
                        self.tevs.push(TEv { start: 0, end: ev.len(), pj: None });
                        self.tool_idx = Some(ix);
                    }
                    _ => self.passthrough(ev, out),
                }
            }
            Some(b"content_block_stop") => {
                if self.w.index.is_some() && self.tool_idx == self.w.index {
                    self.finish_tool(v, ev, out);
                } else {
                    self.passthrough(ev, out);
                }
            }
            _ => self.passthrough(ev, out),
        }
    }

    fn passthrough(&mut self, ev: &[u8], out: &mut Vec<u8>) {
        self.flush_all(out);
        out.extend_from_slice(ev);
    }

    fn text_delta(&mut self, v: &Vault, ev: &[u8], cs: usize, ce: usize, index: u32, out: &mut Vec<u8>) {
        if (self.has_pend && self.pidx != index) || self.tool_idx.is_some() {
            self.flush_all(out);
        }
        let content = &ev[cs..ce];
        if self.clen == 0 && memchr(b'[', content).is_none() {
            out.extend_from_slice(ev);
            self.counts.zero_copy_events += 1;
            return;
        }
        wipe(&mut self.tmp);
        self.tmp.extend_from_slice(&self.carry[..self.clen]);
        self.tmp.extend_from_slice(content);
        wipe(&mut self.tmp2);
        let cstart = restore_run(v, &self.tmp, &mut self.tmp2, true, Dest::Text, &mut self.counts);
        if self.has_pend {
            // onceki event carry'siz (cozulmus kismiyla) gider; carry bu event'e tasinir
            out.extend_from_slice(&self.ph);
            out.extend_from_slice(&self.pt);
            wipe(&mut self.ph);
            wipe(&mut self.pt);
            self.has_pend = false;
        }
        self.clen = 0;
        let nc = (self.tmp.len() - cstart).min(L_MAX - 1);
        if nc == 0 {
            out.extend_from_slice(&ev[..cs]);
            out.extend_from_slice(&self.tmp2);
            out.extend_from_slice(&ev[ce..]);
        } else {
            self.carry[..nc].copy_from_slice(&self.tmp[cstart..cstart + nc]);
            self.clen = nc;
            self.max_carry = self.max_carry.max(nc);
            wipe(&mut self.ph);
            self.ph.extend_from_slice(&ev[..cs]);
            self.ph.extend_from_slice(&self.tmp2);
            wipe(&mut self.pt);
            self.pt.extend_from_slice(&ev[ce..]);
            self.has_pend = true;
            self.pidx = index;
        }
        wipe(&mut self.tmp);
        wipe(&mut self.tmp2);
    }

    fn tool_delta(&mut self, ev: &[u8], a: usize, b: usize, index: u32, out: &mut Vec<u8>) {
        if self.tool_idx != Some(index) {
            return self.passthrough(ev, out);
        }
        let s = self.th.len();
        self.th.extend_from_slice(ev);
        self.tevs.push(TEv { start: s, end: s + ev.len(), pj: Some((s + a, s + b)) });
        if self.th.len() > MAX_TOOL_HOLD {
            // ponytail: SPEC "aşım = block" (M3); M1'de tutulan event'ler oldugu gibi akar, placeholder kalir.
            self.flush_tool(out);
        }
    }

    fn finish_tool(&mut self, v: &Vault, stop: &[u8], out: &mut Vec<u8>) {
        let dest = Dest::Tool(self.tool_sink.unwrap_or(Sink::Unknown));
        wipe(&mut self.tmp);
        for e in &self.tevs {
            if let Some((a, b)) = e.pj {
                unescape_into(&self.th[a..b], &mut self.tmp);
            }
        }
        let mut rewrite = false;
        if memmem::find(&self.tmp, b"[[").is_some() && self.wj.walk(&self.tmp).is_ok() {
            wipe(&mut self.tmp2);
            let mut pos = 0;
            for l in &self.wj.leaves {
                let r = l.range();
                let raw = &self.tmp[r.clone()];
                if memmem::find(raw, b"[[").is_none() {
                    continue;
                }
                self.tmp2.extend_from_slice(&self.tmp[pos..r.start]);
                let before = self.tmp2.len();
                let k = restore_run(v, raw, &mut self.tmp2, true, dest, &mut self.counts);
                self.tmp2.extend_from_slice(&raw[k..]);
                rewrite |= self.tmp2[before..] != *raw;
                pos = r.end;
            }
            self.tmp2.extend_from_slice(&self.tmp[pos..]);
        }
        if rewrite {
            let last = self.tevs.iter().rposition(|e| e.pj.is_some());
            for (k, e) in self.tevs.iter().enumerate() {
                match e.pj {
                    None => out.extend_from_slice(&self.th[e.start..e.end]),
                    Some((a, b)) => {
                        out.extend_from_slice(&self.th[e.start..a]);
                        if Some(k) == last {
                            escape_into(&self.tmp2, out); // tum arguman son delta'da; digerleri bos (event sayisi/sirasi ayni)
                        }
                        out.extend_from_slice(&self.th[b..e.end]);
                    }
                }
            }
            wipe(&mut self.th);
            wipe(&mut self.tmp2);
            self.tevs.clear();
            self.tool_idx = None;
            self.tool_sink = None;
        } else {
            self.flush_tool(out);
        }
        wipe(&mut self.tmp);
        out.extend_from_slice(stop);
    }
}

// ---------------------------------------------------------------- non-streaming govde

/// Non-streaming Messages yaniti: `text` bloklari tam restore, `tool_use.input` `name`'den turetilen `Sink`'e gore (SPEC §3.13); thinking/signature dokunulmaz.
/// Degisiklik varsa `out`'a yeni govdeyi yazar ve `true` doner; ayristirilamazsa ya da degismediyse `false` (govde aynen).
pub fn restore_body(v: &Vault, body: &[u8], out: &mut Vec<u8>, c: &mut Counts) -> Result<bool, Error> {
    let mut w = Walker::new();
    if w.walk(body).is_err() || !w.top_obj {
        return Ok(false);
    }
    let is_tag = |o: u32, t: &[u8]| o != NONE && w.objs[o as usize].ty != NONE && &body[w.leaves[w.objs[o as usize].ty as usize].range()] == t;
    // `tool_use` nesnesinin `name` alani -> Sink (yok/okunamaz = Unknown)
    let sink_of = |o: u32| {
        let n = w.objs[o as usize].name;
        if n == NONE {
            return Sink::Unknown;
        }
        let l = &w.leaves[n as usize];
        let raw = &body[l.range()];
        if l.flags & F_BS != 0 {
            let mut t = Vec::new();
            unescape_into(raw, &mut t);
            Sink::from_tool_name(&t)
        } else {
            Sink::from_tool_name(raw)
        }
    };
    let mut tmp = Zeroizing::new(Vec::new());
    let mut pos = 0;
    let start = out.len();
    let mut changed = false;
    for l in &w.leaves {
        let raw = &body[l.range()];
        if memmem::find(raw, b"[[").is_none() {
            continue;
        }
        // Hedef yalniz ust duzey content block'tan (govde kokunun `content` dizisinin dogrudan elemani) turetilir;
        // baska konumdaki nesneler (ic ice `type`/`name`) hedef belirlemez.
        let (mut o, mut child) = (l.obj, NONE);
        while o != NONE && o != 0 && !(w.objs[o as usize].parent == 1 && w.objs[o as usize].holder == walk::CONTENT && w.objs[o as usize].depth == 3) {
            child = o;
            o = w.objs[o as usize].parent;
        }
        if o == NONE || o == 0 || w.objs[1].parent != 0 {
            continue;
        }
        let dest = if is_tag(o, b"text") {
            if child == NONE && l.key == walk::TEXT && l.flags & F_ARR == 0 {
                Dest::Text
            } else {
                continue;
            }
        } else if is_tag(o, b"tool_use") {
            if (child == NONE && l.key == walk::INPUT && l.flags & F_ARR == 0) || (child != NONE && w.objs[child as usize].holder == walk::INPUT) {
                Dest::Tool(sink_of(o))
            } else {
                continue;
            }
        } else {
            continue;
        };
        wipe(&mut tmp);
        let k = restore_run(v, raw, &mut tmp, true, dest, c);
        tmp.extend_from_slice(&raw[k..]);
        if tmp[..] != *raw {
            out.extend_from_slice(&body[pos..l.start as usize]);
            out.extend_from_slice(&tmp);
            pos = l.range().end;
            changed = true;
        }
        wipe(&mut tmp);
    }
    if changed {
        out.extend_from_slice(&body[pos..]);
    } else {
        out[start..].zeroize();
        out.truncate(start);
    }
    Ok(changed)
}

impl Drop for StreamRestorer {
    fn drop(&mut self) {
        self.carry.zeroize();
    }
}
