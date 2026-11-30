# NLP katmanı spike sonucu (SPEC §5) — 2026-11-30

**Karar: NO-GO, tüm locale'ler için.** Ölçülen dört modelin hiçbiri §5 bütçelerini tutmuyor. Sebep kalite değil, maliyet: SPEC'in birincil adayı (C1 `privaite-pii-minilm` int8) RSS'te 489 MB (sınır 300), hızda 801–876 ms/1K char (sınır 80), soğuk yüklemede 7.2 s (hedef 0.8 s) ve lockfile/minified/UUID satırlarında 11 span (sınır 0) ile kalıyor. §5 Fallback cümlesi uygulanır: `names` komutu ve sidecar yazılmaz, isim koruması `terms.txt` ile kalır.

Tüm sayılar `results/*.json`, `results/report.md`, `lat.log`, `diag-*.log`, `calib.log` dosyalarından alınmıştır.

## 1. Adaylar (Hugging Face'te 2026-11-30'da doğrulandı)

| Aday | Lisans | ONNX (int8) + tokenizer | Yükleme | RSS yüklü / tepe | ms/1K char kısa p50/p95 | uzun p50/p95 |
|---|---|---|---|---|---|---|
| `crp4222/privaite-pii-minilm` (SPEC C1) | BSD-3 | 118.1 + 17.1 MB | 7190 ms | 489 / 533 MB | 876 / 1849 | 801 / 935 |
| `DataikuNLP/kiji-pii-model-onnx` | Apache-2.0 | 66.3 + 0.7 MB | 1450 ms | 184 / 241 MB | 1407 / 2190 | 1625 / 1678 |
| `ScienceSoft/scnsoft-pii-encoder-small` | `other` (research/03: üretimde kullanım yasak) | 107.6 + 17.1 MB | 2144 ms | 508 / 537 MB | 236 / 391 | 556 / 678 |
| `Tamarillo/pii-secrets-guard-small` | Apache-2.0 | 437.4 + 34.4 MB | 19445 ms | 928 / 958 MB | 1685 / 3072 | 1283 / 1956 |
| Kural tabanı (tetikleyici + hitap regex) | — | 0 | — | 18 MB (Python) | 0.3 / 2.2 | 0.3 / 0.3 |

- Kısa = ~200 char, n=200. Uzun = ~4,000 char, **n=12** (istenen ≥ 200 değil; modeller bütçeden ~10 kat yavaş çıktığı için süre sınırı).
- SPEC "113 MB" diyor; privaite int8 dosyası bugün **118.1 MB**. Tokenizer (17.1 MB) SPEC bütçesinde hiç sayılmamış.
- Runtime: `onnxruntime` 1.32.0 paylaşımlı kütüphane 36.6 MB (Python paketi 79.9 MB), `tokenizers` paketi 11.6 MB.
- Tamarillo boyut olarak baştan no-go (437 MB); TR/JA/KO/HI etiketli tek aday olduğu için "kalite tavanı" olarak ölçüldü.
- research/03'teki diğer adlar: GLiNER türevleri (≥ 197 MB) ve `openai/privacy-filter` boyuttan dolayı alınmadı. ÖLÇÜLMEDİ: boyut no-go.
- Adım 4 (int8 quantization denemesi) gerekmedi: dört adayın hepsi hazır int8 dosyasıyla geliyor. Eğitim/fine-tune yapılmadı.

## 2. Kalite — PERSON (SPEC kabul eşiği uygulanmış: ortalama token olasılığı ≥ 0.90, ≥ 2 token veya ≥ 5 harf)

Partial-overlap precision / recall / F1; parantez içi ham sayılar (precision: doğru/tahmin, recall: bulunan/gold). Precision paydası locale'in tüm cümleleridir (isimli + adresli + hard-negative).

