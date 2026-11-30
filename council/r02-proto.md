# R02 — proto — DETECTION ENGINE: alan haritası, escape, byte-preservation

## 1. Fikir değiştirdiğim iki nokta
- **sec'e teslim (r01-sec §1.3, deny-list):** Request yönünde "bilinmeyen block → dokunmadan geç" fail-open'dı; geri alıyorum. Ama tek sınıf yetmez, **iki sınıf** öneriyorum: *Strong* detector'lar (prefix'li secret, PEM, JWT, DB-URL, strong-checksum ID, email) opak liste dışındaki **her string value**'da çalışır; *weak/context-gated* her şey (VKN, My Number, telefon, generic `key=`) yalnız **bilinen metin alanlarında**. Gerekçe: strong sınıf + "alnum run içinde eşleşme yok" (03 §A.9) bilinmeyen bir enum/id/blob alanını bozamaz; context kuralı bozar.
- **Kendi R1 iddiam + perf'e itiraz (r01-perf "per-block cache YOK, pure function yeter"):** user/tool block'ları için doğru, **assistant block'ları için yanlış.** Örnek: `info@acme.com` maskeli; model maskesiz bir URL'deki `acme.com`'dan aynı adresi *kendisi* yazar. Sonraki turda ne taze detection ne vault-substitution upstream'in ürettiği byte'ı geri verir → prefix değişir → cache miss / thinking 400. Çözüm perf'in kendi yedek planı: **`hash(decoded restored leaf) → restore edilmiş span listesi`** (byte değil, leaf başına birkaç u32; 4 MB LRU). Response yolunda yazılır, request'te hit → tam o span'ler geri placeholder olur. Miss → vault-only substitution. Assistant-role'da taze detection hâlâ yok (model-native PII upstream'den geldi; sızıntı = 0).

## 2. Alan haritası (JSON **key'leri hiçbir dialect'te taranmaz**; yalnız string value)
| Dialect | Bilinen metin (strong+weak) | Assistant-origin (span-cache/vault-only) | Opak (0 byte dokunuş) |
|---|---|---|---|
| Anthropic | `system` (str / `[].text`, ilk attribution entry hariç), user `content` str, `text.text`, `tool_result.content` (str / `[].text`), `document.source.data` (yalnız `type:"text"`) | assistant `text.text`, `tool_use.input` leaf'leri | `thinking.*`, `redacted_thinking.data`, `signature`, base64 `source.data`, `cache_control`, `id`/`tool_use_id`/`name`/`type`/`model`, `metadata.*`, **`mcp_servers[].authorization_token`** |
| Responses | `instructions`, `input` str, `input_text.text`, `function_call_output.output` | `output_text.text`, `function_call.arguments`, `reasoning.summary` | `encrypted_content`, `previous_response_id`, item `id`/`call_id`, **`tools[type=mcp].headers/authorization`** |
| Chat | `content` (str / parts`.text`), `role:"tool"` content | assistant `content`, `tool_calls[].function.arguments` | `image_url.url` (data:), `tool_call_id`, `name` |
| Gemini | `systemInstruction.parts[].text`, user `parts[].text`, `functionResponse.response` leaf'leri | model `parts[].text`, `functionCall.args` leaf'leri | `thoughtSignature`, `inlineData.data` |
- `tools[]`: **sec'e yarı teslim** — HMAC deterministik, cache bozulmaz, doğru. Ama yalnız `description` value'ları (strong sınıf) taranır; `name`, property key, `enum`, `const`, `pattern` opak: maskelenirse `tool_use.name`/arg eşleşmesi kırılır.
- `mcp_servers.authorization_token` ve MCP `headers` upstream'in *kullanması gereken* credential'dır; deny-list bunları `ghp_…` diye maskelerse remote MCP 401 verir. Opak listede açıkça durmalı (canary testi: bu alan değişmeden çıkar).
- **JSON-in-string (çift escape):** `function.arguments`, `function_call.arguments`, `function_call_output.output` decoded değeri `{`/`[` ile başlıyorsa scanner **bir kez** re-entrant çalışır (derinlik cap = 2, offset map bileşimi). Başka alanda iç içe decode yok; canary gate'ine "çift-escaped PEM" varyantı eklenir.

