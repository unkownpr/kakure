# 02 — Secret detection algorithms (research, 2026-11-30)

Scope: how to detect secrets in an outbound LLM request body (100 KB+) in well under a few ms, in a small binary.
Evidence tags: **[V]** = I read the primary source (repo file, README, vendor post) today. **[S]** = secondary source / search summary only. **[U]** = unverified or my own estimate. No benchmark was run locally (no Rust/Go toolchain on this host), so all throughput for *our* design is an estimate.

## 1. How the existing scanners work

| Tool | Lang / engine | Detection method | Rules | License | Status |
|---|---|---|---|---|---|
| gitleaks 8.30.1 | Go, RE2-style `regexp` | per-rule `keywords` prefilter (Aho-Corasick) -> regex -> Shannon entropy floor on capture group -> allowlists/stopwords | 222 rules, 221 with keywords, 130 with entropy [V] | MIT [V] | maintained; author moved to Betterleaks |
| Betterleaks | Go, "ahocorasick keyword filters, and re2" [V] | same shape + BPE "token efficiency" filter instead of entropy, Expr filters, optional HTTP validation | gitleaks-compatible TOML | MIT [V, README sidebar] | active |
| TruffleHog 3.x | Go | keyword -> per-detector regex -> **live API verification** (verified / unverified / unknown) | "over 800 secret types" [V] | **AGPL-3.0** [V] | active |
| detect-secrets | Python | plugins: regex detectors, `Base64HighEntropyString` (limit 4.5), `HexHighEntropyString` (limit 3.0), `KeywordDetector`; then heuristic filters | ~25 plugins [U] | Apache-2.0 [V] | slow-moving |
| ripsecrets 0.1.11 | Rust, `regex` crate | **one combined regex**, single pass; known prefixes + "random string assigned to key/token/secret/password" tested with a probabilistic `p_random` | ~30 patterns [U] | MIT [V] | low activity |
| Nosey Parker 0.24 | Rust, Vectorscan | all rules compiled to one Vectorscan DB, one pass, dedup by (rule, capture groups) | 188 rules [V] | Apache-2.0 [V] | **archived 2026-04-24, replaced by Titus** [V] |
| Titus | Go, Hyperscan/Vectorscan "when available, with a pure-Go fallback" [V] | regex + live validation | 487 rules [V] | Apache-2.0 [V] | active |
| Kingfisher 2.20 | Rust, Vectorscan | Vectorscan prefilter + regex, offline checksum templates, live validation by default | 503 rules [V] | Apache-2.0 [V] | active |

Sources: https://github.com/gitleaks/gitleaks/blob/master/config/gitleaks.toml , https://github.com/betterleaks/betterleaks , https://github.com/trufflesecurity/trufflehog , https://github.com/Yelp/detect-secrets , https://github.com/sirwart/ripsecrets , https://github.com/praetorian-inc/noseyparker , https://github.com/praetorian-inc/titus , https://github.com/mongodb/kingfisher

