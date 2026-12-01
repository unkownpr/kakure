// SPDX-License-Identifier: Apache-2.0
//! Anthropic Messages leaf sinif tablosu (SPEC §3.2). Nesne baglami ileri yonde bir gecisle cozulur (ebeveyn < cocuk), leaf basina
//! tablo aramasi; `type`/`role` icerikten sonra gelebilir cunku sinif tum govde yurundukten sonra cozulur.
//! Blok tipi (SPEC §3.2): tablodaki tip -> tablo; bilinen-opak liste -> 0 yazma; bilinmeyen tip -> 400 DEGIL, leaf'ler `Strong` taranir
//! (`--strict` altinda 400). `type` eksik / string degil / escape'li = her modda 400 (parser-differential). Bilinmeyen rol: 400.
use super::{Class, LeafInfo};
use crate::{
    error::Error,
    walk::{self, Walker, F_BAD, F_BS, NONE, O_ROLE_NS},
};

#[derive(Clone, Copy, PartialEq, Eq)]
enum Bt {
    Text,
    Image,
    Document,
    ToolUse,
    ToolResult,
    Thinking,
    Redacted,
    /// Sunucu tool / MCP connector / compaction blogu: tamamen opak.
    Opaque,
    /// Tabloda ve opak listede olmayan tip (yalniz `block_type` doner; baglama `Ctx::Unk` olarak girer).
    Unknown,
    /// Taranabilir ama ozel kurali olmayan (search_result): string'ler Strong, `content` ic blok dizisi.
    Generic,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Ctx {
    Root,
    Top,
    Msg,
    SysBlock,
    Tools,
    Opaque,
    /// Bilinmeyen tipli blogun KENDI seviyesi: leaf'ler `Strong` (hariclerle).
    Unk,
    /// Bilinmeyen tipli blogun ic nesneleri: adi ne olursa olsun her string leaf `Strong`.
    UnkIn,
    Block(Bt),
    Source(Bt),
    ToolInput,
    Other,
}

#[derive(Clone, Copy)]
struct Oc {
    ctx: Ctx,
    assistant: bool,
    unit: u32,
    /// `source.type == "text"` (Source baglaminda).
    src_text: bool,
}

const ATTRIBUTION: &[u8] = b"x-anthropic-billing-header:";

fn raw<'a>(w: &Walker, body: &'a [u8], leaf: u32) -> &'a [u8] {
    &body[w.leaves[leaf as usize].range()]
}

fn block_type(w: &Walker, body: &[u8], o: usize) -> Result<Bt, Error> {
    let ob = &w.objs[o];
    if ob.ty == NONE || w.leaves[ob.ty as usize].flags & F_BS != 0 {
        return Err(Error::UnknownBlockType); // tipsiz ya da escape'li tip: parser-differential
    }
    Ok(match raw(w, body, ob.ty) {
        b"text" => Bt::Text,
        b"image" => Bt::Image,
        b"document" => Bt::Document,
        b"tool_use" => Bt::ToolUse,
        b"tool_result" => Bt::ToolResult,
        b"thinking" => Bt::Thinking,
        b"redacted_thinking" => Bt::Redacted,
        b"search_result" => Bt::Generic,
        b"server_tool_use" | b"web_search_tool_result" | b"web_fetch_tool_result" | b"mcp_tool_use" | b"mcp_tool_result" | b"container_upload" | b"compaction" => Bt::Opaque,
        t if t.ends_with(b"code_execution_tool_result") => Bt::Opaque,
        _ => Bt::Unknown,
    })
}

/// Blok baglami; bilinmeyen tip `--strict`'te hata, aksi halde `Unk` + tip leaf'i sayac listesine.
fn block_ctx(w: &Walker, body: &[u8], o: usize, strict: bool, unk: &mut Vec<u32>) -> Result<Ctx, Error> {
    match block_type(w, body, o)? {
        Bt::Unknown if strict => Err(Error::UnknownBlockType),
        Bt::Unknown => {
            unk.push(w.objs[o].ty);
            Ok(Ctx::Unk)
        }
        bt => Ok(Ctx::Block(bt)),
    }
}