## 3. Escape işleme — 05 §4'ün "fast path = backslash yok" varsayımı gerçek trafikte yanlış
Ajan gövdesinde büyük string'lerin neredeyse tamamı `\n` ve `\"` içerir (dosya okuma, komut çıktısı); "backslash varsa decode + offset map" slow path'i **normal yol** yapar. Üç yol:
- **A (varsayılan):** string'de `\u` ve `\/` yoksa AC **ham byte** üzerinde koşar; validator'lar hit noktasında *escape-aware cursor* ile okur (`\n \t \" \\` = tek decoded char; `\n`/`\"` terminatör, PEM gövdesinde `\n` kabul). Kopya yok, offset = ham offset.
- **B:** `\u` veya `\/` varsa (Aider/LiteLLM = Python `ensure_ascii` → tüm TR/JA/KO/HI metni `\uXXXX` gelir; PHP `\/`) yalnız **o string** scratch'e decode + decoded→raw offset map; match decoded'da, splice ham aralıkta (aralık her zaman tam escape dizisi sınırında). Bypass `"\u0041KIA…"` de buraya düşer.
- **C:** geçersiz escape / lone surrogate / bozuk JSON → dialect-native 400 (fail closed); onarım yok.
- Full-width/Devanagari digit: detect'in sınıf-tablosu yaklaşımını (r01-detect §3) destekliyorum, NFKC kopyası yok. **04 §4.4'e itiraz:** HMAC girdisi `normalized_value` OLMAMALI, decoded **orijinal** byte'lar olmalı; yoksa `＋９０…` ve `+90…` aynı placeholder'a düşer, restore tek yazımı geri verir ve `Edit old_string` dosyayla eşleşmez. Escape yazımı (`\u0041` vs `A`) ise HMAC'e girmez (decoded değer aynı).

## 4. Byte-preservation kuralları (scanner sözleşmesi)
1. Çıktı = girdi; yalnız kabul edilen span'lerin ham aralığı placeholder ile değişir. Placeholder alfabesi escape gerektirmediğinden çevre byte'lara dokunulmaz; whitespace, key sırası, `é` yazımı aynen.
2. Span string-leaf sınırını aşamaz; girdide zaten bulunan `[[TYPE_…]]` biçimli metinle kısmi çakışan span reddedilir.
3. **Overlap:** start'a göre sırala; en uzun kazanır; eşitlikte **sabit rule-id sırası** (PEM > DB-URL > prefix secret > JWT > checksum ID > email > context-generic). Hash-map iterasyon sırası gibi nondeterminism yasak: aynı block → aynı byte, her process'te.
4. Ruleset sürümü oturum boyunca sabit; canlı reload yok (perf'in "mtime check per-request" önerisi prefix'i bozar — yalnız yeni process'te geçerli olsun).
5. `regex` crate core'da **yok** (perf'e katılıyorum): restorer ve scanner'ın ihtiyacı yok, kullanıcı pattern'i v0.1'de yok (advocate: config yok).

## 5. İsim kuralları çatışması: v0.1'de YOK (perf + advocate ile), ama gerekçem protokol
detect'in Tier 1-lite'ı (r01-detect §4) boyut olarak masum; sorun değer sınıfı: isimler **kısa ve model tarafından tahmin edilebilir**. `Can`/`Mark` vault'a girince §1'deki çakışma olasılığı ihmal edilebilir olmaktan çıkar ("Can you…"), ve aynı isim trigger'sız geçtiği block'larda maskesiz kalır → modele hem `[[PERSON_x]]` hem gerçek isim gider, fayda ≈ 0. Sonradan giriş şartım: tip `propagate=false` olur (yalnız trigger span'i, vault-only fallback'e hiç girmez) ve span-cache gate'i yeşil olur. detect'in TR apostrof kuralı (`[[PERSON_x]]'in`) o gün aynen kabul.

## 6. Bütçe (perf'e bırakıyorum, tek ek): yapısal yürüyüş + opak atlama ≥ 1 GB/s (base64'te `"`/`\` yok → `memchr` ile tek sıçrama). Gate: escaped (B yolu) fixture recall'u = ham recall (detect'in önerisi), A/B yolu aynı girdide **aynı span kümesi**.

KARAR ÖNERİSİ:
1. İki sınıflı tarama: strong → opak liste dışı tüm string value'lar; weak/context → yalnız tablodaki metin alanları. Key'ler, tool `name`/schema, MCP credential alanları opak.
2. Escape: ham-byte AC + escape-aware cursor varsayılan; `\u`/`\/` içeren string'de decode+offset map; HMAC girdisi normalize edilmemiş decoded değer. `regex` yok, isim kuralı v0.1'de yok.
3. Assistant-origin leaf'ler için `hash → span list` LRU (4 MB) zorunlu; taze detection yok.
