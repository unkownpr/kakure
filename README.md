<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/kakure-lockup-dark.svg">
    <img src="assets/brand/kakure-lockup-light.svg" alt="kakure" height="72">
  </picture>
</p>

<p align="center">
  A tiny local proxy that hides secrets and personal data from LLM APIs, and puts them back in the reply.
</p>

<p align="center"><b>Status: pre-alpha, not released.</b> Licence: Apache-2.0. Name: Japanese 隠れ, "hidden".</p>

---

kakure sits on `127.0.0.1` between an AI coding agent and the LLM API. Before a request leaves your machine it replaces the secrets and structured personal data it recognises with typed placeholders such as `[[EMAIL_k3f9a2m7qx]]`. When the response comes back it restores the original values.

> **Every value kakure finds is hidden, and if kakure breaks it stops instead of leaking. It does not claim to find everything.** What it finds, the measured rates and the known misses are listed below.

## Status: what exists today

Pre-alpha. There is **no release and no install script**; you build it from source. Milestone M1 is in this tree: the core library and the proxy binary (`kakure run`). It speaks **only the Anthropic Messages API**, detects **only secrets and email addresses**, and has been tried **only with Claude Code, against a fake upstream**. It has not been run against the real API. Do not rely on it for real secrets yet.

| Exists today | Where |
|---|---|
| Rust product: core library and the `kakure` binary (M1) | [`src/`](src/), [`Cargo.toml`](Cargo.toml) |
| Rust tests: invariants, detection, stream restore, listener, end-to-end against a mock upstream, differential test against the Python reference | [`tests/`](tests/), [`tools/`](tools/) |
| Measurements of the product binary (size, memory, idle, latency) | [`docs/OLCUM-M1.md`](docs/OLCUM-M1.md) |
| Smoke test: a real Claude Code CLI through `kakure run` against a fake upstream | [`experiments/client/kakure/`](experiments/client/kakure/) |
| Design spec (in Turkish) | [`docs/SPEC.md`](docs/SPEC.md) |
| Python reference implementation and a reproducible random-data verification harness | [`experiments/`](experiments/) |
| Earlier Rust measurement skeleton (superseded by `src/`), NLP spikes, client behaviour test without kakure | [`spike/`](spike/), [`experiments/nlp/`](experiments/nlp/), [`experiments/client/`](experiments/client/) |
| Research notes and the design review rounds behind the spec | [`research/`](research/), [`council/`](council/) |
| The `olc` and `qa` gates; rules for AI agents working here | [`Makefile`](Makefile), [`AGENTS.md`](AGENTS.md) |

Every number in this README names the file it was read from. Numbers marked "Python reference" describe the reference implementation, not the Rust binary.

## Before and after

All values below are fake. Placeholder ids are illustrative.

```text
You type / the agent reads from a file:
  Mail ayse.yilmaz@not-a-real-firm.dev,
  ANTHROPIC_API_KEY=sk-ant-FAKE-not-a-real-key-4f9a2c7e1b8d

The provider receives:
  Mail [[EMAIL_k3f9a2m7qx]],
  ANTHROPIC_API_KEY=[[SECRET_b7d4n2x6ya]]

The model answers:   "I will write to [[EMAIL_k3f9a2m7qx]] ..."
Your agent receives: "I will write to ayse.yilmaz@not-a-real-firm.dev ..."
```

The fake key is deliberately not in a real key format, so kakure would not mask that exact string; it matches real formats. Reserved documentation values (`example.com`, `.test`) are deliberately not masked. The model's thinking text keeps the placeholders, on your screen too.

## How it works

```mermaid
flowchart LR
  A[Agent<br/>Claude Code, ...] -- "request with real values" --> K[kakure<br/>127.0.0.1]
  K -- "request with placeholders" --> P[LLM API]
  P -- "response with placeholders" --> K
  K -- "response with real values" --> A
```

1. `kakure run -- <agent>` starts a listener on an ephemeral loopback port and passes a base URL with a random path token to the child process only.
2. The request body is read in full and walked as JSON without re-serialising it. Only string values are scanned; keys are not.
3. Detectors run on the decoded text. Today: secret rules and email. Checksums, context words, key-name assignments and your own terms come in M2.
4. Each hit becomes `[[TYPE_id]]`. The id is an HMAC of the value under a key that lives in RAM for the life of the process, so the same value always maps to the same placeholder.
5. A value seen once is also masked wherever it reappears later in the conversation.
6. The masked request goes upstream. Credentials and headers pass through and are not stored.
7. The streamed response is restored placeholder by placeholder, even when a placeholder is split across chunks. Reasoning blocks are forwarded untouched.
8. On any error (malformed JSON, unknown endpoint with a body, size limits) nothing is sent upstream and the agent gets a 4xx.

