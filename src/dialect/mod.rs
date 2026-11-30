// SPDX-License-Identifier: Apache-2.0
//! Dialect'ler: leaf sinif tablosu (SPEC §3.2). M1: yalniz Anthropic Messages (+ `count_tokens`, ayni govde sekli).
pub mod anthropic;

/// Leaf sinifi (SPEC §3.2). `Assistant` hem assistant metnini hem `tool_use.input` (tool arguman) leaf'lerini kapsar.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Class {
    /// strong + weak/context + keyword-assignment + vault-pass (M1: strong detector'lar).
    Text,
    /// yalniz strong detector'lar + vault-pass.
    Strong,
    /// taze tespit yok, yalniz vault-pass.
    Assistant,
    /// 0 yazma (thinking / redacted_thinking / signature).
    Reasoning,
    /// 0 dokunus, taranmaz.
    Opaque,
}

#[derive(Clone, Copy)]
pub struct LeafInfo {
    pub class: Class,
    /// Vault-pass birimi (SPEC §3.10): system+tools = 0.
    pub unit: u32,
}