Notes on the gitleaks keyword prefilter: the README says "Keywords are used for pre-regex check filtering"; the claim that all keywords go into one Aho-Corasick trie comes from a third-party code analysis (https://zarguell.github.io/research-reports/devsecops/analyzing-gitleaks) [S]. TruffleHog's README does not describe its Aho-Corasick keyword stage; that is commonly reported but [U] here.

### gitleaks `generic-api-key` (the widest funnel) [V]
```
(?i)[\w.-]{0,50}?(?:access|auth|(?-i:[Aa]pi|API)|credential|creds|key|passw(?:or)?d|secret|token)
(?:[ \t\w.-]{0,20})[\s'"]{0,3}(?:=|>|:{1,3}=|\|\||:|=>|\?=|,)[\x60'"\s=]{0,5}
([\w.=-]{10,150}|[a-z0-9][a-z0-9+/]{11,}={0,3})(?:[\x60'"\s;]|\\[nr]|$)
entropy = 3.5
```
Plus: allowlist `^[a-zA-Z_.-]+$` (value must contain a digit or special char), a long allowlist regex for benign key names (`api_version`, `access_id`, `author`, `primary_key` ...), and a stopword list (author says 1479 words, each >= 4 chars; a value containing one is dropped). The author's own assessment: "Entropy by itself isn't a very good heuristic", 3.5 came from "trial and error and feedback" (https://lookingatcomputer.substack.com/p/regex-is-almost-all-you-need) [V].

Entropy thresholds across all gitleaks rules [V, counted from the file]: 2.0 x49, 3.0 x53, 3.5 x8, 4.0 x14, 4.5 x3, others x3. Pattern: low floor (2-3) when a distinctive prefix already anchors the match; high floor (3.5-4.5) for generic/context rules.

### ripsecrets `p_random` [V, src/matcher/p_random.rs + mod.rs]
Context regex: `(?i:key|token|secret|password)\w*["']?]?\s*(?:[:=]|:=|=>|<-|>)\s*[\t "'`]?([\w+./=~\-\\`^]{15,90})(?:[\t\n "'`]|</|$)`.
The captured value is classified hex (base 16), upper+digits (36) or base64-ish (64), then `p = P(distinct-char count | random) * P(least likely char-class count | random) * P(common-code-bigram count | random)` (bigram term only for base 64). Reject if `p < 1e-5`, or if there is no digit and `p < 1e-4`. This is a better "is it random?" test than Shannon entropy because it is length- and alphabet-aware. Known weakness: SHAs/ULIDs assigned to `key`/`token` names still fire (https://github.com/CameronWragg/data-driven-second-brain/issues/20) [S].

### detect-secrets false-positive filters [V, detect_secrets/filters/heuristic.py]
`is_sequential_string` (substring of alphabet/digit runs), `is_potential_uuid` (8-4-4-4-12 hex), `is_likely_id_string` (key matches `(^(id|myid|userid)|_id)s?`), `is_templated_secret` (`{..}`, `<..>`, `${..}`), `is_prefixed_with_dollar_sign`, `is_indirect_reference` (`x = get_key()`, `x = req['key']`), `is_lock_file`, `is_not_alphanumeric_string`, `is_swagger_file`, `is_non_text_file`. All are cheap string checks and directly reusable as ideas.

## 2. Published accuracy and speed

Accuracy (all on git repos, not prompts; treat as directional):
- Basak et al. 2023, 9 tools on SecretBench (97,479 labelled secrets, 818 repos): gitleaks precision 46% / recall 88%; TruffleHog precision 6% / recall 52% (pre `--only-verified`); GitHub Secret Scanner precision 75% / recall 6%. Five of nine tools were under 7% precision. https://arxiv.org/pdf/2307.00714 [S — read via search summary, not the PDF]. The benchmark was curated with gitleaks and TruffleHog, which favours their recall.
- Betterleaks "Rare Not Random" (CredData, filter in isolation): BPE token-efficiency 57.3% precision / 98.6% recall vs Shannon entropy 21.1% / 70.4%; cost ~11.75 us vs ~4.55 us per candidate string. https://lookingatcomputer.substack.com/p/rare-not-random [S]. Vendor numbers; needs a tokenizer vocabulary (size cost) so not a fit for a tiny binary.
- Praetorian 2022: Nosey Parker 92.4% precision vs 74.1% regex-only truffleHog3 and 0.4% with entropy checks on. https://www.praetorian.com/blog/nosey-parker-ai-secrets-scanner-release/ [S, vendor]. Takeaway that survives the vendor bias: **free-floating entropy detection destroys precision.**
- Safeguard.sh, 60 seeded secrets: detect-secrets 39 found / 7 FP / 22 s; ripsecrets 33 found / 1 FP / 6 s. https://safeguard.sh/resources/blog/best-secrets-detection-tools-compared-2026 [S].

Speed:
- Kingfisher's own benchmark (Apple M4 Max, 16 logical CPUs, median of 5, detection only), sum over 9 repos: Kingfisher 246.6 s, Nosey Parker 444.9 s, gitleaks 1798.8 s, TruffleHog 2042.3 s. https://github.com/mongodb/kingfisher/blob/main/docs/COMPARISON.md [V, vendor]. No MB/s reported.
- Nosey Parker README: "Scanned 19.19 GiB from 335,849 blobs in 17 seconds (1.11 GiB/s)", hardware unspecified, multicore [V].
- ripsecrets README: "95 times faster or more than other tools" [V]; 0.32 s vs 73.5 s for detect-secrets on the Sentry repo, M1 Air [S].
- Small-input warning: on four short texts gitleaks 92 ms, Kingfisher 1266 ms, TruffleHog 4463 ms (https://github.com/jeielmosi/foco/pull/10) [S]. CLI scanners pay process start + rule compilation every run; none is usable as a per-request subprocess. A proxy must compile once and keep the automaton in memory.

Release artifact sizes (GitHub release API, compressed archives) [V]: ripsecrets linux-x64 1.7 MB, gitleaks linux_x64 8.2 MB, Kingfisher linux-x64 24.5 MB.

## 3. Token formats worth hard-coding

Regexes below are from gitleaks.toml (MIT) unless noted [V].

| Secret | Anchor literal | Shape |
|---|---|---|
| Anthropic API key | `sk-ant-api03-` | `sk-ant-api03-[a-zA-Z0-9_\-]{93}AA`; admin: `sk-ant-admin01-` same shape [S]. `sk-ant-oat01-` (OAuth) shape [U] — match by prefix + charset run |
| OpenAI | `T3BlbkFJ` (base64 of "OpenAI") | `sk-(?:proj\|svcacct\|admin)-(58 or 74 chars)T3BlbkFJ(58 or 74 chars)`, legacy `sk-[a-zA-Z0-9]{20}T3BlbkFJ[a-zA-Z0-9]{20}`. Newer keys may lack the marker [U] — also match `sk-proj-`/`sk-svcacct-` + long run |
| GitHub classic | `ghp_ gho_ ghu_ ghs_ ghr_` | `ghp_[0-9a-zA-Z]{36}`; last 6 chars = CRC32 in base62 |
| GitHub fine-grained | `github_pat_` | `github_pat_\w{82}` |
| AWS access key id | `AKIA ASIA ABIA ACCA A3T` | `(?:A3T[A-Z0-9]\|AKIA\|ASIA\|ABIA\|ACCA)[A-Z2-7]{16}`, entropy >= 3. Secret access key has no prefix: only via context (`aws_secret_access_key`) |
| Slack | `xoxb- xoxp- xoxa- xapp-` | `xoxb-[0-9]{10,13}-[0-9]{10,13}[a-zA-Z0-9-]*` |
| Slack webhook | `hooks.slack.com/` | `hooks.slack.com/(?:services\|workflows\|triggers)/[A-Za-z0-9+/]{43,56}` |
| Google API key | `AIza` | `AIza[\w-]{35}`, entropy >= 4 |
| GitLab PAT | `glpat-` | `glpat-[\w-]{20}` (newer routable tokens are longer [U]) |
| npm | `npm_` | `npm_[a-z0-9]{36}` (case-insens.); CRC32 checksum suffix [S] |
| Hugging Face | `hf_` | `hf_[a-zA-Z]{34}` |
| Stripe | `sk_live_ rk_live_ sk_test_` | `(?:sk\|rk)_(?:test\|live\|prod)_[a-zA-Z0-9]{10,99}` |
| JWT | `eyJ` | `ey[a-zA-Z0-9]{17,}\.ey[a-zA-Z0-9\/\\_-]{17,}\.(sig)?`; validate by base64url-decoding the header to JSON containing `"alg"` |
| PEM private key | `-----BEGIN` | `-----BEGIN[ A-Z0-9_-]{0,100}PRIVATE KEY(?: BLOCK)?-----[\s\S-]{64,}?KEY(?: BLOCK)?-----`. In JSON bodies newlines appear as the two bytes `\n` — the body class must accept that |
| Discord webhook | `discord.com/api/webhooks/` | id digits + `/` + token [U, not checked in file] |
| DB / URL credentials | `://` | `scheme://user:password@host` for postgres, mysql, mongodb(+srv), redis, amqp, https. Redact only the password span; skip if password is `${...}`, `<...>`, `***`, or equals `password`/`changeme` [U, my design] |
| Authorization headers in pasted logs | `Bearer `, `Basic ` | token run >= 20 chars after the literal [U, my design] |