## Build and try

No Rust toolchain is needed on the host: the build runs in Docker, with the same image and settings the `Makefile` gates use. It produces a glibc-linked Linux binary; files created by the container may be owned by root.

```sh
git clone https://github.com/unkownpr/kakure && cd kakure
docker run --rm -w /w -v "$PWD":/w -v spike-cargo-cache:/usr/local/cargo/registry \
  -e CARGO_TARGET_DIR=/w/target rust:1-slim-bookworm cargo build --release

./target/release/kakure run -- claude        # wrap the agent; kakure exits with it, with its exit code
./target/release/kakure run --log kakure.log --strict -- claude
./target/release/kakure --help               # also: --version
```

- `--log <file>` appends one line per request with counters only (route, status, body size, mask count), never values.
- `--strict` rejects a request that carries an unknown content-block type with a 400; by default such a block is scanned and passed on.
- If `ANTHROPIC_BASE_URL` is set in kakure's own environment it is used as the upstream (`https`, or `http` on loopback only); otherwise `api.anthropic.com`. `NODE_EXTRA_CA_CERTS` / `SSL_CERT_FILE` are added to the built-in roots.
- When the agent exits, kakure prints a short session summary to stderr (counts only). The help text and the summary are in Turkish for now.
- `kakure serve`, `kakure scan`, `--mask` and `terms.txt` are in the spec but **not in this version**; the binary refuses them. `kakure run -- claude --bg` is not refused yet: the launcher returns at once, kakure exits with it and the background session is left without a proxy. Do not use it.

Gates (Docker; exit code 2 means failure): `make olc` is the fast gate (Python self-tests and a quick `cargo test`); `make qa` is the full gate (clippy, dependency allow-list, `cargo test --release`, the differential test against the reference, and `experiments/verify.py`, whose regenerated [`experiments/SONUC.md`](experiments/SONUC.md) must be byte-identical to the one in the tree).

## What it detects

**In the binary today (M1).** Detection is rule-based.

| Class | Examples | How |
|---|---|---|
| Prefix secrets (43 rules) | `sk-ant-`, `sk-proj-`, `ghp_`, `github_pat_`, `AKIA`, `xox?-`, `AIza`, `glpat-`, `npm_`, `hf_`, `sk_live_` | prefix rule + character run + length |
| PEM private key, JWT, DB-URL password | `-----BEGIN ... PRIVATE KEY-----`, `eyJ...`, `scheme://user:password@host` | structural rule |
| `Bearer ` / `Basic ` tokens | | character run |
| Email | | format + TLD |

**Planned for M2; measured only in the Python reference, not in the binary.** "Stable" and "experimental" only separate the detection-rate claim.

| Class | How | Label |
|---|---|---|
| Assigned secrets (`DB_PASSWORD=...`, `client_secret: ...`); base64-wrapped secrets | key name + operator + value; decode + inner rule | experimental |
| Payment card (13 to 19 digits); IBAN (87 countries) | Luhn + BIN prefix + length; length table + mod-97 | stable |
| Phone with `+CC` | `+` and 7 to 15 digits | experimental |
| TR TCKN; DE Steuer-ID; ES DNI / NIE; IN GSTIN | checksum, no context word needed | stable |
| TR VKN; US SSN; JA My Number; KO RRN; IN Aadhaar, PAN | checksum or format **and** a context word next to the value | experimental |
| National mobile numbers (TR, US, ES, JA, KO, IN) | pattern + context word | **OFF in v0.1** (93.1 false masks per 100 KB in a stress corpus) |
| Your own terms (`terms.txt` / `--mask`) | literal + up to 8 spelling variants | experimental |
| Names and addresses | no detector; only what you list in `terms.txt` | not available |

Honest reading: **Japanese and Korean have no locale-specific stable entity.** Their IDs are masked only when a context word stands next to them, and the context word lists have not been reviewed by native speakers. Checksum-proven classes are masked without context, so some random numbers will be masked too: 1.20% of random 11-digit numbers, 2.90% of random 16-digit numbers. This is reversible; the cost is that the model cannot do arithmetic on those numbers.

## What it guarantees