/// Leaf'in key'i `..._id` mi (walker yalniz tanidigi key'leri verir; `container_id` gibi digerleri icin value'dan geriye bakilir).
/// Escape'li key eslesmez -> taranir (guvenli yon).
fn key_ends_id(body: &[u8], start: usize) -> bool {
    let ws = |c: u8| matches!(c, b' ' | b'\t' | b'\n' | b'\r');
    let mut j = start.saturating_sub(1); // value'nun acilis tirnagi
    while j > 0 && ws(body[j - 1]) {
        j -= 1;
    }
    if j == 0 || body[j - 1] != b':' {
        return false;
    }
    j -= 1;
    while j > 0 && ws(body[j - 1]) {
        j -= 1;
    }
    j > 0 && body[j - 1] == b'"' && body[..j - 1].ends_with(b"_id")
}

/// Her leaf icin `(sinif, birim)`; `out` yeniden kullanilir. `w` = `body` uzerinde tamamlanmis walker.
/// Yeniden kullanilan nesne-baglam tamponu (istek basina tahsis yok).
#[derive(Default)]
pub struct Classifier {
    oc: Vec<Oc>,
    strict: bool,
    unk: Vec<u32>,
}

impl Classifier {
    pub fn new() -> Self {
        Self::default()
    }
    pub fn set_strict(&mut self, on: bool) {
        self.strict = on;
    }
    pub fn classify(&mut self, w: &Walker, body: &[u8], out: &mut Vec<LeafInfo>) -> Result<(), Error> {
        self.unk.clear();
        classify_into(w, body, out, &mut self.oc, self.strict, &mut self.unk)
    }
    /// Son `classify`da bulunan bilinmeyen tipli bloklarin `type` leaf indeksleri.
    pub fn unknown(&self) -> &[u32] {
        &self.unk
    }
}

pub fn classify(w: &Walker, body: &[u8], out: &mut Vec<LeafInfo>) -> Result<(), Error> {
    classify_into(w, body, out, &mut Vec::new(), false, &mut Vec::new())
}

