# 01 - Existing landscape: local PII/secret redaction proxies for LLM clients

Research date: 2026-11-30. Method: web search + fetching each project's own README/docs.

Evidence labels used below:
- **[V]** = read on the project's own page/docs during this research (still self-reported by the project; nothing was run or benchmarked by us).
- **[3P]** = third-party source only (blog, vendor comparison, search summary).
- **[U]** = unverified / from memory / inferred.
- "n/s" = not stated on the source page.

## 1. TL;DR

1. The category is crowded with tiny projects (0-100 stars) but has no dominant, mature tool. The best-known open one is PasteGuard (849 stars); it is a Bun proxy plus a Python GLiNER detector in a Docker image, i.e. not small.
2. Everyone hits the same wall: secrets + structured PII (regex + checksum) cost microseconds-to-milliseconds and ~10 MB RAM; names/addresses need an NER model that costs 280 MB-1.4 GB disk, 500 MB-1 GB RAM and 0.1-5 s per agent turn on CPU.
3. Multilingual is the weakest axis everywhere. No surveyed local proxy documents coverage for TR/JA/KO/HI. Presidio has TR/KR/IN/DE/ES ID recognizers but none for Japan, and is English-first for NER.
4. Reversible streaming restore is solved in several small projects but is broken or absent in the big gateways (LiteLLM open bugs, Portkey irreversible by design, Cloudflare flag/block only).
5. Reusable rule sets with permissive licenses exist: gitleaks (MIT, ~222 rules), Betterleaks (MIT), Kingfisher (Apache-2.0, 503 rules, Rust crates), Titus (Apache-2.0, 487 rules), Presidio recognizers (MIT). Avoid TruffleHog (AGPL-3.0) and llm-proxy-pii-rust (AGPL-3.0).

## 2. PII frameworks and gateways (not local-agent-first)

