# R03 — perf — NLP tier (donanımı yormadan), thinking invariant'ı, cache kararı

Uyarı: aşağıdaki model hız/RSS rakamları vendor kaynaklı (03 §B.4) veya [U]; hiçbiri bizde ölçülmedi. Hepsi bütçedir, M0 sonrası benchmark ile sabitlenir.

## 1. Fikir değişikliği: cache — proto'ya TESLİM
R1/R2'de "pure function yeter, per-block cache yok" dedim. İki nedenle yanlış kaldı:
- proto r02 §1: modelin kendi yazdığı `info@acme.com` örneği — assistant leaf'te ne taze detection ne vault-substitution upstream byte'ını geri verir. Haklı.
- Model tier pure function DEĞİL: ORT sürümü, thread sayısı, CPU ISA (AVX2/NEON kernel) değişince eşik civarındaki argmax dönebilir; sidecar unload/crash sonrası aynı blok farklı çıkabilir. Ayrıca her turda geçmişi ~15-45 KB/s ile yeniden taramak imkansız.
**Karar:** `HMAC(key, decoded leaf veya NER window)[:16] -> span list` RAM-only LRU, **8 MB cap** (~48 B/entry => ~170k entry). Byte saklanmaz (advocate r02 §2'nin `hash -> upstream bytes` replay'i session boyutunda RSS demek; reddediyorum, span list aynı işi görür). Eviction determinism riskidir: cap dolarsa stderr uyarısı + sayaç. Tier 0 sonuçları cache'e yazılmaz (0.6 ms/100 KB, yeniden hesap daha ucuz); yalnız NER window'ları ve assistant-origin leaf'ler.

