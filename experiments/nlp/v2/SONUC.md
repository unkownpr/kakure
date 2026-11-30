# NLP katmanı spike v2 — hedef: her locale'de PERSON precision ≥ 0.90 **ve** recall ≥ 0.90 (2026-11-30)

**Kısa cevap: hedef tutmadı, ama sınıra geldi.** Hiçbir route, dokunulmamış sentetik test setinde 7 locale'in hepsinde P ≥ 0.90 ve R ≥ 0.90 vermedi. En iyi route (R4: fine-tune + vocab pruning) ilk dokunuşta 5/7 (R4a) ve 6/7 (R4b) locale'de geçti; kalanlar 0.89'da kaldı (DE P 0.896, HI P 0.894 / 0.888). Aynı dondurulmuş R4a konfigürasyonu ikinci mühürlü sette (`test2`) 7/7 geçti; R4b ise orada 5/7'ye düştü; yani sonuç şablon setine göre R4a'da ±5, R4b'de 8–11 puan oynuyor ve "geçti" denemez. Gerçek metinde (WikiANN `rtest`) ölçülen hiçbir route hiçbir locale'de P ≥ 0.90 ve R ≥ 0.90 vermedi; R4a F1: TR 0.88, EN 0.89, DE 0.90, ES 0.91, HI 0.91, **JA 0.77, KO 0.74**. Maliyet: model + tokenizer 135.2 → 49.7 MB, yüklü RSS 481 → 164 MB (uzun metinde tepe 523 → 241 MB); **hız iyileşmedi** (aynı 12 katman; eşit yükte karşılaştırma yapılamadı): 5 tekrarın en iyisinin p50'si 448–1054 ms / 1K char, yani SPEC sınırının (80 ms) 5–13 katı; medyanlarla 9–20 katı.

Tüm sayılar `results/*.json`, `results/report.md` ve `logs/*.log` dosyalarından alınmıştır. Metrik gevşetilmedi: partial-overlap, span düzeyi; precision paydası locale'in tüm cümleleridir (isimli + adresli + hard-negative).

## 1. Değerlendirme disiplini