Five invariants. The product must prove each one in CI on every release. The Rust core runs them in its own tests (89 tests green at the M1 fix round, 0 differences against the Python reference on 26,000 documents, 0 panics in 3.2 M fuzz iterations; [`docs/SPEC.md`](docs/SPEC.md) §1). The proxy binary has end-to-end tests against a mock upstream in `tests/`, but the spec still marks proxy-level proof of the five as not measured.

| Invariant | Evidence from the Python reference ([`experiments/SONUC.md`](experiments/SONUC.md) D6, D18, D19) |
|---|---|
| **Byte-exact restore.** `restore(redact(x)) == x`, wherever the stream is cut. | 0 violations in 20,000 documents; 0 in 315,561 two-part splits and 40,000 random multi-part splits; 0 of 1,000 mangled placeholders wrongly restored |
| **Determinism.** Same key and same prefix give the same bytes. | 0 violations in 20,000 documents |
| **Found values do not leave.** From the point a value is detected, it appears in no upstream byte. | 0 fully detected values left in the output, over 59,885 labelled values |
| **Reasoning blocks untouched.** Signed or encrypted reasoning is forwarded byte-identical in both directions. | request direction: 0 differences in 5,187 thinking/signature comparisons over 1,600 request bodies; response direction not measured |
| **Fail-closed.** On every error path, zero body bytes go upstream. | the reference rejects 2,000 of 2,000 truncated and 2,000 of 2,000 duplicate-key bodies |

## What it does NOT do

**Limits of the binary in this tree**

- **Only secret rules and email are detected.** No national IDs, cards, IBANs or phone numbers yet, and no `terms.txt` (all M2).
- **Names, addresses and other free-text personal data are not masked.** There is no NLP/NER model in the product: the two spikes missed the speed and quality targets and the training data's licence is unclear (see "Names tier").
- **Secrets without a recognised format.** A bare password, or `PASSWORD=...` with a value that matches no rule, goes out in clear.
- **Encoded secrets**: base64-wrapped, hex, double-encoded, compressed, or split across two fields.
- **Late detection.** If a copy of a value went out before kakure first detected it, that copy cannot be recalled. kakure counts it and tells you to rotate.
- **Cap tails.** A prefix or `Bearer` run longer than 512 B is masked up to 512 B and the tail goes out in clear. A JWT whose second dot comes after 8 KB is not masked at all.
- **Fields that are not scanned**: base64 images and PDFs; the message-level `metadata` subtree and `id` / `name` / `model` / `type` values; `mcp_servers[].authorization_token`; JSON keys. Thinking blocks and server-tool result blocks are never rewritten.
- **A secret is restored only into the assistant's text and into local file tools** (`Edit`, `Write`, `Read`, ...). A shell, network, MCP or unknown tool receives the placeholder instead, so a shell command may write the literal `[[SECRET_...]]` text (see "Tool-call safety").
- **Only `POST /v1/messages` and `count_tokens`.** Other endpoints with a body get a 400. No OpenAI dialects, no Gemini.

**Not measured yet**

- A real upstream and a TLS handshake: every proxy measurement and the smoke test used a fake upstream over plain HTTP on loopback.
- macOS, arm64, Windows; a quiet, pinned machine.
- Codex, Aider and every agent other than Claude Code; OAuth-login sessions; interactive mode; IDE integration.
- Long sessions, compaction, sub-agents, `--bg` sessions and several tool calls in one message through kakure.

**Out of reach for any local proxy, or out of scope**

- **Agents that cannot be redirected**: Cursor, Windsurf, Amp, Copilot-hosted models, Zed-hosted models, Gemini CLI with Google login, Bedrock SigV4.
- **Anything already sent** before kakure was in the path, and sessions started outside `kakure run`.
- **Your source code itself** and internal project or host names.
- **Exfiltration by the agent's own tools** (`curl`, `git push`); arguments sent to remote MCP servers. kakure is not egress control.
- **A compromised machine**, malware under your user, a poisoned process environment, swap or hibernation files.
- **Indirect identification** (job title + city + employer).

kakure is **local, reversible pseudonymisation and data minimisation**. It is not anonymisation, not a firewall and not a compliance tool, and it does not make a workflow GDPR- or KVKK-compliant.

## Measured numbers

**The Rust binary** ([`docs/OLCUM-M1.md`](docs/OLCUM-M1.md)). Measured on **one shared, loaded machine** (load average about 1.2 to 2.5, recorded per row in that file), against a fake upstream on a warm connection: **latencies are upper bounds**; sizes and counters are exact. Values are medians of 5 repetitions.