| Tool | Lang / license | Detection | Human languages | Reversible | Streaming | Footprint / latency | Weaknesses |
|---|---|---|---|---|---|---|---|
| **Microsoft Presidio** | Python / MIT, 12.1k stars [V] | Regex + checksum + context words; NER via spaCy / Stanza / transformers [V] | English by default; each recognizer supports one language; per-language NLP model must be added. Country recognizers exist for TR (`TR_NATIONAL_ID`, plate), KR (RRN, FRN, BRN, passport, licence), IN (PAN, Aadhaar, GSTIN, voter, passport), DE (9 entities), ES (NIF, NIE, passport). **No Japan.** [V] | Anonymizer has operators; reversibility n/s on repo page [U: encrypt/decrypt operator exists] | Library, not a proxy | n/s on page. spaCy `en_core_web_lg` is the usual default, several hundred MB [U] | "No guarantee that Presidio will find all sensitive information" [V]. Python + model stack is heavy. Docs warn full-width CJK digits/letters defeat ASCII patterns unless normalized [V] |
| **LLM Guard (ProtectAI)** | Python / MIT, 3.2k stars [V] | Anonymize scanner = BERT NER (`dslim/bert-base-NER`, Chinese variant, AI4Privacy DeBERTa/DistilBERT) + regex [3P from docs] | English + Chinese; docs caveat that entity detection is effectively English-only [3P] | Yes: Vault + Deanonymize scanner [3P] | Library | Docs benchmark: Anonymize 177 ms avg on m5.xlarge, 129 ms with ONNX [3P quoting official docs] | **No longer developed or maintained** ("This project and its associated models on Hugging Face are no longer under active development") [V] |
| **LiteLLM Presidio guardrail** | Python / (LiteLLM core MIT [U]) | Delegates to Presidio; MASK or BLOCK per entity [V] | `presidio_language` default `en`, per-request override [V] | `output_parse_pii` swaps placeholders back [V] | Docs page says nothing on streaming [V]. Open bugs: #46087 (Anthropic `/v1/messages` streams never restored), #49638 (`stream=true` produces unnumbered tokens so restore cannot match), #22821 [3P: issue titles/summaries, not read in full] | Needs **separate Presidio Analyzer and Anonymizer containers** [V]; "analyzer latency grows with payload size", chunks at 500 kB [V] | Heavy multi-container setup; streaming restore unreliable; placeholders renumber per request (#41600) [3P]. "Secret Detection/Redaction" is listed as Enterprise-only [V] |
| **Kong AI Sanitizer** | Kong plugin / **Enterprise only** [V] | External "AI PII Anonymizer Service" Docker container, spaCy NLP + custom regex [V] | Per-language images: EN, ES, FR, DE, IT, **JA, KO**, PT, **TR** [V]. No Hindi listed | Optional restore in responses [V] | n/s [V] | Container per language; n/s | Closed, server-side, not for a laptop |
| **Portkey (now "Prisma AIRS AI Gateway")** | TS gateway; MIT for OSS gateway [3P] | Own "Pro PII", partners (Patronus, Pangea, Bedrock, Azure, Lakera), custom regex [3P from docs] | n/s | **No**: "Redaction is irreversible by design" [3P quoting Portkey docs] | n/s | Cloud/gateway | PII redaction reported as enterprise feature in OSS build [3P, interested source] |
| **Cloudflare AI Gateway DLP** | SaaS [V] | Cloudflare DLP profiles (predefined + custom) [V] | n/s | **No redact action at all**: only Flag or Block (HTTP 400) [V] | Response scanning "buffers the full streamed response before scanning" [V] | Cloud; data leaves the machine before inspection | Not local, not reversible |
| **Lakera Guard (Check Point)** | SaaS; self-host needs enterprise license [3P] | ML classifiers; PII + secrets detectors [3P] | "100+ languages", "<50 ms" are vendor claims [3P, unverified] | Detect/flag API; redaction mentioned by reviewers [3P] | n/a (API call) | Cloud API | Closed; sends prompts to a third party, which defeats the purpose here |
| **Nightfall** | SaaS + endpoint agent [3P, all from vendor site] | ML detectors | n/s | Coding-agent hooks (Cursor, Claude Code, VS Code) documented as scan + block; redaction only stated for browser chat apps [3P] | n/a | Agent claimed ~1% CPU, 50 MB RAM [3P vendor claim] | Closed, enterprise, MDM-oriented |
| **anonLLM** | Python / MIT, 80 stars [V] | n/s; names, emails, phones only [V] | n/s | Yes [V] | Library, OpenAI only in examples | n/s | Toy scope, 35 commits |
| **CodeGate (Stacklok)** | Python / Apache-2.0, 789 stars [V] | Secrets redaction + PII redact/unredact [V] | n/s | PII yes [V] | n/s | Docker | **Archived 2025-06-05**, "experimental project and is no longer maintained" [V] |
| **OpenAI Privacy Filter (OPF)** | Model / Apache-2.0 [V] | Token classifier, 8 labels: person, address, email, phone, url, date, account_number, secret [V] | "Primarily English; selected multilingual robustness evaluation reported"; warns of drops on "non-English text, non-Latin scripts" [V] | n/a (detector) | n/a | "1.5B parameters total and 50M active" [V]. Downstream users report ~809 MB (Omna) to 1.4 GB (8-bit MLX) downloads and 0.5-1.5 s per message on CPU [V on those repos] | Too big and too slow for a "tiny" default; fixed taxonomy; misses novel secret formats [V] |

## 3. Local reversible proxies aimed at coding agents

