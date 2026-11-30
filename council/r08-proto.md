# R08 — proto — PROTOKOL CONFORMANCE SUITE (release gate, aşım = exit 2)
## 1. Fixture biçimi ve sahte upstream
- Dizin: `conformance/<dialect>/<vaka>/` → `tNN.req.json` (client'ın yolladığı gövde), `tNN.up.sse` (upstream'in ham yanıt byte'ları, `\n\n` çerçevesi dahil), `tNN.meta` (düz `anahtar=değer` satırları: header'lar, `content-encoding`, beklenen status). TOML/serde yok; parser `lines()`.
- **Tamamı sentetik, sabit seed'li üreteçten.** Gerçek hesaptan kayıt yok: canary'ler biçimce geçerli ama sahte (`sk-ant-api03-`+deterministik gövde, checksum'ı tutan üretilmiş TCKN/IBAN). Event şekilleri belgelenmiş wire formatından elle kurulur; gerçek trafikle farkı §3'teki canlı smoke yakalar.
- **Şablon belirteçleri** (key process-ömürlü random olduğundan placeholder önceden bilinemez → binary kara kutu test edilir, test-özel key yok): `{{PH:n}}` = sahte upstream'in aldığı request'te görülen n. ayrı placeholder; `{{SIG}}` = `HMAC(mock_key, o ana dek alınan tüm prefix byte'ları)` → Anthropic imza bağını taklit eder, sonraki turda doğrulanır.
- **Sahte upstream** (dev-dep, loopback düz HTTP): aldığı her byte'ı kaydeder; yanıtı iki katmanda böler — **L1 taşıma:** SSE akışı her byte offset'inde 2 parçaya + 1'er byte; **L2 anlam:** placeholder içeren her delta, her bölme noktasında yeniden delta'lara ayrılır. < 4 KB fixture'da tüketici, büyükte seed'li örnekleme. Proxy'ye adres process env'iyle verilir (`ANTHROPIC_BASE_URL=http://127.0.0.1:…`). **sec r07 §2'ye teslim:** R7'de "env'den upstream"e itiraz etmiştim; parite ilkesi (ajan bizsiz de oraya gidecekti; yalnız https veya loopback; başlangıçta görünür) ikna edici, `--upstream` bayrağım düşüyor.
## 2. Invariant'lar (her dialect için aynı liste; Anthropic, Responses SSE, Chat)
| # | Invariant | Geçme ölçütü |
|---|---|---|
| C1 | Passthrough kimliği | Eşleşme yokken: upstream gövde sha256 = client gövde sha256; header kümesi yalnız `host`/`content-length`/`accept-encoding` farkıyla eşit; yanıt byte-identical |
| C2 | Asgari fark | Eşleşme varken: span'ler ve placeholder'lar çıkarılınca iki gövde byte-identical (whitespace, key sırası, escape yazımı aynı) |
| C3 | Prefix determinism | 30 turluk replay (sürücü, aldığı restore edilmiş içerikle geçmişi büyütür): tur k'da yollanan `messages[0..k-1]` bölgesi tur k-1 ile byte-identical; `{{SIG}}` %100 doğrulanır; 2 paralel istekte de |
| C4 | Reasoning zero-touch | `thinking`/`signature`/`redacted_thinking`/`encrypted_content`: aşağı sha = yukarı sha; reasoning kanalında restore sayacı 0; client'a inen reasoning'de canary 0 |
| C5 | Bölünmüş placeholder | L1 × L2'nin her kombinasyonunda: client delta'larının birleşimi = `restore(upstream delta'larının birleşimi)`; event sayısı ve sırası eşit; delta olmayan event'ler byte-identical; akış sonu işareti (`message_stop` / `[DONE]` / `response.completed`) mevcut |
| C6 | Tool-argümanı + escape | Değerler `"`, `\`, satır sonu (PEM), TR/JA metni; derinlik 1 ve 2 (JSON-string içinde JSON): client'ın parse ettiği argüman nesnesi beklenenle eşit (`serde_json` dev-dep oracle), geçersiz JSON 0 |
| C7 | Zehirli-isim tam tur | İzin-atlama bayrağı altında shell'e secret / inert olmayan değer: client `ad__REDACTION_BLOCKED` + **restore edilmemiş** argüman alır; sonraki request'te upstream orijinal adı ve kendi ürettiği byte'ları, `tool_result`'ta sabit notu görür; C3 bozulmaz |
| C8 | Çerçeve/encoding | `Content-Length` = gerçek uzunluk; gzip ve zstd (başlıklı + yalnız magic-byte) gövde çözülür ve taranır (canary upstream'de 0); bilinmeyen encoding 415; bomba reddi; yanıt identity |
| C9 | Bilinmeyen endpoint | Gövdesiz GET passthrough; `/v1/files`, embeddings, batches → native 400 ve **upstream'e 0 byte**; `Upgrade: websocket` → 426 |
| C10 | Hata eşleme | Yerel hatalar (bozuk JSON, yinelenen `role`, derinlik, boyut) → dialect'in kendi error zarfı + 400 + `x-should-retry: false`; upstream 401/429/529 gövde + `retry-after` byte-identical |
| C11 | Canlılık | Bir delta bekletilirken `ping` anında geçer; Responses `.done`/`completed` tam-metin tekrarı = delta'ların restore edilmiş birleşimi |
| C12 | Auth | `Authorization`, `x-api-key`, `anthropic-beta`, `ChatGPT-Account-ID` verbatim; `--log` ve stderr'de grep = 0 |
- **Chair kararının (assistant leaf cache'i v0.1'de yok) dürüst sonucu:** "model değeri kendisi yazar" vakası (r02-proto §1) C3'ü kırar. Bu vaka suite'te **beklenen-başarısız (xfail)** olarak durur ve sayılır; gizlenmez. **advocate r07 §1 "ertele, ölçüme bağla"ya katılıyorum**, şartla: gece cache-read sapması > %1 çıkarsa xfail kaldırılıp cache eklenir.
- advocate r07'nin origin-tagging kesimi C7'yi sadeleştirir (köken fixture'ı gerekmez); `doctor` kesimine de teslim.
## 3. Gerçek-ajan smoke
- **CI'da, API anahtarsız (sahte upstream'e karşı, ajan sürümü pinli):** Claude Code `claude -p`, Codex `codex exec` (+ launcher `-c` ekleri), Aider `--message --yes`; sahte anahtar. Senaryo: canary'li dosyayı oku → `Write`/edit → shell; assert: diske **gerçek** değer yazıldı, upstream'de canary 0, WS denemesi 0, **bilinmeyen-tool fixture'ı** (zehirli ad → client çalıştırmadan hata döner, döngü sürer). Ajanların sahte uçla başsız çalıştığı [U]; çalışmayan ajan "Tested" olamaz.
- **Gece, bloklamayan:** aynı senaryo ajanın `latest` sürümüyle → sürüklenme alarmı.
- **Manuel, release başına imzalı checklist (gerçek hesap ister):** Claude abonelik OAuth; Codex ChatGPT login (zstd gövde, `chatgpt.com` yönlendirmesi); canlı API'de `prefix_mismatch_behavior:"error"` ile 0 adet 400 ve cache-read oranı; placeholder hayatta kalma ≥ %99.5; Tier B eklentileri (Cline, Continue, Zed).
## 4. README etiketlerinin operasyonel anlamı (tablo CI çıktısından üretilir, elle yazılmaz)
- **Tested:** dialect'in C1–C12'si yeşil + pinli sürümde CI smoke yeşil + bu release'in manuel satırı imzalı. Satırda ajan sürümü ve tarih yazar. Gece `latest` smoke'u 7 gün kırmızı kalırsa satır otomatik "Expected (vX'ten beri doğrulanmadı)" olur.
- **Expected:** yeşil bir dialect'i konuşur, ajan smoke'u yok (Cline, Continue, OpenCode, Zed, Goose, SDK'lar). Vaat: wire düzeyi; ajanın tool adları/bilinmeyen-tool davranışı doğrulanmadı → block yerine çalıştırma riski açıkça yazılır.
- **Cannot be protected:** istek kullanıcı-ayarlı base URL'den geçmez (Cursor, Windsurf, Amp, Copilot-hosted, Gemini Google-login). Test yok, çünkü test edilecek yol yok.
KARAR ÖNERİSİ:
1. Suite = sentetik `req.json`+`up.sse`+`meta` fixture'ları, `{{PH:n}}`/`{{SIG}}` şablonlu sahte upstream, L1×L2 bölme fuzz'ı; C1–C12 her dialect için release gate.
2. Assistant-leaf çakışma vakası xfail olarak görünür kalır; gece cache-read sapması > %1 → cache geri gelir.
3. "Tested" = conformance + pinli CI smoke + imzalı manuel satır; README tablosu CI'dan üretilir ve kendiliğinden düşer.