Checksums (offline, zero network, near-zero false positives):
- GitHub: "A 32 bit checksum in the last 6 digits of each token", CRC32 encoded base62 with leading-zero padding; GitHub projected the scanning false-positive rate "down to 0.5%". https://github.blog/engineering/platform-security/behind-githubs-new-authentication-token-formats/ [V]. Which bytes the CRC covers (body without prefix, per third-party reimplementations) is [S] — test against a real revoked token before relying on it.
- Caveat [S]: from April 2026 GitHub is rolling out stateless `ghs_APPID_JWT` installation tokens; do not *require* the checksum for `ghs_`, fall back to prefix + length.
- npm `npm_` tokens carry a CRC32 suffix [S, GitHub blog URL I tried returned 404].
- Kingfisher supports "checksum-aware custom detection ... verify token checksums offline" [V] — its Apache-2.0 rules are a second source for checksum recipes.

For a redacting proxy, use the checksum to *raise* confidence, never as the only gate: a prefix match that fails the checksum should still be redacted (truncated/rotated/new-format tokens), because leaking a real key costs far more than masking a fake one.

## 4. Generic high-entropy secrets without wrecking code

Why this is harder for us than for a scanner: a scanner false positive is a noisy report; a proxy false positive **rewrites the prompt** and can break the agent's task (a masked git SHA, lockfile `integrity` hash, or content hash makes the model produce wrong edits). So the generic tier must be precision-first, the prefix tier recall-first.

