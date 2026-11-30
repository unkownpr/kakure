# R01 — detect (multilingual detection / linguistics): açılış pozisyonu

## Tez
MVP'nin dürüst vaadi: "7 locale'de **structured** PII + secrets, ölçülmüş recall ile". İsim/adres için vaat yok, sadece ölçüm var. Kanıt: aynı Rust proxy'de structured-only ~10 MB / ~20 ms, NER ile ~563 MB / ~4.7 s (01 §5); TR/JA/KO/HI için <100 MB doğrulanmış model yok (03 §B.4).

## MVP kapsamı (detect katmanı, toplam ek veri+kod hedefi ≤ 300 KB)
1. **Tier 0, her zaman açık, tek pass:** secrets prefix seti (02 §3) + email + IBAN (mod-97, ülke uzunluk tablosu) + kart (Luhn + BIN prefix + uzunluk; test kartları allowlist).
2. **Locale pack'leri data olarak (03 §C.2), 7'si de default açık**, ama checksum gücüne göre üç sınıf (03 §C.3):
   - *Strong, context'siz mask:* TCKN (çift kontrol, ~1/100 rastgele geçiş), Steuer-ID (ISO 7064 + tekrar kuralı), DNI/NIE (mod 23), GSTIN (base-36), IBAN, MRZ.
   - *Weak (1/10–1/11), yalnız ±40 char context trigger ile:* VKN, My Number, Aadhaar (Verhoeff + d1∈2–9), IMEI.
   - *Checksum yok, yalnız biçim+context:* KR RRN (tireli + geçerli YYMMDD + G aralığı; 2020 sonrası checksum **zorunlu tutulmaz**, 03 §A.5), PAN, tireli SSN, ulusal telefon biçimleri, DOB. `+CC` önekli E.164 context'siz açık.
3. **Script normalizasyonu kopyasız:** digit sınıfı = ASCII + full-width (U+FF10–19) + Devanagari (U+0966–096F); tire sınıfı = `-`, `－`, `ー`, `‐`. NFKC kopyası yerine scanner'da sınıf tablosu; byte-splice offset'leri bozulmaz. Presidio bu noktada kırılıyor (01 §2).
4. **Tier 1-lite (isim), yalnız trigger/honorific kuralları, <50 KB:** `my name is / adım / ich heiße / me llamo / と申します / 제 이름은 / मेरा नाम`; JA `さん/様/氏`, KO `님/씨` çapasından geriye 1–4 kanji-katakana / 2–4 Hangul; TR apostrof kuralı: gövde maskelenir, ek dışarıda kalır (`[[PERSON_x]]'in`). Script testi 4 range karşılaştırması (4E00–9FFF, 30A0–30FF, AC00–D7A3, 0900–097F); Unicode regex tablosu gerekmez, perf'in ASCII-class kuralıyla (05 §3.4) uyumlu. Default: `user` rolündeki düz metinde açık, `tool_result` içinde kapalı.
5. **Türkçe casing:** trigger listesinde `İ/ı` varyantları açıkça data olarak yazılır (`DOĞUM TARİHİ`, `doğum tarihi`); ASCII case-insensitive automaton `İ→i` katlamaz.
6. **Kod FP kuralları (03 §A.9):** alnum run içinde eşleşme yok; UUID/SHA/base64 içinde digit-run taranmaz; loopback/RFC1918/doc IP'leri atlanır; `example.*`, `noreply@`, `12345678950`, `123-45-6789` allowlist.

## Açıkça KAPSAM DIŞI (MVP)
- NER modeli ve sidecar (tier 2): sadece arayüz notu, kod yok. GLiNER int8 Person recall 0.58, bazı export'larda sıfır isim (03 §B.4, 01 §3).
- İsim gazetteer/FST: tek sözlük isabeti koda zarar verir (`Mark`, `Will`, `Deniz`, `Can`), en büyük hazır kaynak sızıntı kökenli (03 §B.3). Tier 1-lite ölçülmeden eklenmez.
- Adres, kurum adı, plaka, çıplak posta kodu, çıplak tarih, çıplak 9/10 haneli sayılar, ETH/BTC adresi, MAC.
- libphonenumber metadata, MeCab/segmenter, generic entropy için `mask` (yalnız `warn`; 02 §4, 01 §5).
- OCR / image / PDF içeriği.

## Ölçüm (MVP'nin parçası, sonradan eklenen iş değil)
- Generator-etiketli agent-biçimli korpus (06 §4.4): 7 locale × (`.env`, YAML, SQL dump, CSV, stack trace, `git log`, sohbet). Her fixture'ın **`\uXXXX`-escaped ve full-width varyantı** da üretilir; escaped yolun recall'u ham yolla eşit olmalı (05 §4 slow path, non-Latin metinde istisna değil olabilir — ölçülmeli).
- Hard-negative korpus: lockfile'lar, minified JS, UUID dökümü, epoch/ID dolu loglar. Gate: mask sınıfında ≤ 0.5 FP / 100 KB (06 §4.3).
- Gate: strong-checksum ID + email için locale başına recall ≥ 98%, precision ≥ 95%; tek harmanlanmış F1 **yayınlanmaz**, tablo entity × locale.
- İsimler için hedef yok, sonuç yayınlanır: dil başına ~100 elle etiketli prompt (yarısı kod ağırlıklı) + şartları uygunsa REDACT (altı hedef dili kapsayan tek set, 06 §4.1). Çıta: Presidio 0.195.

## En büyük risk
**Ölçülmemiş çokdillilik iddiası.** (a) Generator korpusu döngüsel: kendi regex'imizi kendi üreticimizle sınıyoruz; gerçek TR/JA/KO metni için doğrulanmış public benchmark yok (03 §B.5). (b) Trigger ifadeleri ve telefon biçimleri [M] etiketli, native review görmedi (03 açık maddeler). (c) Serbest anlatıdaki isimlerde tier 1-lite recall'u düşük kalacak; "7 dil destekli" başlığı bunu gizlerse 06 §6 risk #1 (false sense of security) doğrudan bizim katmandan doğar.
İkincil risk: frozen per-block redaction (04 §4.3 kural 2) kaçan bir span'i oturum boyunca kalıcı kılar ve blok sınırını aşan context trigger'ları çalışmaz; detect kalitesi ilk taramada doğru olmak zorunda.

KARAR ÖNERİSİ:
1. MVP = tier 0 (secrets + checksum sınıflı 7 locale pack) + tier 1-lite trigger kuralları; NER, gazetteer, adres MVP dışı.
2. Entity × locale recall/precision tablosu ve hard-negative FP gate'i ilk release'in çıkış koşulu; README'de "isim/adres: best-effort, ölçülen değer X" yazar.
3. Weak/none-checksum her desen context-gated; default'ta context'siz yalnız strong-checksum ID'ler maskelenir.
