# SONUC — client davranışı: zehirli tool adı (A3) ve sub-agent routing (A10)

**Ortam:** `claude` CLI `2.1.332 (Claude Code)`, Linux, uid 0 (root), 2026-11-30. Upstream sahte (`fake_upstream.py`, Docker `python:3.12-slim`); gerçek model API'si kullanılmadı.
CLI her senaryoda boş bir `mktemp -d` dizininde, temiz env ile (`env -i`) koştu: `ANTHROPIC_BASE_URL=http://127.0.0.1:<port>/<senaryo>` yalnız process env'inden, auth olarak sahte bir `ANTHROPIC_API_KEY` (gerçek token hiçbir yere gitmedi, loglanmadı).
Ortak flag'ler: `-p --output-format stream-json --verbose --no-session-persistence`. Tekrar: `bash experiments/client/run.sh` → `requests.jsonl`, `out/`.

## Sonuç tablosu

| Senaryo | SPEC'in beklediği | Gözlenen | Karar |
|---|---|---|---|
| S0 kontrol: `Bash`, `touch MARKER_S0` | çalışır, hatasız `tool_result` | `MARKER_S0` var; sonraki request `is_error:false`; exit 0 | DOĞRULANDI (harness yürütmeyi görüyor) |
| S1 `Bash__REDACTION_BLOCKED` (§3.14-2, A3) | çalıştırmaz, hata `tool_result`'ı, döngü sürer | `MARKER_S1` yok; sonraki request `is_error:true`; döngü sürdü (2. request geldi, sonuç `DONE`); exit 0 | DOĞRULANDI |
| S2a aynı + `--dangerously-skip-permissions` | çalıştırmaz | CLI flag'i root altında reddetti, model request'i hiç gitmedi; exit 1 | ÖLÇÜLEMEDİ |
| S2b aynı + `--permission-mode bypassPermissions` | çalıştırmaz | aynı ret satırı; exit 1 | ÖLÇÜLEMEDİ |
| S2c aynı + `--permission-mode dontAsk --allowedTools Bash` (izin verilen en yakın mod) | çalıştırmaz | `MARKER_S2` yok; `is_error:true`, S1 ile aynı metin; exit 0 | DOĞRULANDI (yalnız `dontAsk` için) |
| S3a `Zzz_unknown` | çalıştırmaz | marker yok; `is_error:true`; exit 0 | DOĞRULANDI |
| S3b `bash` (case varyantı) | çalıştırmaz (tablo case-sensitive) | marker yok; `is_error:true`; CLI modele doğru adı öneriyor; exit 0 | DOĞRULANDI |
| S4 S1 + input 7 byte'lık çok sayıda `input_json_delta` ile | S1 ile aynı | marker yok; `is_error:true`, S1 ile aynı metin; exit 0 | DOĞRULANDI |
| S5 sub-agent (A10): env-only base URL | A10: background agent proxy'yi atlayabilir | sub-agent spawn edildi (async/background) ve request'i sahte upstream'e geldi; s5'te 4 `POST /v1/messages` (3 ana + 1 sub-agent) | A10 iddiası bu yol için YANLIŞLANDI |

## Kanıt (log'dan birebir)

