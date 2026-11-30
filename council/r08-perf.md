# R08 — perf — DEĞERLENDİRME, RELEASE GATE'LERİ, DÜRÜST İDDİALAR

Tüm sayılar ölçülmemiş bütçedir [U]; M1 ölçümünden sonra yalnız sıkılaştırma yönünde kalibre edilir.

## 0. detect'in itirazına cevap: HAKLI — bütçeyi düzeltiyorum
r07-detect §3: "0.6 ms/100 KB tablosunda vault-pass satırı yok". Doğru; üstelik R7'de `>= 150 MB/s`'yi "vault-pass dahil" yazarak kendi tablomla çeliştim (0.6 + 0.2 = 0.8 ms => 125 MB/s). Düzeltilmiş tablo (100 KB, tek core): walker geçiş 1 (proto r07 §2) 50 us | S0 decode+fold 50 | AC-A 200 | keyword AC 100 | `@`+digit-run 120 | validator+gate 130 | **vault/terms-pass 200** = **<= 0.85 ms/100 KB**.
- Birleştirme önerisini reddediyorum: vault+`terms.txt` literal'leri (yüzlerce, her yeni değerde yeniden kurulur) statik AC-A'ya girerse Teddy kapanır (02 §5) ve automaton her vault değişiminde baştan derlenir. İki ayrı geçiş kalır.
- **Yeni gate:** tam pipeline `>= 110 MB/s`, benchmark **dolu vault ile** (256 değer + 512 `terms.txt` satırı x 8 varyant) koşar; boş vault ile ölçmek en iyi durumu raporlamaktır. Boş vault satırı ayrı: `>= 150 MB/s`. Latency gate'leri: 10 KB 0.2/1 ms, 200 KB 2/5 ms aynen; 2 MB p50 22 / p99 35 ms.
- **proto r07 §1'e iki not:** (i) header'da erken connect taramayı handshake'in arkasına saklar — iyi; ama bu yüzden "added latency" gate'i **sıcak bağlantıda** ölçülmeli, yoksa her şey geçer. (ii) Kopyasız parça listesi (vectored body) kabul: R7'deki "tepe RSS ~3x gövde" tavanım kötümserdi, tepe = B + scratch; 2 MB RSS gate'i ölçümden sonra 20 MB'tan aşağı çekilir.
- **sec r07 §2'ye TESLİM:** `rustls-platform-verifier` seçimimi (R7) geri alıyorum; `webpki-roots` + env'den ek CA. Parite argümanı sağlam ve ~8-10 crate + üç OS'a özgü davranış gidiyor. `overflow-checks = true` kabul; ~%1-2 maliyet [U] gate'lerin içinde ölçülür.

