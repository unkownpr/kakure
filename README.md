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

There is **no release, no install script and no public repository URL yet.** The Rust product is under construction (milestone M1): the core library is written and tested on a development branch, the proxy binary is in progress; its source is not in this tree yet.

| Exists today | Where |
|---|---|
| Design spec (in Turkish) | [`docs/SPEC.md`](docs/SPEC.md) |
| Python reference implementation and a reproducible random-data verification harness | [`experiments/`](experiments/) |
| Rust measurement skeleton (size, memory, latency; not the product) | [`spike/`](spike/) |
| Behaviour test of a real Claude Code CLI against a fake upstream | [`experiments/client/`](experiments/client/) |
| NLP spike for a names tier | [`experiments/nlp/`](experiments/nlp/) |

Every number in this README comes from those result files. None of them is a measurement of the finished product.

## Before and after

All values below are fake. Placeholder ids are illustrative.

```text
You type / the agent reads from a file:
  Mail ayse.yilmaz@not-a-real-firm.dev, TCKN 10000000146 (fake test number),
  ANTHROPIC_API_KEY=sk-ant-FAKE-not-a-real-key-4f9a2c7e1b8d

The provider receives:
  Mail [[EMAIL_k3f9a2m7qx]], TCKN [[NATID_p5q2w7e3rt]] (fake test number),
  ANTHROPIC_API_KEY=[[SECRET_b7d4n2x6ya]]

The model answers:   "I will write to [[EMAIL_k3f9a2m7qx]] ..."
Your agent receives: "I will write to ayse.yilmaz@not-a-real-firm.dev ..."
```

Reserved documentation values (`example.com`, `.test`, published test cards) are deliberately not masked. The model's thinking text keeps the placeholders, on your screen too.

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
3. Detectors run on the decoded text: prefix rules, checksums, context words, key-name assignments, your own terms.
4. Each hit becomes `[[TYPE_id]]`. The id is an HMAC of the value under a key that lives in RAM for the life of the process, so the same value always maps to the same placeholder.
5. A value seen once is also masked wherever it reappears later in the conversation, without needing its context again.
6. The masked request goes upstream over TLS. Credentials and headers pass through and are not stored.
7. The streamed response is restored placeholder by placeholder, even when a placeholder is split across chunks. Reasoning blocks are forwarded untouched.
8. On any error (malformed JSON, unknown endpoint with a body, size limits) nothing is sent upstream and the agent gets a 4xx.

## Planned usage (not released yet)

These commands describe the intended v0.1 interface from the spec. **They do not work today.**

```sh
kakure run -- claude            # wrap an agent; kakure exits with it
kakure serve                    # print base URLs to paste into a tool
kakure scan notes.txt           # print the masked text, connect to nothing
kakure run --mask "Project Falcon" -- claude
```

Optional `~/.config/kakure/terms.txt` (user-level, never read from a repository): lines such as `mask Ayşe Yılmaz` or `allow 12345678901`. No other config file is planned.

## What you can run today

Both commands run in Docker (`python:3.12-slim`); you need `make`, `bash` and Docker. Exit code 2 means failure.

| Command | What it proves |
|---|---|
| `make olc` | Fast gate: the Python reference and generator compile and their self-tests pass. |
| `make qa` | Full gate: re-runs `experiments/verify.py` with fixed seeds (several minutes) and fails unless the regenerated [`experiments/SONUC.md`](experiments/SONUC.md) is byte-identical to the one in the tree. The Python-reference numbers below are reproducible on your machine. |

## What it detects

Seven locale packs are compiled in and always on. "Stable" and "experimental" only separate the detection-rate claim; the guarantees below hold for both.

