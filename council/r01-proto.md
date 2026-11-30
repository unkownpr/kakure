# R01 — proto (Agent Protocol & Integration) — açılış pozisyonu

**Tez:** Bu ürünün zor kısmı detection değil, wire-fidelity. Mevcut araçların hepsi tool-call argümanlarını veya Anthropic stream'ini en az bir kez bozdu (04 §3: LiteLLM #46087/#31950/#49638, PasteGuard #203). Detector %99 recall yapsa bile ajanı bozan proxy 1 günde kaldırılır.

## MVP kapsamı (benim koltuğumdan)
1. **Sadece reverse proxy, Tier A/B** (04 §1): tek port, path-routed. Dialect sırası: (a) Anthropic Messages + `count_tokens`, (b) OpenAI Responses **SSE**, (c) Chat Completions, (d) Gemini API-key modu — (d) ancak kayıtlı gerçek fixture ile doğrulanırsa MVP'ye girer; 04 §2.4 alan adları ve `thoughtSignature` hâlâ [U].
2. **M0 = detector'sız şeffaf proxy.** Önce byte-identical passthrough kanıtlanır: Claude subscription OAuth (`Authorization` + `anthropic-beta` verbatim), `ping` anında relay, upstream error body ve `retry-after`/`x-should-retry` aynen (04 §5.8). Detector bundan sonra takılır.
3. **Byte-splice, reserialize yok** (04 §4.3 kural 4, 05 §4). Tanınmayan her block/event/alan byte-identical geçer.
4. **Opak liste hard-coded:** `thinking`/`signature`/`redacted_thinking`, `encrypted_content`, `thoughtSignature`, base64 source, `tools[]`, Claude Code attribution block. Thinking'e **iki yönde de sıfır dokunuş** — `thinking_delta` içinde restore da yok (kullanıcı thinking'de placeholder görür; kabul).
5. **Tek restorer**, iki mod: plain / JSON-string-içi (restore edilen değer JSON-escape edilir). Hold-back ≤ max placeholder uzunluğu (~24 byte), content-block/tool-call index başına. Responses'ta `.done` ve `response.completed` tam-metin tekrarları da restore edilir (04 §2.3 tuzağı). Non-streaming yanıt: string-leaf yürüyüşü.
6. **Placeholder:** `[[TYPE_xxxxxxxx]]`, id = base32(HMAC(key, type‖0x00‖value))[:8], sabit genişlik, alfabe yalnız `[A-Z0-9_\[\]]`. **Sayaç (`EMAIL_1`) yok**: paralel subagent'larda tespit sırasına bağlı, prefix'i bozar (04 §4.4). Restore yalnız vault'ta olan token için (forgery bedavaya çözülür, 06 §2.5).
7. **Sıkıştırma:** ingress'te gzip + zstd decode (Codex ChatGPT login'de zstd default, 04 §5.3); bilinmeyen `Content-Encoding` → 415, asla taranmamış forward yok. Upstream'e `Accept-Encoding: identity`. İstemci gzip gönderdiyse upstream'e de gzip'le (2 MB gövde 20 Mbit uplink'te ~0.8 s vs ~0.2 s; her turda ödenir).
8. **Launcher + doctor:** `run -- claude|codex|gemini|aider`; doctor Codex'e `supports_websockets=false` yazar (aksi 5–75 s reconnect, 04 §2.3).

## Değişmez (invariant) — tasarımın omurgası
**`redact(prefix)` yalnızca (key, ruleset_version, prefix) saf fonksiyonudur.** Sonuçları:
- Detection kararı block bazında dondurulur; sonradan öğrenilen değer geçmiş block'lara geriye dönük uygulanmaz (04 §4.3 kural 2).
- **Assistant-role block'larda taze detection YOK**; yalnızca o konuma kadar vault'a girmiş değerler → placeholder (vault-only substitution). Aksi halde modelin kendi yazdığı `support@acme.com` sonraki turda maskelenir, upstream'in ürettiği byte'lar değişir → `bound to a different conversation` 400. Bu, 04 §4.3 kural 3'ün `hash(restored block)` cache'ine ihtiyaç duymayan, restart'ta yeniden türetilebilir halidir.
- ruleset/config oturum ortasında değişirse eski block'lar cache'ten replay edilir; yeni kural yalnız yeni block'lara.
- Key: MVP'de **process-ömürlü random** (`run` wrapper = oturum). `--resume` bir kez prefix değiştirir; ama cache TTL zaten 5 dk/1 sa olduğundan kayıp ≈ 0, thinking için Claude Code kendi kurtarır [V]. Keychain persist opt-in, sonra.

## Açıkça KAPSAM DIŞI
MITM/CA (Cursor, Windsurf, Amp, Copilot-hosted → "korunmuyor" diye belgelenir) · Bedrock SigV4 + eventstream codec · WebSocket frame proxy / Realtime (upgrade'e hızlı temiz ret) · image/PDF OCR (passthrough + uyarı) · cross-dialect çeviri · format-preserving fake · **system prompt'a açıklama notu enjekte etmek** (cache prefix + attribution strip riski, 04 §4.2; 06 §2.2: faydası da ölçülmemiş) · Batches/Files API (varsayılan lokal 4xx blok) · tool-adına göre sink-aware restore (ajan başına tool isimleri farklı, shell opak; MVP'de tek anahtar: `restore_secrets_in_tools = all|none`, default `all` — yoksa `Edit old_string` dosyayla eşleşmez, ajan çalışmaz).

## Araştırmaya itiraz
- 04 §5.8 "fail closed → local 5xx" **yanlış kod**: SDK'lar 5xx'i backoff ile tekrar dener (Claude Code ~10 kez). Lokal hata **dialect'in kendi error envelope'unda 400 + `x-should-retry: false`** dönmeli; kullanıcı mesajı görür, döngü olmaz.
- 02 §7 `[REDACTED:github_pat:1]` ve 03 `[NAME_1]` önerileri sayaçlı ve `:` içeriyor — reddediyorum (madde 6).

## En büyük tek risk
**Sessiz determinism bozulması.** Prefix'te 1 byte fark → cache tamamen miss + preserved-thinking 400; Claude Code bunu thinking'i atarak sessizce toparlar (04 §4.3), yani hata yüksek sesle değil **fatura ve kalite düşüşü** olarak görünür ve kimse proxy'den şüphelenmez. Kapı (PR gate, exit 2): her byte offset'te split round-trip %100; iki-tur replay'de redacted prefix byte-identical; gece koşusu: 50 turluk tool'lu oturum `prefix_mismatch_behavior:"error"` ile **0 adet 400**, cache-read oranı proxy'siz koşudan ≤ %1 sapma.

KARAR ÖNERİSİ:
1. MVP = reverse proxy + 3 dialect (Anthropic, Responses-SSE, Chat) + koşullu Gemini; M0 şeffaf passthrough ve conformance suite detector'dan ÖNCE yazılır.
2. "redact(prefix) saf fonksiyon" invariant'ı ve "assistant block'ta taze detection yok" kuralı anayasa maddesi olsun; HMAC'li sabit genişlikte `[[TYPE_id]]`, sayaç yasak.
3. Fail-closed = dialect-native 400, 5xx değil; thinking iki yönde dokunulmaz.