## 2. NLP tier tasarımı
- **Ayrı process (sidecar `<tool>-ner`), core'a asla link edilmez.** Gerekçe: (i) idle unload'da 150-400 MB'ı OS'a kesin geri vermenin tek yolu process'i öldürmek (05 §9.4: allocator geri vermez); (ii) ORT C++ crash izolasyonu (PasteGuard SIGSEGV, 01 §3); (iii) core <= 5 MB kalır. IPC: stdio pipe, length-prefixed frame; ~20-50 us/çağrı [U], inference'ın yanında gürültü.
- **Model yokken core:** yalnız IPC client + prefilter (~birkaç yüz satır, 0 yeni crate). `<tool> model install` açık komut; sha256 core binary'de pinli. Kurulu değilse tier yok, maliyet 0.
- **Model sınıfı:** multilingual MiniLM-L12-H384 sınıfı int8 ONNX token classifier (~110 MB; 117M parametrenin 96M'i embedding tablosu, 03 §B.4), yalnız PERSON + ADDRESS etiketleri — diğer her tip Tier 0'da. Dosya `mmap`: embedding'de yalnız dokunulan satırlar RSS'e girer [U]. Runtime: ORT shared lib (~17-22 MB, 05 §8). `model2vec` (05 §8) elendi: token-level PII modeli yok, context'siz (03 §B.4). **Dürüst sınır:** TR/JA/KO/HI için doğrulanmış küçük model YOK (03 §C.5); arayüz "pluggable ONNX token classifier", model seçimi detect'in etiketli setiyle yapılır.
- **Hangi metin:** (a) user-role prose: her zaman; (b) `tool_result`: yalnız core'daki prefilter'dan geçen window'lar; (c) assistant-origin, `system`, `tools[]`: asla (cache/vault). Window = satır sınırında greedy <= 450 char, leaf'in pure function'ı.
- **Prefilter (us mertebesi, core'da):** window'da harf+boşluk oranı >= %70 VE (satır başı olmayan Capitalised token VEYA Hangul/Kana/Han/Devanagari harf run'ı) VE lockfile/hex/base64/minified değil. Hedef: tool_result byte'larının >= %90'ını eler [U]; gate: etiketli isim span'lerinin >= %95'i prefilter'dan geçmeli.
- **Literal propagation (asıl recall kaldıracı):** modelin bulduğu değer vault'a girer; sonraki bloklarda sec'in vault-pass AC'si (r02 S4) ile HER role'de literal olarak maskelenir — modeli 200 KB'lık `git log` üzerinde koşmadan. proto'nun kısa-isim itirazı (r02 §5) için eşik: yalnız çok-token'lı veya >= 8 byte değer + kelime sınırı. sec'e not: AC "request başına" değil, vault versiyonu değişince yeniden kurulur. advocate'in `--mask` literal listesi (r02 §1a) aynı AC'ye girer; 0 ek maliyet, destekliyorum.
- **Lazy load / idle unload:** sidecar ilk uygun window'da spawn (load ~200-500 ms [U]); 90 s iş yoksa kendi kendine çıkar (stdin read timeout). Core'da timer yok => unload sonrası idle wakeup yine 0.
- **CPU:** `intra_op = min(2, fiziksel çekirdek/2)`, `inter_op = 1`, **`allow_spinning = 0`** (ORT varsayılanı spin eder, boşta CPU yakar), `nice +5`. GPU/NPU yok.
- **Bütçe:** vendor rakamı 22.7 ms/1000 char (8 thread M1 Pro) => 2 thread'de ~12-15 KB/s varsayıyorum [U]. Tipik tur (<= 2 KB yeni uygun metin): p50 <= 150 ms duvar, <= 300 ms CPU. Sidecar RSS <= 250 MB yüklüyken, 0 değilken. Response yolunda model YOK => TTFT delta değişmez (<= 1 ms). Kıyas: gating'siz aynı sınıf 22 KiB turda ~4.7 s / 563 MB (01 §5).
- **Bütçe aşımı:** uygun yeni metin > 64 KB ise (resume sonrası soğuk cache) varsayılan `wait` + stderr ilerleme satırı; `skip` yalnız user config. Timer'lı timeout yok (sec r02: wall-clock determinism'i kırar) — bayt sayacı.

## 3. (A) Chain-of-thought invariant'ı
1. Outbound request'in HİÇBİR alanında vault değeri yok => provider-side thinking yalnız placeholder üzerinde üretilir (04 §4.3 sonu).
2. `thinking`/`signature`/`redacted_thinking`/`encrypted_content`/`thoughtSignature`: iki yönde 0 byte değişiklik; `thinking_delta`'da restore YOK. Perf yan faydası: hold-back buffer yok, saf pass-through.
3. Lokal kullanıcı thinking'de placeholder görür (proto r01 §4; kabul). Görüntüde restore istenirse ayrı, client'a geri dönmeyen kanal gerekir — MVP dışı.
**Test:** (i) canary: mock upstream'e ulaşan tüm byte'larda canary = 0; (ii) response'taki her thinking block'un hash'i = sonraki request'teki hash; (iii) gece: 50 tur, `prefix_mismatch_behavior:"error"` => 0 adet 400 (04 §4.3), model tier açık ve sidecar tur ortasında öldürülmüşken de.

## 4. Placeholder / vault
`[[TYPE_xxxxxxxx]]`, id = base32(HMAC-SHA256(process-ömürlü key, type || 0x00 || decoded orijinal byte'lar))[:8], sabit genişlik; `ring::hmac`. proto r02 §3'e katılıyorum: HMAC girdisi normalize edilmemiş değer (fold yalnız eşleşme içindir). Vault RAM-only. Escape yolunda proto'nun A/B çift yolu yerine detect'in tek uniform decode'u (r02-detect S0): iki yolun "aynı span kümesi" testini yazmak 50 us tasarruftan pahalı.

KARAR ÖNERİSİ:
1. NLP tier = opsiyonel sidecar (ORT + ~110 MB int8 MiniLM-sınıfı, PERSON/ADDRESS), lazy spawn, 90 s idle'da exit, <= 2 thread, spinning kapalı; yalnız user prose + prefilter'lı tool_result window'ları; bulunan değer literal olarak yayılır. Core <= 5 MB aynen.
2. `hash -> span list` LRU (8 MB, RAM-only) NER window'ları ve assistant-origin leaf'ler için zorunlu; Tier 0 cache'siz. "Cache yok" pozisyonumu geri alıyorum.
3. Thinking iki yönde dokunulmaz; kullanıcı placeholder görür; üç test release gate'i.