Rules distilled from the sources above:
1. **Never flag on entropy alone.** Require an assignment context: key name containing `password|passwd|pwd|secret|token|api[_-]?key|private[_-]?key|credential|auth` followed by `= : => :=` within ~25 bytes (gitleaks + ripsecrets both do this). Praetorian's 74% -> 0.4% precision drop is the cost of ignoring this [S].
2. Candidate value: 16-150 chars of `[A-Za-z0-9+/=_.~-]` (ripsecrets uses 15-90, gitleaks 10-150). For `password`-type keys allow 8+ and skip the randomness test, since human passwords are low-entropy.
3. Randomness: Shannon >= 3.0 for hex-only values, >= 3.5 otherwise (gitleaks 3.5; detect-secrets 3.0 hex / 4.5 base64), **and** at least one digit (gitleaks's "hacky" letter-only allowlist; ripsecrets tightens its cutoff without digits). Optional upgrade: port ripsecrets `p_random` (~150 lines, MIT).
4. Cheap rejections, in this order:
   - templated / indirect: starts with `$`, `${`, `{{`, `<`, `%`, `process.env`, `os.environ`, ends with `(`/`)`/`]` (detect-secrets).
   - UUID shape; pure hex of length exactly 32/40/64 (MD5, git SHA-1, SHA-256) unless the key name is `secret`/`password`/`private`.
   - integrity/hash context on the same line: `sha1-`, `sha256-`, `sha512-`, `integrity`, `checksum`, `digest`, `hash`, `commit`, `rev`, `etag`, `nonce`.
   - benign key names: `*_id`, `key_name`, `public_key`, `api_version`, `token_type`, `max_tokens`, `tokenizer`, `keyboard`, `primary_key`, `foreign_key` (gitleaks allowlist regex; `max_tokens` matters specifically for LLM payloads) [last three examples are my additions, U].
   - sequential/repeated strings, values containing a stopword of >= 4 letters (gitleaks stopwords), file paths and URLs without userinfo.
   - base64 blobs longer than ~200 chars (images, source maps, protobufs): skip the generic tier entirely for them; in LLM payloads, skip image/document `data` fields by JSON path [U, my design].
5. Lockfiles and vendored content: scanners skip by path (gitleaks global allowlist: `go.sum`, `node_modules`, `gradle.lockfile`, images, fonts [V]). A proxy sees no path, so rule 4's same-line context checks have to do that job.

## 5. Fast multi-pattern matching

Numbers from BurntSushi's `rebar` barometer (https://github.com/BurntSushi/rebar) [V], single thread:

| Workload | hyperscan | rust/regex | re2 | go/regexp | pcre2/jit |
|---|---|---|---|---|---|
| Nosey Parker rule set, 96 patterns, multi-pattern search | 4.3 GB/s | 103.6 MB/s | fails | unsupported | 13.3 MB/s (single) |
| same, compile time | 133-212 ms | 2.0-2.4 ms | - | - | 0.6 ms |
| literal alternation (few literals) | 13.8 GB/s | 12.0 GB/s | 926 MB/s | 28 MB/s | 1.6 GB/s |
| dictionary, multi | 8.0 GB/s | 186.8 MB/s | - | - | - |
| overall search geomean (lower = better) | 2.37 | 3.08 | 10.39 | 74.79 | 6.00 |

Reading it for our budget: scanning 100 KB with ~100 full regexes as one Rust `regex` multi-pattern automaton costs about 1 ms (100 KB / 103.6 MB/s); Hyperscan does it in ~25 us but costs a C++ dependency, a 100+ ms compile at startup, and x86/ARM build pain. Go's `regexp` is 1-2 orders slower, which is why gitleaks needs the keyword prefilter at all.

Engine notes:
- **Aho-Corasick prefilter** (Rust `aho-corasick`): one automaton over all anchor literals. Its packed/Teddy SIMD searcher is used automatically "as a prefilter when applicable", only for a small pattern count — "on the order of 100 or so" — and only on x86_64/aarch64; it "can be quite a bit faster than Aho-Corasick", sometimes an order of magnitude (https://docs.rs/aho-corasick/latest/aho_corasick/packed/index.html) [V]. Above that it falls back to the DFA/NFA; I expect roughly 0.5-2 GB/s for ~200 literals in DFA mode [U].
- **`RegexSet`**: single pass, but reports only *which* patterns matched, not where; the documented workaround is to re-scan with each matching regex (https://docs.rs/regex/latest/regex/struct.RegexSet.html) [V]. Not ideal for redaction, which needs offsets. `regex-automata`'s multi-pattern `meta::Regex`/DFA does return (pattern id, span) [U, from memory of the crate docs].
- **Binary size**: `regex` adds ~1.7 MB vs ~100 kB for `regex-lite` (https://github.com/daniel7grant/min-sized-crates) [S]; `regex-lite` is slower and has no multi-pattern or SIMD prefilters. Vectorscan static-link size: no published figure found [U]; Kingfisher's 24.5 MB archive is mostly other features.
- **RE2**: linear-time, ~1 GB/s on literals, no usable multi-pattern offsets API; no advantage over Rust `regex` here.

## 6. Rule-set licensing

| Source | License | Reuse |
|---|---|---|
| gitleaks `config/gitleaks.toml` (222 rules) | MIT, "Copyright (c) 2019 Zachary Rice" [V] | Yes — keep the copyright notice. Best starting set; each rule already has `keywords` (our prefilter literals) and `entropy` |
| Betterleaks rules | MIT [V] | Yes |
| ripsecrets | MIT [V] | Yes (`p_random`, context regex) |
| Kingfisher rules (503, YAML, checksum templates) | Apache-2.0 [V] | Yes with NOTICE/attribution |
| Nosey Parker / Titus rules | Apache-2.0 [V] | Yes with attribution |
| detect-secrets | Apache-2.0 [V] | Yes (filters) |
| TruffleHog detectors | **AGPL-3.0** [V] | Do not copy; reading for format facts only |
| Hyperscan / Vectorscan | BSD-3-Clause [S] | Fine, if ever used |

Other projects already port gitleaks.toml to Rust with a memchr -> Aho-Corasick -> entropy -> regex pipeline (https://github.com/whit3rabbit/secrets-scanner) [S] — worth reading before writing ours.

## 7. Recommended algorithm

Rust, compile everything once at proxy start, one pass over the raw request bytes, redact by span.

**Stage 0 — scope.** Scan only text that the user controls: message/tool-result/system string values. Skip base64 media fields by JSON path. Scan the raw JSON-escaped bytes (no unescape copy); patterns tolerate `\n`, `\"`, `\/` escapes as gitleaks's `\\[nr]` terminators do. Replacement placeholders use only `[A-Za-z0-9_]` so the JSON stays valid without re-encoding.

**Stage 1 — one Aho-Corasick pass (the only full scan).** Automaton A, case-sensitive, ~120 distinctive literals: `sk-ant-`, `sk-proj-`, `T3BlbkFJ`, `ghp_`, `github_pat_`, `AKIA`, `xoxb-`, `AIza`, `glpat-`, `npm_`, `hf_`, `sk_live_`, `eyJ`, `-----BEGIN`, `hooks.slack.com/`, `://`, `Bearer ` ... Automaton B, ASCII case-insensitive, ~15 context keywords: `password`, `passwd`, `secret`, `token`, `api_key`, `apikey`, `credential`, `private_key`, `auth`. Either two automata or one with a per-pattern flag; emits `(rule_id, offset)`. Prompts with no hit exit here.

**Stage 2 — anchored verify at each hit (touches only a few hundred bytes per hit).** For prefix rules: a hand-written validator per format — walk forward with a 256-entry char-class table, check length range and word boundary. This avoids the regex crate entirely for the top ~40 formats; long-tail gitleaks rules can be loaded through `regex-automata` anchored searches behind a cargo feature. For context rules: from the keyword, skip `[\w.-]{0,20}`, optional quote, require an assignment operator, optional quote, capture the value run.

**Stage 3 — confidence.**
- Prefix tier: accept on shape. CRC32/base62 check for `gh?_` and `npm_`, JWT header decode, per-rule Shannon floor from gitleaks (2.0-3.0) to drop `ghp_xxxxxxxx...` placeholders. Checksum pass = high confidence; checksum fail = still redact, lower confidence label.
- Generic tier: section 4 filters, then Shannon >= 3.0 (hex) / 3.5 (other) + digit present. Shannon over a <=150-byte value is a 256-bucket histogram: tens of nanoseconds.
- No live verification, ever: it would send the secret to a third party and add network latency.

**Stage 4 — resolve and redact.** Sort spans, merge overlaps (prefer the longer / higher-confidence span, e.g. PEM block over an inner base64 run, DB URL password over generic), emit output in one copy with stable placeholders (`[REDACTED:github_pat:1]`), same secret -> same placeholder within a conversation.

**Cross-request cache [U, my design].** Agents resend the whole conversation every turn. Hash each message/content block (xxh3 or similar) and cache its redacted form; only the new tail is scanned. This matters more than the choice of regex engine.

**Data structures.** `aho_corasick::AhoCorasick` (DFA kind) x1-2; `[u8; 256]` class table; static rule table `{id, literal, validator fn, min_len, max_len, entropy_min, checksum}`; `SmallVec<Span>`; `phf`/sorted-slice stopword set. Memory: automaton well under 1 MB for ~150 literals [U].

**Expected throughput [U — estimate, must be benchmarked].**
- Stage 1: 0.5-2 GB/s for ~150 literals on one core -> 50-200 us per 100 KB. Faster if the literal set is trimmed so Teddy stays active (<= ~100 patterns, per the aho-corasick docs).
- Stages 2-4: proportional to hits; noisy keywords (`token`, `key`, `auth`) in code may fire a few hundred times per 100 KB at well under 1 us each -> <= 100-200 us.
- Total: roughly **0.1-0.5 ms per 100 KB uncached**, single thread, no allocation in the hot path; near zero for cached prefix blocks.
- Sanity bounds from rebar: the lazy alternative (all rules in one Rust `regex` multi-pattern automaton, no prefilter design) is ~1 ms per 100 KB; Hyperscan would be ~25 us but is not worth the C++ dependency at this input size.
- Binary: `aho-corasick` + `memchr` + hand validators should fit in a few hundred kB of added code [U]; enabling the full gitleaks long tail via `regex-automata` adds on the order of 1-2 MB [S for `regex`, U for `regex-automata` alone].

**One check to leave behind.** A corpus test: (a) one synthetic token per rule must be redacted; (b) a fixture of `package-lock.json`, `Cargo.lock`, `go.sum`, a git log, a UUID-heavy JSON dump and a minified JS bundle must produce **zero** redactions. (b) is the test that protects agents from being broken by the proxy.

## 8. Open items / not verified

- No local benchmark; section 7 numbers are derived from rebar and crate docs.
- Exact CRC32 input bytes for GitHub and npm checksums; `sk-ant-oat01-` and newest OpenAI/GitLab token shapes; Discord webhook regex.
- SecretBench paper figures were taken from search summaries, not the PDF.
- TruffleHog's internal keyword prefilter and detect-secrets plugin count are from general knowledge, not read today.
- PII detection is out of scope here (separate topic).