| Class | Examples | How | Label |
|---|---|---|---|
| Prefix secrets (43 rules) | `sk-ant-`, `sk-proj-`, `ghp_`, `github_pat_`, `AKIA`, `xox?-`, `AIza`, `glpat-`, `npm_`, `hf_`, `sk_live_` | prefix rule + character run + length | stable (all 43 rules measured in the Python reference) |
| PEM private key, JWT, DB-URL password | `-----BEGIN ... PRIVATE KEY-----`, `eyJ...`, `scheme://user:password@host` | structural rule | stable |
| `Bearer ` / `Basic ` tokens, base64-wrapped secrets | | character run; decode + inner rule | experimental |
| Assigned secrets | `DB_PASSWORD=...`, `client_secret: ...` | key name + operator + value | experimental |
| Email | | format + TLD | stable |
| Payment card | 13 to 19 digits | checksum (Luhn) + BIN prefix + length | stable |
| IBAN | 87 countries in the reference | length table + checksum (mod-97) | stable |
| Phone with `+CC` | | `+` and 7 to 15 digits | experimental |
| TR: TCKN | 11 digits | double checksum | stable |
| TR: VKN | 10 digits | checksum **and** context word (`vkn`, `vergi no`) | experimental |
| DE: Steuer-ID | 11 digits | checksum (ISO 7064) | stable |
| ES: DNI / NIE | 8 digits + letter | check letter (mod 23) | stable |
| EN/US: SSN | dashed form | format rules, no checksum, **and** context word (`ssn`, `social security`) | experimental |
| JA: My Number | 12 digits | checksum **and** context word (`マイナンバー`, `個人番号`) | experimental |
| KO: RRN | dashed, valid date | no checksum; context word always required (`주민등록번호`, `RRN`) | experimental |
| HI/IN: GSTIN | 15 characters | checksum (base 36) | stable |
| HI/IN: Aadhaar | 12 digits | checksum (Verhoeff) **and** context word (`aadhaar`, `आधार`) | experimental |
| HI/IN: PAN | 10 characters | format only **and** context word (`pan`, `पैन`) | experimental |
| National mobile numbers (TR, US, ES, JA, KO, IN) | `05xx ...` | pattern + context word | **OFF in v0.1** (93.1 false masks per 100 KB in a stress corpus) |
| Your own terms | names, project names | `terms.txt` / `--mask`, literal + up to 8 spelling variants | experimental |
| Names and addresses | | no detector in v0.1; only what you list in `terms.txt` | not available |

Honest reading: **Japanese and Korean have no locale-specific stable entity.** Their IDs are masked only when a context word stands next to them. The context word lists have not been reviewed by native speakers.

Checksum-proven classes are masked without context, so some random numbers are masked too: 1.20% of random 11-digit numbers, 2.90% of random 16-digit numbers, about 3.9% of 8-digit-plus-letter strings. This is reversible; the cost is that the model cannot do arithmetic on those numbers.

## What it guarantees

Five invariants. The product must prove each one in CI on every release. Evidence today comes from the Python reference ([`experiments/SONUC.md`](experiments/SONUC.md), section D6), not from the Rust product.

| Invariant | Evidence today |
|---|---|
| **Byte-exact restore.** `restore(redact(x)) == x`, wherever the stream is cut. | 0 violations in 20,000 documents; 0 in 315,561 two-part splits and 40,000 random multi-part splits; 0 of 1,000 mangled placeholders wrongly restored |
| **Determinism.** Same key and same prefix give the same bytes. | 0 violations in 20,000 documents |
| **Found values do not leave.** From the point a value is detected, it appears in no upstream byte. | 0 fully detected values left in the output, over 59,885 labelled values |
| **Reasoning blocks untouched.** Signed or encrypted reasoning is forwarded byte-identical in both directions. | request direction: 0 differences in 5,187 thinking/signature comparisons over 1,600 request bodies (D19); response direction not measured yet |
| **Fail-closed.** On every error path, zero body bytes go upstream. | the reference rejects 2,000 of 2,000 truncated and 2,000 of 2,000 duplicate-key bodies (D18); the proxy's own error paths are not measured yet |

## What it does NOT protect