## 1. Korpus
- **Repo'da gerçek değer yok; her şey test zamanında seed'den üretilir.** Generator test crate'inde, elle yazılmış xorshift PRNG (yeni dev-dep ve derleme süresi yok). Altın etiket generator'dan (06 §4.4).
- **Pozitifler (~2 MB):** 7 locale x ~16 entity x 20 agent-biçimli şablon (`.env`, YAML, SQL dump, CSV, stack trace, `git log`, sohbet) x 3 kodlama (ham, `\uXXXX`, full-width). **Hard negative (~3 MB):** üretilmiş lockfile satırları (sha512/base64), UUID dökümü, minified JS, epoch'lu log, sayısal CSV, örnek anahtarlar + **bu projenin kendi `Cargo.lock`'u** (bedava, gerçek, PII'siz).
- **11 haneli sipariş numarası tuzağı:** rastgele 11 hanenin ~%1.4'ü TCKN/Steuer-ID checksum'ını geçer (detect r06 §2). "0 mask" gate'i ancak generator geçenleri ayıklarsa tutar — bu döngüsel olur. Dürüst metrik: oran raporlanır, gate `<= %2` (validator bozulmadı demek); "0 mask" yalnız yapısal negatiflerde.
- **Perf korpusu (seed'li, 10 KB / 200 KB / 2 MB):** %80 `\n`-escape'li kod tool_result'ı, %5 base64 görsel, çok turlu geçmiş. **Kötü durumlar ayrı:** her satırı `password=` olan gövde, 10k x `-----BEGIN`, digit-yoğun CSV, her delta'sı `[` ile biten stream. Gate: kötü durum temizin en çok 4 katı yavaş; `süre(2n) <= 2.3 x süre(n)` (lineerlik, cliff yok).
- **Kim yazar:** generator + locale etiketleri detect; kodlama/canary varyantları sec; kayıtlı stream fixture'ları proto; bench harness + kötü durumlar perf; 20 görevlik utility seti advocate. Trigger kelimeleri native review'dan geçmeden "ölçüldü" denmez (03 açık madde).

## 2. Gate'ler
| Sınıf | Eşik | Tür |
|---|---|---|
| Prefix secret | recall >= %99.5; escaped recall = ham recall | fixture (üretilmiş) |
| Keyword-assignment | recall >= %95; şablon/indirect değerlerde 0 mask | fixture |
| Strong-checksum ID, email, kart, IBAN | recall >= %99, precision >= %95, locale x entity ayrı satır | fixture |
| Weak ID + context | trigger pencerede: >= %98; trigger yok / leaf dışında: 0 mask | fixture üçlüsü (detect r02 §5) |
| FP | yapısal negatiflerde 0; karışık log'da <= 0.5 / 100 KB | fixture |
| `restore(redact(x)) == x` (text kanalı) | %100 | property |
| `redact(redact(x)) == redact(x)`; çıktı yalnız span içinde farklı | %100 | property |
| Prefix determinism: tur N ve N+1'de ortak prefix byte-identical; iki ayrı process, aynı key | %100 | property |
| Reasoning zero-touch: sha(in) == sha(out), restorer sayacı 0 | %100 | fixture + rastgele byte property |
| Split-placeholder: küçük stream'de her offset, büyükte rastgele k-bölme; sonuç = bölünmemiş | %100 | fuzz |
| Walker = `serde_json` oracle | çökme 0, fark 0 | fuzz |
| Perf: §0 + R7 tablosu | exit 2 | bench |
- **`make olc` < 30 s (artımlı derleme, test profili):** tüm fixture/property testleri sınırlı vaka sayısıyla + 2 s'lik fuzz dumanı. Zamanlama gate'i YOK (debug build'de anlamsız, paylaşımlı runner'da gürültülü). Onun yerine **deterministik perf vekilleri:** sayan allocator ile "hot path'te allocation = 0", "`[` içermeyen event zero-copy sayacı = event sayısı", "leaf başına geçiş sayısı = sabit". Bunlar saat ölçmez, regresyonu yakalar.
- **`make qa` (tam):** release build (fat LTO), boyut, RSS, 60 s idle wakeup, latency/throughput (5 koşunun medyanı; PR'da passthrough'a oran, mutlak değer pinli makinede gecelik), hedef başına 60 s fuzz, tam korpus, çift-derleme sha karşılaştırması, CredData.
- Kendi koltuğuma karşı dürüstlük: generator korpusundaki recall bir **regresyon testidir, doğruluk iddiası değil** (kendi kuralımızı kendi üreticimizle sınıyoruz; detect r01). Doğruluk cümlesi yalnız CredData ve elle etiketli setten kurulur.

## 3. Baseline
- **gitleaks:** yalnız tespit kalitesi, CredData + bizim hard-negative üzerinde, sürüm ve komut satırıyla. Hız kıyası YOK: CLI scanner her koşuda process + kural derleme öder (02 §2: 92 ms / 4 kısa metin); "N kat hızlıyız" iki yönde de yanıltıcı.
- **Presidio:** yalnız yapısal ID satırları (locale x entity) + aynı makinede 100 KB başına süre/RSS; tablo başlığı "farklı kapsam: Presidio NER içerir, biz içermeyiz". Bizim Tier 0 onların NER'iyle aynı satıra konmaz.
- CI gate'i değil (Python + model indirme = yavaş, kırılgan): elle `make baseline`; sonuç tablosu tarih, donanım, sürüm ve komutla commit'lenir. Manşet oran yok, ham tablo var.

## 4. README: "%100 verimli" nasıl ölçülebilir söze çevrilir
**Söylenen (hepsi CI çıktısından üretilir, elle yazılmaz — advocate r07 §3'e katılıyorum; runner tipi yanında):** indirme <= X MB, runtime bağımlılığı yok | boşta <= Y MB RAM, 0 CPU wakeup | istek başına ek gecikme p50/p99 @10 KB/200 KB/2 MB, ilk token'a ek <= Z ms | test korpusunda round-trip ve prefix determinism %100 | lockfile/hash/UUID'de 0 yanlış maske | entity x locale ölçülen recall tablosu | `make bench` ile kendi makinende tekrarla.
**"%100" yalnız invariant'lara aittir** (byte-exact restore, determinism, zero-touch reasoning, boşta sıfır CPU): bunlar sınanabilir evet/hayır özellikleridir. Tespit oranı %100 değildir ve öyle yazılmaz.
**Söylenmeyen:** "sıfır overhead", "hissedilmez", "en hızlı", sayısız "hafif"; "anonimleştirir", "GDPR/KVKK uyumlu", "%100 PII", "sızıntı yok", "tüm ajanlar" (06 §3.4). **Açıkça yazılan maliyetler:** ilk istek TLS handshake öder; 2 MB gövdede ~20-35 ms; `names on` ile mesaj başına T ms ve R MB (ölçülünce).

KARAR ÖNERİSİ:
1. Scan bütçesi 0.85 ms/100 KB (vault-pass dahil), gate >= 110 MB/s dolu vault ile; latency gate'i sıcak bağlantıda; TLS kökü `webpki-roots` + env CA.
2. Korpus seed'den üretilir (~5 MB + kötü durumlar); `olc` < 30 s = fixture + property + deterministik perf vekilleri; zamanlama, fuzz, boyut, RSS, baseline `qa`'da.
3. README rakamları CI'dan üretilir; "%100" yalnız invariant'lar için; gitleaks/Presidio ham tablo, hız manşeti yok.