| Project | Lang / license / stars | Detection | Human languages | Reversible + streaming | Footprint / latency (self-reported) | Weaknesses |
|---|---|---|---|---|---|---|
| **PasteGuard** (sgasser) | Bun + Hono proxy, Python detector / Apache-2.0 / 849 [V] | Checksums + format checks (python-stdnum) + GLiNER `urchade/gliner_multi_pii-v1`; "GLiNER is currently the only backend" [V]. Secrets list given, method n/s [V] | "Detection is multilingual", no list, no per-language config [V] | Yes; restores "supported placeholders", incl. streaming [V] | n/s on current pages. Old Show HN figure "~500 MB RAM, 10-50 ms" predates the GLiNER rewrite [3P, stale]. Docker-only all-in-one image | Two runtimes in a container; detector reached over HTTP on :5002; a SIGSEGV workaround is documented for 0.9.3 [V]. Older descriptions saying "Presidio, 24 languages" are outdated [3P] |
| **Kiji Privacy Proxy** (Dataiku) | Go (CGO) + Node + Python + Rust toolchain / Apache-2.0 / 461 [V] | Quantized DistilBERT on ONNX Runtime, 26 PII types, custom regex [V] | n/s [V] | Yes (realistic fake values, restored); streaming n/s [V] | Linux tarball ~150 MB, macOS DMG ~400 MB; "sub-100ms latency for most requests" [V] | MITM cert + PAC; desktop app macOS-only; heavy build chain [V] |
| **llm-proxy-pii-rust** (francesco-stimola) | Rust / **AGPL-3.0-or-later** + commercial / 1 [V] | Deterministic: email, Luhn cards, IBAN mod-97, API keys by prefix, phones (`phonenumber` crate), national IDs for 10 countries (US IT GB ES FR DE NL PT LV CN), VAT for 5. Optional NER: XLM-RoBERTa-base-NER-HRL (ONNX), optional GLiNER multi PII int8 [V] | NER "10 languages" (not listed). IDs: no TR/JA/KO/IN [V] | Per-request vault; incremental SSE restore incl. split placeholders; `tool_calls` args; native Anthropic `/v1/messages` [V] | **Structured-only: ~10 MB RAM, ~20 ms per 22.3 KiB Claude Code turn. Hybrid NER: ~563 MB RAM, ~4.7 s per turn (2.5-7.1 s)**; both models ~1073 MB (debug build, one laptop) [V] | Best published numbers on the NER cost cliff. GLiNER int8 Person recall 0.58 vs XLM-R 0.83 [V]. False positives (11-digit numbers, IPv4-like strings). AGPL: do not copy code |
| **Cover** (DavidCarliez) | Go, no cgo / Apache-2.0 / 63 [V] | Regex + built-in detectors + key-aware rules (JSON keys, headers, cookies, query, form). Optional llama.cpp Qwen2.5-0.5B (~490 MB GGUF) [V] | n/s [V] | Yes for pseudonymize/placeholder; SSE restore for OpenAI Responses, Chat Completions, Anthropic; tool args buffered until complete [V] | n/s | Single-line matching only; optional model skips strings outside 8-2000 bytes [V] |
| **Tokenhush** (fregie) | Go, `CGO_ENABLED=0` / Apache-2.0 / 7 [V] | Six detectors: vendor prefixes, JWT, PEM, Luhn cards, email; entropy **off by default** [V] | None documented; no national IDs [V] | Yes, `__PII_<type>_<digest>__`; **buffers whole response incl. SSE, "nothing streams token-by-token"** [V] | Single binary; "measured overhead is not published yet" [V] | Misses base64/hex/URL-encoded secrets and secrets in JSON keys; entropy "false positives on real agent traffic broke function calling" [V] |
| **ai-privacy-cloak** (miloshke) | Go 1.23 / MIT / 2 [V] | Regex + Shannon entropy + checksums (Luhn, IBAN, ABA); "no ML dependency" [V] | n/s; names/addresses explicitly deferred [V] | `{{TYPE_n}}` placeholders, TTL vault; token-level incremental streaming restore incl. tool-call args [V] | "worst-case p95 latency ~120 µs" on its own 21-case corpus [V] | "Early scaffold / MVP. Not production-ready"; skips fields named `id`, `type` etc. [V] |
| **ai-proxy** (lee-to; fork abdullayevbahrom) | Rust 1.85 / MIT / 0 on fork [V] | Regex + entropy + structural (JWT, connection strings, .env); optional local model or OPF, off by default [V] | n/s [V] | Default masking is **one-way** (`sk-***...***xyz`); opt-in placeholders restore only email/phone by default; SSE rolling buffer [V] | n/s | Optional MITM mode with local CA for subscription traffic; silent fallback to regex-only [V] |
| **llm-redact-proxy** (CupOfGeo) | Python / MIT / 0 [V] | ~35 gitleaks-derived regexes on raw bytes + OPF MLX 8-bit [V] | English-centric (OPF) | Keyed BLAKE2b placeholders, in-memory map (4096 cap), SSE restore across chunk splits [V] | 1.4 GB model; "roughly 0.7 s per 6 KB on M-series" [V] | Apple Silicon only. Documents the **rehydration-oracle** risk of un-redacting into tool calls [V] |
| **PrivAiTe** (crp4222) | Python 3.11 / BSD-3 / 73 [V] | Presidio + OPF (default), own MiniLM model, or model-free `light` preset [V] | EN + FR spaCy models installed; benchmark English only [V] | Yes incl. streamed content, tool calls, reasoning; secrets and cards permanently redacted [V] | Docker image ~3 GB; model ~900 MB; median 17-196 ms per document by preset (M1 Pro) [V] | Binds `0.0.0.0` by default, gateway routes accept requests without key [V] |
| **Rehydra SDK** | TS/Node [U: inferred from npm layout] / MIT / 111 [V] | Regex + ~280 MB quantized NER (ONNX) + secret detection [V] | n/s; regex rules skew UK/FR [V] | AES-256-GCM vault; sentence-buffered streaming [V] | 280 MB model; no latency numbers [V] | "Codex can't use it" (Responses API unsupported); Cursor unsupported [V] |
| **Omna** (gaurjin) | Python shell MIT + **binary-only engine** / 1 [V] | 240 secret rules, checksums, 50 international ID formats (incl. Aadhaar, PAN, UPI), name lists (US + Indian), ~64 MB compact model on by default, OPF ~809 MB opt-in [V] | n/s [V] | PII reversible (encrypted registry); secrets restored in text but not tool calls by default; streams relayed [V] | "16 ms to mask a 68 KB request"; compact model ~15 ms/message; OPF 0.5 s typed message, 14 s per 64 KB [V] | Engine closed; telemetry on by default; thinking blocks not masked; fail-open via PAC [V] |
| **CloakPipe** (rohansx) | Rust / MIT / 52 [V] | Regex default; optional `ner` feature (ONNX GLiNER-PII) [V] | n/s | Reversible on MCP tool-call args [V] | Policy eval ~0.05 ms p99 [V] | Now positioned as an MCP gate, not an LLM HTTP proxy; no SSE [V] |
| **LocalGuard** (Lexus2016) | n/s / **no license, no source visible** / 5 [V] | "Pattern matching plus an on-device AI model" [V] | n/s | Yes [V] | n/s | Paid (EUR 49/yr); effectively closed [V] |
| **phantom-secrets** | Rust / MIT [V] | Different approach: real secrets live in keychain, `.env` holds `phm_` tokens, proxy injects at egress [V] | n/a | n/a | n/s | Does not scan prompts; no PII [V] |
| **LLM-Sentinel** (raaihank) | Go / MIT / 3 [V] | "80+ patterns" [V] | n/s | One-way (`[EMAIL_MASKED]`) [U: inferred] | 10-17 ms on blocked requests [V] | Last changelog 2025-09 [V] |

