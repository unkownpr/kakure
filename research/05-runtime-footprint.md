# 05 - Implementation language, libraries, footprint

Date: 2026-11-30. Scope: local LLM-API proxy that scans/rewrites JSON bodies and SSE responses.
Targets: static binary < 5-10 MB, idle RSS < 10-20 MB, ~0 idle CPU, < 5 ms p99 added latency at 200 KB.

Evidence labels: **[V]** read from the primary source in this session; **[S]** secondary/self-reported
(one project's PR or issue, blog); **[U]** unverified - my estimate or prior knowledge, not checked.
Nothing here was measured locally: this machine has no `cargo` or `go`. Every size/RSS estimate for
*our* binary is [U] until a skeleton is built (see "First milestone").

## 1. Recommendation in one screen

| Layer | Choice | Why |
|---|---|---|
| Language | Rust (stable, musl static on Linux) | Only option that meets size, RSS and regex speed together |
| Runtime | `tokio` current-thread, features `rt,net,time,io-util` only | One thread blocked in epoll/kqueue when idle; no worker pool |
| HTTP | `hyper` 1.x + `hyper-util`, `http1` client+server only; no axum, no reqwest | Proxy needs no router; HTTP/2 costs ~0.6 MB [S] |
| TLS upstream | `rustls` + `ring` provider (not aws-lc-rs) | aws-lc-rs costs ~1.3-1.4 MB more [S] |
| Trust roots | `rustls-platform-verifier` (macOS/Windows), OS bundle + `SSL_CERT_FILE` on Linux | Corporate TLS-inspection CAs live in the OS store |
| Matching | `aho-corasick` literal prefilter -> anchored `regex-automata` verification; `memchr` for structure | Avoids the weak spot of multi-regex lazy DFA (section 3) |
| JSON | Hand-written string-span scanner over raw bytes; no parse/re-serialize | Byte preservation for prompt cache + thinking signatures |
| Config | TOML, compiled lazily on first request | Human-edited pattern lists |
| Distribution | `dist` (cargo-dist): GitHub releases + shell/PowerShell installers + Homebrew tap + npm | One config generates all of them [V] |
| Launch model | `tool run -- claude` wrapper by default; `tool serve` for a daemon | Zero footprint when the wrapped tool is not running |
| ML tier | Separate optional sidecar binary, never linked into core | Smallest runtime option adds 3.8 MB + 8 MB model [S] |

Estimated core binary: **3-4.5 MB stripped** (range 2.5-6) [U]. Estimated idle RSS: **3-8 MB**, plus the
lazy-DFA cache (2 MiB default) once the first request has been scanned [U].

## 2. Language comparison

| Stack | Static binary | Idle RSS | Multi-pattern scan speed | Verdict |
|---|---|---|---|---|
| Rust hyper+rustls(ring) | 3.9-4.2 MB for comparable apps [S] | ~6 MiB (single worker) [S] | 100 MB/s - 1.8 GB/s [V] | Recommended |
| Go net/http | ~4.9 MB (`-s -w`, net/http+TLS+JSON) [S] | 6-8 MB fresh, 31-32 MB plateau after traffic [S] | 0.65-110 MB/s [V] | Fails latency goal on regex |
| Zig | very small [U] | very small [U] | no mature regex engine [U] | std TLS not production-grade [S] |
| C | smallest [U] | smallest [U] | Hyperscan/PCRE2 available | Memory-unsafe parser on untrusted input in a security tool |
| Bun `--compile` | 62 MB macOS / 81 MB Linux [S] | tens of MB [U] | JS regex, backtracking | 10x over size budget |
| Deno `compile` | 68 / 105 MB [S] | tens of MB [U] | same | same |
| Node SEA | 123-150 MB [S] | ~40-50 MB [U] | same | same |
| Python | needs interpreter or 20+ MB bundle [U] | 20-40 MB [U] | `re` backtracking | same, plus slow startup |

Rust data points (none is exactly our stack; all are tokio + rustls apps):
- dufs (hyper file server, TLS): ~7.4 MB -> ~3.9 MB stripped after `opt-level="s"` + ring [V, PR text; platform not stated].
- gtunnel (reqwest+tokio+ratatui, macOS arm64): 11.54 MB default -> 9.42 (strip) -> 6.72 (fat LTO, cgu=1)
  -> 5.64 (panic=abort) -> **4.20 MB** (ring instead of aws-lc-rs); gzip -9 2.16 MB [V, issue text].
- shane-o.dev dev server: 18 MB -> 14 (strip) -> 12 (opt z) -> 8.1 (lto) -> 7.9 (cgu=1) -> 7.0 (panic=abort) [S].
- Idle RSS: kube-rs watcher 6.3 MiB vs client-go 23.1 MiB, both pinned to one worker thread [S]. Blog
  figures for hyper vs net/http hello-world (9 vs 18 MB idle) agree in direction but are low-rigor [S].

Go: size is acceptable; two things disqualify it.
1. `regexp` is a pure Thompson NFA. rebar geometric mean 74.79 vs rust/regex 3.08 (lower is better) [V] -
   roughly 24x slower. A 200 KB body at ~30 MB/s is ~6.7 ms for a single pass, over budget before any I/O [derived].
2. Fixes are worse than the problem: coregex is pre-1.0 and an external audit found 16 correctness bugs
   (author's own report) [S]; Hyperscan bindings need cgo, which ends easy cross-compiles and static linking [U].
Also: one Go proxy reported RSS not returning below 31-32 MB after traffic, even with `madvdontneed=1` [S].

Zig: third-party reports list std TLS gaps (issuer CA status unverified, TLS 1.2 ECDSA rejection, handshake
failure on small records), and std.http does not accept a pluggable TLS implementation [S]. I/O API was
rewritten in 0.16 (`std.Io`) [S]. Not a base for a security-sensitive TLS client today.

Lighter Rust runtimes (may_minihttp, tiny_http, monoio): not recommended. tiny_http is synchronous
thread-per-connection with no client side; monoio is io_uring-first (Linux), we need macOS/Windows; all three
lack hyper's HTTP/1.1 edge-case coverage (chunked, 100-continue, upgrades). Size gain over trimmed hyper is
well under 1 MB [U]. Not researched in depth.

## 3. Regex / multi-pattern engines

rebar summary (github.com/BurntSushi/rebar, current README) [V]. Geometric mean of speed ratios, lower is better:

| Engine | Search | Compile |
|---|---|---|
| hyperscan 5.4.2 | 2.37 (28 benches) | 582.92 (7) |
| rust/regex 1.12.2 | 3.08 (38) | 11.85 (14) |
| pcre2/jit 10.47 | 6.00 (34) | 6.20 (11) |
| re2 2025-11-05 | 10.39 (31) | 12.28 (10) |
| go/regexp 1.25.4 | 74.79 (31) | 5.24 (10) |

Benchmarks closest to our workload [V]:

| Benchmark | rust/regex | hyperscan | go/regexp |
|---|---|---|---|
| aws-keys full | 1800.7 MB/s | - | 110.8 MB/s |
| aws-keys quick | 1788.3 MB/s | 1321.2 MB/s | 890.8 MB/s |
| noseyparker multi (many secret regexes) | **103.6 MB/s** | **4.3 GB/s** | - |
| noseyparker compile-multi | 2.41 ms | 132.96 ms | - |
| dictionary single / multi | 712.6 / 186.8 MB/s | - / 8.0 GB/s | 649.1 KB/s / - |
| dictionary compile single / multi | 7.71 / 13.06 ms | - / 19.62 ms | 5.39 ms / - |
| bounded-repeat context | 103.3 MB/s | 497.7 MB/s | 31.3 MB/s |

Reading:
- A single well-formed secret regex runs at ~1.8 GB/s: 200 KB in ~0.11 ms [derived].
- Throwing all patterns into one multi-regex is the bad case: ~100 MB/s, i.e. ~2 ms per 200 KB and ~50 ms
  for a 5 MB body [derived]. The README attributes this to the lazy DFA: "with the default cache sizes,
  profiling suggests that it is spending a lot of its time building the DFA" [V].
- Hyperscan wins multi-pattern by 40x but costs 100+ ms compile, a C++ dependency, a larger binary, and arm64
  needs the Vectorscan fork [U for the last three]. Rejected for a small static binary.

Design that follows from this:
1. **Literal prefilter**: most secret formats have a fixed prefix (`sk-ant-`, `AKIA`, `ghp_`, `xoxb-`,
   `-----BEGIN`). One `aho-corasick` automaton finds candidates; an anchored regex verifies at each hit.
   Stays near memchr speed on clean input, which is nearly all input.
2. **Prefix-less PII** (email, phone, card, IBAN): hand-written candidate finders - `memchr('@')` then verify
   outward; digit-run scan then Luhn / mod-97. Cheaper and more precise than regex.
3. Use `regex-automata` directly rather than `regex::RegexSet`: RegexSet reports which patterns matched but
   not offsets [S], and we need offsets to rewrite.
4. ASCII classes everywhere (`(?-u:\w)`, `(?-u:\b)`). `\w` is ~140,000 codepoints and Unicode `\b` forces
   the DFA engines to fall back on non-ASCII input [V, regex docs + rebar]. Dropping the `unicode-*`
   features also shrinks the binary [V that it shrinks; amount U].

Memory and compilation:
- aho-corasick heap for 100,000 patterns: noncontiguous NFA 99 MB, contiguous NFA 21 MB, full DFA 1.6 GB [S,
  crate docs via search]. We will have ~50-500 literals, so this is KB-scale; let the crate pick (DFA for
  small sets, Teddy SIMD for very small sets) [S].
- Lazy DFA cache default is 2 MiB per cache [S]. A full cache is cleared and rebuilt; repeated clearing makes
  the engine give up on the lazy DFA and use a slower one [V, RegexSetBuilder docs]. `[01]*1[01]{N}`-style
  bounded repeats fill it even when large. Budget 2-8 MiB and expose it in config; it counts against RSS.
- `perf-dfa-full` is off by default and brings "fairly sizeable increases in binary size" [V]. Leave it off.
- Build-time compilation: regex-automata can serialize full DFAs and load them without compiling [U]. Not
  worth it - startup compile is ~2-13 ms for large sets [V] and user-supplied patterns need a runtime compiler
  anyway. Compile lazily on first request so `--help` and the wrapper path stay instant.
- User-supplied patterns are untrusted input: keep `size_limit` small; search is worst-case O(m*n) with no
  backtracking blowup [V].

## 4. JSON: no full parse

Why not parse + re-serialize: Anthropic's own caching guidance says "The cache key is derived from the exact
bytes of the rendered prompt up to each `cache_control` breakpoint. A single byte difference at position N -
a timestamp, a reordered JSON key, a different tool in the list - invalidates the cache for all breakpoints
at positions >= N" [V, anthropics/skills prompt-caching.md]. The key is over the *rendered prompt*, so raw
JSON whitespace probably does not matter by itself [U], but a re-serializer can change escapes (`\u00e9` vs
`é`, `\/`), number formatting and key order. Byte-preserving splice removes the whole class of risk.

Library speed, for reference only (we do not need them in the hot path):
- twitter.json struct deserialize: sonic-rs 827.74 us, simd-json 1.0872 ms, serde_json from_slice 2.2895 ms [S].
- sonic-rs lazy `get` is 1.5-2.8 GiB/s validated, 6.5-12.8 GiB/s unchecked [S, third-party flexon benchmarks].
- `sonic_rs::LazyValue::as_raw_str()` returns the source text unchanged [S] - usable, but SIMD-feature and
  size cost for something ~150 lines of scanner does. jiter: not researched.

Scanner design (single pass, in-place splice into an output buffer):
- Walk bytes with `memchr2(b'"', b'\\')`. Track only: in-string, depth, and whether the string just closed
  is followed by `:` (key) or not (value). Copy everything outside matched spans verbatim.
- **Escapes**: fast path - a string span with no backslash is matched directly on raw bytes. Slow path -
  decode `\n`, `\"`, `\uXXXX` (incl. surrogate pairs) into a scratch buffer with a decoded->raw offset map,
  match on decoded text, splice the JSON-escaped replacement over the raw range. Without this,
  `"AKIA\u0049..."` or a key split by `\n` evades the scanner.
- Skip by key: `signature`, `data` under `thinking`/`redacted_thinking`, base64 image/document payloads.
  This is both correctness and the biggest speed win on multi-MB bodies (images are most of the bytes).
- **Placeholders must be deterministic and reversible** (same secret -> same token for the whole session).
  Otherwise turn N+1 re-renders turn N differently and every cache breakpoint after it misses.
- **Thinking blocks**: with tool use, thinking and `redacted_thinking` blocks must come back exactly as
  received; altered blocks produce 400 "invalid signature" errors [S, Claude docs via search + third-party
  reports]. If the response path un-redacts text inside a thinking block, the request path must re-redact it
  to the identical bytes. Safer rule: never rewrite inside thinking blocks in either direction.
- Malformed JSON: do not try to repair. Config choice between fail-closed (reject) and pass-through.

SSE response: same scanner per `data:` line, but a placeholder can be split across `text_delta` events, so the
restorer needs a small hold-back buffer (max placeholder length) per content block.

## 5. TLS, HTTP/2, pooling

- Provider size, isolated rustls probe (thin LTO, stripped, arm64 macOS): ring 1.4 MB vs aws-lc-rs 2.7 MB [S].
  Whole-app deltas agree: 1.37 MB (timon) [V], 1.44 MB (gtunnel) [V]. AWS SDK team reported ~4 MB in
  less-optimized builds because dead-code elimination does not reach the C code [S].
  Trade-off: ring has no post-quantum key exchange [S]. Acceptable for v1; revisit if upstreams require it.
- ring also builds without cmake/NASM pain on Windows compared with aws-lc-rs [U].
- Roots: `webpki-roots` (Mozilla list baked in) breaks behind corporate TLS inspection. `rustls-native-certs`
  loads OS roots but validates with webpki, ignoring OS distrust decisions. `rustls-platform-verifier` uses OS
  verification APIs on Windows/macOS with revocation; on Linux it still uses webpki [S, README via search].
  Gotcha: in native-certs 0.8.5 `SSL_CERT_FILE` replaces the platform store instead of adding to it [S].
  Always offer an `extra_ca_file` config key.
- HTTP/2: measured cost 0.62 MB (16.67 -> 16.05 MB, reqwest app) [V]. api.anthropic.com and api.openai.com
  negotiate h2 via ALPN per a third-party issue [S]; official SDKs default to HTTP/1.1 unless h2 is opted in [S].
  Recommendation: HTTP/1.1 only in v1, behind a cargo feature for h2. A laptop has a handful of concurrent
  streams; a keep-alive pool covers it.
- Local side: plain HTTP on 127.0.0.1 via `ANTHROPIC_BASE_URL` / `OPENAI_BASE_URL`. No local TLS termination,
  no generated CA, no HTTPS_PROXY MITM. That removes the server half of rustls and the trust-store install step.
- Pooling: `hyper-util` legacy client pool, idle timeout below the upstream's (start at 60-90 s [U]).
  A warm connection matters more than anything in section 3: a fresh TLS 1.3 handshake is one extra round
  trip, tens of ms, and would dominate the 5 ms budget on the first request after idle.

## 6. Binary-size settings

```toml
[profile.release]
opt-level = "s"      # "z" can lose vectorisation in memchr/aho-corasick hot loops [S]; measure both
lto = "fat"
codegen-units = 1
panic = "abort"
strip = "symbols"
```

Per-step effect in the two measured apps: strip -18 to -22%, fat LTO + cgu=1 -29 to -34%, panic=abort
-11 to -16% [V/S]. Thin LTO and feature-trimming tokio "save nothing" beyond that in gtunnel [V].
Per-crate override `opt-level = 3` for `memchr`, `aho-corasick`, `regex-automata` if "s" slows scanning [U].
`default-features = false` on everything; no `clap` derive (hand-rolled args or `lexopt`) [U on savings].
Do not use UPX: it defeats page sharing, raises RSS and triggers antivirus heuristics [U].

Rough budget [U]: tokio+hyper h1 1.0-1.5 MB; rustls+ring 1.4 MB; regex-automata+aho-corasick+memchr
0.5-1.0 MB; verifier/roots 0.2-0.4 MB; std + config + CLI 0.4-0.7 MB.

## 7. Distribution and launch model

- `dist` (cargo-dist, v0.34.0 on 2026-11-01) ships its own releases as: shell installer, PowerShell
  installer, Homebrew tap, npm package, with prebuilt archives for macOS arm64/x64, Windows x64 MSVC and
  Linux gnu + musl on arm64/x64; Windows signing via Azure Artifact Signing since 0.33 [V, release pages].
- winget: no evidence dist publishes to it [S]; plan a manifest PR to microsoft/winget-pkgs per release [U].
  Windows arm64 prebuilt: not confirmed [U].
- npm wrapper matters here: the target users already have Node (Claude Code, Codex). `npx tool run -- claude`
  is the lowest-friction install. Use per-platform optional-dependency packages, not a postinstall download [U].
- `cargo install` / `cargo binstall` for free; musl target gives the static Linux binary.
- macOS: sign + notarize. Browser-downloaded unsigned binaries are quarantined by Gatekeeper [U].
- **Wrapper first**: `tool run -- claude` binds an ephemeral 127.0.0.1 port, sets the base-URL env vars for
  the child only, exits with it. No daemon, no port conflicts, no service installer, nothing running when
  idle. `tool serve --port N` covers IDE extensions and always-on use; launchd/systemd/Task Scheduler
  installers can wait until someone asks.
- Config: one TOML file (`~/.config/tool/config.toml`, `%APPDATA%` on Windows) + env overrides. Reload on
  SIGHUP or mtime check per request; no file-watcher thread.

## 8. Optional ML tier

| Option | Added size | Notes |
|---|---|---|
| `ort` static (ONNX Runtime 1.31) | ~19 MB (macOS arm64, stripped) [V, issue text] | x86-64 prebuilts assume x86-64-v3; no macOS x64 prebuilt |
| ONNX Runtime shared lib | 17-45 MB [S] | Load dynamically; ~22 MB generic CPU package [S] |
| ORT minimal build (ORT format, reduced ops) | 4-7 MB *expected*, not measured [S] | Custom build per platform; breaks when model ops change |
| `tract` | 7.8 MB of code in a trimmed 26 MB app [S]; whole binaries 16-18.7 MB [S] | Pure Rust, no C++ toolchain |
| `candle` | ~4.9 MB [V, issue text] | No int8 BERT-class model per same source |
| `model2vec-rs` (static embeddings) | ~3.8 MB [V, issue text] | No inference runtime: tokenize, table lookup, mean, normalize |
| `burn` | ~2 MB for a tiny model [S] | No ONNX import per same source; unclear |

Models: potion-base-8M is 8.3 MiB int8 / 32 MiB f32; potion-base-2M is 2.3 MiB int8 [S]. model2vec-rs
~8000 embeddings/s single-threaded [S, vendor benchmark].

Recommendation: ship the ML tier as a **separate sidecar binary** downloaded on demand, spoken to over
stdio or a Unix socket/named pipe. The core never links it, so core size and RSS are unaffected and the
sidecar can be ort-based without constraint. Caveat [U]: static embeddings have no token context, so they
suit span *classification* ("is this candidate a real secret / a person name?") better than NER; finding
names and addresses in free text needs a contextual model, which means ort or tract and 20+ MB.

## 9. Top risks

1. **Byte-exactness regressions**: any non-deterministic placeholder or touched thinking block silently
   multiplies the user's bill (cache misses) or causes 400s. Needs a golden-file test: body in -> body out
   identical except matched spans, and redact(unredact(x)) == x.
2. **Escape handling bugs** are both a bypass (secret hidden behind `\uXXXX`) and a corruption risk (bad
   splice breaks JSON). Fuzz the scanner against serde_json as an oracle.
3. **Multi-regex throughput cliff**: ~100 MB/s if patterns end up in one lazy DFA, or if users add
   prefix-less patterns. 5 MB bodies would take ~50 ms. Mitigate with the prefilter design, base64 skipping,
   and a per-request scan-time metric.
4. **Estimates are unmeasured**: binary 3-4.5 MB and RSS 3-8 MB are extrapolated from other apps. RSS after
   several multi-MB bodies depends on the allocator returning memory; reuse one body buffer per connection
   and cap its retained capacity.
5. **Trust store / corporate network**: platform-verifier behaviour differs per OS, Linux has no OS verifier,
   and upstream HTTP proxies (`HTTPS_PROXY`, CONNECT) are not in the minimal hyper stack - must be written.
6. **ring**: no post-quantum key exchange; maintenance cadence has been a recurring concern [U].
7. **HTTP/1.1-only upstream**: fine today; if a provider requires h2 for some endpoint, +0.6 MB.

## First milestone (turns [U] into [V])

Skeleton: hyper h1 server -> rustls(ring) h1 client pass-through, release profile above, three targets.
Record stripped size, idle RSS after 0 and after 100 x 2 MB requests, idle wakeups/s, p99 added latency at
200 KB. Then add the scanner and re-measure. Decide `opt-level` "s" vs "z" from that data.

## Sources

- rebar: https://github.com/BurntSushi/rebar
- regex crate docs: https://docs.rs/regex/latest/regex/ , https://docs.rs/regex/latest/regex/struct.RegexSetBuilder.html
- lazy DFA cache default: https://github.com/fancy-regex/fancy-regex/issues/306
- aho-corasick: https://docs.rs/aho-corasick/latest/aho_corasick/struct.AhoCorasick.html , https://github.com/BurntSushi/aho-corasick/blob/master/DESIGN.md
- Rust size: https://github.com/johnthagen/min-sized-rust , https://shane-o.dev/articles/rust-binary-size , https://github.com/gcheliz/gtunnel/issues/91 , https://github.com/sigoden/dufs/pull/763
- ring vs aws-lc-rs, HTTP/2 cost: https://github.com/joshrotenberg/timon/pull/97 , https://github.com/PerryTS/perry/pull/11107 , https://github.com/aws/aws-lc-rs/issues/745
- Trust roots: https://github.com/rustls/rustls-platform-verifier , https://github.com/transact-rs/sqlx/issues/4408
- Go: https://github.com/kubetail-org/kubeslim/issues/9 , https://github.com/rroblf01/gofly , https://github.com/firestoned/rs-vs-go , https://github.com/coregx/coregex , https://dev.to/kolkov/go-regexp-too-slow-i-built-coregex-a-drop-in-replacement-an-audit-found-16-bugs-heres-what-5e9i
- Zig TLS: https://github.com/ziglang/zig/pull/23005 , https://github.com/kmoneil/rest-core.zig/pull/2 , https://github.com/ziglang/zig/issues/18963
- JS runtimes: https://flaviocopes.com/javascript-single-executable/ , https://gist.github.com/guest271314/9b1adad3db3deba64e118f844a77bad6
- JSON: https://github.com/cloudwego/sonic-rs , https://docs.rs/sonic-rs/latest/sonic_rs/lazyvalue/struct.LazyValue.html , https://github.com/cyruspyre/flexon
- Prompt cache bytes: https://github.com/anthropics/skills/blob/main/skills/claude-api/shared/prompt-caching.md
- Thinking signatures: https://platform.claude.com/docs/en/build-with-claude/thinking , https://github.com/langgenius/dify/issues/41092
- HTTP/2 at providers: https://github.com/openai/openai-python/issues/3476
- Distribution: https://github.com/axodotdev/cargo-dist/releases/tag/v0.34.0 , https://github.com/axodotdev/cargo-dist/releases
- ML: https://github.com/withcoral/coral/issues/2858 , https://github.com/benblazak/_compare-ml-runners , https://github.com/Domica/CapRust/issues/80 , https://github.com/Gilfeather/furnace/pull/39 , https://github.com/MinishLab/model2vec-rs , https://github.com/flowercomputers/encoders , https://github.com/microsoft/onnxruntime/discussions/6551