| Locale | privaite P | privaite R | privaite F1 | Tamarillo F1 (1/3 örneklem) | scnsoft P / F1 | Kural P / R / F1 |
|---|---|---|---|---|---|---|
| TR | 0.90 (227/252) | 0.71 (227/320) | 0.79 | 0.88 (P 88/93, R 88/107) | 0.82 / 0.85 | 1.00 (73/73) / 0.23 (73/320) / 0.37 |
| EN | 0.95 (248/262) | 0.78 (248/320) | 0.85 | 0.86 (P 80/80, R 80/106) | 0.95 / 0.96 | 1.00 (81/81) / 0.25 (81/320) / 0.40 |
| DE | 0.92 (243/265) | 0.76 (243/320) | 0.83 | 0.86 (P 80/80, R 80/107) | 0.91 / 0.93 | 1.00 (87/87) / 0.27 (87/320) / 0.43 |
| ES | 0.91 (240/264) | 0.75 (240/320) | 0.82 | 0.88 (P 84/84, R 84/107) | 0.94 / 0.91 | 1.00 (88/88) / 0.28 (88/320) / 0.43 |
| JA | 0.92 (211/229) | 0.66 (211/320) | 0.77 | 0.90 (P 86/86, R 86/106) | 0.85 / 0.89 | 1.00 (74/74) / 0.23 (74/320) / 0.38 |
| KO | 0.91 (213/234) | 0.67 (213/320) | 0.77 | 0.90 (P 88/88, R 88/107) | 0.75 / 0.84 | 1.00 (28/28) / 0.09 (28/320) / 0.16 |
| HI | 0.91 (221/244) | 0.69 (221/320) | 0.78 | 0.88 (P 86/88, R 86/107) | 0.82 / 0.85 | 1.00 (75/75) / 0.23 (75/320) / 0.38 |