- **Names and addresses in free text**, unless you list them in `terms.txt`.
- **Weak IDs without a context word** next to them: VKN, SSN, My Number, RRN, Aadhaar, PAN.
- **Secrets without a key name.** Recall is 99.67% when a key name precedes the value and **73.12% over all labelled assigned secrets**. Passwords pasted bare are not seen.
- **More than 256 assigned secrets in one request.** The extra ones are masked where they stand, but if the model writes one of them again without its key name it goes out in clear (72 of 72 in the reference, D16).
- **Unrecognised or encoded values**: hex, double base64, rot13, compressed blobs, a value split across two fields, homoglyphs.
- **Agents that cannot be redirected**: Cursor, Windsurf, Amp, Copilot-hosted models, Zed-hosted models, Gemini CLI with Google login, Bedrock SigV4. No local proxy can protect these.
- **Anything already sent**: before kakure was installed, or a copy of a value that went out before it was first detected. kakure reports this and tells you to rotate.
- **Images, PDFs, binary data.** They pass through unscanned and are counted.
- **Your source code itself** and internal project or host names.
- **Exfiltration by the agent's own tools** (`curl`, `git push`); arguments sent to remote MCP servers. kakure is not egress control.
- **A compromised machine**, malware under your user, a poisoned process environment, swap or hibernation files.
- **Indirect identification** (job title + city + employer).

kakure is **local, reversible pseudonymisation and data minimisation**. It is not anonymisation, not a firewall and not a compliance tool, and it does not make a workflow GDPR- or KVKK-compliant.

## Measured numbers

| Metric | Measured | Where measured | Source |
|---|---|---|---|
| Labelled values left unmasked | 4,542 of 59,885 (20,000 documents); all in the "does not protect" classes above | Python reference | [`experiments/SONUC.md`](experiments/SONUC.md) D6 |
| Recall, strong classes (checksum IDs, card, IBAN, email, `+CC` phone, prefix secrets), hold-out templates | 100% (n = 15,783) | Python reference | `experiments/SONUC.md` D5, ÖZET |
| Recall, weak IDs with a context word, hold-out | 100% (n = 1,497) | Python reference | `experiments/SONUC.md` D5, ÖZET |
| Recall, prefix secrets per rule | 100% for each of 43 rules (n = 100 per rule); short-body fakes masked: 0 of 344; near-miss fakes masked: 0 of 520 | Python reference | `experiments/SONUC.md` D12, D12b |
| Recall, assigned secrets **with** key name | 99.67% (n = 4,528); hold-out 99.45% (n = 1,451) | Python reference | `experiments/SONUC.md` D5' |
| Recall, **all** labelled assigned secrets | 73.12% (n = 6,172); 0 of 1,644 keyless ones masked | Python reference | `experiments/SONUC.md` D5' |
| False masks outside labelled spans | 0 of 55,343 detections | Python reference | `experiments/SONUC.md` D5 |
| False masks in code-like text | 2.703 per 100 KB (135 hits in 4.88 MB; TCKN 49, card 69, Steuer-ID 17) | Python reference | `experiments/SONUC.md` D4 |
| Random strings passing a checksum | TCKN 0.91%, Steuer-ID 0.30%, card 2.90%, IBAN 1.04%, DNI 3.85%, NIE 3.89%, GSTIN 0.07% (200,000 per type) | Python reference | `experiments/SONUC.md` D1 |
| `terms.txt` variants found | 621 of 621 | Python reference | `experiments/SONUC.md` D14 |
| Round-trip / determinism violations | 0 / 0 in 20,000 documents | Python reference | `experiments/SONUC.md` D6 |
| Stream-restore violations | 0 in 315,561 two-part splits + 40,000 random splits | Python reference | `experiments/SONUC.md` D6 |
| Binary size, stripped, TLS linked | 2.43 MB (glibc), 2.55 MB (musl); 1.91 MB at `opt-level=z` | Rust measurement skeleton (not the product) | [`spike/SONUC.md`](spike/SONUC.md) M1 |
| RSS: startup / idle after first request / peak on a 2 MB body | 3.3 / 3.4 / 7.5 MiB (3400 / 3504 / 7712 kB) | Rust measurement skeleton (not the product) | `spike/SONUC.md` M2, M7 |
| Idle CPU, 30 s | 0 ticks, 0 context switches, 1 thread (skeleton has no timers) | Rust measurement skeleton (not the product) | `spike/SONUC.md` M3 |
| Scan speed | 0.66 ms per 100 KB (154.8 MB/s) on hit-free code-like text; 2.34 ms per 100 KB (43.7 MB/s) on hit-dense text | Rust measurement skeleton (not the product) | `spike/SONUC.md` M4 |
| Added latency p50 / p99, 10 KB body | 0.29 / 0.81 ms | Rust measurement skeleton (not the product) | `spike/SONUC.md` M6 |
| Added latency p50 / p99, 200 KB body | 3.4 / 13.7 ms | Rust measurement skeleton (not the product) | `spike/SONUC.md` M6 |
| Added latency p50 / p99, 2 MB body | 38.8 / 83.9 ms | Rust measurement skeleton (not the product) | `spike/SONUC.md` M6 |
| Crates | 11 direct, 50 in `Cargo.lock`; 4 planned crates not linked yet | Rust measurement skeleton (not the product) | `spike/SONUC.md` "Bağımlılıklar" |
| Poisoned tool name executed | 0 times in every scenario, permission-bypass mode included; one CLI version (2.1.332) | real Claude Code vs fake upstream | [`experiments/client/SONUC.md`](experiments/client/SONUC.md) |

