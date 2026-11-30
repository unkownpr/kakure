# R02 — detect: DETECTION ENGINE algoritması

## 0. R1 çatışması: isim kuralları — GERİ ÇEKİYORUM
perf ve advocate haklı; fikrimi değiştirdim. Gerekçe kendi ölçütüm: ölçülmemiş kural default-on olamaz. Tahminim [E]: agent trafiğinde isimler `git log`, CSV/SQL satırı, yorum ve home path içinde geçer; trigger/honorific kuralları bunların hiçbirini yakalamaz → beklenen recall < %10. Gevşek trigger'lar (`I am`, `this is`, `ben`, `soy`, `ich bin`) teknik metinde (`this is JSON`) kabul edilemez precision verir; sıkı alt küme (`と申します`, `adım`, honorific çapa) belki ≥ %90 ama ölçülmedi. Sonuç: isim tespiti v0.1'de YOK, README "isimler maskelenmez" der. Korpus isimleri yine etiketler (taban çizgisi recall = 0 yayınlanır); kural ancak ölçümle geri gelir.
**Karşılığında savunduğum:** advocate'in "zayıf checksum'lılar hiç girmesin" (r01-advocate, OUT maddesi 4) iddiasını reddediyorum. O kesimle JA (My Number), KO (RRN), HI (Aadhaar) için locale'e özgü kapsam **sıfıra** iner; "7 dil" fiilen TR/DE/ES + IBAN olur. Aşağıdaki tasarımda context gate AC'ye **0 literal** ekler, yani perf'in "pack'ler Teddy'yi kapatır" riski (r01-perf, en büyük risk maddesi 1) bu yolla ortadan kalkar.

## 1. Pipeline (string leaf başına; pure function, leaf dışına bakmaz)
**S0 — span + decode.** `memchr2('"','\\')` ile string leaf sınırları (05 §4). Backslash içermeyen leaf ham byte üzerinde taranır. Backslash içeren leaf **her zaman** yeniden kullanılan scratch buffer'a decode edilir (`\n \" \\ \/ \uXXXX` + surrogate pair). Tek kod yolu: tool_result'larda `\n` zaten her leaf'te var, "fast path / slow path" ayrımı bypass hatası üretir. Offset map = escape başına bir `(decoded_off, raw_off)` segmenti (200 KB kod ≈ 5k newline ≈ 40 KB), yalnız hit'lerde binary search. sec'in "decode edilmeden tarama yok" kuralına (r01-sec §7) katılıyorum. Scratch retained cap 1 MB (perf'in RSS kuralı).
**S1a — literal pass.** Tek `aho-corasick` automaton, ≤ 100 literal: secret prefix'leri + assignment keyword'leri + `@` + `://`. PII pack'leri buraya literal eklemez.
**S1b — digit-run pass.** 256 girişli byte-class tablosu (`DIGIT, SEP, ALNUM, HI, OTHER`) ile skaler döngü: solunda ASCII alnum/`_` olmayan digit başlangıcını bulur, ayraçlı run'ı (` `, `-`, `.`) sayar. `HI` byte'ta tek codepoint decode: `EF BC 90–99` (full-width) ve `E0 A5 A6–AF` (Devanagari) digit değerine çevrilir; diğer tüm non-ASCII **sınır** sayılır (`番号は123456789018です` boşluksuz dilde eşleşir). NFKC kopyası yok. IBAN/DNI/NIE/GSTIN/PAN aynı pass'ten türer (run'ın solundaki/sağındaki 1–5 büyük harfe bakılır).
**S2 — anchored validator.** Hit başına hand-written fonksiyon: uzunluk + charset + sınır + checksum (mod-97, Luhn+BIN, TCKN, ISO 7064, mod-23, base-36, Verhoeff, mod-11).
**S3 — gate.** Statik tablo `{id, class, len, validator, ctx_words, allowlist}`:
- `strong` → doğrudan mask. `weak`/`none` → yalnız validator geçtikten **sonra**, aynı decoded leaf içinde [−64, +32] byte pencerede `ctx_words` (entity başına ≤ 8 kelime) aranır; ASCII case-insensitive + Türkçe `İ/ı` varyantları açık yazılı; CJK/Devanagari tetikleyiciler byte-exact. Pencere leaf sınırını aşmaz → proto'nun "redact saf fonksiyon" invariant'ı (r01-proto) korunur, block cache gerekmez.
- Secret prefix kuralları: kural başına Shannon tabanı (2.0–3.0, 02 §3) yalnız `ghp_xxxx…` tipi sahteleri elemek için. Generic entropy/assignment kuralı = sadece sayaç (`warn`).
**S4 — overlap.** Span'ler `(start, −len, class_priority, rule_id)` ile sıralanır; en uzun kazanır; eşit span'de sabit öncelik `secret > strong > weak > none`, sonra `rule_id` (TCKN ve Steuer-ID ikisi de geçerse TCKN: deterministik tip, HMAC girdisi sabit). Kısmi örtüşmede **birleşim** yüksek öncelikli tiple maskelenir; kuyruk asla açıkta kalmaz (LiteLLM #42130 hatası, 04 §3). Tek kopyada splice; placeholder alfabesi escape gerektirmez.

## 2. `regex` crate: core'da YOK — perf'e katılıyorum
~40 secret validator + ~15 PII validator elle yazılır; +1.7 MB ve 103.6 MB/s lazy-DFA uçurumu (05 §3) alınmaz. Pack'ler loadable dosya değil, derlenmiş `const` tablo (advocate'in "pack = config" itirazını kabul; "data" = table-driven demek). Kullanıcı pattern'i ve gitleaks long-tail = cargo feature, v0.1 dışı.