fn classify_into(w: &Walker, body: &[u8], out: &mut Vec<LeafInfo>, oc: &mut Vec<Oc>, strict: bool, unk: &mut Vec<u32>) -> Result<(), Error> {
    if !w.top_obj {
        return Err(Error::BadShape);
    }
    let n = w.objs.len();
    oc.clear();
    oc.reserve(n);
    oc.push(Oc { ctx: Ctx::Root, assistant: false, unit: 0, src_text: false });
    let mut unit = 0u32;
    let mut prev_asst = true; // ilk assistant-disi oge birim 1'i acar
    for o in 1..n {
        let ob = &w.objs[o];
        let p = oc[ob.parent as usize];
        let h = ob.holder;
        let mut c = Oc { ctx: Ctx::Other, assistant: p.assistant, unit: p.unit, src_text: false };
        c.ctx = match p.ctx {
            Ctx::Root => Ctx::Top,
            Ctx::Top => match h {
                walk::MESSAGES => {
                    if ob.flags & O_ROLE_NS != 0 || ob.role == NONE || w.leaves[ob.role as usize].flags & F_BS != 0 {
                        return Err(Error::UnknownRole);
                    }
                    let asst = match raw(w, body, ob.role) {
                        b"assistant" => true,
                        b"user" | b"system" => false, // messages ici role:"system" (Claude Code 2.1.332/2.1.333): user ile ayni kural
                        _ => return Err(Error::UnknownRole),
                    };
                    if asst || prev_asst {
                        unit += 1;
                    }
                    prev_asst = asst;
                    c.assistant = asst;
                    c.unit = unit;
                    Ctx::Msg
                }
                walk::SYSTEM => match block_ctx(w, body, o, strict, unk)? {
                    Ctx::Block(Bt::Text) => Ctx::SysBlock,
                    Ctx::Unk => Ctx::Unk,
                    _ => return Err(Error::UnknownBlockType), // bilinen ama system'de gecersiz tip (image, tool_use, ...)
                },
                walk::TOOLS => Ctx::Tools,
                walk::METADATA | walk::CACHE_CONTROL => Ctx::Opaque,
                _ => Ctx::Other,
            },
            Ctx::Msg => match h {
                walk::CONTENT => block_ctx(w, body, o, strict, unk)?,
                walk::CACHE_CONTROL => Ctx::Opaque,
                _ => Ctx::Other,
            },
            Ctx::Block(Bt::Opaque) => Ctx::Opaque,
            Ctx::Block(bt) => match h {
                walk::CACHE_CONTROL => Ctx::Opaque,
                walk::SOURCE => {
                    c.src_text = ob.ty != NONE && raw(w, body, ob.ty) == b"text";
                    Ctx::Source(bt)
                }
                walk::INPUT if bt == Bt::ToolUse => Ctx::ToolInput,
                walk::CONTENT if bt == Bt::ToolResult || bt == Bt::Generic => block_ctx(w, body, o, strict, unk)?,
                _ => Ctx::Other,
            },
            Ctx::Source(_) => match h {
                walk::CONTENT => block_ctx(w, body, o, strict, unk)?,
                _ => Ctx::Other,
            },
            Ctx::SysBlock | Ctx::Other => match h {
                walk::CACHE_CONTROL | walk::METADATA => Ctx::Opaque,
                _ => Ctx::Other,
            },
            Ctx::Unk | Ctx::UnkIn => Ctx::UnkIn,
            k @ (Ctx::Opaque | Ctx::Tools | Ctx::ToolInput) => k,
        };
        oc.push(c);
    }

    out.clear();
    out.reserve(w.leaves.len());
    for l in &w.leaves {
        let c = oc[l.obj as usize];
        let text = if c.assistant { Class::Assistant } else { Class::Text };
        let k = l.key;
        let universal = |dflt: Class| match k {
            walk::TYPE | walk::ID | walk::TOOL_USE_ID | walk::NAME | walk::MODEL | walk::AUTHORIZATION_TOKEN => Class::Opaque,
            walk::SIGNATURE => Class::Reasoning,
            _ => dflt,
        };
        let class = match c.ctx {
            Ctx::Root => Class::Opaque,
            Ctx::Opaque => Class::Opaque,
            Ctx::Tools => {
                if k == walk::DESCRIPTION {
                    Class::Strong
                } else {
                    Class::Opaque
                }
            }
            Ctx::ToolInput => {
                if c.assistant {
                    Class::Assistant
                } else {
                    Class::Strong
                }
            }
            Ctx::Top => match k {
                walk::SYSTEM => Class::Text,
                _ => universal(Class::Strong),
            },
            Ctx::Msg => match k {
                walk::CONTENT => text,
                walk::ROLE => Class::Opaque,
                _ => universal(Class::Strong),
            },
            Ctx::SysBlock => match k {
                walk::TEXT => {
                    if body[l.range()].starts_with(ATTRIBUTION) {
                        Class::Opaque
                    } else {
                        Class::Text
                    }
                }
                _ => universal(Class::Strong),
            },
            Ctx::Block(bt) => match (bt, k) {
                (_, walk::TYPE) => Class::Opaque,
                (Bt::Opaque, _) => Class::Opaque,
                (Bt::Text, walk::TEXT) => text,
                (Bt::ToolUse, walk::INPUT) => {
                    if c.assistant {
                        Class::Assistant
                    } else {
                        Class::Strong
                    }
                }
                (Bt::ToolResult, walk::CONTENT) => text,
                (Bt::Thinking, walk::THINKING | walk::SIGNATURE | walk::DATA) | (Bt::Redacted, walk::DATA | walk::SIGNATURE) => Class::Reasoning,
                _ => universal(Class::Strong),
            },
            Ctx::Source(_) => match k {
                walk::DATA => {
                    if c.src_text {
                        text
                    } else {
                        Class::Opaque // base64 gorsel/PDF: taranmaz
                    }
                }
                walk::CONTENT => text,
                _ => universal(Class::Strong),
            },
            Ctx::Other => universal(Class::Strong),
            Ctx::UnkIn => Class::Strong, // hariclar yalniz blogun kendi seviyesinde; ic `data`/`id` sizinti olmasin
            // SPEC §3.2 (3): `type`/`id`/`*_id`/`signature`/`data` degerleri disinda her string leaf Strong
            Ctx::Unk => match k {
                walk::TYPE | walk::ID | walk::TOOL_USE_ID | walk::DATA => Class::Opaque,
                walk::SIGNATURE => Class::Reasoning,
                _ if key_ends_id(body, l.start as usize) => Class::Opaque,
                _ => Class::Strong,
            },
        };
        if matches!(class, Class::Text | Class::Strong | Class::Assistant) && l.flags & F_BAD != 0 {
            return Err(Error::BadEscape);
        }
        out.push(LeafInfo { class, unit: c.unit });
    }
    Ok(())
}