Others seen but not examined: yatuk/tamga (Go, 46), sphragis-oss/sphragis (Go, 9), ranajahanzaib/agent-egress-firewall, werbot/shade, carbon-evolution/llm-firewall, SieveAI-dev/sieve, pokrovai/pokrov, niclasedge/rust-redactor, noxway/privacy-guard-proxy [3P, GitHub topic listing only].

## 4. Secret scanners (source of rules, not proxies)

| Tool | Lang / license | Rules | Engine notes | Embeddable | Status / caveat |
|---|---|---|---|---|---|
| **gitleaks** | Go / **MIT**, 31.4k stars [V] | ~222 `[[rules]]` in `config/gitleaks.toml` (auto-generated file) [V, count approximate] | Regex + keywords prefilter + entropy + allowlists [U for detail] | Go | "Gitleaks is feature complete... I'm shifting my focus to Betterleaks"; security patches only [V] |
| **Betterleaks** | Go / **MIT** [V] | Count n/s; TOML `[[rules]]` with `id`, `regex`, `keywords`; filter/validation logic in **Expr** (expr-lang) [V] | Aho-Corasick keyword filter + RE2; BPE-token "rarity" filter to cut natural-language false positives [V] | Go library (`ScanString`); experimental C/Rust/Node bindings [V] | v2 in flux; Expr filters are not portable as plain data |
| **Kingfisher** (MongoDB) | Rust / **Apache-2.0** [V] | 503 bundled; "Betterleaks is the main catalog" + selected Veles detectors + first-party [V] | Multithreaded Vectorscan; loads Betterleaks TOML and own YAML [V] | README lists `kingfisher-scanner`, `kingfisher-rules`, `kingfisher-core` crates [V]; a third-party page claims no crates.io package [3P] - check before depending | Vectorscan is a C++ dependency (build + binary size cost) [U]. Live validation is on by default in the CLI [3P] |
| **Titus** (Praetorian) | Go / **Apache-2.0** [V] | 487 rules "drawn from NoseyParker and Kingfisher", YAML [V] | Hyperscan/Vectorscan with pure-Go fallback [V] | Go library [V] | Successor to Nosey Parker |
| **Nosey Parker** | Rust / Apache-2.0 [3P] | YAML rules with examples [U] | Hyperscan | - | Archived 2026-04-24, points to Titus [3P] |
| **ripsecrets** | Rust / **MIT** [V] | Small pattern list in `src/lib.rs` (count n/s) + probabilistic "random string assigned to secret-named variable" heuristic [V] | One combined regex fed to ripgrep machinery; claims 95x faster than trufflehog on one repo [V] | Rust | Quiet since 2025 [3P]. The combined-regex + randomness-test design is the closest fit for a hot-path scanner |
| **detect-secrets** (Yelp) | Python / **Apache-2.0** [V] | 27 plugins: regex, Base64/Hex entropy (limits 4.5 / 3.0), KeywordDetector [V] | Python | Python only | Useful as a reference for entropy thresholds and keyword lists |
| **TruffleHog** | Go / **AGPL-3.0** since v3 [V] | 700-800+ detectors with live verification [V] | Go code detectors, not data rules | - | **Do not copy**: AGPL, and detectors are code not a rule file |