| Metric | Measured |
|---|---|
| Binary size, stripped | 2.69 MB (glibc, the default build); 2.81 MB (musl, static) |
| RSS: startup / idle after the first request / peak on a 2 MB body / peak after 100 × 2 MB | 3.64 / 3.95 / 6.00 / 6.76 MiB |
| Idle, 60 s (fresh, and after one request) | 0 CPU ticks, 0 voluntary context switches, 1 thread |
| Added latency p50 / p99, 10 KB body | 0.42 / 1.22 ms |
| Added latency p50 / p99, 200 KB body | 3.31 / 7.17 ms |
| Added latency p50 / p99, 2 MB body | 22.37 / 29.02 ms |
| Same, p50, for a proxy that masks nothing (the cost of the extra hop) | 0.32 / 1.72 / 7.87 ms |
| Ratio p50(kakure) / p50(proxy that masks nothing), 10 KB / 200 KB / 2 MB | 1.17 / 1.39 / 1.48 |
| Scan time per 100 KB, in-process: hit-free code-like text / generated corpus / hit-dense stress text | 0.428 / 1.137 / 2.731 ms |
| Crates | 14 direct, 66 in `Cargo.lock` |

An `opt-level=z` build is smaller (2.16 MB) but missed the 200 KB latency gate in that run (p50 4.66 ms against a limit of 4 ms); the default is `opt-level=3`.

**Smoke test with a real agent** ([`experiments/client/kakure/SONUC.md`](experiments/client/kakure/SONUC.md)). Claude Code 2.1.333 through `kakure run` against a fake upstream: scenarios K0 to K5 passed. With kakure in the path, the synthetic secret and email were seen raw upstream in 0 of 8 requests (in 1 of 1 in the control run without kakure); the reply text and a file written with `Write` got the originals back; a `Bash` command got the placeholder for the secret and the original for the email. **One green run, one CLI version.**

**Python reference** ([`experiments/SONUC.md`](experiments/SONUC.md); synthetic corpus generated from the same specification as the detector, so a regression check, not an accuracy claim; mostly M2 classes).

| Metric | Measured | Section |
|---|---|---|
| Labelled values left unmasked | 4,542 of 59,885 (20,000 documents); all in classes that are missed by design (no key name, no context word) | D6 |
| Recall, strong classes (checksum IDs, card, IBAN, email, prefix secrets), hold-out templates | 100% (n = 15,783) | D5 |
| Recall, weak IDs with a context word, hold-out | 100% (n = 1,497) | D5 |
| Recall, prefix secrets per rule | 100% for each of 43 rules (n = 100 per rule); short-body fakes masked: 0 of 344; near-miss fakes masked: 0 of 520 | D12, D12b |
| Recall, assigned secrets **with** a key name / **all** labelled assigned secrets | 99.67% (n = 4,528) / **73.12%** (n = 6,172; 0 of 1,644 keyless ones masked) | D5' |
| More than 256 assigned secrets in one request, rewritten by the model without the key name | 72 of 72 went out in clear | D16 |
| False masks in code-like text | 2.703 per 100 KB (135 hits in 4.88 MB) | D4 |
| Random strings passing a checksum | TCKN 0.91%, Steuer-ID 0.30%, card 2.90%, IBAN 1.04%, DNI 3.85%, NIE 3.89%, GSTIN 0.07% | D1 |
| `terms.txt` variants found | 621 of 621 | D14 |

## Agent coverage

| Label | Agents | Meaning |
|---|---|---|
| **Tried** (today) | Claude Code 2.1.333 only | The smoke test above: fake upstream, one green run. |
| Planned | Codex (M3), Aider (M4, wire level only) | Not tested at all; their API dialects are not in the binary. |
| **Expected** later | Cline, Continue, OpenCode, Zed (BYOK), Copilot BYOK custom endpoint, SDK scripts | Speak a planned API dialect; unverified. |
| **Cannot be protected** | Cursor, Windsurf, Amp, Copilot-hosted, Zed-hosted, Gemini CLI "Login with Google", Bedrock SigV4 | The request does not go through a user-set base URL. |
| Later | Gemini CLI with API key, Goose, Windows | Not in v0.1. |

## Tool-call safety

A restored value inside a tool call can do damage, so restore is decided per tool, from the tool's name:

- Assistant text and local file tools (`Edit`, `Write`, `Read`, ...): every value is restored.
- Shell tools (`Bash`, ...), MCP tools and unknown tools: a secret is never restored. An email is restored only if it contains no shell metacharacters.
- Network tools (`WebFetch`, ...): a secret is never restored.