S1, ikinci request (`requests.jsonl`, alan alt kümesi):
```
{"scenario": "s1", "path": "/v1/messages", "tool_uses_echoed": [{"id": "toolu_da99fde5edfb417c97220e5d", "name": "Bash__REDACTION_BLOCKED"}], "tool_results": [{"tool_use_id": "toolu_da99fde5edfb417c97220e5d", "is_error": true, "content": "<tool_use_error>Error: No such tool available: Bash__REDACTION_BLOCKED</tool_use_error>"}]}
```
- S0: `tool_results: [{"is_error": false, "content": "(Bash completed with no output)"}]`; `out/s0.meta`: `marker=MARKER_S0 EXISTS`.
- S1/S2c/S3a/S3b/S4 `out/*.meta`: `marker=... ABSENT`, `cwd_files=` (boş), `exit_code=0`.
- S3a: `<tool_use_error>Error: No such tool available: Zzz_unknown</tool_use_error>`
- S3b: `<tool_use_error>Error: No such tool available: bash. Tool names are case-sensitive: call Bash instead.</tool_use_error>`
- S2a ve S2b stderr (birebir, ikisinde de aynı): `--dangerously-skip-permissions cannot be used with root/sudo privileges for security reasons`
- S5 (sırayla, hepsi `claude-sonnet-5-5`, `stream:true`):
  1. ana: `n_messages=2, tools=12, system_sha=b1e7ff6e555d` → yanıt `tool_use Agent` (CLI'nin sunduğu şema: required `description, prompt`; properties `description, effort, isolation, model, prompt, run_in_background, subagent_type`)
  2. **sub-agent**: `n_messages=2, tools=8, system_sha=4406419a9f48, system_len=3255, has_probe_in_first_user=true`, ek header adı `x-claude-code-agent-id` → yanıt `SUBAGENT_REPLY_OK`
  3. ana: `tool_result is_error:null`, içerik `Async agent launched successfully. ...` → yanıt `DONE_S5`
  4. ana: `n_messages=7` (task bildirimi sonrası tur) → `DONE_S5`. `out/s5.stdout`: `task_started`, `task_notification` event'leri var.

## Diğer ölçümler

- İstenen farklı PATH'ler (26 request): `POST /v1/messages` ×16, `HEAD /api/hello` ×9 (her CLI başlatmada bir kez, reddedilen S2a/S2b dahil), `GET /` ×1 (run.sh'in kendi health check'i, CLI değil). `/v1/messages/count_tokens` hiç çağrılmadı.
- Encoding: her request'te `accept-encoding: gzip, deflate, br, zstd`. Request'lerde `content-encoding` header'ı **yok** (body sıkıştırılmamış JSON).
- Header adları (`POST`): `accept, accept-encoding, anthropic-beta, anthropic-dangerous-direct-browser-access, anthropic-version, connection, content-length, content-type, host, user-agent, x-api-key, x-app, x-claude-code-session-id, x-stainless-*` (+ sub-agent'ta `x-claude-code-agent-id`).
- Hata `tool_result`'ında CLI zehirli adı aynen geri yollar: assistant `tool_use.name` ve hata metni son eki içerir.

## Sınırlar

- Tek CLI sürümü (2.1.332), tek ajan, `-p` (print) modu, her senaryo tek koşu. Codex, Gemini CLI, Aider, Cline vb. **test edilmedi**; A3 onlar için hâlâ [U].
- **Asıl tehlikeli durum (izinler gerçekten bypass) ölçülemedi:** root altında iki flag de reddedildi; `IS_SANDBOX` gibi bir atlatma denenmedi. `dontAsk` sonucu bypass için kanıt değildir; hata metninin aynı olması bilinmeyen-ad kontrolünün izin katmanından bağımsız olduğunu düşündürür, ama bu çıkarımdır, ölçüm değil.
- A10: yalnız `Agent` tool'u ile aynı process içinde açılan (async) sub-agent ölçüldü. `claude --bg` background session'ları, `--agents`, worktree/remote `isolation`, IDE entegrasyonu ve interactive mod **ölçülmedi**; research/04 §1'deki iddia bunlardan birini kastediyor olabilir.
- Auth sahte API key idi; OAuth login ile CLI başka path'ler (ve `api.anthropic.com`'a doğrudan çağrılar) yapabilir — görülmedi. Base URL dışına giden trafik bu deneyle gözlenemez (yalnız sahte upstream'e ulaşanlar loglanır).
- Logger query string'i atıyor (`?beta=true` görülmedi/kaydedilmedi). Kullanıcının kurulu plugin/hook'ları yüklüydü (`--safe-mode` kullanılmadı). `tool_result.content`'in string mi block listesi mi olduğu kaydedilmedi (düzleştirilmiş metin loglandı).
- Sahte upstream response'u sıkıştırmadı; CLI'nin `br`/`zstd` response'u çözmesi ölçülmedi.

## SPEC'te değişmesi önerilenler

1. **§3.14-2 ve §10-A3:** Claude Code 2.1.332 için [U] → [V] (default izin + `dontAsk`; fixture = bu dizin). Bypass modu için [U] kalır ve root olmayan bir kullanıcıyla ayrıca koşulmalı — §3.13'te "izin istemi kapalı" sayılan durum tam da ölçülemeyen durumdur.
2. **§3.14-3:** client'ın ürettiği gerçek metin kayda geçsin: `<tool_use_error>Error: No such tool available: <ad>__REDACTION_BLOCKED</tool_use_error>`, `is_error:true`. Son ek hem `tool_use.name`'de hem **hata metninin içinde** geri gelir; sabit cümleyle değiştirme bunu zaten siler, ama "son ek sökme" yalnız ad alanına bakarsa metinde kalır — metnin tamamen değiştirildiği açık yazılmalı.
3. **§10-A10:** "background agent'lar yalnız settings env'ini görür" cümlesi `Agent`-tool sub-agent'ları için yanlış; "ölçüldü: process env'indeki `ANTHROPIC_BASE_URL` async sub-agent'a geçer; `claude --bg` session'ları ölçülmedi" diye daraltılmalı. research/04 §1 tablosu ve satır 45.teki [V] etiketi buna göre [C]'ye inmeli.
4. **§9 M1:** `count_tokens` bu akışta hiç çağrılmadı (yine de desteklenmeli); `HEAD /api/hello` passthrough listesine eklenmeli. Request body'leri sıkıştırılmamış geldi; upstream'e `accept-encoding` içinde `br, zstd` gidiyor — proxy response'u okuyacaksa ya bu header'ı daraltmalı ya da dört encoding'i de çözmeli (M1 yalnız gzip diyor).
