# R08 — advocate: EVALUATION, RELEASE GATES, HONEST CLAIMS

## 1. Gate'ler: ölçüt tek — "bu test kırmızıyken kullanıcı ya sızdırır ya aracı siler mi?" Hayırsa gate değil, rapor.
| Gate | `make olc` (< 30 sn) | `make qa` (tam) | Gece (canlı API, PR gate değil) | Milestone |
|---|---|---|---|---|
| Validator birim testi (kural başına 1 pozitif + 1 negatif) | evet | evet | | M1 |
| Round-trip: küçük fixture seti, **her byte offset'te** split | evet (~20 fixture) | tüm kayıtlı stream'ler | | M1 |
| Canary: mock upstream'e 0 (düz, `\u`, gzip, split SSE, tool_result) + log'da 0 | evet | + thinking replay, 3 tur | | M1 |
| Byte-identical: span dışı her byte aynı; reasoning alanı hash eşit | evet | evet | | M1 |
| Hard-negative: lockfile / git log / UUID / minified'da **0 mask** | mini (~200 KB) | tam korpus | | M1 mini, M2 tam |
| Entity x locale recall/precision (generator korpusu) | | evet | | M2 |
| İki turluk redacted prefix byte-identical | | evet | | M2 |
| Boyut / RSS / idle wakeup / gecikme **oranı** (passthrough'a göre) | | evet | mutlak süre, pinli makine | M1 (perf M0) |
| Scanner fuzz (oracle: `serde_json`), `cargo deny` bans | | evet (hedef başına 60 sn) | | M2 |
| İsim zehirleme: 3 client fixture'ı | | evet | | M3 |
| Placeholder survival >= %99.5, 0 adet 400, cache-read sapması, 5 `.env` görevi | | | evet | M3+ |
**Kestiklerim (spekülatif özelliği test eden ya da karşılığı olmayan gate'ler):**
- **perf R7 §2'deki "Windows <= 6.0 MB" ve "npm platform paketi <= 2.5 MB":** ikisi de chair kararıyla v0.1'de yok. Var olmayan hedefin gate'i olmaz.
- **detect R3 B.5 "dil başına 150 elle etiketli belge" release gate'i:** 7 dil x 150 = 1050 belge el emeği. Yalnız `names on` kararı için gerekli; v0.1.0'ı bekletmez. Generator korpusu döngüseldir (detect R1 kendisi yazdı): o tablo **regresyon gate'idir, kalite iddiası değil**; README'de "sentetik" etiketiyle durur.
- **sec R2'nin "her validator gitleaks regex'ine karşı differential fuzz"u:** 45 validator için 45 harness. M1'de kural başına örnekler yeter; differential fuzz yalnız ortak scanner ve restorer DFA için.
- Sidecar/model gate'leri, span-cache testleri, Gemini fixture'ları: kod yokken test yok. CredData (19 M satır), REDACT, SecretBench: elle koşulur, sonucu yayınlanır, gate değildir (lisans + süre).
- **Teslim, sec R7 §1:** bağımlılık bütçesi (direct <= 14, lock <= 70, yeni crate görünür diff) ucuz ve bu konumdaki araç için gerekli; `qa`'ya girer.

## 2. README vaadi (uzman olmayan biri için, 5 cümle)
> **Ne yapar:** Yapay zekâ ajanına yazdıkların ve ajanın okuduğu dosyalar şirkete gitmeden önce, tanıdığı API anahtarlarını, parolaları, e-postaları, kimlik / kart / IBAN numaralarını ve senin listelediğin kelimeleri bilgisayarında etiketlerle değiştirir; cevap gelince yerine koyar.
> **%100 olan:** Değiştirdiği her şeyi harfi harfine geri koyar ve modelin "düşünme" metninde de yalnız etiket bulunur; bu her sürümde test edilir.
> **%100 olmayan:** Tanımadığı şeyi kaçırır. Hiçbir araç her kişisel veriyi yakalayamaz, bu da yakalamaz; ne kadarını yakaladığı aşağıda dil dil ölçülmüş tablodadır.
> **Bilgisayarına yükü:** tek dosya, [ölçülen] MB; boşta işlemci kullanmaz; isteklerine [ölçülen] ms ekler.
> **Ne değildir:** güvenlik duvarı ya da yasal uyum aracı değildir.

**KORUMAZ listesi (README'de başlık olarak):**
1. Serbest metindeki isim ve adresler (listene yazmadıysan).
2. Görseller, PDF'ler, ekran görüntüleri: taranmadan gider.
3. Kaynak kodunun kendisi ve iç proje / sunucu adları.
4. Tanınmayan biçimde ya da kodlanmış (hex, sıkıştırılmış) anahtarlar.
5. Ajanın kendi komutlarıyla dışarı veri göndermesi (`curl`, `git push`).
6. Cursor, Windsurf, Amp, Copilot'un kendi modelleri.
7. Kurulumdan önce gitmiş olan her şey; sağlayıcının hesabını ve IP'ni bilmesi.
8. Dolaylı ipuçları (unvan + şehir + işyeri gibi).

## 3. Rapor: tek ekran (child çıkınca; `scan` aynı sayıları stderr'e basar)
```
<tool> — oturum özeti (claude, 42 dk)
İstek      : 118 görüldü · 118 tarandı · 0 reddedildi
Maskelenen : 4 secret · 2 email · 1 TCKN · 3 listendeki kelime
Geri konan : 31 · bloklanan tool çağrısı: 1 (Bash: değer shell için güvenli değil) · bozuk etiket: 0
Taranmayan : 2 görsel
```
- **`0 istek görüldü`** ise tek ve büyük satır: `KORUNMADIN: ajan proxy üzerinden hiç istek göndermedi.` En tehlikeli sessiz hata bu (ajan base URL'i yok saydı, background agent, yanlış login modu). Çıkış kodu child'ınki kalır.
- Geç tespit varsa (sec R3, kabul): `2 secret daha önce maskesiz gitmiş: değiştir (rotate).`
- Değer asla; kural kimliği ve konum yalnız `--log`'da. "Olası" / "şüpheli" satırı yok (R5).

## 4. Şeytanın avukatlığı: "önce yalnız secret, PII deneysel"
**Savunma:** Secret'ın kesin ground truth'u var (prefix biçimi), zararı somut ve anlık, FP ~0, açık benchmark'ı var (CredData). 20 rakibin hepsi PII tarafında battı (01 §5). 7 pack test matrisini 7 ile çarpar; context kelimeleri [M], hiçbir ana dil konuşuru görmedi (03 açık maddeler); tek ölçümümüz döngüsel. Secret-only iki milestone erken çıkar ve hiçbir cümlesi yalan olmaz.
**Buna inanıyor muyum? Hayır, ama doğru çizgiyi gösteriyor.** Sınır "secret / PII" değil, **"checksum'la kanıtlı / context'e bağlı"**:
- **Kararlı (stable):** secret'lar + email + TCKN, Steuer-ID, DNI/NIE, GSTIN, IBAN, kart. Algoritmaları test vektörüyle doğrulanmış (03, [T]); bir secret prefix'i kadar deterministik. Bunları "deneysel" demek sahibin isteğine haksızlık.
- **Deneysel (README tablosunda ve raporda böyle etiketli):** context'e bağlı her şey: VKN, My Number, RRN, Aadhaar, PAN, SSN, ulusal mobil; ve isimler (yalnız `terms.txt`).
- **Dürüst sonucu:** JA ve KO'nun locale'e özgü kapsamı bugün **tamamen deneysel** sınıfta (My Number 1/11 + context, RRN checksum'sız). "7 dil" cümlesi bu ayrımla birlikte yazılır; ana dil konuşuru context kelimelerini gözden geçirince etiket kalkar.
Yapım sırası zaten secret-first (R7: M1 secret + email, M2 pack'ler); etiket ise sıraya göre değil kanıta göre verilir.

KARAR ÖNERİSİ:
1. `olc` = 5 gate (validator, split round-trip, canary, byte-identical, mini hard-negative); gerisi `qa`; canlı API testleri gece. Var olmayan özelliğin gate'i yazılmaz; 1050 belgelik el etiketi v0.1.0 şartı değil.
2. README: yukarıdaki 5 cümle + 8 maddelik KORUMAZ listesi; "%100" yalnız geri koyma ve thinking için kullanılır.
3. Entity'ler "kararlı / deneysel" diye iki sınıfta yayınlanır; rapor `0 istek = KORUNMADIN` satırını basar.