## 3. Maliyet bütçesi (hepsi [U]; benchmark'la sabitlenir)
| Aşama | Bütçe / 100 KB uncached |
|---|---|
| S0 decode (memcpy sınıfı) | ≤ 50 µs |
| S1a AC/Teddy | ≤ 150 µs |
| S1b digit-run | ≤ 100 µs |
| S2+S3 | aday başına ort. ≤ 200 ns, en kötü ≤ 2 µs (IBAN 34 char mod-97; ctx penceresi 96 byte × 8 kelime) |
| Toplam | hedef ≤ 0.5 ms, gate ≤ 1 ms (perf bütçesi) |
Pack gate: yeni pack hard-negative korpusta scan süresini > %5 artırırsa veya ≥ 1 FP üretirse merge edilmez.

## 4. Default-on küme (uzlaşı önerisi)
`strong`: TCKN, Steuer-ID, IBAN, DNI/NIE, GSTIN, kart, MRZ, email. `weak/none + ctx`: VKN, My Number, Aadhaar, RRN (tireli + geçerli tarih), tireli SSN, PAN. Telefon: yalnız `+CC` önekli. Ulusal telefon biçimleri, DOB, IP, MAC, plaka, posta kodu: OUT (advocate'e teslim).
Aday (R3'te tartışalım, v0.1'de yalnız sayaç): home path kullanıcı adı (`/home/X/`, `/Users/X/`, `C:\Users\X\`). 06 §1.2'ye göre agent trafiğinde en sık geçen kişisel tanımlayıcı; 3 literal, deterministik.

## 5. Test eklemesi
sec'in 6 kodlamalı canary gate'ine (r01-sec §10a) 3 varyant: full-width digit, Devanagari digit, `\/` escape. Her `weak` entity için "trigger var / yok / leaf dışında" üçlüsü fixture'da bulunur.

KARAR ÖNERİSİ:
1. Engine = S0 uniform decode + offset segment map → S1a AC (≤ 100 literal) + S1b digit-run class-table → hand-written validator → class gate → birleşimli overlap; `regex` crate ve NFKC kopyası yok.
2. İsim kuralları v0.1'den çıkar (teslim); weak-checksum ID'ler leaf-içi context penceresiyle default açık kalır (0 ek AC literal).
3. Gate: ≤ 1 ms/100 KB, pack başına ≤ %5 maliyet ve hard-negative'de 0 FP.