- **Exact-span F1 (privaite, eşikli):** TR 0.61, EN 0.85, DE 0.83, ES 0.82, JA 0.71, KO 0.72, HI 0.75. TR'de düşük, çünkü gold span yalnız çıplak isim; model `Ahmet'in` ekini veya `Bey`'i span'e katıyor. Maskeleme için zararsız, ama sayı budur.
- **Eşiksiz (argmax) privaite:** recall 0.88–1.00'a çıkıyor, precision 0.75–0.82'ye düşüyor; hard-negative'de 100 cümlede 20.3–32.0 PERSON FP (TR 87/300). Eşikle 4.7–8.3'e iniyor (TR 25/300, EN 14/300). Yani 0.90 eşiği şart; recall bedeli ~25 puan.
- **Hard-negative örnekleri (privaite, ham):** `Yıldız`, `Vue`, `Docker`, `Grafana`, `Kafka`, `Baker` PERSON etiketlendi. "Kelime olarak kullanılan isim" (Deniz, Can, Will, May, Rose…) alt kümesinde eşikli FP: 7 locale'de 0.
- **kiji:** eşikli modda her locale'de 0 span (hiçbir span 0.90 ortalamaya ulaşmıyor). Ham modda (1/3 örneklem) EN R 0.51 (54/106), TR 0.11 (12/107), JA/KO/HI 0.00. Vocab'ı Latin ağırlıklı; Latin dışı script'lerde kullanılamaz.
- **Held-out isimler (%30) / görülen isimler recall'ı (privaite, eşikli):** TR 0.73/0.70, EN 0.81/0.76, JA 0.60/0.69, KO 0.72/0.64. Sistematik fark yok; hiçbir aday bu isim listelerinde ayarlanmadı (kural tabanı da isim listesine bakılmadan yazıldı).

## 3. Kalite — ADDRESS ve kod satırları (privaite, eşikli)

| Locale | ADDRESS recall (herhangi örtüşme) | Karakter kapsaması | ADDRESS precision |
|---|---|---|---|
| TR | 0.95 (104/110) | 0.57 | 0.95 (159/167) |
| EN | 0.99 (109/110) | 0.60 | 0.96 (109/113) |
| DE | 0.96 (106/110) | 0.54 | 0.99 (106/107) |
| ES | 1.00 (110/110) | 0.66 | 0.96 (110/115) |
| JA | 0.07 (8/110) | 0.03 | 0.53 (8/15) |
| KO | 0.29 (32/110) | 0.14 | 0.97 (32/33) |
| HI | 0.83 (91/110) | 0.45 | 0.99 (96/97) |

- Karakter kapsaması ~0.6: model sokak kısmını `ADDRESS`, şehir/posta kodunu `LOCATION` etiketliyor; SPEC yalnız `ADDRESS`'i kullandığı için adresin yaklaşık %40'ı açıkta kalır. Kural tabanında ADDRESS yok (recall 0/110, her locale).
- Lockfile / minified JS / UUID satırları (300 satır): privaite eşikli **11 span**, ham 29 span. scnsoft, Tamarillo, kiji, kural: 0.

## 4. SPEC §5 eşikleriyle karşılaştırma (aday: privaite int8; 2 thread, `allow_spinning=0`, `--cpus 2`)

| Kalem | Hedef / No-go | Ölçülen | Sonuç |
|---|---|---|---|
| Model dosyası | ≤ 60 MB / > 120 MB | 118.1 MB (+ 17.1 MB tokenizer = 135.2 MB) | Hedef KALDI; no-go sınırını yalnız tokenizer sayılmazsa GEÇTİ |
| Sidecar + runtime | ≤ 25 MB / > 40 MB | ORT kütüphanesi 36.6 MB; + tokenizers 11.6 MB = 48.2 MB | KALDI (hedef); Rust sidecar boyutu ÖLÇÜLMEDİ: sidecar yazılmadı |
| RSS yüklü | ≤ 250 MB / > 300 MB | 489 MB yüklü, 533 MB tepe (yükleme öncesi Python 79 MB) | **KALDI** |
| RSS boşta | 0 | ÖLÇÜLMEDİ: lazy spawn / 90 s çıkış kodu yok | — |
| Hız, 2 thread | ≤ 40 / > 80 ms/1K char | kısa p50 876, p95 1849; uzun p50 801, p95 935 | **KALDI** (no-go'nun ~10 katı) |
| Soğuk yükleme | ≤ 800 ms | 7190 ms (dosyalar page cache'te) | **KALDI** |
| Tipik tur ≤ 2 KB | p50 ≤ 150 ms / > 300 ms | 500 char mesaj: p50 261 ms, p95 486 ms (n=50). 2 KB doğrudan ÖLÇÜLMEDİ; 801 ms/1K'dan türetilen ≈ 1.6 s | **KALDI** |
| Enerji | ≤ 30 CPU-sn / saat | 1,090–1,143 CPU-ms / 1K char → 30 CPU-sn ≈ 27K char (türetilmiş) | KALDI (saatte ~55 adet 500 char'lık mesajdan sonrası aşar) |
| Prefilter | ≥ %90 eleme, ≥ %95 geçiş | ÖLÇÜLMEDİ: prefilter kodu ve M2 korpusu yok | — |
| PERSON precision ≥ 0.90 | script başına | TR 0.90, EN 0.95, DE 0.92, ES 0.91, JA 0.92, KO 0.91, HI 0.91 | GEÇTİ (TR 227/252 = 0.901, sınırda) |
| TR recall ≥ 0.70 | | 0.71 (227/320) | GEÇTİ (sınırda) |
| ADDRESS precision ≥ 0.85 | script başına | Latin 0.95–0.99, KO 0.97, HI 0.99, JA 0.53 (8/15) | JA KALDI, diğerleri GEÇTİ |
| lockfile/minified/UUID'de 0 span | | 11 span / 300 satır | **KALDI** |
| Karşı oy (detect r07): ≤ 15 ms/1K, yükleme ≤ 500 ms | | 801–876 ms/1K, 7190 ms | KALDI |

## 5. Hız sayıları ne kadar güvenilir?

Ölçüm paylaşımlı ve dolu bir sunucuda yapıldı: Intel Xeon E5-2699C v4 2.2 GHz (AVX2, AVX-512/VNNI yok), 12 çekirdek, ölçüm sırasında load average 10.5–21.6; aynı makinede başka konteynerler koşuyordu. Aynı konteynerde fp32 matmul kalibrasyonu 135.9 ve 67.9 GFLOPS verdi (iki ayrı an), yani gürültü en az 2 kat. Sakin bir dizüstünde sayılar daha iyi çıkar. Yine de:

- Düz İngilizce düzyazı, 1,000 char (223 token), privaite: p50 337 ms, **gözlenen en iyi tek koşu 267 ms** → no-go'nun 3.3 katı.
- `allow_spinning=1` ile aynı metin: p50 421 ms, en iyi 252 ms. SPEC'in istediği `allow_spinning=0` yavaşlığın sebebi değil.
- 6 katmanlı scnsoft bile en iyi koşuda 104 ms/1K (p50 202): L6 mimarisi de 80 ms sınırını tutmuyor.
- Agent-biçimli metin token açısından yoğun: 349–363 token / 1K char (JA 603, KO 559); düzyazıda 223. Model kartındaki "23 ms / 1K char" (M1 Pro, 8 thread, düzyazı) bu ürünün girdisi ve 2 thread sınırı için geçerli değil.
- RSS, boyut ve kod satırlarındaki 11 span sunucu yükünden bağımsızdır; karar hız sayısı olmadan da NO-GO'dur.
- Apple Silicon ve AVX-512'siz 4 çekirdek dizüstü: ÖLÇÜLMEDİ: bu ortamda o donanım yok.

## 6. Kullanıcı ne alırdı? (privaite açılsaydı)

- Disk: 135.2 MB model + tokenizer, artı 36.6 MB runtime kütüphanesi ≈ 172 MB.
- RAM: sidecar yüklüyken ~489 MB (tepe 533 MB).
- Gecikme: 500 char'lık tipik kullanıcı mesajına +261 ms p50, +486 ms p95; ilk mesajda +7.2 s yükleme.
- CPU/pil: mesaj başına ~0.5 CPU-saniye (1,090–1,143 CPU-ms / 1K char); 20 KB'lık bir yapıştırma ≈ 22 CPU-saniye, 2 çekirdek dolu.
- Karşılığı: isimlerin ~%66–78'i yakalanır (kural tabanı %9–28), adresin sokak kısmı Latin'de %95+, JA'da %7.
- Sahibin koşulu "gerçekten verimli çalışsın, donanımı yormasın, disk yemesin" idi; bu sayılar o koşulu sağlamıyor.

## 7. Sınırlamalar

- Eval seti **sentetik**: şablonlar ve isim listeleri (locale başına ≥ 60 ad + ≥ 60 soyad) bu spike'ta elle yazıldı, gerçek trafik değil. Şablon sayısı az (locale başına ~12 düzyazı + 5 taşıyıcı); gerçek metinde hem recall hem precision daha düşük beklenir. research/03 de sentetik benchmark'ların isim tespitini abarttığını söylüyor. Kalite satırlarındaki "GEÇTİ" bu yüzden zayıf kanıttır.
- TR/JA/KO/HI cümleleri anadili konuşur tarafından gözden geçirilmedi (KO edatları, TR ek uyumu yaklaşık).
- Tamarillo ve kiji kalite ölçümü 1/3 örneklemde (locale başına ~107 isim, ~37 adres, 100 negatif); privaite, scnsoft, kural tam sette.
- Uzun metin gecikmesi n=12, 500 char n=50. 510 token'lık örtüşmesiz pencere kullanıldı; pencere sınırına düşen span kaybolur.
- RSS Python harness'inde ölçüldü (yorumlayıcı + import'lar 79 MB); Rust sidecar daha düşük olabilir, ÖLÇÜLMEDİ.
- Spike ~60 dakika sürdü (hedef ~40). Bir ara, kendi konteynerimi `ancestor=python:3.12-slim` filtresiyle durdururken aynı imajı kullanan başka bir işe ait konteyneri (`compassionate_meninsky`) de öldürdüm; o işin sahibi yeniden koşturmalı.

## 8. SPEC §5 için önerilen değişiklikler (birebir yerine konacak cümleler)

1. Başlık: `## 5. NLP katmanı (v0.1.0'da ürün kodu yok; spike sonucu NO-GO, bkz. experiments/nlp/SONUC.md)`
2. Bütçe tablosunda "(hedef, ölçülmedi)" ibareleri yerine: `ölçülen (privaite int8, 2 thread, Xeon E5-2699C v4, yüklü sunucu): model 118.1 MB + tokenizer 17.1 MB; runtime 36.6 MB; RSS 489 MB; 801–876 ms / 1K char; soğuk yükleme 7.2 s; 500 char p50 261 ms`.
3. Spike paragrafındaki aday cümlesi: `Adaylar: C1 \`privaite-pii-minilm\` int8 (118.1 MB + 17.1 MB tokenizer, BSD-3) ölçüldü ve RSS, hız, soğuk yükleme ve kod satırı FP'sinde no-go verdi; C2 (vocab pruning) boyutu ve RSS'i düşürür ama hızı değiştirmez (maliyet encoder katmanlarında), bu yüzden C2/C3'e hız hedefi tutacak bir mimari bulunmadan başlanmaz.`
4. Fallback paragrafının son cümlesi: `TR/JA/KO/HI için bütçeye sığan doğrulanmış küçük model bugün **yoktur**: sentetik sette privaite PERSON precision 0.90–0.92 / recall 0.66–0.71 verir ama 489 MB RSS ve ~800 ms / 1K char ile; bütçe içinde kalan tek yöntem (tetikleyici + hitap kuralları) precision 1.00, recall 0.09–0.28 verir (experiments/nlp/SONUC.md).`
5. Bütçe tablosuna yeni satır: `| Tokenizer dosyası | model bütçesine dahil | — |` (XLM-R `tokenizer.json` tek başına 17.1 MB).
6. §10 A7 sonuna: `NLP spike'ı 2026-11-30'da koşuldu: NO-GO (maliyet); TR için kalite kanıtı artık sıfır değil, sentetik ve sınırda.`

## 9. Yeniden üretim ve temizlik

`run.sh` başındaki üç komut (latency → accuracy → report); `gen_eval.py` seed'li ve deterministik; `diag.py` token yoğunluğu ve düzyazı hız kontrolü, `calib.py` donanım kalibrasyonu. Bind mount'ta model dosyası yok; hepsi `nlp-hf-cache` adlı Docker volume'unda (818 MB, pip cache dahil). Silmek için: `docker volume rm nlp-hf-cache`.