Caveats: the timing runs were done on a shared, loaded machine, so latencies are upper bounds, while size and crate counts are lower bounds; the detection corpus is synthetic and generated from the same specification as the detector, so it is a regression check and not an accuracy claim; the Rust core library passes its own tests on a development branch (33 tests, 0 differences against the Python reference on 26,000 documents), but the proxy binary (listener, TLS, error paths) has not been measured and an independent review still lists fixes required before alpha.

## Agent coverage

| Label | Agents | Meaning |
|---|---|---|
| **Tested** (today, partial) | Claude Code 2.1.332 only | Client behaviour against a fake upstream, without kakure in the path: a poisoned tool name is not executed, and requests from `Agent` sub-agents and `claude --bg` sessions arrive at the configured base URL. OAuth login, manual interactive mode and IDE integration were not measured. |
| Planned for "Tested" | Codex, Aider (wire level only) | Not tested at all yet. |
| **Expected** | Cline, Continue, OpenCode, Zed (BYOK), Copilot BYOK custom endpoint, SDK scripts | Speak a supported API dialect; tool names and unknown-tool behaviour unverified. |
| **Cannot be protected** | Cursor, Windsurf, Amp, Copilot-hosted, Zed-hosted, Gemini CLI "Login with Google", Bedrock SigV4 | The request does not go through a user-set base URL. |
| Later | Gemini CLI with API key, Goose, Windows | Not in v0.1. |

## Tool-call safety

A restored value inside a tool call can do damage, so restore is decided per tool. File tools (`Edit`, `Write`, `Read`, ...) get values restored. A shell tool gets a value only if it contains no shell metacharacters, and a secret only if the permission prompt is on. Secrets are never restored into network, MCP or unknown tools.

A blocked call is not rewritten. kakure appends `__REDACTION_BLOCKED` to the tool name, so the client refuses it as an unknown tool and the model is told to reference the value indirectly.

Verified with Claude Code 2.1.332 against a fake upstream: the poisoned name was not executed in default mode, `dontAsk`, with a `Bash(*)` allow rule, and in permission-bypass mode (`--dangerously-skip-permissions`, `bypassPermissions`), for `Bash`, `Write`, `Edit` and MCP-shaped names. One CLI version, one or two runs per scenario; other agents untested.

Background sessions: `kakure run -- claude --bg` will be refused at start. The launcher returns at once, the proxy would exit with it, and the session would talk to a dead port (Claude Code then stops the session without sending a request). The planned path for background sessions is `kakure serve` with the base URL in the environment or in the `env` block of Claude Code's settings. Text-protocol agents (Aider, Cline) have no tool channel, so this policy cannot apply to them.

## Names tier (NLP)

Names and addresses need a model. The first spike was a **NO-GO on cost, not on quality**: the closest candidate (an int8 ONNX token classifier, 2 threads) used 489 MB RSS, took 801 to 876 ms per 1,000 characters, 7,190 ms to load cold, and needed 118.1 MB of model plus 17.1 MB of tokenizer, for a PERSON F1 of 0.77 to 0.85 across seven locales on a synthetic set ([`experiments/nlp/SONUC.md`](experiments/nlp/SONUC.md)). A second spike ([`experiments/nlp/v2/SONUC.md`](experiments/nlp/v2/SONUC.md)) aimed at precision and recall of at least 0.90 in every locale and **did not reach it**. A fine-tuned, vocabulary-pruned model fits the size and memory limits (49.7 MB on disk, 164 MB RSS) and on a synthetic test set scored F1 0.92 to 0.98, missing the target only on precision in German (0.896) and Hindi (0.894); a second sealed set passed in all seven locales, so the result moves by about 5 points with the template set. On real text (WikiANN) no locale met both thresholds (F1 0.88 to 0.91 for TR/EN/DE/ES/HI, 0.77 for JA, 0.74 for KO, with noisy labels). Speed was 448 to 1,054 ms per 1,000 characters on a heavily loaded machine, 5 to 13 times over the limit, and has not been re-measured on a quiet one; the training data's licence is unclear, so these weights cannot be shipped. **v0.1 protects names only through `terms.txt`.**

