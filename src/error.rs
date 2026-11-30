// SPDX-License-Identifier: Apache-2.0
//! Hata tipi. Her varyant sabit bir anlam tasir; hicbir hata deger, offset ya da placeholder id'si icermez (SPEC §3.16, invariant I7).

/// Fail-closed hatalari: hepsi dialect-native 400 + `x-should-retry: false` olarak doner (5xx degil: SDK'lar retry eder).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Error {
    /// Bozuk / kesik JSON ya da yapi hatasi.
    InvalidJson,
    /// Ayni nesnede taninan key iki kez (parser-differential).
    DuplicateKey,
    /// Derinlik > 128.
    TooDeep,
    /// Govde > 64 MB.
    TooLarge,
    /// Leaf sayisi siniri.
    TooManyLeaves,
    /// Taranacak leaf'te gecersiz escape.
    BadEscape,
    /// Beklenen govde sekli degil (ust duzey nesne degil, rolsuz mesaj, ...).
    BadShape,
    /// `type` eksik / string degil / escape'li, system'de gecersiz tip; `--strict` altinda bilinmeyen tip (SPEC §3.2).
    UnknownBlockType,
    /// `user` / `assistant` disinda rol.
    UnknownRole,
    /// Validator is butcesi (8 x govde) asildi.
    WorkBudget,
    /// Tek bir request kendi basina vault kayit (65 536) ya da bellek sinirini asiyor (birikim bunu uretmez: eskiler atilir, SPEC §3.11).
    VaultFull,
    /// Ayni id, farkli deger.
    IdCollision,
    /// OS CSPRNG yok.
    Rng,
}

impl Error {
    pub const fn message(self) -> &'static str {
        match self {
            Error::InvalidJson => "request body is not valid JSON",
            Error::DuplicateKey => "duplicate key in request object",
            Error::TooDeep => "JSON nesting is too deep",
            Error::TooLarge => "request body is too large",
            Error::TooManyLeaves => "request body has too many string values",
            Error::BadEscape => "invalid escape sequence in a scanned string",
            Error::BadShape => "request body does not have the expected shape",
            Error::UnknownBlockType => "unknown content block type",
            Error::UnknownRole => "unknown message role",
            Error::WorkBudget => "request is too expensive to scan",
            Error::VaultFull => "redaction table is full: one request has too many distinct sensitive values; shrink the context (/compact or /clear)",
            Error::IdCollision => "redaction id collision",
            Error::Rng => "no secure random source",
        }
    }
    pub const fn status(self) -> u16 {
        400
    }
    /// `x-should-retry: false` (SPEC §3.16).
    pub const HEADERS: [(&'static str, &'static str); 2] = [("content-type", "application/json"), ("x-should-retry", "false")];

    /// Anthropic hata zarfi (`{"type":"error","error":{...}}`).
    pub fn write_body(self, out: &mut Vec<u8>) {
        out.extend_from_slice(br#"{"type":"error","error":{"type":"invalid_request_error","message":"kakure: "#);
        out.extend_from_slice(self.message().as_bytes());
        out.extend_from_slice(br#""}}"#);
    }
    pub fn body(self) -> Vec<u8> {
        let mut v = Vec::with_capacity(160);
        self.write_body(&mut v);
        v
    }
}

impl core::fmt::Display for Error {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.write_str(self.message())
    }
}
impl std::error::Error for Error {}