In M1 a value that may not be restored simply stays a placeholder in the tool call, and the session summary counts it. The designed behaviour (M3) is to block such a call by appending `__REDACTION_BLOCKED` to the tool name, so the client refuses it as an unknown tool. That client behaviour was checked without kakure in the path: Claude Code 2.1.332 did not execute a poisoned tool name in default mode, `dontAsk`, with a `Bash(*)` allow rule, or in permission-bypass mode ([`experiments/client/SONUC.md`](experiments/client/SONUC.md); one CLI version, one or two runs per scenario).

## Names tier (NLP)

Names and addresses need a model, and the product has none. The first spike ([`experiments/nlp/SONUC.md`](experiments/nlp/SONUC.md)) was a no-go on cost: 489 MB RSS and 801 to 876 ms per 1,000 characters. The second ([`experiments/nlp/v2/SONUC.md`](experiments/nlp/v2/SONUC.md)) aimed at precision and recall of at least 0.90 in every locale. Its fine-tuned, pruned model fits the size and memory limits (49.7 MB on disk, 164 MB RSS) but **missed the quality target on real text** (WikiANN: 0 of 7 locales met both thresholds) and **the speed target** (240 to 553 ms per 1,000 characters at low load, 3 to 7 times over the limit). The training data's licence is unclear, so those weights cannot be shipped. Until that changes, names are covered only by `terms.txt`, which arrives in M2.

## Design constraints

- One binary. No daemon, no auto-update, no telemetry.
- Writes nothing to disk. Key and value table live in RAM and die with the process. The optional `--log` holds counters, never values.
- Listens on `127.0.0.1` only, ephemeral port, random path token, exact `Host` check; requests carrying `Origin` or `Sec-Fetch-*` are refused.
- No TLS interception and no local CA, ever.
- No periodic timers: zero CPU when idle (measured above).
- Dependency bans checked in `make qa`: `regex`, `serde`, `serde_json`, `clap`, `openssl`, `h2`, `reqwest`, `tracing`/`log` and others. Limits: at most 15 direct crates and 70 in `Cargo.lock`.
- `unsafe` forbidden outside one small system module; panics abort.

## Roadmap

| Milestone | Scope | State |
|---|---|---|
| **M1** (alpha) | `kakure run -- claude`; Anthropic Messages API; prefix secrets, PEM, JWT, DB-URL, email; text restore; per-tool restore rule; listener hardening and fail-closed | core and proxy binary written and measured; open: refusing `--bg` and classifying three content-block types against the API reference; not yet run against the real API |
| **M2** | Digit IDs, the seven locale packs, checksums, context words, assigned secrets, `terms.txt`, the rest of the vault pass, `kakure scan` | not started |
| **M3** | Tool-call blocking; OpenAI Responses API; Codex launcher | not started |
| **M4 = v0.1.0** | Chat Completions and Aider; `kakure serve`; release with `install.sh`; `SECURITY.md` | not started |
| Later | Gemini, names tier (only if it meets the quality, cost and licence conditions in the spec), Windows | |

## Reproducing the measurements

- Product binary: `tools/olc_m1.sh` (runs in Docker, rewrites `docs/OLCUM-M1.md`; takes a while).
- Smoke test: `bash experiments/client/kakure/run.sh` (needs the `claude` CLI and Docker; set `KAKURE=<path to the binary>`; uses a fake key and a fake upstream).
- Python reference: `make qa`.
- Client behaviour without kakure: `bash experiments/client/run.sh` and `bash experiments/client/bypass/run.sh`. NLP spikes: the Docker commands in the header of `experiments/nlp/run.sh`.

## Contributing

Reports of a missed value (false negative) or a wrongly masked value (false positive) are the most useful contribution. **Never include real data.** Send a value-free shape signature instead: replace every digit with `9`, every upper-case letter with `A`, every lower-case letter with `a`, and keep the surrounding words (for example `vergi no: 9999999999`).

## Security

There is no `SECURITY.md` yet and **no process for reporting a vulnerability has been defined**. `SECURITY.md` is planned for v0.1.0. Until then, do not post exploitable details or real secrets in public issues.

## Licence

Apache-2.0; the full text is in [`LICENSE`](LICENSE).

## Brand assets

The mark is a disc behind the slats of a lowered blind: the value is still there, just hidden. Use the files in [`assets/brand/`](assets/brand/) unmodified; "dark" and "light" in a file name refer to the background the file is for. Rules are in [`assets/brand/README.md`](assets/brand/README.md).