- **Sentetik setler** (`gen_eval2.py`, seed'li): `train` / `dev` / `test` / `test2`. Dördü arasında isim havuzları (locale ve split başına 19–39 ad + 19–39 soyad), cümle şablonları, yapısal taşıyıcılar (JSON log, e-posta başlığı, CSV, stack trace), tech terimleri, fonksiyon adları, şehir ve sokak parçaları **ayrıktır** (`selfcheck()` çakışmada patlar). `test` ve `test2`: locale başına 420 PERSON + 420 hard-negative + 160 ADDRESS, artı 400 kod satırı. Taşıyıcılar: sohbet düzyazısı, kod yorumu, commit mesajı, JSON, e-posta, CSV, stack trace; TR ekli biçimler (`Ahmet'in`, `Mehmet Bey'den`), JA `さん/様/くん` boşluksuz, KO `님/씨`, HI Devanagari (%70) + Latin harfli (%30).
- **Gerçek metin:** WikiANN / PAN-X (`unimelb-nlp/wikiann` @ `f0a3be6d`, lisans alanı **`unknown`**, metin Wikipedia). `validation` → `rdev` (dil başına 1,000; HI 834), `test` → `rtest` (dil başına 2,000; HI 926 = tamamı), yinelenen cümleler atıldı. Ölçüm span düzeyi partial-overlap, yalnız PER. Etiketler otomatik üretilmiş ("silver"): bağlantı verilmemiş kişi adları etiketsizdir (§5).
- **Ayar yalnız `dev` + `rdev` üzerinde** yapıldı (aggregation, token eşiği, script başına eşik, filtre bayrakları). Her route `test` + `rtest`'e bir kez dokundu. R4'ün `test` hatalarına teşhis için bakıldı; ardından **hiçbir şey değiştirilmedi**, aynı dondurulmuş konfigürasyonlar `test2`'de de koşuldu ve iki sayı birlikte veriliyor.

## 2. PERSON — route × locale (P / R / F1, partial-overlap)

Sentetik `test` (ilk dokunuş):

| Locale | R1 privaite, decoding | R2 privaite + filtreler | R3 scnsoft † | R3 davlan-distil | **R4a** ft-pruned, decoding | **R4b** ft-pruned + filtreler |
|---|---|---|---|---|---|---|
| TR | 0.97 / 0.83 / 0.90 | 0.93 / 0.97 / 0.95 | 0.97 / 0.89 / 0.93 | 0.88 / 0.73 / 0.80 | 1.00 / 0.95 / 0.97 | 0.99 / 0.97 / 0.98 |
| EN | 0.99 / 0.96 / 0.98 | 0.99 / 0.99 / 0.99 | 1.00 / 0.96 / 0.98 | 0.86 / 0.97 / 0.92 | 1.00 / 0.95 / 0.97 | 1.00 / 0.99 / 0.99 |
| DE | 0.86 / 0.94 / 0.90 | 0.94 / 1.00 / 0.97 | 0.95 / 0.98 / 0.97 | 0.97 / 0.98 / 0.97 | **0.896** / 0.97 / 0.93 | 0.98 / 0.99 / 0.99 |
| ES | 0.97 / 0.93 / 0.95 | 0.98 / 0.99 / 0.99 | 1.00 / 0.96 / 0.98 | 0.99 / 0.94 / 0.96 | 0.98 / 0.97 / 0.98 | 0.99 / 0.99 / 0.99 |
| JA | 0.93 / 0.95 / 0.94 | 0.96 / 0.95 / 0.96 | 0.96 / 0.97 / 0.96 | 0.99 / 0.90 / 0.94 | 0.96 / 0.99 / 0.97 | 0.98 / 0.99 / 0.98 |
| KO | 0.90 / 0.898 / 0.90 | 0.90 / 0.88 / 0.89 | 0.91 / 0.80 / 0.85 | 0.79 / 0.40 / 0.53 | 0.95 / 0.95 / 0.95 | 0.95 / 0.96 / 0.95 |
| HI | 0.85 / 0.89 / 0.87 | 0.88 / 0.95 / 0.91 | 0.92 / 0.91 / 0.92 | 0.69 / 0.62 / 0.65 | **0.894** / 0.95 / 0.92 | **0.888** / 0.97 / 0.93 |
| 7/7 geçti mi | hayır (TR, DE, KO, HI) | hayır (KO, HI) | hayır (TR, KO) | hayır (TR, EN, JA, KO, HI) | **hayır (DE, HI)** | **hayır (HI)** |

Gerçek metin `rtest` (WikiANN PER):

| Locale | R1 | R2 | R3 scnsoft † | R3 davlan-distil | **R4a** | **R4b** |
|---|---|---|---|---|---|---|
| TR | 0.93 / 0.85 / 0.89 | 0.76 / 0.88 / 0.82 | 0.71 / 0.78 / 0.74 | 0.80 / 0.85 / 0.82 | 0.96 / 0.81 / 0.88 | 0.94 / 0.82 / 0.88 |
| EN | 0.91 / 0.85 / 0.88 | 0.76 / 0.86 / 0.81 | 0.77 / 0.75 / 0.76 | 0.79 / 0.85 / 0.82 | 0.94 / 0.84 / 0.89 | 0.92 / 0.82 / 0.87 |
| DE | 0.94 / 0.84 / 0.89 | 0.84 / 0.91 / 0.88 | 0.82 / 0.78 / 0.80 | 0.88 / 0.91 / 0.90 | 0.96 / 0.85 / 0.90 | 0.93 / 0.89 / 0.91 |
| ES | 0.93 / 0.85 / 0.89 | 0.77 / 0.89 / 0.82 | 0.82 / 0.78 / 0.80 | 0.86 / 0.88 / 0.87 | 0.96 / 0.86 / 0.91 | 0.94 / 0.85 / 0.89 |
| JA | 0.56 / 0.81 / 0.66 | 0.55 / 0.82 / 0.66 | 0.50 / 0.82 / 0.62 | 0.52 / 0.85 / 0.65 | 0.76 / 0.79 / 0.77 | 0.75 / 0.79 / 0.77 |
| KO | 0.58 / 0.77 / 0.66 | 0.62 / 0.62 / 0.62 | 0.57 / 0.44 / 0.49 | 0.50 / 0.59 / 0.54 | 0.73 / 0.75 / 0.74 | 0.74 / 0.65 / 0.69 |
| HI | 0.87 / 0.89 / 0.88 | 0.86 / 0.86 / 0.86 | 0.78 / 0.71 / 0.75 | 0.70 / 0.80 / 0.75 | 0.89 / 0.93 / 0.91 | 0.89 / 0.90 / 0.90 |

† `ScienceSoft/scnsoft-pii-encoder-small`: lisans üretimde kullanımı yasaklıyor; yalnız referans. `Babelscape/wikineural-multilingual-ner` (CC BY-NC-SA, 178.1 MB int8) yalnız `dev`/`rdev`'de ölçüldü: sentetik F1 TR 0.91, KO 0.86, HI 0.84; gerçek F1 JA 0.75, KO 0.76. `test`: ÖLÇÜLMEDİ: CPU bütçesi (makine yükü 25–41) ve lisans zaten üretime izin vermiyor. Ensemble denenmedi: ÖLÇÜLMEDİ: tek model bile hız sınırını aşıyor.

R4 ham sayılar (doğru/tahmin, bulunan/gold) ve ikinci mühürlü set:

| Locale | R4a `test` | R4a `test2` (P / R) | R4a `rtest` | R4b `test` | R4b `test2` (P / R) |
|---|---|---|---|---|---|
| TR | 400/401, 400/420 | 395/396, 395/420 (1.00 / 0.94) | 703/735, 709/872 | 407/411, 407/420 | 385/404, 385/420 (0.95 / 0.92) |
| EN | 400/401, 400/420 | 417/417, 417/420 (1.00 / 0.99) | 808/858, 836/998 | 415/416, 415/420 | 401/402, 401/420 (1.00 / 0.95) |
| DE | 407/454, 407/420 | 406/430, 406/420 (0.94 / 0.97) | 789/820, 813/953 | 417/426, 417/420 | 391/437, 391/420 (**0.89** / 0.93) |
| ES | 409/416, 409/420 | 387/398, 387/420 (0.97 / 0.92) | 721/753, 745/866 | 416/419, 416/420 | 389/401, 389/420 (0.97 / 0.93) |
| JA | 415/433, 415/420 | 397/402, 397/420 (0.99 / 0.95) | 643/846, 689/872 | 415/423, 415/420 | 369/376, 369/420 (0.98 / **0.88**) |
| KO | 401/421, 401/420 | 406/415, 406/420 (0.98 / 0.97) | 632/862, 649/863 | 402/422, 402/420 | 389/409, 389/420 (0.95 / 0.93) |
| HI | 397/444, 397/420 | 400/426, 400/420 (0.94 / 0.95) | 400/447, 411/442 | 406/457, 406/420 | 379/408, 379/420 (0.93 / 0.90) |

Diğer route'ların ham sayıları `results/report.md`'de. Exact-boundary F1 (R4a, `test`): TR 0.92, EN 0.97, DE 0.90, ES 0.91, JA 0.95, HI 0.88, **KO 0.51** (gold çıplak isim; span Korece ekle birlikte kelime sınırına yapışıyor — maskeleme için zararsız, sayı budur).

## 3. ADDRESS, kod satırları, maliyet

| Route | ADDRESS recall / karakter kapsaması (`test`) | Kod satırında span (`test` 400 satır) | Model + tokenizer | RSS yüklü / tepe | ms / 1K char, kısa ~200 char p50 / p95 | uzun ~4,000 char p50 / p95 | loadavg |
|---|---|---|---|---|---|---|---|
| R1 privaite | 0.99–1.00 / 0.41–0.69 (LOCATION eklenince 0.67–0.96) | 0 (`dev`'de 3/300) | 118.1 + 17.1 MB | 481 / 523 MB (ilk koşu 482 / 531) | 590 / 835 (5 tekrarın min'i), 832 / 1461 (medyanı), n=200 | 647 / 878 (min), 851 / 1152 (medyan), n=100 | 9.6–16.3 |
| R2 privaite + filtre | aynı | 0 | + stoplist 84 KB | aynı | aynı model; tamamı kod olan metinde model atlanır | aynı | aynı |
| R3 scnsoft † | 1.00 / 0.50–1.00 | 0 | 107.6 + 17.1 MB (spike-1 ölçümü) | ÖLÇÜLMEDİ: süre (spike-1: 508 / 537) | ÖLÇÜLMEDİ: süre | ÖLÇÜLMEDİ: süre | — |
| R3 davlan-distil | ADDRESS etiketi yok; LOC ile 1.00 / 0.38–0.60 | 0 | 135.2 + 2.9 MB | ÖLÇÜLMEDİ: süre | ÖLÇÜLMEDİ: süre | ÖLÇÜLMEDİ: süre | — |
| R4 fine-tune, vocab tam | `dev`: 1.00 / 1.00 | `dev`: 0 | 118.2 + 9.6 MB | 462 / 540 MB (tek pencere) | ÖLÇÜLMEDİ: süre (encoder ft-pruned ile aynı) | ÖLÇÜLMEDİ: süre | 33.0 (RSS ölçümü) |
| **R4a / R4b ft-pruned** | 1.00 / 1.00 (precision 160/160; HI 163/163) | 0 (`test2`: R4a 3, R4b 0) | **47.2 + 2.5 = 49.7 MB** | **167** / 517 MB (16 pencere tek batch); pencereler tek tek: **164 / 241 MB** | 448 / 757 (min), 681 / 1036 (medyan), n=200 | 1054 / 1500 (min), 1615 / 2089 (medyan), n=100 | 12.8–33.0 |

- **Hız üst sınırdır:** makine paylaşımlı ve ölçüm boyunca yüklüydü (loglarda loadavg 4.2–40.7; başka işlerin konteynerleri 4–10 çekirdek kullanıyordu). privaite ve ft-pruned aynı encoder'dır (12 katman × 384); aradaki fark yük gürültüsüdür. privaite için yarıda kesilen ilk koşu (loadavg 7–9): kısa 280 / 403 (min). İkinci tur (tek pencere, n=100 / 30): ft-pruned kısa 712 / 1170 (min), 1132 / 1893 (medyan), loadavg 26.3–28.6; uzun metin turu ve diğer modeller yük 35–41'e çıkınca kesildi (ÖLÇÜLMEDİ: süre). Aynı model, yük iki katına çıkınca 1.6 kat yavaş ölçülüyor.
- Vocab pruning (250,002 → 65,191 parça: 7 dilin korpusunda görülen parçalar + tüm tek karakterler): int8 118.2 → 47.2 MB, tokenizer 9.6 → 2.5 MB, RSS yüklü / uzun metin tepe 462 / 540 → 164 / 241 MB (aynı ağırlıklar, pencereler tek tek, `logs/rss-check.log`). Kalite pratikte değişmedi (`dev`, aynı konfigürasyon; kod satırı span'i 0 → 1, sentetik F1 önce → sonra: TR 0.98 → 0.98, EN 0.98 → 0.99, DE 0.98 → 0.98, ES 0.99 → 0.99, JA 0.97 → 0.96, KO 0.97 → 0.97, HI 0.94 → 0.95; `rdev` F1 farkı ≤ 0.01). `<unk>` oranı `dev` 0.0000, `rdev` 0.00008.
- ADDRESS sonucu zayıf kanıttır: test adresleri eğitimdeki üreteçle aynı biçimdedir (sokak/şehir parçaları farklı). Gerçek adres seti: ÖLÇÜLMEDİ: lisansı uygun açık set bulunmadı.
- Kod-satırı filtresi fine-tune'dan sonra gereksiz ve zararlı: R4'te filtre açık/kapalı kod satırı span'i 0 / 0 (`test`), ama `test2`'de isim taşıyan stack-trace satırını (`ActiveRecord::RecordNotFound (...name=...)`) kod saydı: 174 gold isim bu satırlarda, 160'ı filtre yüzünden kaçtı (recall TR 408 → 385, JA 399 → 369 / 420). `dev` ve `test`'te bedeli 0'dı; `dev` bunu göremedi.
- Runtime (spike-1'den, aynı sürüm `onnxruntime` 1.32.0): paylaşımlı kütüphane 36.6 MB. Rust sidecar: ÖLÇÜLMEDİ: yazılmadı. int8 ↔ fp32 farkı: ÖLÇÜLMEDİ: süre.

## 4. Hangi route hedefi tutuyor?

- **Sentetik `test`, 7 locale'de P ≥ 0.90 ve R ≥ 0.90:** hiçbiri. En yakın R4b (yalnız HI P 0.888) ve R4a (DE P 0.896, HI P 0.894). `test2`'de R4a 7/7 (P 0.94–1.00, R 0.92–0.99), R4b 5/7 (DE P 0.89, JA R 0.88). İki sette de her locale'de F1 ≥ 0.92 veren tek konfigürasyon R4a'dır (`test` 0.92–0.98, `test2` 0.95–1.00).
- **Gerçek metin (`rtest`):** ölçülen hiçbir route, hiçbir locale (wikineural `rtest`'te koşmadı; `rdev`'de yalnız DE'de 0.96 / 0.92 verdi). Durdurma ölçütü (her locale'de F1 ≥ 0.85) de tutmadı: R4a'da JA 0.77, KO 0.74.
- Route başına bedel: R1 sıfır iş, 4 locale kalır. R2 (+ 84 KB stoplist, + kurallar) 2 locale kalır, gerçek metinde precision düşer (TR 0.93 → 0.76: düşük eşik). R3 ya lisanslı ya TR/KO/HI'de zayıf ve daha büyük. R4: 67 dk CPU eğitimi, model 2.7 kat küçülür, sentetikte P ve R 0.88–1.00 (iki set birlikte).

## 5. 0.90 altında kalanlar ve neden (R4a; örnekler `logs/errors-ft-pruned-R1.log`)

- **HI sentetik (P 397/444).** Model sıradan Hintçe kelimeleri isim sanıyor: `क्वेरी तेज़` ("…धीमी रिपोर्ट क्वेरी तेज़ की"), `लगातार चेतावनी` ("Remix के लॉग में लगातार चेतावनी…"), `विजय हमारी` ("इस मैच में विजय हमारी होगी" — विजय hem "zafer" hem isim), `सामान` ("कृपया सामान मकान नंबर…"), `Istio` / `Cassandra`. Sebep: eğitimde yalnız 1,940 Hintçe sentetik cümle (+ 1,561 WikiANN-hi) görüldü; `dev` şablonlarında bu kelimeler yoktu (dev P 0.96).
- **DE sentetik (P 407/454).** 47 FP'nin örnekleri isim görünümlü tech terimleri: `Envoy`, `Travis`, `Jira`, `Julia`, `Hugo` ("Ich sehe ständig Warnungen in den Logs von Julia."). `Julia`, `Hugo`, `Travis`, `Otto` gerçekten de kişi adıdır; bu cümlelerde model ile etiket arasındaki fark bağlamdan çözülemez. Stoplist (R4b) DE'yi 0.98'e çıkarıyor ama `test2` terimlerinin 28/66'sı listede yok (DE P 0.89).
- **JA gerçek (P 643/846, R 689/872).** FP: `大門正機`, `甲斐田ゆき`, `井川鶴子`, `アル・サッド` (kulüp), `須原宿` (yer). Örneklenen 40 FP'nin (R4b örneklemi) 22'si gerçekte kişi/karakter adı (WikiANN etiketlememiş), 17'si gerçek hata (kulüp, yer, eser adı), 1'i belirsiz. FN: `DAIGO`, `SUGIZO`, `チモカリス`, `持留新作`, `ベルガリオン`.
- **KO gerçek (P 632/862, R 649/863).** FP: `건륭제는`, `손책은`, `장성택을` (kişi, etiketsiz), `시애틀 시호크스` (takım), `툰창 현` (yer). 40 FP'nin 14'ü gerçekte kişi adı, 26'sı gerçek hata. FN: `세종`, `중종`, `명종의` (kral unvanları), `미니 마우스`, `진림`.
- **TR / EN / DE / ES / HI gerçek (R 0.81–0.93).** Kaçanlar: TR `Sezen Aksu` ("( Ft. Sezen Aksu ) - 3:52"), `Yıldırım'ın`, `Manuel Puig`; EN `Jermaine O'Neal`, `Ding Junhui`; DE `Hoagy Carmichael`, `Bob Brown`; ES `Jimi Hendrix`, `Alfonso`; HI `वीनस विलियम्स`. Gold'un kendisi de gürültülü: `King 's Counsel`, `Self-Changing Gears`, `gleichnamigen Sohn`, `aristotelischen`, `Creta ( mitología )`, `प्लाज़्मा ( भौतिकी )` PER etiketli.
- Bu denetim elle ve yazarın kendisince yapıldı (ana dil konuşuru değil, n = 40); FP'lerin bu oranı kişi sayılırsa R4b precision'ı JA 0.75 → ≈ 0.89, KO 0.74 → ≈ 0.83 olur (türetilmiş). Gerçek metin hedefi etiket gürültüsü ayıklansa bile JA/KO'da tutmuyor.

## 6. En iyi konfigürasyon (R4a) — Rust sidecar için tarif

- **Model:** taban `crp4222/privaite-pii-minilm` @ `e5f6a01d465c9a2489a74a95ff1151359b759213` (BSD-3, XLM-R vocab, 12 × 384, 31 BIO etiketi). Fine-tune edilmiş ağırlıklar Hub'da **yok**; `nlp-hf-cache` volume'unda `/root/.cache/kakure-v2/models/ft-pruned/`: `model_int8.onnx` (47.2 MB), `tokenizer.json` (2.5 MB, Unigram, 65,191 parça + `<mask>`), `config.json` (id2label). `train4.py` ile yeniden üretilir.
- **Eğitim:** 32,000 dizi (17,300 WikiANN train — 7 dil, validation/test'te geçen cümleler çıkarıldı — + 14,700 `train` üreteci: isimler WikiANN-train PER span'lerinden, 1,255 dev/test ismi ve 166 dev/test tech terimi dışlandı; hard-negative ve kod satırları O), 1,000 adım, batch 32, max_len 96, lr 4e-5 (warmup %6 + doğrusal iniş), embedding'ler ve encoder katmanları 0–5 dondurulmuş (10.7M eğitilen parametre), 4,028 sn, 4 CPU thread. Loss: softmax olasılıkları PERSON (B+I) / ADDRESS (B+I) / diğer olarak toplanıp NLL. Export: opset 17, `quantize_dynamic` (QUInt8).
- **Girdi/çıktı:** `input_ids`, `attention_mask` (int64, `[batch, seq]`) → `logits [batch, seq, 31]`. `<s> … </s>`; 510 token pencere, 384 adım (126 örtüşme); örtüşen token, kenara daha uzak olduğu pencerenin olasılığını alır. Sidecar pencereleri tek tek koşmalı (toplu koşuda RSS tepe 517 MB, tek tek 241 MB).
- **PERSON decoding:** token olasılığı `p = softmax[1] + softmax[2]` (B-PERSON + I-PERSON). `p ≥ 0.20` olan ve aralarında yalnız boşluk bulunan ardışık token'lar tek span; span skoru = token `p`'lerinin **maksimumu**; span, CJK dışında harf/rakam (ve Devanagari U+0900–U+0963) boyunca kelime sınırına genişler, kesme işaretinde durur (TR eki dışarıda kalır); en az 2 harf. Baskın script'e göre eşik: **Latin 0.90, Hiragana/Katakana/Han 0.60, Hangul 0.50, Devanagari 0.60** (`configs/ft-pruned.R1.json`). Stoplist, kural, kod filtresi **yok**.
- **ADDRESS:** `softmax[5] + softmax[6] ≥ 0.50`; boşluk ve virgül üzerinden birleştir.
- R4b ek olarak: stoplist (`stoplist.txt`, 10,677 terim, 84 KB; kaynaklar: PyPI top 5,000, GitHub linguist dilleri, Stack Overflow ilk 2,000 tag, Homebrew ilk 3,000, crates.io ilk 1,000, npm high-impact ilk 5,000, Debian popcon ilk 3,000 — test terimlerine bakılmadan kuruldu; `test` terimlerinin 66/70'i, `test2`'nin 38/66'sı listede), tetikleyici/hitap kuralları (`k2.py` `RULES`), kod-satırı sezgiseli; eşikler Latin 0.75, CJK 0.60, Hangul 0.50, Devanagari 0.60. Önerilmez: kod filtresi recall yiyor, stoplist `John`, `Julia`, `Hugo`, `Jackson` gibi adlarla çakışıyor.

## 7. Sınırlamalar

- Sentetik setlerin dördü de aynı yazarın elinden çıktı; isim ve şablon ayrık olsa da yapısal alışkanlıklar ortaktır, yani sentetik sayı iyimserdir. `test` ile `test2` arasındaki oynama (R4a ±5, R4b 8–11 puan) bunun ölçüsüdür. TR/JA/KO/HI cümlelerini ana dil konuşuru görmedi.
- `test` hatalarına bakıldıktan sonra temiz set olarak yalnız `test2` kaldı ve o da kullanıldı; bundan sonraki her değişiklik yeni şablonlu bir set ister. "R4a + yalnız stoplist" gibi varyantlar bu yüzden denenmedi: ÖLÇÜLMEDİ: temiz set kalmadı.
- R4, WikiANN train ile eğitildi; `rtest` aynı dağılımdandır ve buna rağmen tutmuyor. WikiANN'in lisans alanı `unknown`: bu ağırlıkları dağıtmadan önce hukuki onay gerekir. `ai4privacy` (lisans `other`), WikiNEural ve MultiNERD (CC BY-NC-SA) eğitimde kullanılmadı.
- İkinci eğitim turu (`ft2`, +16.5K dizi, 3,922 sn'de süre sınırına takıldı, 515/813 adım) yalnız `dev`'de ölçüldü: `rdev` F1 JA 0.77 → 0.78, KO 0.79 → 0.80; fark küçük olduğu için seçilmedi, test'e dokunmadı.
- Hız ve RSS Python harness'inde, yüklü makinede ölçüldü; R3 modellerinin hız/RSS'i ölçülmedi. Katman azaltma (hızın tek çaresi) denenmedi: ÖLÇÜLMEDİ: R4 süre sınırı (2.5 saat) doldu.
- privaite'in diğer 13 sınıfı (CONTACT, DATE, SECRET …) fine-tune sonrası ölçülmedi; loss onları serbest bırakır ama korunduğu doğrulanmadı.

## 8. SPEC §5 için önerilen cümleler (birebir)

1. Başlık: `## 5. NLP katmanı — iki spike de NO-GO: kalite sınırda, hız sınırın 5–13 katı`
2. Durum paragrafı: `v0.1.0'da ürün kodu yok. İkinci spike (experiments/nlp/v2/SONUC.md) bitti: fine-tune + vocab pruning ile model + tokenizer 49.7 MB'a, yüklü RSS 164 MB'a indi; sentetik testte PERSON 7 locale'in 5'inde (filtrelerle 6'sında) P ≥ 0.90 ve R ≥ 0.90 verdi, kalanlar 0.89'da kaldı (DE, HI); ikinci mühürlü sette filtresiz konfigürasyon 7/7, filtreli 5/7 geçti. Gerçek metinde (WikiANN) hiçbir locale P ≥ 0.90 ve R ≥ 0.90 vermedi (F1 0.74–0.91; JA 0.77, KO 0.74). Hız iyileşmedi: 448–1054 ms / 1K char (5 tekrarın en iyisinin p50'si; yüklü makine, üst sınır).`
3. Tabloya sütun: `İkinci spike: fine-tune + pruning (ölçüldü, experiments/nlp/v2/SONUC.md)` — satırlar: `47.2 + 2.5 = 49.7 MB` · `ölçülmedi` · `164 MB yüklü, uzun metinde tepe 241 MB (pencereler tek tek; toplu koşuda 517 MB; Python harness)` · `**448–1054 ms / 1K char** (min-of-5 p50; medyan 681–1615; loadavg 13–33; aynı 12 katman)` · `2460 ms` · `ölçülmedi` · `ölçülmedi` · `sentetik test P 0.89–1.00, R 0.95–0.99 (F1 0.92–0.98); gerçek metin F1 0.74–0.91` · `sentetik 160/160; gerçek adres seti ölçülmedi` · `0 / 400 satır (ikinci sette 3)` · `ölçülmedi`.
4. Tasarım paragrafındaki eşik cümlesi yerine: `Kabul: token olasılığı B-PERSON + I-PERSON; span skoru token maksimumu; script başına eşik Latin 0.90, Kana/Han 0.60, Hangul 0.50, Devanagari 0.60; en az 2 harf. ADDRESS ≥ 0.50.`
5. Karar kuralı paragrafının sonuna: `İkinci spike sonucu: maliyet sınırlarından boyut ve RSS tuttu, hız tutmadı (no-go sınırının 5–13 katı); kalite hedefi sentetikte sınırda, gerçek metinde tutmadı. Kural gereği \`names\` komutu ve sidecar yazılmaz. Owner hız sınırını gevşetirse açık kalan işler: Hintçe hard-negative'ler, JA/KO gerçek metin, katman azaltılmış model, WikiANN lisans onayı.`

## 9. Yeniden üretim ve temizlik

`bash experiments/nlp/v2/run.sh` setleri yeniden üretir, dondurulmuş `configs/*.json` ile volume'daki olasılık cache'inden bütün route'ları yeniden puanlar ve `results/report.md`'yi yazar. `FULL=1` eksik adımları (venv, WikiANN, R3 export, R4 eğitim ≈ 67 dk CPU, inference, tuning) baştan yapar; `LAT=1` hız/RSS ölçer. Betikler: `gen_eval2.py`, `prep_real.py`, `build_stoplist.py`, `k2.py` (infer / tune / score / lat / errors / sweep), `train4.py` (data / train / export / prune), `d.sh` (konteyner sarmalayıcı, hepsi `kakure-nlp-*`). `stoplist.txt` ölçülen sürümdür; kaynak listeler zamanla değişir. Bind mount'ta model dosyası yok; hepsi `nlp-hf-cache` volume'unda (6,079 MB: pip + HF cache, venv, WikiANN, olasılık cache'leri, R3/R4 modelleri). Silmek için: `docker volume rm nlp-hf-cache`. Bu spike başka işe ait hiçbir konteyneri durdurmadı.