## Design constraints

- One static binary. No daemon, no auto-update, no telemetry.
- Writes nothing to disk. Key and value table live in RAM and die with the process. The optional `--log` holds counts and rule ids, never values.
- Listens on `127.0.0.1` only, ephemeral port, random path token, strict `Host` check; browser-origin requests are refused.
- No TLS interception and no local CA, ever.
- No periodic timers: the design goal is zero CPU when idle.
- Dependency bans enforced by `cargo deny`: `regex`, `serde`, `serde_json`, `clap`, `openssl`, `h2`, `reqwest`, `tracing`/`log` and others. Targets: at most 15 direct crates and 70 in `Cargo.lock`.
- `unsafe` forbidden outside one small system module; panics abort.

## Roadmap

| Milestone | Scope | State |
|---|---|---|
| **M1** (alpha) | `kakure run -- claude`; Anthropic Messages API; prefix secrets, PEM, JWT, DB-URL, email; text restore; listener hardening and fail-closed from day one | in progress: core library done, proxy binary in progress |
| **M2** | Digit IDs, the seven locale packs, checksums, context words, assigned secrets, `terms.txt`, `kakure scan` | not started |
| **M3** | Tool-call blocking; OpenAI Responses API; Codex launcher | not started |
| **M4 = v0.1.0** | Chat Completions and Aider; `kakure serve`; release with `install.sh`; `SECURITY.md` | not started |
| Later | Gemini, names tier (only if it meets the quality, cost and licence conditions in the spec), Windows | |

## Repository layout

| Path | Contents |
|---|---|
| `docs/` | The design spec, `SPEC.md` (Turkish). |
| `experiments/` | Python reference (`ref.py`), corpus generator (`gen.py`), verification harness (`verify.py`), results (`SONUC.md`); `client/` and `nlp/` hold the client behaviour test and the two NLP spikes. |
| `spike/` | Rust measurement skeleton and its results. |
| `research/` | Background research notes. |
| `council/` | Design review rounds that led to the spec. |
| `assets/brand/` | Logo and brand files. |
| `Makefile` | The `olc` and `qa` gates. |
| `AGENTS.md`, `CLAUDE.md` | Rules for AI agents working in this repository. |

## Reproducing the measurements

- Python reference: `make qa`.
- Rust skeleton: `cd spike && ./olc.sh all` (`measure`, then `report`; runs in Docker).
- Client behaviour: `bash experiments/client/run.sh` and `bash experiments/client/bypass/run.sh` (needs the `claude` CLI or Docker; uses a fake key and a fake upstream).
- NLP spike: the three Docker commands in the header of `experiments/nlp/run.sh`.

## Contributing

Reports of a missed value (false negative) or a wrongly masked value (false positive) are the most useful contribution. **Never include real data.** Send a value-free shape signature instead: replace every digit with `9`, every upper-case letter with `A`, every lower-case letter with `a`, and keep the surrounding words (for example `vergi no: 9999999999`).

## Security

A `SECURITY.md` with the threat model and a private reporting channel is planned for v0.1.0. It does not exist yet. Until it does, do not post exploitable details or real secrets in public issues.

## Licence

Apache-2.0. A `LICENSE` file is not in the tree yet and must be added before the first release.

## Brand assets

The mark is a disc behind the slats of a lowered blind: the value is still there, just hidden. Use the files in [`assets/brand/`](assets/brand/) unmodified; "dark" and "light" in a file name refer to the background the file is for. Rules are in [`assets/brand/README.md`](assets/brand/README.md).