## 5. Cross-cutting findings

- **The NER cost cliff is the central design problem.** Same Rust proxy, same machine: ~10 MB / ~20 ms structured-only versus ~563 MB / ~4.7 s with XLM-R NER per 22 KiB agent turn [V, llm-proxy-pii-rust]. OPF-based tools report 0.5-14 s per message on CPU [V, Omna, llm-redact-proxy]. Only Omna claims a small model (~64 MB, ~15 ms) and it is closed [V].
- **Agent turns are large and repetitive.** llm-redact-proxy caches detection per content block so only new text is scanned [V]. This is the cheapest latency win available and almost nobody else does it.
- **Entropy detection breaks agents.** Tokenhush turned it off because false positives "broke function calling" [V]; cloak calls it its most false-positive-prone rule [V]. Coding traffic is full of hashes, UUIDs, base64 and lockfiles.
- **Streaming restore must handle placeholders split across SSE chunks, and tool-call argument deltas** (JSON-escaped). Done by cloak, Cover, llm-proxy-pii-rust, llm-redact-proxy; got wrong by LiteLLM [3P] and avoided by Tokenhush (buffers everything) [V].
- **Stable placeholders matter.** LiteLLM renumbers per request (#41600) [3P]. Digest-derived placeholders (Tokenhush, llm-redact-proxy) keep the same text across turns [V]; this should also keep provider prompt caches valid [U: our inference, not stated by any source].
- **Restoring secrets into tool calls is a rehydration oracle** for prompt injection [V, llm-redact-proxy]. Several projects therefore restore PII but not secrets in tool calls (Omna, PrivAiTe, ai-proxy) [V].
- **Subscription/OAuth logins and Cursor are the hard clients.** Base-URL proxies cover API-key mode; Codex subscription traffic needs MITM + CA trust (ai-proxy) [V]; Cursor agent traffic ignores base URLs (Tokenhush, Rehydra, Omna) [V]. Claude Code subscription via `ANTHROPIC_BASE_URL` was reported as needing hooks in one fork [3P, unverified].
- **Not scanned by most:** base64/hex-encoded secrets, JSON keys, images/PDFs, model thinking blocks [V, various].

## 6. The unfilled gap

No surveyed project combines all of:

1. **One static binary, no Python, no Docker, no mandatory model download** - only Tokenhush, cloak, Cover, ai-proxy qualify, and they have thin detection.
2. **A full secret rule catalogue** (hundreds of rules with keyword prefilter) - the small proxies ship 6-80 patterns; only Omna claims 240 and it is closed.
3. **Multilingual structured PII with checksums beyond US/EU** - nobody local covers TR (TCKN), JP (My Number), KR (RRN), IN (Aadhaar/PAN) together. Presidio has the logic for TR/KR/IN/DE/ES but lives in Python; Japan is missing even there.
4. **Names/addresses in non-Latin scripts at low cost** - every option is either English-centric (OPF, bert-base-NER) or 280 MB-1 GB (GLiNER multi, XLM-R). Unsolved in this landscape.
5. **Correct incremental SSE restore** for Anthropic Messages + OpenAI Chat + OpenAI Responses including tool-call arguments.
6. **Published, reproducible latency/RAM numbers.** Most projects publish none; those that do use one laptop and their own corpus.

A defensible position: structured tier (secrets + checksum-validated IDs + phones + emails for many locales) as the always-on default in a ~10 MB-RAM binary, with name/address NER as an optional, separately downloaded tier. That matches where the measured costs actually are.

## 7. What we can reuse

| Asset | License | How to use | Caveat |
|---|---|---|---|
| gitleaks `config/gitleaks.toml` (~222 rules) | MIT | Import as data: id, regex, keywords, entropy, allowlists. Keep the MIT notice | Frozen (feature complete). Go RE2 syntax; should port to Rust `regex` with few changes [U] |
| Betterleaks `config/betterleaks.toml` | MIT | Newer superset by the same author; same TOML shape | Filters are Expr expressions; need an Expr subset or manual porting |
| Kingfisher rules / `kingfisher-rules` crate | Apache-2.0 | 503 rules, loads Betterleaks TOML natively; could be a direct Rust dependency | Verify crates exist on crates.io; license of the bundled Betterleaks/Veles-derived rules not stated on the README [V]; Vectorscan build weight [U] |
| Titus rules (487, YAML) | Apache-2.0 | Alternative catalogue with Nosey Parker lineage (rules carry examples usable as tests [U]) | Overlaps Kingfisher |
| ripsecrets | MIT | Design reference: single combined regex + randomness test gated on variable name | Small pattern list |
| detect-secrets | Apache-2.0 | Entropy limits (4.5 base64 / 3.0 hex), keyword lists | Python |
| Presidio predefined recognizers | MIT | Port regex + checksum + context words for TR, KR, IN, DE, ES, IT, PL, FI, SE, SG, AU, etc. | Context words are per-language; no Japan; normalize full-width CJK first |
| `phonenumber` crate (libphonenumber port) | n/s here [U: Apache-2.0] | Phone validation, as used by llm-proxy-pii-rust | Metadata adds binary size [U] |
| python-stdnum | [U: LGPL-2.1+, from memory] | Reference for national ID checksum algorithms only | Do not copy code without checking the license; algorithms themselves are public |
| OpenAI Privacy Filter | Apache-2.0 | Optional heavy tier | 1.5B params, English-first |
| `urchade/gliner_multi_pii-v1` | [U: Apache-2.0, from memory] | Optional multilingual NER tier (PasteGuard's choice) | int8 Person recall 0.58 in one test [V, llm-proxy-pii-rust] |
| **Do not reuse** | | TruffleHog (AGPL-3.0), llm-proxy-pii-rust (AGPL-3.0), LocalGuard (no license), Omna engine (binary-only) | |

## 8. Not verified / open questions

- Actual rule count of Betterleaks; exact gitleaks count (222 is a model-assisted count of the raw file).
- PasteGuard image size, RAM and latency after the GLiNER rewrite (no current figures found).
- Whether Claude Code subscription (OAuth) traffic passes cleanly through an `ANTHROPIC_BASE_URL` proxy.
- Lakera, Nightfall and Portkey details come from vendor or competitor pages only.
- Small multilingual NER candidates (model size vs recall for TR/JA/KO/HI) were out of scope here and are the key unknown for gap item 4.
- All latency/RAM figures are self-reported by each project on its own hardware; none were reproduced.

## 9. Sources

- https://github.com/sgasser/pasteguard , https://github.com/sgasser/pasteguard/blob/main/docs/installation.mdx , https://news.ycombinator.com/item?id=46574406
- https://github.com/microsoft/presidio , https://presidio.dataprivacystack.org/supported_entities/ , https://presidio.dataprivacystack.org/analyzer/languages/
- https://github.com/protectai/llm-guard , https://protectai.github.io/llm-guard/input_scanners/anonymize/
- https://docs.litellm.ai/docs/proxy/guardrails/pii_masking_v2 , https://github.com/BerriAI/litellm/issues/46087 , /issues/49638 , /issues/22821 , /issues/41600
- https://developer.konghq.com/plugins/ai-sanitizer/
- https://portkey.ai/docs/product/guardrails/pii-redaction
- https://developers.cloudflare.com/ai-gateway/features/dlp/
- https://appsecsanta.com/lakera , https://www.nightfall.ai/products/ai-security
- https://github.com/fsndzomga/anonLLM , https://github.com/stacklok/codegate
- https://github.com/openai/privacy-filter
- https://github.com/dataiku/kiji-proxy
- https://github.com/francesco-stimola/llm-proxy-pii-rust
- https://github.com/DavidCarliez/cover , https://github.com/fregie/tokenhush , https://github.com/miloshke/ai-privacy-cloak
- https://github.com/abdullayevbahrom/ai-proxy , https://github.com/CupOfGeo/llm-redact-proxy , https://github.com/crp4222/PrivAiTe
- https://github.com/rehydra-ai/rehydra-sdk , https://github.com/gaurjin/omna-plugin , https://github.com/rohansx/cloakpipe
- https://github.com/Lexus2016/LocalGuard , https://github.com/SAY-5/phantom-secrets , https://github.com/raaihank/llm-sentinel
- https://github.com/topics/pii-redaction?l=go
- https://github.com/gitleaks/gitleaks , https://raw.githubusercontent.com/gitleaks/gitleaks/master/config/gitleaks.toml
- https://github.com/betterleaks/betterleaks , https://github.com/mongodb/kingfisher , https://github.com/praetorian-inc/titus
- https://github.com/sirwart/ripsecrets , https://github.com/Yelp/detect-secrets , https://github.com/trufflesecurity/trufflehog
