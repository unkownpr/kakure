# SONUC — tasarim konseyi sayisal iddialarinin rastgele veriyle olcumu (tur-10 degisiklikleri, B3-B6 olcumleri dahil)

Uretici: `experiments/verify.py` (sabit seed'ler, stdlib). Hiz/bellek OLCULMEDI. Bu dosyadaki her sayi verify.py ciktisidir. Ornek sayilari: D1 200,000/tur, D2 20,000/tur, D3 50 seed/hucre, D3' 50 seed/hucre, D4 ve D4' 100x50 KB, D5 ve D5' 20,000 belge, D6 20,000 belge (stream 2,000, mutasyon 1,000), D7 ve D7' 5,000 belge, D9 3 seed x N (her seferinde 200 yerlestirme), D10 74+80 ad x 200 deger, D11 5,000 belge x 2 kacis ve 4,000+20,000 yaprak, D12 20,000 belge, D13 3,000 belge x 2 tasiyici ve 100x50 KB, D14 200 terim.

## D1. Rastgele gecme orani (checksum/biçim validator'u, baglamsiz)

Ornek: her tur 200,000 rastgele dize (`gen.random_run` + tura uygun alfabe), seed 1000+. Aralik: Wilson %95. `[biçim-only]` satirlari checksum'sizdir; 'rastgele gecme' kavrami anlamsizdir (yalniz bilgi).

| tur | uretilen dize | gecen | gecme % | %95 GA |
|---|---|---|---|---|
| TCKN | 11 hane (rastgele) | 1,818 | 0.909 | [0.87, 0.95] |
| TR_VKN | 10 hane | 19,954 | 9.977 | [9.85, 10.11] |
| DE_STEUER_ID | 11 hane (TCKN ile ayni ornek) | 595 | 0.297 | [0.27, 0.32] |
| ES_DNI | 8 hane + rastgele A-Z | 7,702 | 3.851 | [3.77, 3.94] |
| ES_NIE | XYZ + 7 hane + A-Z | 7,773 | 3.886 | [3.80, 3.97] |
| JP_MY_NUMBER | 12 hane | 19,830 | 9.915 | [9.78, 10.05] |
| KR_RRN | 6 hane-7 hane | 5,913 | 2.957 | [2.88, 3.03] |
| IN_AADHAAR | 12 hane (ilk hane 0-9) | 16,143 | 8.072 | [7.95, 8.19] |
| IN_PAN | konuma gore harf/rakam (A-Z x5, 4 hane, A-Z) | 76,935 | 38.468 | [38.25, 38.68] |
| IN_GSTIN | 2 hane,5 harf,4 hane,harf,3 alnum | 133 | 0.067 | [0.06, 0.08] |
| IBAN | TR/DE/ES + 2 hane + rastgele hane (gercek uzunluk) | 2,071 | 1.036 | [0.99, 1.08] |
| CREDIT_CARD | 16 hane | 5,806 | 2.903 | [2.83, 2.98] |
| EMAIL | [biçim-only] a-z0-9 @ a-z . a-z | 200,000 | 100.000 | [100.00, 100.00] |
| PHONE_E164 | [biçim-only] + 11 hane | 179,967 | 89.984 | [89.85, 90.11] |
| SECRET_PREFIXED | [biçim-only] 40 alnum (onek yok) | 0 | 0.000 | [0.00, 0.00] |
| SECRET_ASSIGNED | [biçim-only] 16-40 alnum | 200,000 | 100.000 | [100.00, 100.00] |

11 haneli ayni ornekte: TCKN 0.909 %, Steuer-ID 0.297 %, ikisinden en az biri 1.203 %.

Tum checksum'li/biçimli turlerde en yuksek rastgele gecme: IN_PAN %38.47; TR_VKN %9.98; JP_MY_NUMBER %9.92; IN_AADHAAR %8.07.
SPEC §3.7'nin yogun-leaf kurali turleri (TCKN, Steuer, DNI/NIE, kart) icinde en yuksek: ES_NIE %3.89; ES_DNI %3.85; CREDIT_CARD %2.90; TCKN %0.91; DE_STEUER_ID %0.30.

**Konsey/SPEC iddialari ile yan yana**

| iddia | iddia % | olculen % |
|---|---|---|
| 11 haneli rastgele ~%1.4 TCKN/Steuer'den gecer (konsey) | 1.4 | TCKN 0.909 / Steuer 0.297 / birlesim 1.203 |
| VKN rastgele gecis ~1/10 (SPEC §4) | 10 | 9.977 |
| kart rastgele gecis ~%10, 'en yuksek' (SPEC §3.7) | 10 | 2.903 |

## D2. Capraz dogrulama: `gen.VALID[tur]` -> `ref.VALIDATORS[tur]`

Ornek: her tur 20,000 uretilen deger (seed 2000+). %100 degilse uretec ile dedektor ayni kurali farkli okumustur.

| tur | n | gecen | gecme % | %95 GA |
|---|---|---|---|---|
| TCKN | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| TR_VKN | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| DE_STEUER_ID | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| ES_DNI | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| ES_NIE | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| JP_MY_NUMBER | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| KR_RRN | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| IN_AADHAAR | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| IN_PAN | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| IN_GSTIN | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| IBAN | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| CREDIT_CARD | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| EMAIL | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| PHONE_E164 | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| SECRET_PREFIXED | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |
| SECRET_ASSIGNED | 20,000 | 20,000 | 100.000 | [99.98, 100.00] |

Tum turler %100: uretec/dedektor tutarli.

## D3. Yogunluk (gecme-orani) kurali esigi — baglam kelimesi YOK

Veri: `gen.dense_leaf(seed, n_runs, uzunluk, valid_fraction, tur)`; her hucre 50 seed ortalamasi. `ref.detect(text, density_threshold=esik)`, `density_min_runs=8` (varsayilan), kural `fixed30` (esik parametreyle degistirilir). Uzunluklar: TCKN/Steuer 11, kart 16, DNI 9. `gen.dense_leaf(..., 'ES_DNI')` artik dogrudan kullanilir (eski ValueError gen.py'de duzeltildi; D3'te ES_DNI icin ayri leaf kurulmuyor). TR_VKN bu tablodan cikarildi: ref artik VKN'yi yalniz baglamla maskeliyor (SPEC §4), yogunluk kuralina girmiyor; ayri olcum D3' basinda.

Tanim: **FN** = gecerli kimlik satirlarindan tam span ile maskelenmeyenlerin orani; **FP** = rastgele satirlardan maskelenenlerin orani (rastgele sayinin kendiliginden checksum'u gecmesi dahil: baglamsiz dedektorun kacinilmaz tabani). `-` = o hucrede payda yok. Hucre: `FN%/FP%`. Esik < pay ise yogun-leaf kurali o uzunlugu baglama kilitler (gecerli olanlar da maskelenmez); n_runs < 8 ise kural hic devreye girmez.

### n_runs = 3  (en genis %95 GA yari-genisligi: +-6.6 puan)

| tur | valid_fraction | esik 0.1 | esik 0.2 | esik 0.3 | esik 0.5 |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 0.01 | -/1.3 | -/1.3 | -/1.3 | -/1.3 |
| TCKN | 0.05 | -/2.7 | -/2.7 | -/2.7 | -/2.7 |
| TCKN | 0.1 | -/0.7 | -/0.7 | -/0.7 | -/0.7 |
| TCKN | 0.3 | 0/0.0 | 0/0.0 | 0/0.0 | 0/0.0 |
| TCKN | 0.5 | 0/0.0 | 0/0.0 | 0/0.0 | 0/0.0 |
| TCKN | 0.9 | 0/- | 0/- | 0/- | 0/- |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 0.01 | -/1.3 | -/1.3 | -/1.3 | -/1.3 |
| DE_STEUER_ID | 0.05 | -/2.7 | -/2.7 | -/2.7 | -/2.7 |
| DE_STEUER_ID | 0.1 | -/0.7 | -/0.7 | -/0.7 | -/0.7 |
| DE_STEUER_ID | 0.3 | 0/0.0 | 0/0.0 | 0/0.0 | 0/0.0 |
| DE_STEUER_ID | 0.5 | 0/0.0 | 0/0.0 | 0/0.0 | 0/0.0 |
| DE_STEUER_ID | 0.9 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/2.0 | -/2.0 | -/2.0 | -/2.0 |
| CREDIT_CARD | 0.01 | -/0.7 | -/0.7 | -/0.7 | -/0.7 |
| CREDIT_CARD | 0.05 | -/4.0 | -/4.0 | -/4.0 | -/4.0 |
| CREDIT_CARD | 0.1 | -/1.3 | -/1.3 | -/1.3 | -/1.3 |
| CREDIT_CARD | 0.3 | 0/3.0 | 0/3.0 | 0/3.0 | 0/3.0 |
| CREDIT_CARD | 0.5 | 0/6.0 | 0/6.0 | 0/6.0 | 0/6.0 |
| CREDIT_CARD | 0.9 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/4.7 | -/4.7 | -/4.7 | -/4.7 |
| ES_DNI | 0.01 | -/0.7 | -/0.7 | -/0.7 | -/0.7 |
| ES_DNI | 0.05 | -/4.0 | -/4.0 | -/4.0 | -/4.0 |
| ES_DNI | 0.1 | -/2.0 | -/2.0 | -/2.0 | -/2.0 |
| ES_DNI | 0.3 | 0/3.0 | 0/3.0 | 0/3.0 | 0/3.0 |
| ES_DNI | 0.5 | 0/2.0 | 0/2.0 | 0/2.0 | 0/2.0 |
| ES_DNI | 0.9 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |

### n_runs = 7  (en genis %95 GA yari-genisligi: +-5.5 puan)

| tur | valid_fraction | esik 0.1 | esik 0.2 | esik 0.3 | esik 0.5 |
|---|---|---|---|---|---|
| TCKN | 0 | -/1.1 | -/1.1 | -/1.1 | -/1.1 |
| TCKN | 0.01 | -/1.4 | -/1.4 | -/1.4 | -/1.4 |
| TCKN | 0.05 | -/1.1 | -/1.1 | -/1.1 | -/1.1 |
| TCKN | 0.1 | 0/2.3 | 0/2.3 | 0/2.3 | 0/2.3 |
| TCKN | 0.3 | 0/0.4 | 0/0.4 | 0/0.4 | 0/0.4 |
| TCKN | 0.5 | 0/2.7 | 0/2.7 | 0/2.7 | 0/2.7 |
| TCKN | 0.9 | 0/2.0 | 0/2.0 | 0/2.0 | 0/2.0 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/1.1 | -/1.1 | -/1.1 | -/1.1 |
| DE_STEUER_ID | 0.01 | -/1.4 | -/1.4 | -/1.4 | -/1.4 |
| DE_STEUER_ID | 0.05 | -/1.1 | -/1.1 | -/1.1 | -/1.1 |
| DE_STEUER_ID | 0.1 | 0/2.0 | 0/2.0 | 0/2.0 | 0/2.0 |
| DE_STEUER_ID | 0.3 | 0/1.2 | 0/1.2 | 0/1.2 | 0/1.2 |
| DE_STEUER_ID | 0.5 | 0/2.7 | 0/2.7 | 0/2.7 | 0/2.7 |
| DE_STEUER_ID | 0.9 | 0/0.0 | 0/0.0 | 0/0.0 | 0/0.0 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/3.4 | -/3.4 | -/3.4 | -/3.4 |
| CREDIT_CARD | 0.01 | -/3.7 | -/3.7 | -/3.7 | -/3.7 |
| CREDIT_CARD | 0.05 | -/1.7 | -/1.7 | -/1.7 | -/1.7 |
| CREDIT_CARD | 0.1 | 0/1.3 | 0/1.3 | 0/1.3 | 0/1.3 |
| CREDIT_CARD | 0.3 | 0/3.6 | 0/3.6 | 0/3.6 | 0/3.6 |
| CREDIT_CARD | 0.5 | 0/4.0 | 0/4.0 | 0/4.0 | 0/4.0 |
| CREDIT_CARD | 0.9 | 0/2.0 | 0/2.0 | 0/2.0 | 0/2.0 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/3.7 | -/3.7 | -/3.7 | -/3.7 |
| ES_DNI | 0.01 | -/4.9 | -/4.9 | -/4.9 | -/4.9 |
| ES_DNI | 0.05 | -/5.4 | -/5.4 | -/5.4 | -/5.4 |
| ES_DNI | 0.1 | 0/2.7 | 0/2.7 | 0/2.7 | 0/2.7 |
| ES_DNI | 0.3 | 0/4.0 | 0/4.0 | 0/4.0 | 0/4.0 |
| ES_DNI | 0.5 | 0/4.7 | 0/4.7 | 0/4.7 | 0/4.7 |
| ES_DNI | 0.9 | 0/4.0 | 0/4.0 | 0/4.0 | 0/4.0 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |

### n_runs = 8  (en genis %95 GA yari-genisligi: +-12.6 puan)

| tur | valid_fraction | esik 0.1 | esik 0.2 | esik 0.3 | esik 0.5 |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.8 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 0.01 | -/1.2 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 0.05 | -/2.0 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 0.1 | 0/1.7 | 92/1.1 | 100/0.0 | 100/0.0 |
| TCKN | 0.3 | 0/2.7 | 0/2.0 | 88/2.0 | 100/0.0 |
| TCKN | 0.5 | 0/0.5 | 0/0.0 | 0/0.0 | 0/0.0 |
| TCKN | 0.9 | 0/2.0 | 0/2.0 | 0/2.0 | 0/2.0 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.8 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 0.01 | -/1.2 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 0.05 | -/2.0 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 0.1 | 0/0.9 | 100/0.0 | 100/0.0 | 100/0.0 |
| DE_STEUER_ID | 0.3 | 0/3.0 | 0/1.7 | 93/1.7 | 100/0.0 |
| DE_STEUER_ID | 0.5 | 0/0.0 | 0/0.0 | 0/0.0 | 0/0.0 |
| DE_STEUER_ID | 0.9 | 0/2.0 | 0/2.0 | 0/2.0 | 0/2.0 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/2.8 | -/1.5 | -/0.0 | -/0.0 |
| CREDIT_CARD | 0.01 | -/2.2 | -/0.5 | -/0.0 | -/0.0 |
| CREDIT_CARD | 0.05 | -/2.0 | -/0.0 | -/0.0 | -/0.0 |
| CREDIT_CARD | 0.1 | 0/2.3 | 84/2.3 | 100/0.0 | 100/0.0 |
| CREDIT_CARD | 0.3 | 0/3.3 | 0/3.3 | 80/3.3 | 100/0.0 |
| CREDIT_CARD | 0.5 | 0/5.0 | 0/5.0 | 0/5.0 | 0/5.0 |
| CREDIT_CARD | 0.9 | 0/4.0 | 0/4.0 | 0/4.0 | 0/4.0 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/4.0 | -/1.0 | -/0.0 | -/0.0 |
| ES_DNI | 0.01 | -/3.0 | -/0.5 | -/0.0 | -/0.0 |
| ES_DNI | 0.05 | -/7.0 | -/2.0 | -/0.0 | -/0.0 |
| ES_DNI | 0.1 | 0/3.7 | 76/3.7 | 98/0.6 | 100/0.0 |
| ES_DNI | 0.3 | 0/4.7 | 0/4.7 | 72/4.7 | 100/0.0 |
| ES_DNI | 0.5 | 0/5.0 | 0/5.0 | 0/5.0 | 0/5.0 |
| ES_DNI | 0.9 | 0/0.0 | 0/0.0 | 0/0.0 | 0/0.0 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |

### n_runs = 20  (en genis %95 GA yari-genisligi: +-13.8 puan)

| tur | valid_fraction | esik 0.1 | esik 0.2 | esik 0.3 | esik 0.5 |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 0.01 | -/0.6 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 0.05 | 86/0.7 | 100/0.0 | 100/0.0 | 100/0.0 |
| TCKN | 0.1 | 0/0.8 | 100/0.0 | 100/0.0 | 100/0.0 |
| TCKN | 0.3 | 0/1.9 | 0/1.9 | 0/1.9 | 100/0.0 |
| TCKN | 0.5 | 0/2.2 | 0/2.2 | 0/2.2 | 0/2.2 |
| TCKN | 0.9 | 0/1.0 | 0/1.0 | 0/1.0 | 0/1.0 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 0.01 | -/0.6 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 0.05 | 88/0.6 | 100/0.0 | 100/0.0 | 100/0.0 |
| DE_STEUER_ID | 0.1 | 0/0.1 | 100/0.0 | 100/0.0 | 100/0.0 |
| DE_STEUER_ID | 0.3 | 0/0.3 | 0/0.3 | 0/0.3 | 100/0.0 |
| DE_STEUER_ID | 0.5 | 0/0.4 | 0/0.2 | 0/0.2 | 0/0.2 |
| DE_STEUER_ID | 0.9 | 0/0.0 | 0/0.0 | 0/0.0 | 0/0.0 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.7 | -/0.0 | -/0.0 | -/0.0 |
| CREDIT_CARD | 0.01 | -/1.0 | -/0.0 | -/0.0 | -/0.0 |
| CREDIT_CARD | 0.05 | 64/2.2 | 100/0.0 | 100/0.0 | 100/0.0 |
| CREDIT_CARD | 0.1 | 0/2.9 | 92/1.0 | 100/0.0 | 100/0.0 |
| CREDIT_CARD | 0.3 | 0/2.1 | 0/2.1 | 0/2.1 | 100/0.0 |
| CREDIT_CARD | 0.5 | 0/4.8 | 0/4.8 | 0/4.8 | 0/4.8 |
| CREDIT_CARD | 0.9 | 0/2.0 | 0/2.0 | 0/2.0 | 0/2.0 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/1.9 | -/0.4 | -/0.0 | -/0.0 |
| ES_DNI | 0.01 | -/2.6 | -/0.5 | -/0.0 | -/0.0 |
| ES_DNI | 0.05 | 58/3.6 | 96/0.6 | 100/0.0 | 100/0.0 |
| ES_DNI | 0.1 | 0/4.4 | 82/2.2 | 100/0.0 | 100/0.0 |
| ES_DNI | 0.3 | 0/4.4 | 0/4.4 | 0/4.4 | 98/0.6 |
| ES_DNI | 0.5 | 0/2.6 | 0/2.6 | 0/2.6 | 0/2.6 |
| ES_DNI | 0.9 | 0/3.0 | 0/3.0 | 0/3.0 | 0/3.0 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |

### n_runs = 100  (en genis %95 GA yari-genisligi: +-13.3 puan)

| tur | valid_fraction | esik 0.1 | esik 0.2 | esik 0.3 | esik 0.5 |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| TCKN | 0.05 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| TCKN | 0.1 | 0/0.9 | 100/0.0 | 100/0.0 | 100/0.0 |
| TCKN | 0.3 | 0/1.1 | 0/1.1 | 0/1.1 | 100/0.0 |
| TCKN | 0.5 | 0/0.7 | 0/0.7 | 0/0.7 | 0/0.7 |
| TCKN | 0.9 | 0/1.8 | 0/1.8 | 0/1.8 | 0/1.8 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| DE_STEUER_ID | 0.05 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| DE_STEUER_ID | 0.1 | 0/0.3 | 100/0.0 | 100/0.0 | 100/0.0 |
| DE_STEUER_ID | 0.3 | 0/0.2 | 0/0.2 | 0/0.2 | 100/0.0 |
| DE_STEUER_ID | 0.5 | 0/0.2 | 0/0.2 | 0/0.2 | 0/0.2 |
| DE_STEUER_ID | 0.9 | 0/0.4 | 0/0.4 | 0/0.4 | 0/0.4 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| CREDIT_CARD | 0.01 | 98/0.2 | 100/0.0 | 100/0.0 | 100/0.0 |
| CREDIT_CARD | 0.05 | 84/1.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| CREDIT_CARD | 0.1 | 0/3.2 | 100/0.0 | 100/0.0 | 100/0.0 |
| CREDIT_CARD | 0.3 | 0/3.0 | 0/3.0 | 0/3.0 | 100/0.0 |
| CREDIT_CARD | 0.5 | 0/2.6 | 0/2.6 | 0/2.6 | 0/2.6 |
| CREDIT_CARD | 0.9 | 0/3.2 | 0/3.2 | 0/3.2 | 0/3.2 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| ES_DNI | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| ES_DNI | 0.05 | 66/2.1 | 100/0.0 | 100/0.0 | 100/0.0 |
| ES_DNI | 0.1 | 0/3.7 | 100/0.0 | 100/0.0 | 100/0.0 |
| ES_DNI | 0.3 | 0/3.6 | 0/3.6 | 0/3.6 | 100/0.0 |
| ES_DNI | 0.5 | 0/3.5 | 0/3.5 | 0/3.5 | 0/3.5 |
| ES_DNI | 0.9 | 0/4.4 | 0/4.4 | 0/4.4 | 0/4.4 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |

### n_runs = 1000  (en genis %95 GA yari-genisligi: +-3.9 puan)

| tur | valid_fraction | esik 0.1 | esik 0.2 | esik 0.3 | esik 0.5 |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| TCKN | 0.05 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| TCKN | 0.1 | 0/0.9 | 100/0.0 | 100/0.0 | 100/0.0 |
| TCKN | 0.3 | 0/0.9 | 0/0.9 | 0/0.9 | 100/0.0 |
| TCKN | 0.5 | 0/0.9 | 0/0.9 | 0/0.9 | 0/0.9 |
| TCKN | 0.9 | 0/1.0 | 0/1.0 | 0/1.0 | 0/1.0 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| DE_STEUER_ID | 0.05 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| DE_STEUER_ID | 0.1 | 0/0.3 | 100/0.0 | 100/0.0 | 100/0.0 |
| DE_STEUER_ID | 0.3 | 0/0.3 | 0/0.3 | 0/0.3 | 100/0.0 |
| DE_STEUER_ID | 0.5 | 0/0.4 | 0/0.4 | 0/0.4 | 0/0.4 |
| DE_STEUER_ID | 0.9 | 0/0.3 | 0/0.3 | 0/0.3 | 0/0.3 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| CREDIT_CARD | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| CREDIT_CARD | 0.05 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| CREDIT_CARD | 0.1 | 0/2.9 | 100/0.0 | 100/0.0 | 100/0.0 |
| CREDIT_CARD | 0.3 | 0/2.8 | 0/2.8 | 0/2.8 | 100/0.0 |
| CREDIT_CARD | 0.5 | 0/2.9 | 0/2.9 | 0/2.9 | 0/2.9 |
| CREDIT_CARD | 0.9 | 0/3.0 | 0/3.0 | 0/3.0 | 0/3.0 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| ES_DNI | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 100/0.0 |
| ES_DNI | 0.05 | 98/0.1 | 100/0.0 | 100/0.0 | 100/0.0 |
| ES_DNI | 0.1 | 0/4.1 | 100/0.0 | 100/0.0 | 100/0.0 |
| ES_DNI | 0.3 | 0/3.8 | 0/3.8 | 0/3.8 | 100/0.0 |
| ES_DNI | 0.5 | 0/3.7 | 0/3.7 | 0/3.7 | 0/3.7 |
| ES_DNI | 0.9 | 0/3.8 | 0/3.8 | 0/3.8 | 0/3.8 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |

### Ozet: esik basina ortalama FN% (4 tur ortalamasi) ve rastgele-only FP%

| esik | FN vf=.01 | FN vf=.05 | FN vf=.1 | FN vf=.3 | FN vf=.5 | FN vf=.9 | FP vf=0 (n>=8) | FP vf=0 (n<8, kural kapali) |
|---|---|---|---|---|---|---|---|---|
| 0.1 | 100 | 87 | 0 | 0 | 0 | 0 | 0.68 | 2.01 |
| 0.2 | 100 | 100 | 98 | 0 | 0 | 0 | 0.18 | 2.01 |
| 0.3 | 100 | 100 | 100 | 0 | 0 | 0 | 0.00 | 2.01 |
| 0.5 | 100 | 100 | 100 | 100 | 0 | 0 | 0.00 | 2.01 |

Veriden okunan (n_runs 20/100/1000, 4 tur ortalamasi): her esik icin FN > %50 olan en yuksek valid_fraction ve rastgele-only FP (n>=8):

- esik 0.1: FN>%50 en yuksek vf = 0.05; rastgele-only FP (kural acik) %0.68
- esik 0.2: FN>%50 en yuksek vf = 0.1; rastgele-only FP (kural acik) %0.18
- esik 0.3: FN>%50 en yuksek vf = 0.1; rastgele-only FP (kural acik) %0.00
- esik 0.5: FN>%50 en yuksek vf = 0.3; rastgele-only FP (kural acik) %0.00

### SPEC senaryosu: 'gercek kimlik sutunu + iki rastgele sutun' (n_runs=99, valid_fraction=1/3)

| tur | FN% esik 0.1 | FN% esik 0.2 | FN% esik 0.3 | FN% esik 0.5 |
|---|---|---|---|---|
| TCKN | 0 | 0 | 0 | 100 |
| DE_STEUER_ID | 0 | 0 | 0 | 100 |
| CREDIT_CARD | 0 | 0 | 0 | 100 |
| ES_DNI | 0 | 0 | 0 | 100 |

Kucuk-n ('n_runs < 8') icin yukaridaki n_runs=3 ve 7 tablolari: kural kapali, FN 0 ve FP = kendiliginden gecme tabani olmali.

## D3'. Yogunluk kuralinin dort varyanti x iki yaprak tanimi — baglam kelimesi YOK

Veri: **dense** = `gen.dense_leaf` (tek sutun, `id,value` basligi); **mixed** = `gen.mixed_column(..., with_other_columns=True)` (basliksiz CSV/SQL; tutar + tarih + siparis-no sutunlari). Tur: TCKN, DE_STEUER_ID, CREDIT_CARD, ES_DNI, ES_NIE; n_runs in (8, 20, 100, 1000) (+ n<8: (1, 3, 7)); valid_fraction in (0, 0.01, 0.02, 0.05, 0.1, 0.3, 1.0); her hucre 50 seed, ayni leaf dort kurala da verilir (eslesmis karsilastirma). `ref.detect(text, density_rule=...)`, `density_min_runs=8`, fixed30 esigi 0.30. Kurallar: fixed30 (SPEC §3.7: gecen orani < %30 ise baglam); excess (sec: gecen >= 2 ve oran > 3 x p); binom (detect: binom ust kuyrugu < 0.001); always (yogunluk kurali yok; taban). `p` = `ref.P_RAND` (D1 olcumunden sabit tablo).

**FN** = gecerli kimlik satirlarindan tam span ile maskelenmeyenlerin orani; **FP** = ayni leaf'te gecerli olmayan (rastgele) kimlik satirlarina dusen yanlis maske sayisi / rastgele satir sayisi (`mixed`'de tutar/tarih/siparis-no sutunlarindaki yanlis maskeler de dahil; rastgele sayinin kendiliginden checksum'u gecmesi dahil: `always` kuralinin tabani). `-` = o hucrede payda yok (or. n=20, vf=.01 -> 0 gecerli satir). Hucre: `FN%/FP%`.

Kendi tablomuz D1 ile tutarli mi (`ref.P_RAND` vs bu kosunun D1 olcumu):

| tur | ref.P_RAND % | D1 olcumu % (bu kosu) | fark (puan) |
|---|---|---|---|
| TCKN | 0.909 | 0.909 | +0.000 |
| DE_STEUER_ID | 0.297 | 0.297 | -0.001 |
| CREDIT_CARD | 2.903 | 2.903 | +0.000 |
| ES_DNI | 3.851 | 3.851 | +0.000 |
| ES_NIE | 3.886 | 3.886 | -0.001 |

**TR_VKN (artik baglam sartli; yogunluk kuralina girmez)**: baglamsiz 100 VKN'lik tamamen gecerli sutun (n=100, vf=1.0), maskelenen gecerli VKN orani: fixed30 %0.0 (0/5000); excess %0.0 (0/5000); binom %0.0 (0/5000); always %0.0 (0/5000) (beklenen 0: VKN tasarim geregi baglam ister; D5 baglamli recall'u olcer).

### Yaprak: dense

#### dense, n_runs = 8  (en genis %95 GA yari-genisligi: +-12.6 puan)

| tur | valid_fraction | fixed30 | excess | binom | always |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.8 |
| TCKN | 0.01 | -/0.0 | -/0.0 | -/0.0 | -/1.2 |
| TCKN | 0.02 | -/0.0 | -/0.0 | -/0.0 | -/0.8 |
| TCKN | 0.05 | -/0.0 | -/0.0 | -/0.0 | -/2.0 |
| TCKN | 0.1 | 100/0.0 | 92/1.1 | 100/0.0 | 0/1.7 |
| TCKN | 0.3 | 88/2.0 | 0/2.0 | 88/2.0 | 0/2.7 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.8 |
| DE_STEUER_ID | 0.01 | -/0.0 | -/0.0 | -/0.0 | -/1.2 |
| DE_STEUER_ID | 0.02 | -/0.0 | -/0.0 | -/0.0 | -/0.8 |
| DE_STEUER_ID | 0.05 | -/0.0 | -/0.0 | -/0.0 | -/2.0 |
| DE_STEUER_ID | 0.1 | 100/0.0 | 100/0.0 | 100/0.0 | 0/0.9 |
| DE_STEUER_ID | 0.3 | 93/1.7 | 0/1.7 | 0/1.7 | 0/3.0 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.0 | -/1.5 | -/0.0 | -/2.8 |
| CREDIT_CARD | 0.01 | -/0.0 | -/0.5 | -/0.0 | -/2.2 |
| CREDIT_CARD | 0.02 | -/0.8 | -/1.2 | -/0.0 | -/3.0 |
| CREDIT_CARD | 0.05 | -/0.0 | -/0.0 | -/0.0 | -/2.0 |
| CREDIT_CARD | 0.1 | 100/0.0 | 84/2.3 | 100/0.0 | 0/2.3 |
| CREDIT_CARD | 0.3 | 80/3.3 | 0/3.3 | 100/0.0 | 0/3.3 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/0.0 | -/1.0 | -/0.0 | -/4.0 |
| ES_DNI | 0.01 | -/0.0 | -/0.5 | -/0.0 | -/3.0 |
| ES_DNI | 0.02 | -/0.0 | -/1.0 | -/0.0 | -/3.0 |
| ES_DNI | 0.05 | -/0.0 | -/2.0 | -/0.0 | -/7.0 |
| ES_DNI | 0.1 | 98/0.6 | 76/3.7 | 100/0.0 | 0/3.7 |
| ES_DNI | 0.3 | 72/4.7 | 0/4.7 | 100/0.0 | 0/4.7 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 0 | -/0.0 | -/0.5 | -/0.0 | -/3.8 |
| ES_NIE | 0.01 | -/0.0 | -/0.0 | -/0.0 | -/3.2 |
| ES_NIE | 0.02 | -/0.0 | -/1.0 | -/0.0 | -/3.5 |
| ES_NIE | 0.05 | -/1.5 | -/2.0 | -/0.0 | -/6.2 |
| ES_NIE | 0.1 | 100/0.0 | 82/2.6 | 100/0.0 | 0/2.6 |
| ES_NIE | 0.3 | 76/4.7 | 0/4.7 | 96/1.3 | 0/4.7 |
| ES_NIE | 1.0 | 0/- | 0/- | 0/- | 0/- |

#### dense, n_runs = 20  (en genis %95 GA yari-genisligi: +-14.0 puan)

| tur | valid_fraction | fixed30 | excess | binom | always |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.0 | -/0.0 | -/1.2 |
| TCKN | 0.01 | -/0.0 | -/0.6 | -/0.0 | -/1.3 |
| TCKN | 0.02 | -/0.0 | -/0.6 | -/0.0 | -/1.6 |
| TCKN | 0.05 | 100/0.0 | 86/0.7 | 100/0.0 | 0/1.1 |
| TCKN | 0.1 | 100/0.0 | 0/0.8 | 86/0.8 | 0/1.2 |
| TCKN | 0.3 | 0/1.9 | 0/1.9 | 0/1.9 | 0/1.9 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.0 | -/0.0 | -/1.2 |
| DE_STEUER_ID | 0.01 | -/0.0 | -/0.6 | -/0.0 | -/1.3 |
| DE_STEUER_ID | 0.02 | -/0.0 | -/0.6 | -/0.0 | -/1.6 |
| DE_STEUER_ID | 0.05 | 100/0.0 | 88/0.6 | 100/0.0 | 0/1.1 |
| DE_STEUER_ID | 0.1 | 100/0.0 | 0/0.1 | 98/0.1 | 0/1.0 |
| DE_STEUER_ID | 0.3 | 0/0.3 | 0/0.3 | 0/0.3 | 0/0.6 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.0 | -/0.7 | -/0.0 | -/2.2 |
| CREDIT_CARD | 0.01 | -/0.0 | -/1.0 | -/0.0 | -/2.9 |
| CREDIT_CARD | 0.02 | -/0.0 | -/0.8 | -/0.0 | -/3.1 |
| CREDIT_CARD | 0.05 | 100/0.0 | 64/2.2 | 100/0.0 | 0/2.2 |
| CREDIT_CARD | 0.1 | 100/0.0 | 0/2.9 | 98/0.3 | 0/2.9 |
| CREDIT_CARD | 0.3 | 0/2.1 | 0/2.1 | 0/2.1 | 0/2.1 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/0.0 | -/0.7 | -/0.0 | -/3.4 |
| ES_DNI | 0.01 | -/0.0 | -/2.0 | -/0.5 | -/4.7 |
| ES_DNI | 0.02 | -/0.0 | -/0.3 | -/0.0 | -/3.1 |
| ES_DNI | 0.05 | 100/0.0 | 78/2.5 | 100/0.0 | 0/3.6 |
| ES_DNI | 0.1 | 100/0.0 | 42/4.4 | 96/0.7 | 0/4.4 |
| ES_DNI | 0.3 | 0/4.4 | 0/4.4 | 0/4.4 | 0/4.4 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 0 | -/0.0 | -/1.5 | -/0.0 | -/3.8 |
| ES_NIE | 0.01 | -/0.0 | -/0.6 | -/0.0 | -/4.2 |
| ES_NIE | 0.02 | -/0.0 | -/0.6 | -/0.0 | -/3.8 |
| ES_NIE | 0.05 | 100/0.0 | 82/2.2 | 98/0.4 | 0/4.4 |
| ES_NIE | 0.1 | 100/0.0 | 50/3.1 | 100/0.0 | 0/3.1 |
| ES_NIE | 0.3 | 0/5.1 | 0/5.1 | 0/5.1 | 0/5.1 |
| ES_NIE | 1.0 | 0/- | 0/- | 0/- | 0/- |

#### dense, n_runs = 100  (en genis %95 GA yari-genisligi: +-13.9 puan)

| tur | valid_fraction | fixed30 | excess | binom | always |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.3 | -/0.0 | -/1.2 |
| TCKN | 0.01 | 100/0.0 | 72/0.7 | 98/0.1 | 0/1.2 |
| TCKN | 0.02 | 100/0.0 | 44/0.9 | 98/0.1 | 0/1.2 |
| TCKN | 0.05 | 100/0.0 | 0/0.8 | 44/0.8 | 0/1.1 |
| TCKN | 0.1 | 100/0.0 | 0/1.0 | 0/0.9 | 0/1.3 |
| TCKN | 0.3 | 0/1.1 | 0/1.2 | 0/1.1 | 0/1.4 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.3 | -/0.0 | -/1.2 |
| DE_STEUER_ID | 0.01 | 100/0.0 | 62/0.7 | 100/0.0 | 0/1.4 |
| DE_STEUER_ID | 0.02 | 100/0.0 | 0/0.4 | 94/0.1 | 0/1.2 |
| DE_STEUER_ID | 0.05 | 100/0.0 | 0/0.3 | 0/0.3 | 0/1.1 |
| DE_STEUER_ID | 0.1 | 100/0.0 | 0/0.8 | 0/0.3 | 0/1.2 |
| DE_STEUER_ID | 0.3 | 0/0.2 | 0/0.5 | 0/0.2 | 0/1.3 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.0 | -/0.0 | -/0.0 | -/3.1 |
| CREDIT_CARD | 0.01 | 100/0.0 | 96/0.3 | 98/0.2 | 0/2.8 |
| CREDIT_CARD | 0.02 | 100/0.0 | 100/0.0 | 100/0.0 | 0/2.9 |
| CREDIT_CARD | 0.05 | 100/0.0 | 72/1.5 | 84/1.0 | 0/3.0 |
| CREDIT_CARD | 0.1 | 100/0.0 | 0/3.2 | 0/3.2 | 0/3.2 |
| CREDIT_CARD | 0.3 | 0/3.0 | 0/3.0 | 0/3.0 | 0/3.0 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/0.0 | -/0.0 | -/0.0 | -/3.9 |
| ES_DNI | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 0/3.7 |
| ES_DNI | 0.02 | 100/0.0 | 100/0.0 | 100/0.0 | 0/4.1 |
| ES_DNI | 0.05 | 100/0.0 | 92/0.7 | 92/0.7 | 0/4.0 |
| ES_DNI | 0.1 | 100/0.0 | 16/3.6 | 16/3.6 | 0/3.7 |
| ES_DNI | 0.3 | 0/3.6 | 0/3.6 | 0/3.6 | 0/3.6 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 0 | -/0.0 | -/0.0 | -/0.0 | -/4.0 |
| ES_NIE | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 0/4.0 |
| ES_NIE | 0.02 | 100/0.0 | 98/0.2 | 98/0.2 | 0/3.6 |
| ES_NIE | 0.05 | 100/0.0 | 94/0.5 | 94/0.5 | 0/3.7 |
| ES_NIE | 0.1 | 100/0.0 | 18/3.7 | 18/3.7 | 0/3.9 |
| ES_NIE | 0.3 | 0/3.3 | 0/3.3 | 0/3.3 | 0/3.3 |
| ES_NIE | 1.0 | 0/- | 0/- | 0/- | 0/- |

#### dense, n_runs = 1000  (en genis %95 GA yari-genisligi: +-14.0 puan)

| tur | valid_fraction | fixed30 | excess | binom | always |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.0 | -/0.0 | -/1.2 |
| TCKN | 0.01 | 100/0.0 | 100/0.0 | 74/0.3 | 0/1.2 |
| TCKN | 0.02 | 100/0.0 | 42/0.6 | 0/0.9 | 0/1.2 |
| TCKN | 0.05 | 100/0.0 | 0/0.9 | 0/0.9 | 0/1.1 |
| TCKN | 0.1 | 100/0.0 | 0/0.9 | 0/0.9 | 0/1.2 |
| TCKN | 0.3 | 0/0.9 | 0/1.0 | 0/0.9 | 0/1.3 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.0 | -/0.0 | -/1.2 |
| DE_STEUER_ID | 0.01 | 100/0.0 | 0/0.3 | 6/0.3 | 0/1.2 |
| DE_STEUER_ID | 0.02 | 100/0.0 | 0/0.3 | 0/0.3 | 0/1.2 |
| DE_STEUER_ID | 0.05 | 100/0.0 | 0/0.3 | 0/0.3 | 0/1.3 |
| DE_STEUER_ID | 0.1 | 100/0.0 | 0/0.3 | 0/0.3 | 0/1.2 |
| DE_STEUER_ID | 0.3 | 0/0.3 | 0/0.3 | 0/0.3 | 0/1.2 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.0 | -/0.0 | -/0.0 | -/2.9 |
| CREDIT_CARD | 0.01 | 100/0.0 | 100/0.0 | 98/0.1 | 0/2.8 |
| CREDIT_CARD | 0.02 | 100/0.0 | 100/0.0 | 40/1.9 | 0/2.9 |
| CREDIT_CARD | 0.05 | 100/0.0 | 98/0.1 | 0/2.9 | 0/2.9 |
| CREDIT_CARD | 0.1 | 100/0.0 | 0/2.9 | 0/2.9 | 0/2.9 |
| CREDIT_CARD | 0.3 | 0/2.8 | 0/2.8 | 0/2.8 | 0/2.8 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/0.0 | -/0.0 | -/0.0 | -/3.7 |
| ES_DNI | 0.01 | 100/0.0 | 100/0.0 | 98/0.1 | 0/3.8 |
| ES_DNI | 0.02 | 100/0.0 | 100/0.0 | 64/1.6 | 0/3.8 |
| ES_DNI | 0.05 | 100/0.0 | 100/0.0 | 0/3.9 | 0/3.9 |
| ES_DNI | 0.1 | 100/0.0 | 0/4.1 | 0/4.1 | 0/4.1 |
| ES_DNI | 0.3 | 0/3.8 | 0/3.8 | 0/3.8 | 0/3.8 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 0 | -/0.0 | -/0.0 | -/0.0 | -/3.7 |
| ES_NIE | 0.01 | 100/0.0 | 100/0.0 | 98/0.1 | 0/3.9 |
| ES_NIE | 0.02 | 100/0.0 | 100/0.0 | 54/2.0 | 0/3.9 |
| ES_NIE | 0.05 | 100/0.0 | 100/0.0 | 0/3.9 | 0/3.9 |
| ES_NIE | 0.1 | 100/0.0 | 0/3.8 | 0/3.8 | 0/3.8 |
| ES_NIE | 0.3 | 0/4.0 | 0/4.0 | 0/4.0 | 0/4.0 |
| ES_NIE | 1.0 | 0/- | 0/- | 0/- | 0/- |

#### dense, n_runs < 8 (kural hic devreye girmez: dort kural ayni olmali)

| tur | n_runs | valid_fraction | fixed30 | excess | binom | always |
|---|---|---|---|---|---|---|
| TCKN | 1 | 0 | -/2.0 | -/2.0 | -/2.0 | -/2.0 |
| TCKN | 1 | 0.3 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 1 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| TCKN | 3 | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 3 | 0.3 | 0/0.0 | 0/0.0 | 0/0.0 | 0/0.0 |
| TCKN | 3 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| TCKN | 7 | 0 | -/1.1 | -/1.1 | -/1.1 | -/1.1 |
| TCKN | 7 | 0.3 | 0/0.4 | 0/0.4 | 0/0.4 | 0/0.4 |
| TCKN | 7 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 1 | 0 | -/2.0 | -/2.0 | -/2.0 | -/2.0 |
| DE_STEUER_ID | 1 | 0.3 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 1 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 3 | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 3 | 0.3 | 0/0.0 | 0/0.0 | 0/0.0 | 0/0.0 |
| DE_STEUER_ID | 3 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 7 | 0 | -/1.1 | -/1.1 | -/1.1 | -/1.1 |
| DE_STEUER_ID | 7 | 0.3 | 0/1.2 | 0/1.2 | 0/1.2 | 0/1.2 |
| DE_STEUER_ID | 7 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 1 | 0 | -/4.0 | -/4.0 | -/4.0 | -/4.0 |
| CREDIT_CARD | 1 | 0.3 | -/2.0 | -/2.0 | -/2.0 | -/2.0 |
| CREDIT_CARD | 1 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 3 | 0 | -/2.0 | -/2.0 | -/2.0 | -/2.0 |
| CREDIT_CARD | 3 | 0.3 | 0/3.0 | 0/3.0 | 0/3.0 | 0/3.0 |
| CREDIT_CARD | 3 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 7 | 0 | -/3.4 | -/3.4 | -/3.4 | -/3.4 |
| CREDIT_CARD | 7 | 0.3 | 0/3.6 | 0/3.6 | 0/3.6 | 0/3.6 |
| CREDIT_CARD | 7 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 1 | 0 | -/6.0 | -/6.0 | -/6.0 | -/6.0 |
| ES_DNI | 1 | 0.3 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| ES_DNI | 1 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 3 | 0 | -/4.7 | -/4.7 | -/4.7 | -/4.7 |
| ES_DNI | 3 | 0.3 | 0/3.0 | 0/3.0 | 0/3.0 | 0/3.0 |
| ES_DNI | 3 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 7 | 0 | -/3.7 | -/3.7 | -/3.7 | -/3.7 |
| ES_DNI | 7 | 0.3 | 0/4.0 | 0/4.0 | 0/4.0 | 0/4.0 |
| ES_DNI | 7 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 1 | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| ES_NIE | 1 | 0.3 | -/4.0 | -/4.0 | -/4.0 | -/4.0 |
| ES_NIE | 1 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 3 | 0 | -/4.0 | -/4.0 | -/4.0 | -/4.0 |
| ES_NIE | 3 | 0.3 | 0/10.0 | 0/10.0 | 0/10.0 | 0/10.0 |
| ES_NIE | 3 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 7 | 0 | -/3.7 | -/3.7 | -/3.7 | -/3.7 |
| ES_NIE | 7 | 0.3 | 0/2.8 | 0/2.8 | 0/2.8 | 0/2.8 |
| ES_NIE | 7 | 1.0 | 0/- | 0/- | 0/- | 0/- |

### Ozet (dense): kural basina ortalama FN% — gercek oran <= %10 sutunlarda ve ustunde (n in 20/100/1000, 5 tur ortalamasi)

| kural | FN vf=.01 | FN vf=.02 | FN vf=.05 | FN vf=.1 | FN vf=.3 | FN vf=1.0 | FN ort. (vf<=.1) | FN n=100 vf=.05 |
|---|---|---|---|---|---|---|---|---|
| fixed30 | 100 | 100 | 100 | 100 | 0 | 0 | 100.0 | 100.0 |
| excess | 83 | 68 | 64 | 8 | 0 | 0 | 51.9 | 51.6 |
| binom | 87 | 65 | 54 | 34 | 0 | 0 | 56.8 | 62.8 |
| always | 0 | 0 | 0 | 0 | 0 | 0 | 0.0 | 0.0 |

### Ozet (dense): rastgele-only (vf=0) FP% — tur basina, n>=8 ortalamasi; son sutunlar n=8 ve n=1000 ve n<8 (kural kapali)

| kural | TCKN | DE_STEUER_ID | CREDIT_CARD | ES_DNI | ES_NIE | ort. (n>=8) | n=8 | n=1000 | n<8 |
|---|---|---|---|---|---|---|---|---|---|
| fixed30 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 | 0.00 | 0.000 | 2.52 |
| excess | 0.08 | 0.08 | 0.55 | 0.43 | 0.50 | 0.329 | 0.60 | 0.000 | 2.52 |
| binom | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 | 0.00 | 0.000 | 2.52 |
| always | 1.08 | 1.08 | 2.73 | 3.75 | 3.81 | 2.490 | 2.40 | 2.548 | 2.52 |

FP% (rastgele satirlar) gercek oran arttikca (dense, n>=8 ortalamasi):

| kural | vf=.01 | vf=.05 | vf=.1 | vf=.3 | vf=1.0 |
|---|---|---|---|---|---|
| fixed30 | 0.00 | 0.07 | 0.03 | 2.65 | - |
| excess | 0.39 | 0.87 | 2.27 | 2.68 | - |
| binom | 0.09 | 0.78 | 1.28 | 2.09 | - |
| always | 2.57 | 2.88 | 2.52 | 2.90 | - |

### Yaprak: mixed

#### mixed, n_runs = 8  (en genis %95 GA yari-genisligi: +-12.3 puan)

| tur | valid_fraction | fixed30 | excess | binom | always |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.5 | -/0.0 | -/1.0 |
| TCKN | 0.01 | -/0.0 | -/0.0 | -/0.0 | -/1.8 |
| TCKN | 0.02 | -/0.0 | -/0.0 | -/0.0 | -/1.0 |
| TCKN | 0.05 | -/0.0 | -/0.0 | -/0.0 | -/1.0 |
| TCKN | 0.1 | 100/0.0 | 92/1.1 | 100/0.0 | 0/1.7 |
| TCKN | 0.3 | 100/0.0 | 0/0.7 | 96/0.7 | 0/1.3 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.5 | -/0.0 | -/1.0 |
| DE_STEUER_ID | 0.01 | -/0.0 | -/0.0 | -/0.0 | -/1.8 |
| DE_STEUER_ID | 0.02 | -/0.0 | -/0.0 | -/0.0 | -/1.0 |
| DE_STEUER_ID | 0.05 | -/0.0 | -/0.0 | -/0.0 | -/1.0 |
| DE_STEUER_ID | 0.1 | 100/0.0 | 96/0.6 | 96/0.6 | 0/1.4 |
| DE_STEUER_ID | 0.3 | 100/0.0 | 0/1.0 | 0/0.3 | 0/2.7 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.5 | -/2.0 | -/0.5 | -/4.5 |
| CREDIT_CARD | 0.01 | -/0.0 | -/1.0 | -/0.0 | -/4.5 |
| CREDIT_CARD | 0.02 | -/0.5 | -/0.5 | -/0.5 | -/2.8 |
| CREDIT_CARD | 0.05 | -/0.2 | -/1.2 | -/0.2 | -/4.0 |
| CREDIT_CARD | 0.1 | 96/1.1 | 88/2.3 | 100/0.0 | 0/2.3 |
| CREDIT_CARD | 0.3 | 80/4.7 | 0/4.7 | 98/1.7 | 0/4.7 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/0.8 | -/1.2 | -/0.0 | -/3.8 |
| ES_DNI | 0.01 | -/0.5 | -/0.5 | -/0.5 | -/3.2 |
| ES_DNI | 0.02 | -/0.8 | -/1.2 | -/0.8 | -/4.5 |
| ES_DNI | 0.05 | -/0.0 | -/1.0 | -/0.0 | -/5.8 |
| ES_DNI | 0.1 | 98/2.0 | 74/5.4 | 100/1.4 | 0/5.4 |
| ES_DNI | 0.3 | 82/3.3 | 0/3.3 | 100/0.3 | 0/3.3 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 0 | -/0.5 | -/1.5 | -/0.5 | -/4.2 |
| ES_NIE | 0.01 | -/1.0 | -/2.5 | -/0.2 | -/5.0 |
| ES_NIE | 0.02 | -/0.5 | -/2.5 | -/0.5 | -/5.5 |
| ES_NIE | 0.05 | -/0.2 | -/1.8 | -/0.2 | -/4.2 |
| ES_NIE | 0.1 | 96/2.0 | 76/4.9 | 100/0.9 | 0/4.9 |
| ES_NIE | 0.3 | 86/3.7 | 0/3.7 | 96/2.0 | 0/3.7 |
| ES_NIE | 1.0 | 0/- | 0/- | 0/- | 0/- |

#### mixed, n_runs = 20  (en genis %95 GA yari-genisligi: +-14.0 puan)

| tur | valid_fraction | fixed30 | excess | binom | always |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.0 | -/0.0 | -/1.1 |
| TCKN | 0.01 | -/0.0 | -/0.0 | -/0.0 | -/0.8 |
| TCKN | 0.02 | -/0.0 | -/0.0 | -/0.0 | -/1.3 |
| TCKN | 0.05 | 100/0.0 | 86/0.7 | 100/0.0 | 0/1.5 |
| TCKN | 0.1 | 100/0.0 | 0/1.1 | 96/0.4 | 0/1.4 |
| TCKN | 0.3 | 100/0.0 | 0/0.9 | 0/0.9 | 0/0.9 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.0 | -/0.0 | -/1.1 |
| DE_STEUER_ID | 0.01 | -/0.0 | -/0.0 | -/0.0 | -/0.8 |
| DE_STEUER_ID | 0.02 | -/0.0 | -/0.0 | -/0.0 | -/1.3 |
| DE_STEUER_ID | 0.05 | 100/0.0 | 90/0.7 | 100/0.0 | 0/1.6 |
| DE_STEUER_ID | 0.1 | 100/0.0 | 0/0.8 | 94/0.4 | 0/1.3 |
| DE_STEUER_ID | 0.3 | 98/0.1 | 0/0.3 | 0/0.1 | 0/1.0 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.2 | -/1.4 | -/0.2 | -/3.2 |
| CREDIT_CARD | 0.01 | -/0.5 | -/1.6 | -/0.5 | -/3.0 |
| CREDIT_CARD | 0.02 | -/0.2 | -/1.6 | -/0.2 | -/3.3 |
| CREDIT_CARD | 0.05 | 100/0.1 | 58/2.5 | 100/0.1 | 0/2.6 |
| CREDIT_CARD | 0.1 | 100/0.3 | 0/2.8 | 100/0.3 | 0/2.9 |
| CREDIT_CARD | 0.3 | 0/4.1 | 0/4.1 | 0/4.1 | 0/4.3 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/0.1 | -/0.1 | -/0.1 | -/3.0 |
| ES_DNI | 0.01 | -/0.4 | -/0.8 | -/0.4 | -/4.4 |
| ES_DNI | 0.02 | -/0.3 | -/0.9 | -/0.3 | -/3.9 |
| ES_DNI | 0.05 | 100/0.0 | 82/2.4 | 98/0.4 | 0/4.5 |
| ES_DNI | 0.1 | 100/0.1 | 40/4.7 | 100/0.1 | 0/4.8 |
| ES_DNI | 0.3 | 0/3.6 | 0/3.6 | 0/3.6 | 0/3.7 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 0 | -/0.3 | -/0.6 | -/0.3 | -/3.5 |
| ES_NIE | 0.01 | -/0.0 | -/0.0 | -/0.0 | -/3.1 |
| ES_NIE | 0.02 | -/0.3 | -/1.2 | -/0.3 | -/4.2 |
| ES_NIE | 0.05 | 100/0.5 | 84/2.3 | 100/0.5 | 0/4.0 |
| ES_NIE | 0.1 | 100/0.3 | 46/4.0 | 98/0.7 | 0/4.3 |
| ES_NIE | 0.3 | 0/4.4 | 0/4.4 | 0/4.4 | 0/4.6 |
| ES_NIE | 1.0 | 0/- | 0/- | 0/- | 0/- |

#### mixed, n_runs = 100  (en genis %95 GA yari-genisligi: +-14.0 puan)

| tur | valid_fraction | fixed30 | excess | binom | always |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.4 | -/0.0 | -/1.5 |
| TCKN | 0.01 | 100/0.0 | 88/0.5 | 98/0.1 | 0/1.7 |
| TCKN | 0.02 | 100/0.0 | 66/1.1 | 98/0.1 | 0/1.6 |
| TCKN | 0.05 | 100/0.0 | 0/1.5 | 50/1.0 | 0/1.7 |
| TCKN | 0.1 | 100/0.0 | 0/1.3 | 0/1.2 | 0/1.5 |
| TCKN | 0.3 | 100/0.0 | 0/1.2 | 0/1.1 | 0/1.5 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.4 | -/0.0 | -/1.5 |
| DE_STEUER_ID | 0.01 | 100/0.0 | 72/0.4 | 98/0.1 | 0/1.6 |
| DE_STEUER_ID | 0.02 | 100/0.0 | 0/0.6 | 94/0.1 | 0/1.6 |
| DE_STEUER_ID | 0.05 | 100/0.0 | 0/0.6 | 0/0.4 | 0/1.7 |
| DE_STEUER_ID | 0.1 | 100/0.0 | 0/0.5 | 0/0.5 | 0/1.4 |
| DE_STEUER_ID | 0.3 | 100/0.0 | 0/0.7 | 0/0.6 | 0/1.9 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.0 | -/0.0 | -/0.0 | -/3.4 |
| CREDIT_CARD | 0.01 | 100/0.0 | 98/0.2 | 100/0.0 | 0/3.0 |
| CREDIT_CARD | 0.02 | 100/0.0 | 98/0.3 | 98/0.2 | 0/2.9 |
| CREDIT_CARD | 0.05 | 100/0.0 | 72/1.6 | 82/1.1 | 0/3.1 |
| CREDIT_CARD | 0.1 | 100/0.0 | 0/3.4 | 0/3.3 | 0/3.8 |
| CREDIT_CARD | 0.3 | 0/2.3 | 0/2.4 | 0/2.3 | 0/3.0 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/0.0 | -/0.0 | -/0.0 | -/4.2 |
| ES_DNI | 0.01 | 100/0.0 | 98/0.2 | 98/0.2 | 0/4.2 |
| ES_DNI | 0.02 | 100/0.0 | 100/0.1 | 100/0.0 | 0/4.1 |
| ES_DNI | 0.05 | 100/0.0 | 94/0.6 | 94/0.5 | 0/4.0 |
| ES_DNI | 0.1 | 100/0.0 | 10/3.9 | 10/3.9 | 0/4.4 |
| ES_DNI | 0.3 | 0/3.8 | 0/3.9 | 0/3.8 | 0/4.2 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 0 | -/0.0 | -/0.0 | -/0.0 | -/4.1 |
| ES_NIE | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 0/4.0 |
| ES_NIE | 0.02 | 100/0.0 | 100/0.1 | 100/0.0 | 0/4.5 |
| ES_NIE | 0.05 | 100/0.0 | 94/0.5 | 94/0.4 | 0/4.5 |
| ES_NIE | 0.1 | 100/0.0 | 14/3.7 | 14/3.6 | 0/4.0 |
| ES_NIE | 0.3 | 0/3.9 | 0/3.9 | 0/3.9 | 0/4.3 |
| ES_NIE | 1.0 | 0/- | 0/- | 0/- | 0/- |

#### mixed, n_runs = 1000  (en genis %95 GA yari-genisligi: +-13.8 puan)

| tur | valid_fraction | fixed30 | excess | binom | always |
|---|---|---|---|---|---|
| TCKN | 0 | -/0.0 | -/0.0 | -/0.0 | -/1.7 |
| TCKN | 0.01 | 100/0.0 | 100/0.0 | 76/0.4 | 0/1.6 |
| TCKN | 0.02 | 100/0.0 | 68/0.5 | 0/1.2 | 0/1.6 |
| TCKN | 0.05 | 100/0.0 | 0/1.1 | 0/1.1 | 0/1.6 |
| TCKN | 0.1 | 100/0.0 | 0/1.1 | 0/1.1 | 0/1.6 |
| TCKN | 0.3 | 100/0.0 | 0/1.2 | 0/1.2 | 0/1.7 |
| TCKN | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 0 | -/0.0 | -/0.0 | -/0.0 | -/1.7 |
| DE_STEUER_ID | 0.01 | 100/0.0 | 2/0.5 | 4/0.5 | 0/1.6 |
| DE_STEUER_ID | 0.02 | 100/0.0 | 0/0.4 | 0/0.4 | 0/1.6 |
| DE_STEUER_ID | 0.05 | 100/0.0 | 0/0.4 | 0/0.4 | 0/1.5 |
| DE_STEUER_ID | 0.1 | 100/0.0 | 0/0.4 | 0/0.4 | 0/1.5 |
| DE_STEUER_ID | 0.3 | 100/0.0 | 0/0.4 | 0/0.4 | 0/1.6 |
| DE_STEUER_ID | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 0 | -/0.0 | -/0.0 | -/0.0 | -/3.1 |
| CREDIT_CARD | 0.01 | 100/0.0 | 100/0.0 | 100/0.0 | 0/3.2 |
| CREDIT_CARD | 0.02 | 100/0.0 | 100/0.0 | 42/1.9 | 0/3.2 |
| CREDIT_CARD | 0.05 | 100/0.0 | 100/0.0 | 0/2.8 | 0/3.1 |
| CREDIT_CARD | 0.1 | 100/0.0 | 0/3.2 | 0/3.2 | 0/3.5 |
| CREDIT_CARD | 0.3 | 0/3.0 | 0/3.0 | 0/3.0 | 0/3.4 |
| CREDIT_CARD | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 0 | -/0.0 | -/0.0 | -/0.0 | -/4.3 |
| ES_DNI | 0.01 | 100/0.0 | 100/0.0 | 98/0.1 | 0/4.0 |
| ES_DNI | 0.02 | 100/0.0 | 100/0.0 | 74/1.2 | 0/4.1 |
| ES_DNI | 0.05 | 100/0.0 | 100/0.0 | 0/3.9 | 0/4.1 |
| ES_DNI | 0.1 | 100/0.0 | 0/3.8 | 0/3.8 | 0/4.1 |
| ES_DNI | 0.3 | 0/3.8 | 0/3.8 | 0/3.8 | 0/4.2 |
| ES_DNI | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 0 | -/0.0 | -/0.0 | -/0.1 | -/4.1 |
| ES_NIE | 0.01 | 100/0.0 | 100/0.0 | 98/0.1 | 0/4.1 |
| ES_NIE | 0.02 | 100/0.0 | 100/0.0 | 68/1.4 | 0/4.0 |
| ES_NIE | 0.05 | 100/0.0 | 100/0.0 | 0/4.0 | 0/4.3 |
| ES_NIE | 0.1 | 100/0.0 | 0/4.0 | 0/4.0 | 0/4.3 |
| ES_NIE | 0.3 | 0/3.9 | 0/4.0 | 0/3.9 | 0/4.4 |
| ES_NIE | 1.0 | 0/- | 0/- | 0/- | 0/- |

#### mixed, n_runs < 8 (kural hic devreye girmez: dort kural ayni olmali)

| tur | n_runs | valid_fraction | fixed30 | excess | binom | always |
|---|---|---|---|---|---|---|
| TCKN | 1 | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 1 | 0.3 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| TCKN | 1 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| TCKN | 3 | 0 | -/1.3 | -/1.3 | -/1.3 | -/1.3 |
| TCKN | 3 | 0.3 | 0/2.0 | 0/2.0 | 0/2.0 | 0/2.0 |
| TCKN | 3 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| TCKN | 7 | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.9 |
| TCKN | 7 | 0.3 | 76/1.2 | 0/1.2 | 76/1.2 | 0/1.6 |
| TCKN | 7 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 1 | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 1 | 0.3 | -/0.0 | -/0.0 | -/0.0 | -/0.0 |
| DE_STEUER_ID | 1 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 3 | 0 | -/1.3 | -/1.3 | -/1.3 | -/1.3 |
| DE_STEUER_ID | 3 | 0.3 | 0/2.0 | 0/2.0 | 0/2.0 | 0/2.0 |
| DE_STEUER_ID | 3 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| DE_STEUER_ID | 7 | 0 | -/0.0 | -/0.0 | -/0.0 | -/0.9 |
| DE_STEUER_ID | 7 | 0.3 | 88/0.8 | 0/0.8 | 0/0.8 | 0/1.6 |
| DE_STEUER_ID | 7 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 1 | 0 | -/2.0 | -/2.0 | -/2.0 | -/2.0 |
| CREDIT_CARD | 1 | 0.3 | -/10.0 | -/10.0 | -/10.0 | -/10.0 |
| CREDIT_CARD | 1 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 3 | 0 | -/1.3 | -/1.3 | -/1.3 | -/1.3 |
| CREDIT_CARD | 3 | 0.3 | 0/1.0 | 0/1.0 | 0/1.0 | 0/1.0 |
| CREDIT_CARD | 3 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| CREDIT_CARD | 7 | 0 | -/1.4 | -/1.4 | -/1.4 | -/1.4 |
| CREDIT_CARD | 7 | 0.3 | 0/1.6 | 0/1.6 | 0/1.6 | 0/1.6 |
| CREDIT_CARD | 7 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 1 | 0 | -/6.0 | -/6.0 | -/6.0 | -/6.0 |
| ES_DNI | 1 | 0.3 | -/4.0 | -/4.0 | -/4.0 | -/4.0 |
| ES_DNI | 1 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 3 | 0 | -/4.0 | -/4.0 | -/4.0 | -/4.0 |
| ES_DNI | 3 | 0.3 | 0/4.0 | 0/4.0 | 0/4.0 | 0/4.0 |
| ES_DNI | 3 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_DNI | 7 | 0 | -/6.0 | -/6.0 | -/6.0 | -/6.0 |
| ES_DNI | 7 | 0.3 | 0/5.6 | 0/5.6 | 0/5.6 | 0/5.6 |
| ES_DNI | 7 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 1 | 0 | -/8.0 | -/8.0 | -/8.0 | -/8.0 |
| ES_NIE | 1 | 0.3 | -/8.0 | -/8.0 | -/8.0 | -/8.0 |
| ES_NIE | 1 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 3 | 0 | -/4.7 | -/4.7 | -/4.7 | -/4.7 |
| ES_NIE | 3 | 0.3 | 0/3.0 | 0/3.0 | 0/3.0 | 0/3.0 |
| ES_NIE | 3 | 1.0 | 0/- | 0/- | 0/- | 0/- |
| ES_NIE | 7 | 0 | -/2.9 | -/2.9 | -/2.9 | -/2.9 |
| ES_NIE | 7 | 0.3 | 0/4.0 | 0/4.0 | 0/4.0 | 0/4.0 |
| ES_NIE | 7 | 1.0 | 0/- | 0/- | 0/- | 0/- |

### Ozet (mixed): kural basina ortalama FN% — gercek oran <= %10 sutunlarda ve ustunde (n in 20/100/1000, 5 tur ortalamasi)

| kural | FN vf=.01 | FN vf=.02 | FN vf=.05 | FN vf=.1 | FN vf=.3 | FN vf=1.0 | FN ort. (vf<=.1) | FN n=100 vf=.05 |
|---|---|---|---|---|---|---|---|---|
| fixed30 | 100 | 100 | 100 | 100 | 40 | 0 | 100.0 | 100.0 |
| excess | 86 | 73 | 64 | 7 | 0 | 0 | 53.2 | 52.0 |
| binom | 87 | 67 | 55 | 34 | 0 | 0 | 57.5 | 64.0 |
| always | 0 | 0 | 0 | 0 | 0 | 0 | 0.0 | 0.0 |

### Ozet (mixed): rastgele-only (vf=0) FP% — tur basina, n>=8 ortalamasi; son sutunlar n=8 ve n=1000 ve n<8 (kural kapali)

| kural | TCKN | DE_STEUER_ID | CREDIT_CARD | ES_DNI | ES_NIE | ort. (n>=8) | n=8 | n=1000 | n<8 |
|---|---|---|---|---|---|---|---|---|---|
| fixed30 | 0.00 | 0.00 | 0.18 | 0.21 | 0.20 | 0.118 | 0.35 | 0.000 | 2.60 |
| excess | 0.24 | 0.24 | 0.85 | 0.36 | 0.54 | 0.445 | 1.15 | 0.016 | 2.60 |
| binom | 0.00 | 0.00 | 0.18 | 0.03 | 0.23 | 0.086 | 0.20 | 0.025 | 2.60 |
| always | 1.32 | 1.32 | 3.56 | 3.82 | 3.99 | 2.803 | 2.90 | 2.964 | 2.71 |

FP% (rastgele satirlar) gercek oran arttikca (mixed, n>=8 ortalamasi):

| kural | vf=.01 | vf=.05 | vf=.1 | vf=.3 | vf=1.0 |
|---|---|---|---|---|---|
| fixed30 | 0.12 | 0.06 | 0.30 | 2.24 | - |
| excess | 0.41 | 0.96 | 2.65 | 2.57 | - |
| binom | 0.16 | 0.86 | 1.49 | 2.11 | - |
| always | 2.86 | 3.00 | 3.04 | 3.02 | - |

## D4. Kod-benzeri negatiflerde yanlis pozitif (SPEC §7 H1: A = B ve toplam <= 3.2 / 100 KB)

Veri: `gen.negatives(seed, 50)` x 100 seed = 5,114,696 bayt (4.88 MB; 49.9 x 100 KB). Etiketli hassas veri 0, '@' yok. (A) = her 50 KB dosya tek leaf (`ref.detect(dosya)`); (B) = her satir ayri leaf. `ref.detect` varsayilani SPEC §3.7 (yogunluk kurali yok): leaf bolunmesinden bagimsiz olmali, yani **A = B** (esit degilse leaf'e bagli gizli durum var = fail). Eski yogunluk kurali varyantlari D3'/D4'te karsilastirma icin durur.

| olcum | isabet | FP / 100 KB | yakl. %95 GA (Poisson) | SPEC kapisi | karar |
|---|---|---|---|---|---|
| TOPLAM (A: dosya=leaf) | 135 | 2.703 | [2.25, 3.16] | <= 3.2 | GECIYOR |
| TOPLAM (B: satir=leaf) | 135 | 2.703 | [2.25, 3.16] | <= 3.2 | GECIYOR |
| A = B | 135 / 135 | - | - | esit | GECIYOR |

Tura gore kirilim:

| tur | A isabet | A / 100 KB | B isabet | B / 100 KB |
|---|---|---|---|---|
| TCKN | 49 | 0.981 | 49 | 0.981 |
| DE_STEUER_ID | 17 | 0.340 | 17 | 0.340 |
| CREDIT_CARD | 69 | 1.381 | 69 | 1.381 |

(A) ilk 10 yanlis pozitif (`<<...>>` = maskelenen span, 30 karakter her yanda):

- `CREDIT_CARD` `846)<NL>order_no=75262779503 ref=<<4993380523599>><NL>color: #8308c4; background: #`
- `DE_STEUER_ID` `e; background: #b58;<NL>order_no=<<91703585569>> ref=1066983724265<NL>ts=16964569`
- `CREDIT_CARD` `a.3"<NL>order_no=78919149893 ref=<<4890433011475>><NL>[2021-04-09T15:29:06Z] INFO q`
- `CREDIT_CARD` `c=")<NL>order_no=40238978341 ref=<<4216807638661>><NL>!function(g,o){var h=g.length`
- `CREDIT_CARD` `5417<NL>order_no=50407931666 ref=<<4449949322965>><NL>url("data:image/png;base64,LP`
- `TCKN` `7aVZiigJ/C1S6VuA==")<NL>order_no=<<43811002054>> ref=5474356936036<NL>ts=16481440`
- `TCKN` `d; background: #d7e;<NL>order_no=<<69059282416>> ref=8934251750736<NL>order_no=31`
- `CREDIT_CARD` `c17;<NL>order_no=18154722150 ref=<<4885464328764>><NL>      "integrity": "sha512-8z`
- `TCKN` `": "11.11.27-beta.8"<NL>order_no=<<20887561210>> ref=9790267580592<NL>request_id=`
- `TCKN` `e; background: #4d5;<NL>order_no=<<92550530212>> ref=6325071771406<NL>      "inte`

## D4'. Kod negatiflerinde FP / 100 KB — dort yogunluk kurali x iki yaprak tanimi

Veri: `gen.negatives(4000+seed, 50)` x 100 seed = 5,114,696 bayt (49.9 x 100 KB), D4 ile ayni korpus. **A** = her dosya tek yaprak (SPEC H1: <= 3.2 ve A = B); **B** = her satir ayri yaprak (rapor; SPEC kapisi: A = B ve <= 3.2; yalniz `always` yaprak bolunmesinden bagimsizdir).

| kural | A isabet | A FP/100 KB | A kapi <= 3.2 (SPEC H1) | B isabet | B FP/100 KB | B kapi <= 3.2 |
|---|---|---|---|---|---|---|
| fixed30 (SPEC §3.7: gecen orani < %30 ise baglam) | 0 | 0.000 | GECIYOR | 135 | 2.703 | GECIYOR |
| excess (sec: gecen >= 2 ve oran > 3 x p) | 16 | 0.320 | GECIYOR | 135 | 2.703 | GECIYOR |
| binom (detect: binom ust kuyrugu < 0.001) | 0 | 0.000 | GECIYOR | 135 | 2.703 | GECIYOR |
| always (yogunluk kurali yok; taban) | 135 | 2.703 | GECIYOR | 135 | 2.703 | GECIYOR |

Tura gore kirilim (FP/100 KB, `A / B`):

| tur | fixed30 | excess | binom | always |
|---|---|---|---|---|
| TCKN | 0.000 / 0.981 | 0.280 / 0.981 | 0.000 / 0.981 | 0.981 / 0.981 |
| DE_STEUER_ID | 0.000 / 0.340 | 0.040 / 0.340 | 0.000 / 0.340 | 0.340 / 0.340 |
| CREDIT_CARD | 0.000 / 1.381 | 0.000 / 1.381 | 0.000 / 1.381 | 1.381 / 1.381 |

## D5. Recall / precision (`gen.corpus(5001, n)`)

Ornek: 20,000 belge, 59,885 etiketli span. **tam** = (baslangic, bitis) birebir; **kismi** = ust uste biner ama birebir degil; **kacan** = hic ortusmez. Tur etiketi farkli ama span ayni olan 35 durum 'tam' sayildi (maskeleme acisindan sizinti degil). Gate sinifi: guclu >= %99, zayif+baglam >= %97, anahtar-atama >= %95 (gorev metni). Zayif turlerde (VKN, JP, KR, Aadhaar, PAN) payda = etiketli span'in [-64,+32] penceresinde `gen.CTX[tur]` kelimesi OLAN olanlar (SPEC §3.6 'tetikleyici pencerede'). SECRET_ASSIGNED'da payda = gen `assigned_keyed` bayragi True olan span'ler (anahtar adi degerden ONCE yazilmis; `SMTP_PASS` dahil); digerleri (anahtar adi yok / deger sonrasi yorumda) 'tetikleyicisiz': ayri tabloda ve D5'te iki paydayla raporlanir. Gate hucre kararlari n>=20 hucrelerde verilir.

### Tur bazinda recall (gate sinifi hedefiyle)

| tur | alt-kume | n | tam | kismi | kacan | recall % | %95 GA (Wilson) | gate % | karar |
|---|---|---|---|---|---|---|---|---|---|
| TCKN | hepsi | 1367 | 1367 | 0 | 0 | 100.00 | [99.72, 100.00] | 99 | GECIYOR |
| TCKN | holdout | 480 | 480 | 0 | 0 | 100.00 | [99.21, 100.00] | 99 | GECIYOR |
| TCKN | sablon (holdout degil) | 887 | 887 | 0 | 0 | 100.00 | [99.57, 100.00] | 99 | GECIYOR |
| TR_VKN | hepsi | 403 | 403 | 0 | 0 | 100.00 | [99.06, 100.00] | 97 | GECIYOR |
| TR_VKN | holdout | 149 | 149 | 0 | 0 | 100.00 | [97.49, 100.00] | 97 | GECIYOR |
| TR_VKN | sablon (holdout degil) | 254 | 254 | 0 | 0 | 100.00 | [98.51, 100.00] | 97 | GECIYOR |
| DE_STEUER_ID | hepsi | 1611 | 1611 | 0 | 0 | 100.00 | [99.76, 100.00] | 99 | GECIYOR |
| DE_STEUER_ID | holdout | 520 | 520 | 0 | 0 | 100.00 | [99.27, 100.00] | 99 | GECIYOR |
| DE_STEUER_ID | sablon (holdout degil) | 1091 | 1091 | 0 | 0 | 100.00 | [99.65, 100.00] | 99 | GECIYOR |
| ES_DNI | hepsi | 1317 | 1317 | 0 | 0 | 100.00 | [99.71, 100.00] | 99 | GECIYOR |
| ES_DNI | holdout | 455 | 455 | 0 | 0 | 100.00 | [99.16, 100.00] | 99 | GECIYOR |
| ES_DNI | sablon (holdout degil) | 862 | 862 | 0 | 0 | 100.00 | [99.56, 100.00] | 99 | GECIYOR |
| ES_NIE | hepsi | 1299 | 1299 | 0 | 0 | 100.00 | [99.71, 100.00] | 99 | GECIYOR |
| ES_NIE | holdout | 457 | 457 | 0 | 0 | 100.00 | [99.17, 100.00] | 99 | GECIYOR |
| ES_NIE | sablon (holdout degil) | 842 | 842 | 0 | 0 | 100.00 | [99.55, 100.00] | 99 | GECIYOR |
| JP_MY_NUMBER | hepsi | 1251 | 1251 | 0 | 0 | 100.00 | [99.69, 100.00] | 97 | GECIYOR |
| JP_MY_NUMBER | holdout | 473 | 473 | 0 | 0 | 100.00 | [99.19, 100.00] | 97 | GECIYOR |
| JP_MY_NUMBER | sablon (holdout degil) | 778 | 778 | 0 | 0 | 100.00 | [99.51, 100.00] | 97 | GECIYOR |
| KR_RRN | hepsi | 1227 | 1227 | 0 | 0 | 100.00 | [99.69, 100.00] | 97 | GECIYOR |
| KR_RRN | holdout | 407 | 407 | 0 | 0 | 100.00 | [99.06, 100.00] | 97 | GECIYOR |
| KR_RRN | sablon (holdout degil) | 820 | 820 | 0 | 0 | 100.00 | [99.53, 100.00] | 97 | GECIYOR |
| IN_AADHAAR | hepsi | 412 | 412 | 0 | 0 | 100.00 | [99.08, 100.00] | 97 | GECIYOR |
| IN_AADHAAR | holdout | 173 | 173 | 0 | 0 | 100.00 | [97.83, 100.00] | 97 | GECIYOR |
| IN_AADHAAR | sablon (holdout degil) | 239 | 239 | 0 | 0 | 100.00 | [98.42, 100.00] | 97 | GECIYOR |
| IN_PAN | hepsi | 996 | 996 | 0 | 0 | 100.00 | [99.62, 100.00] | 97 | GECIYOR |
| IN_PAN | holdout | 295 | 295 | 0 | 0 | 100.00 | [98.71, 100.00] | 97 | GECIYOR |
| IN_PAN | sablon (holdout degil) | 701 | 701 | 0 | 0 | 100.00 | [99.45, 100.00] | 97 | GECIYOR |
| IN_GSTIN | hepsi | 1361 | 1361 | 0 | 0 | 100.00 | [99.72, 100.00] | 99 | GECIYOR |
| IN_GSTIN | holdout | 513 | 513 | 0 | 0 | 100.00 | [99.26, 100.00] | 99 | GECIYOR |
| IN_GSTIN | sablon (holdout degil) | 848 | 848 | 0 | 0 | 100.00 | [99.55, 100.00] | 99 | GECIYOR |
| IBAN | hepsi | 4272 | 4272 | 0 | 0 | 100.00 | [99.91, 100.00] | 99 | GECIYOR |
| IBAN | holdout | 1462 | 1462 | 0 | 0 | 100.00 | [99.74, 100.00] | 99 | GECIYOR |
| IBAN | sablon (holdout degil) | 2810 | 2810 | 0 | 0 | 100.00 | [99.86, 100.00] | 99 | GECIYOR |
| CREDIT_CARD | hepsi | 8202 | 8202 | 0 | 0 | 100.00 | [99.95, 100.00] | 99 | GECIYOR |
| CREDIT_CARD | holdout | 2901 | 2901 | 0 | 0 | 100.00 | [99.87, 100.00] | 99 | GECIYOR |
| CREDIT_CARD | sablon (holdout degil) | 5301 | 5301 | 0 | 0 | 100.00 | [99.93, 100.00] | 99 | GECIYOR |
| EMAIL | hepsi | 8433 | 8433 | 0 | 0 | 100.00 | [99.95, 100.00] | 99 | GECIYOR |
| EMAIL | holdout | 2924 | 2924 | 0 | 0 | 100.00 | [99.87, 100.00] | 99 | GECIYOR |
| EMAIL | sablon (holdout degil) | 5509 | 5509 | 0 | 0 | 100.00 | [99.93, 100.00] | 99 | GECIYOR |
| PHONE_E164 | hepsi | 8514 | 8514 | 0 | 0 | 100.00 | [99.95, 100.00] | 99 | GECIYOR |
| PHONE_E164 | holdout | 3063 | 3063 | 0 | 0 | 100.00 | [99.87, 100.00] | 99 | GECIYOR |
| PHONE_E164 | sablon (holdout degil) | 5451 | 5451 | 0 | 0 | 100.00 | [99.93, 100.00] | 99 | GECIYOR |
| SECRET_PREFIXED | hepsi | 8277 | 8277 | 0 | 0 | 100.00 | [99.95, 100.00] | 99 | GECIYOR |
| SECRET_PREFIXED | holdout | 3008 | 3008 | 0 | 0 | 100.00 | [99.87, 100.00] | 99 | GECIYOR |
| SECRET_PREFIXED | sablon (holdout degil) | 5269 | 5269 | 0 | 0 | 100.00 | [99.93, 100.00] | 99 | GECIYOR |
| SECRET_ASSIGNED | hepsi | 4528 | 4513 | 0 | 15 | 99.67 | [99.45, 99.80] | 95 | GECIYOR |
| SECRET_ASSIGNED | holdout | 1451 | 1443 | 0 | 8 | 99.45 | [98.92, 99.72] | 95 | GECIYOR |
| SECRET_ASSIGNED | sablon (holdout degil) | 3077 | 3070 | 0 | 7 | 99.77 | [99.53, 99.89] | 95 | GECIYOR |

### Tetikleyicisiz span'ler (zayif: gen.CTX kelimesi pencerede yok; anahtar-atama: anahtar adi degerden once yazilmamis (keyed=False)) — ref'in yine de maskeledigi oran
(ref'in baglam listesi gen.CTX'ten genis: ornegin `kr_rrn`/`in_aadhaar` anahtar adi ASCII baglam kelimesi tasir.)

| tur | baglamsiz n | yine de maskelenen | % |
|---|---|---|---|
| TR_VKN | 902 | 518 | 57.43 |
| JP_MY_NUMBER | 1260 | 0 | 0.00 |
| KR_RRN | 1281 | 784 | 61.20 |
| IN_AADHAAR | 934 | 586 | 62.74 |
| IN_PAN | 394 | 0 | 0.00 |
| SECRET_ASSIGNED | 1644 | 0 | 0.00 |

### tur x carrier: recall % (n) — zayif turlerde yalniz baglamli, SECRET_ASSIGNED'da yalniz tetikleyicili span'ler; `*` = gate alti (n>=20)

| tur | env | json_log | sql_dump | csv | stack_trace | code | prose |
|---|---|---|---|---|---|---|---|
| TCKN | 100.0 (125) | 100.0 (126) | 100.0 (195) | 100.0 (171) | 100.0 (205) | 100.0 (151) | 100.0 (394) |
| TR_VKN | - | - | - | - | - | - | 100.0 (403) |
| DE_STEUER_ID | 100.0 (131) | 100.0 (160) | 100.0 (199) | 100.0 (198) | 100.0 (205) | 100.0 (138) | 100.0 (580) |
| ES_DNI | 100.0 (132) | 100.0 (106) | 100.0 (190) | 100.0 (175) | 100.0 (151) | 100.0 (139) | 100.0 (424) |
| ES_NIE | 100.0 (135) | 100.0 (110) | 100.0 (154) | 100.0 (181) | 100.0 (154) | 100.0 (132) | 100.0 (433) |
| JP_MY_NUMBER | - | - | - | - | - | - | 100.0 (1251) |
| KR_RRN | - | - | - | - | - | - | 100.0 (1227) |
| IN_AADHAAR | - | - | - | - | - | - | 100.0 (412) |
| IN_PAN | 100.0 (168) | 100.0 (129) | 100.0 (178) | - | 100.0 (71) | 100.0 (48) | 100.0 (402) |
| IN_GSTIN | 100.0 (121) | 100.0 (135) | 100.0 (205) | 100.0 (162) | 100.0 (173) | 100.0 (145) | 100.0 (420) |
| IBAN | 100.0 (389) | 100.0 (423) | 100.0 (528) | 100.0 (571) | 100.0 (550) | 100.0 (408) | 100.0 (1403) |
| CREDIT_CARD | 100.0 (1161) | 100.0 (1110) | 100.0 (1554) | 100.0 (1487) | 100.0 (1461) | 100.0 (1162) | 100.0 (267) |
| EMAIL | 100.0 (1200) | 100.0 (1107) | 100.0 (1558) | 100.0 (1625) | 100.0 (1518) | 100.0 (1152) | 100.0 (273) |
| PHONE_E164 | 100.0 (1196) | 100.0 (1147) | 100.0 (1599) | 100.0 (1604) | 100.0 (1490) | 100.0 (1173) | 100.0 (305) |
| SECRET_PREFIXED | 100.0 (1111) | 100.0 (1113) | 100.0 (1517) | 100.0 (1661) | 100.0 (1491) | 100.0 (1094) | 100.0 (290) |
| SECRET_ASSIGNED | 99.9 (2093) | 99.4 (1996) | - | - | - | 99.8 (439) | - |

### tur x locale: recall % (n) — zayif turlerde yalniz baglamli, SECRET_ASSIGNED'da yalniz tetikleyicili span'ler; `*` = gate alti (n>=20)

| tur | tr | en | de | es | ja | ko | hi |
|---|---|---|---|---|---|---|---|
| TCKN | 100.0 (1367) | - | - | - | - | - | - |
| TR_VKN | 100.0 (403) | - | - | - | - | - | - |
| DE_STEUER_ID | - | - | 100.0 (1611) | - | - | - | - |
| ES_DNI | - | - | - | 100.0 (1317) | - | - | - |
| ES_NIE | - | - | - | 100.0 (1299) | - | - | - |
| JP_MY_NUMBER | - | - | - | - | 100.0 (1251) | - | - |
| KR_RRN | - | - | - | - | - | 100.0 (1227) | - |
| IN_AADHAAR | - | - | - | - | - | - | 100.0 (412) |
| IN_PAN | - | - | - | - | - | - | 100.0 (996) |
| IN_GSTIN | - | - | - | - | - | - | 100.0 (1361) |
| IBAN | 100.0 (1290) | - | 100.0 (1734) | 100.0 (1248) | - | - | - |
| CREDIT_CARD | 100.0 (915) | 100.0 (1905) | 100.0 (1067) | 100.0 (909) | 100.0 (1224) | 100.0 (1256) | 100.0 (926) |
| EMAIL | 100.0 (968) | 100.0 (1908) | 100.0 (1112) | 100.0 (905) | 100.0 (1248) | 100.0 (1308) | 100.0 (984) |
| PHONE_E164 | 100.0 (952) | 100.0 (1967) | 100.0 (1044) | 100.0 (900) | 100.0 (1295) | 100.0 (1384) | 100.0 (972) |
| SECRET_PREFIXED | 100.0 (974) | 100.0 (1944) | 100.0 (1021) | 100.0 (891) | 100.0 (1269) | 100.0 (1306) | 100.0 (872) |
| SECRET_ASSIGNED | 99.8 (595) | 99.6 (539) | 99.8 (647) | 99.5 (554) | 99.5 (791) | 99.6 (824) | 99.8 (578) |

### Gate'i gecemeyen hucreler ve ilk 3 kacan/kismi ornek

Yok.

### Precision: dedektorun etiketsiz yerde buldugu span'ler (FP)

| dedektor turu | etiketli yerde (TP) | etiketsiz (FP) | precision % |
|---|---|---|---|
| TCKN | 1383 | 0 | 100.00 |
| TR_VKN | 920 | 0 | 100.00 |
| DE_STEUER_ID | 1595 | 0 | 100.00 |
| ES_DNI | 1317 | 0 | 100.00 |
| ES_NIE | 1299 | 0 | 100.00 |
| JP_MY_NUMBER | 1251 | 0 | 100.00 |
| KR_RRN | 1993 | 0 | 100.00 |
| IN_AADHAAR | 998 | 0 | 100.00 |
| IN_PAN | 996 | 0 | 100.00 |
| IN_GSTIN | 1361 | 0 | 100.00 |
| IBAN | 4272 | 0 | 100.00 |
| CREDIT_CARD | 8220 | 0 | 100.00 |
| EMAIL | 8433 | 0 | 100.00 |
| PHONE_E164 | 8515 | 0 | 100.00 |
| SECRET_PREFIXED | 8277 | 0 | 100.00 |
| SECRET_ASSIGNED | 4513 | 0 | 100.00 |
| TOPLAM | 55343 | 0 | 100.00 |

FP'nin carrier'a gore dagilimi: FP yok.

## D5'. Anahtar-atama recall'i: uc anahtar kurali x payda

Veri: `gen.corpus(5001, 20,000)` (D5 ile ayni), yalniz SECRET_ASSIGNED etiketli span'ler; tam span eslesmesi. **keyed** payda = gen `assigned_keyed` True (anahtar adi degerden once yazilmis, KEYS = DB_PASSWORD, API_SECRET, SECRET_KEY, AUTH_TOKEN, REDIS_PASSWORD, JWT_SECRET, SMTP_PASS, CLIENT_SECRET); **tumu** = keyed + anahtarsiz/deger-sonrasi anahtarli. Kurallar: **spec** = SPEC §3.8 tam kural (ref varsayilani); **old** = eski ref kurali (ad parcalari `pass passwd password pwd secret token key(yalniz api+key) apikey auth credential(s) private`, BENIGN son ekleri); **bare** = old + cipli `key` parcasi; **specn** = spec + ad normalizasyonu (OLCUM ADAYI, SPEC degil): literal listesi eslesmeden once ad snake_case yapilir (`-` `.` -> `_`, camelCase siniri -> `_`: `signingKey`, `accessToken`, `x-api-key`).

| kural | payda | n | tam | recall % | %95 GA (Wilson) |
|---|---|---|---|---|---|
| spec | keyed | 4528 | 4513 | 99.67 | [99.45, 99.80] |
| spec | tumu | 6172 | 4513 | 73.12 | [72.00, 74.21] |
| spec | keyed-holdout | 1451 | 1443 | 99.45 | [98.92, 99.72] |
| old | keyed | 4528 | 4528 | 100.00 | [99.92, 100.00] |
| old | tumu | 6172 | 4528 | 73.36 | [72.25, 74.45] |
| old | keyed-holdout | 1451 | 1451 | 100.00 | [99.74, 100.00] |
| bare | keyed | 4528 | 4528 | 100.00 | [99.92, 100.00] |
| bare | tumu | 6172 | 4528 | 73.36 | [72.25, 74.45] |
| bare | keyed-holdout | 1451 | 1451 | 100.00 | [99.74, 100.00] |
| specn | keyed | 4528 | 4513 | 99.67 | [99.45, 99.80] |
| specn | tumu | 6172 | 4513 | 73.12 | [72.00, 74.21] |
| specn | keyed-holdout | 1451 | 1443 | 99.45 | [98.92, 99.72] |

- keyed kacan ornegi (spec): code `AUTH_TOKEN = "<<QEz-fXfVc*FNZHod-.O%>>"<NL>const queue = "DE629347`
- keyed kacan ornegi (spec): json_log `e","data":{"AUTH_TOKEN":"<<UqDJQEZgnh^zBU^SR>>"},"ts":79964}<NL>{"event":"`
- keyed kacan ornegi (spec): json_log `g":"login","AUTH_TOKEN":"<<Ti^GTnTLmj^j^%xugEYQnHqmBQ>>","req":"queue"}<NL>{"level"`
- keyed kacan ornegi (specn): code `AUTH_TOKEN = "<<QEz-fXfVc*FNZHod-.O%>>"<NL>const queue = "DE629347`
- keyed kacan ornegi (specn): json_log `e","data":{"AUTH_TOKEN":"<<UqDJQEZgnh^zBU^SR>>"},"ts":79964}<NL>{"event":"`
- keyed kacan ornegi (specn): json_log `g":"login","AUTH_TOKEN":"<<Ti^GTnTLmj^j^%xugEYQnHqmBQ>>","req":"queue"}<NL>{"level"`

Negatiflerde (D4 korpusu, dosya = yaprak) SECRET_ASSIGNED yanlis pozitifi (FP / 100 KB): spec 0.000 (0 isabet), old 0.000 (0 isabet), bare 0.000 (0 isabet), specn 0.000 (0 isabet) (SPEC H1: sinif disi her sinifta 0).

## D6. Degismezler

Ornek: (a)(b)(c) 20,000 corpus belgesi (D5 ile ayni, `corpus(5001, n)`); (d) ilk 2,000 belge; (e) 1,000 mutasyon. `ref.redact` anahtari sabit.

| degismez | ornek | ihlal | %95 GA gecme % (Wilson) |
|---|---|---|---|
| (a) 'restore(redact(x)) == x' | 20,000 belge | 0 ihlal | [99.98, 100.00] |
| (b) iki redact bayt-ozdes (metin + vault) | 20,000 belge | 0 ihlal | [99.98, 100.00] |
| (c) redact ciktisinda etiketli ozgun deger kaldi (toplam) | 59,885 span | 4542 | [92.20, 92.62] |
| (c1) ... bunlardan D5'te TAM tespit edilmis olanlar (gercek sizinti hatasi) | 59,885 span | 0 |  |
| (c2) ... bunlardan D5'te tespit edilemeyenler/kismi (D5 kaciklari) | 59,885 span | 4542 |  |

(c2) turlere gore: IN_AADHAAR 348, IN_PAN 394, JP_MY_NUMBER 1260, KR_RRN 497, SECRET_ASSIGNED 1659, TR_VKN 384.
Uretilen placeholder'lar: 55,343; en uzun placeholder (ref.py biçimi) = 21 bayt (ref.L_MAX = 21, tur kodu tablosundan turetilir; SPEC tavani 25).

### (d) StreamRestorer

| senaryo | adet | degismez ihlali (cikti != restore) | gorulen en buyuk max_holdback (bayt) |
|---|---|---|---|
| her 2-parca bolunme | 315,561 | 0 | 20 |
| belge basina 20 rastgele 2-6 parcali bolunme | 40,000 | 0 |  |
| karakter karakter (ek) | 2,000 belge | 0 | 20 |

Kapi: max_holdback <= L_MAX = 21. Olculen en buyuk: 20 bayt.

### (e) Bozulmus placeholder

| mutasyon | ihlal (restore dokundu / baska seyi bozdu) |
|---|---|
| '[[X]]' -> '[X]' | 0 |
| kucuk harf | 0 |
| kirpilmis id (-2 hane) | 0 |
| TYPE degistirilmis ('PERSON', uretilmeyen rezerve tur) | 0 |
| TOPLAM | 0 / 1000 mutasyon |

Beklenen: mutasyona ugrayan placeholder aynen kalir, diger placeholder'lar normal restore edilir.

## D7. JSON kacisi ve Unicode

Ornek: `corpus(5001, n)` ilk 5,000 belge (14,973 etiketli span). Her belge `json.dumps` (tirnaksiz ic metin) ile `ensure_ascii=True/False` kacislandi; **ham kacisli metinde decode OLMADAN** `ref.detect` kosuldu (ref.py decode etmez) ve etiketli degerin kacisli konumuna tam span eslesmesi arandi. Taban = ayni belgelerin kacissiz recall'i. Decode adimi kontrolu: `json.loads(kacisli) == orijinal` ihlali 0 (0 ise decode sonrasi metin birebir ayni, dolayisiyla recall tabana esit).

Gate'siz genel resim: tum etiketli span'ler (baglamsiz/tetikleyicisiz olanlar dahil, bu yuzden JP/KR/Aadhaar/SECRET_ASSIGNED tabani %100 degil), tam span recall %.

| tur | n | taban recall % | ensure_ascii=True ham % | ensure_ascii=False ham % | fark (puan) True | fark (puan) False |
|---|---|---|---|---|---|---|
| TCKN | 366 | 100.00 | 97.81 | 97.81 | -2.19 | -2.19 |
| TR_VKN | 334 | 73.05 | 73.05 | 73.05 | +0.00 | +0.00 |
| DE_STEUER_ID | 384 | 100.00 | 97.66 | 97.66 | -2.34 | -2.34 |
| ES_DNI | 317 | 100.00 | 98.11 | 98.11 | -1.89 | -1.89 |
| ES_NIE | 345 | 100.00 | 99.13 | 99.13 | -0.87 | -0.87 |
| JP_MY_NUMBER | 699 | 56.22 | 0.00 | 56.22 | -56.22 | +0.00 |
| KR_RRN | 639 | 81.85 | 31.46 | 81.53 | -50.39 | -0.31 |
| IN_AADHAAR | 304 | 74.34 | 47.37 | 74.34 | -26.97 | +0.00 |
| IN_PAN | 344 | 69.77 | 69.48 | 69.48 | -0.29 | -0.29 |
| IN_GSTIN | 354 | 100.00 | 96.89 | 96.89 | -3.11 | -3.11 |
| IBAN | 1040 | 100.00 | 97.79 | 97.79 | -2.21 | -2.21 |
| CREDIT_CARD | 2016 | 100.00 | 97.42 | 97.42 | -2.58 | -2.58 |
| EMAIL | 2081 | 100.00 | 97.12 | 97.12 | -2.88 | -2.88 |
| PHONE_E164 | 2120 | 100.00 | 97.17 | 97.17 | -2.83 | -2.83 |
| SECRET_PREFIXED | 2032 | 100.00 | 93.55 | 93.55 | -6.45 | -6.45 |
| SECRET_ASSIGNED | 1598 | 72.97 | 9.64 | 9.64 | -63.33 | -63.33 |
| TOPLAM | 14973 | 92.48 | 77.97 | 83.28 | -14.51 | -9.20 |

Carrier'a gore (tum turler):

| carrier | n | taban % | ascii=True ham % | ascii=False ham % |
|---|---|---|---|---|
| env | 2186 | 98.81 | 77.49 | 77.49 |
| json_log | 2123 | 96.94 | 72.44 | 72.44 |
| sql_dump | 2256 | 96.05 | 96.05 | 96.05 |
| csv | 2140 | 88.74 | 77.24 | 77.24 |
| stack_trace | 1910 | 92.46 | 90.94 | 90.94 |
| code | 2205 | 74.56 | 69.25 | 69.25 |
| prose | 2153 | 100.00 | 63.07 | 100.00 |

Escape esitligi (SPEC §7: ham ve `\uXXXX` belgede span kumesi birebir): span kumesi tabandan FARKLI belge sayisi: ensure_ascii=True 1318, ensure_ascii=False 1034 (/ 5,000).

### Tam genislik rakam (U+FF10-FF19, '-' -> U+FF0D), yalniz rakamli turler

| tur | n | taban % | tam genislik recall % | %95 GA |
|---|---|---|---|---|
| TCKN | 366 | 100.00 | 100.00 | [98.96, 100.00] |
| TR_VKN | 334 | 73.05 | 73.05 | [68.05, 77.53] |
| DE_STEUER_ID | 384 | 100.00 | 100.00 | [99.01, 100.00] |
| JP_MY_NUMBER | 699 | 56.22 | 56.22 | [52.52, 59.86] |
| KR_RRN | 639 | 81.85 | 81.85 | [78.67, 84.64] |
| IN_AADHAAR | 304 | 74.34 | 74.34 | [69.15, 78.93] |
| CREDIT_CARD | 2016 | 100.00 | 100.00 | [99.81, 100.00] |
| TOPLAM | 4742 | 87.56 | 87.56 | [86.59, 88.47] |

## D7'. `ref.detect_escaped` (decode + ofset haritasi) — kacisli metinde span kumesi = kacissiz span kumesi mi

Veri: `corpus(5001, n)` ilk 5,000 belge, uc kacis varyanti. Beklenen: `ref.detect(duz)` span'leri `json.dumps` kacis uzunluklariyla ham ofsete tasinir (bagimsiz hesap: `len(json.dumps(duz[:i])[1:-1])`); `ref.detect_escaped(ham)` ayni (baslangic, bitis, tur) kumesini vermeli. Fark = belge basina kume esitsizligi. Ayrica etiketli span recall'i (duz vs kacisli).

| varyant | belge | dedektor span | kume farki (belge) | etiketli recall % (duz) | etiketli recall % (detect_escaped, ham ofset) |
|---|---|---|---|---|---|
| ensure_ascii=True | 5,000 | 13847 | 0 | 92.48 | 92.48 |
| ensure_ascii=False | 5,000 | 13847 | 0 | 92.48 | 92.48 |
| ensure_ascii=True + emoji onek (surrogate cifti) | 5,000 | 13847 | 0 | 92.48 | 92.48 |


## D8. Kisa placeholder: TYPE kodu tablosu, L_MAX ve max_holdback

`ref.TYPE_CODE` (SPEC §3.11 TYPE kumesi) ve `id = base32lower(HMAC-SHA256)[:10]`; `ref.L_MAX` kodda tablodan turetilir: `2 + TYPE_MAX + 1 + 10 + 2`.

| ref turu | TYPE kodu |
|---|---|
| TCKN | NATID |
| TR_VKN | NATID |
| DE_STEUER_ID | NATID |
| ES_DNI | NATID |
| ES_NIE | NATID |
| JP_MY_NUMBER | NATID |
| KR_RRN | NATID |
| IN_AADHAAR | NATID |
| IN_PAN | NATID |
| IN_GSTIN | NATID |
| IBAN | IBAN |
| CREDIT_CARD | CARD |
| EMAIL | EMAIL |
| PHONE_E164 | PHONE |
| SECRET_PREFIXED | SECRET |
| SECRET_ASSIGNED | SECRET |
| TERM | TERM |

| TYPE kodu | placeholder uzunlugu (bayt) | karakter-karakter akista max_holdback | restore dogru |
|---|---|---|---|
| CARD | 19 | 18 | evet |
| EMAIL | 20 | 19 | evet |
| IBAN | 19 | 18 | evet |
| NATID | 20 | 19 | evet |
| PHONE | 20 | 19 | evet |
| SECRET | 21 | 20 | evet |
| TERM | 19 | 18 | evet |

`TYPE_MAX` = 6, **`L_MAX` = 21** (SPEC tavani 25; <= 25). Korpusta uretilen en uzun placeholder: 21 bayt; korpus akislarinda gorulen en buyuk max_holdback: 20 bayt; sentetik en kotu: 20 bayt (= L_MAX - 1 beklenir: 20).

## D9. B3 — vault-pass: cap'li literal kumesi vs rakam-dizisi hash aramasi (cap'siz)

Senaryo: 1. turda N gecerli kimlik iceren dokum (`gen.id_dump`, satir basina bir deger, baglam kelimesi yok; `weak`: JP/KR/Aadhaar, her satirda baglam kelimesi) `ref.redact` ile maskelenir; vault 1. turda maskelenen degerlerdir. 2. tur: 'asistan' metni (`gen.assistant_turn`) vault'taki degerlerden rastgele 200 tanesini **acik** ve baglam kelimesi OLMADAN icerir (%60 duz, %20 bosluk, %20 tire ayracli yazim); taze tespit yok (ASSISTANT sinifi), yalniz `ref.vault_spans`. Olcu: 2. turda maskesiz kalan deger sayisi. 3 seed x N; dokum bileseni (strong): %40 TCKN, %20 Steuer-ID, %20 kart, %10 IBAN, %10 DNI (rakamli %80, harfli %20). Stratejiler: (a) vault'un konuma gore ilk `cap` degeri literal olarak aranir, kalani aranmaz (SPEC §3.10 bugunku hal); (b) rakam-dizisi degerleri normalize edilip (ayraclar atilir) sozlukte O(1) aranir, cap yalniz kalan literal'lere (harfli kimlik, secret, terim); (b+) = (b) + 9-34 karakterlik alnum kimlikler de sozlukte. `beyond` = vault'ta 1024. siradan sonra gelen deger.

### Guclu kimlikler (baglamsiz dokum)

| N | vault / dokumdeki deger (ort.) | strateji | maskesiz kalan / yerlestirilen | % | duz | bosluklu | tireli | rakamli deger | harfli deger | 1024. siradan sonraki |
|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 500 / 500 | (a) cap 1024 | 266/600 | 44.3 | 0/334 | 149/149 | 117/117 | 207/477 | 59/123 | 0/0 |
| 500 | 500 / 500 | (a) cap 4096 | 266/600 | 44.3 | 0/334 | 149/149 | 117/117 | 207/477 | 59/123 | 0/0 |
| 500 | 500 / 500 | (b) hash, cap'siz (SPEC §10-B3 onerisi) | 59/600 | 9.8 | 0/334 | 31/149 | 28/117 | 0/477 | 59/123 | 0/0 |
| 500 | 500 / 500 | (b+) hash + harfli kimlikler | 0/600 | 0.0 | 0/334 | 0/149 | 0/117 | 0/477 | 0/123 | 0/0 |
| 2000 | 2000 / 2000 | (a) cap 1024 | 416/600 | 69.3 | 171/355 | 140/140 | 105/105 | 326/473 | 90/127 | 281/281 |
| 2000 | 2000 / 2000 | (a) cap 4096 | 245/600 | 40.8 | 0/355 | 140/140 | 105/105 | 195/473 | 50/127 | 110/281 |
| 2000 | 2000 / 2000 | (b) hash, cap'siz (SPEC §10-B3 onerisi) | 50/600 | 8.3 | 0/355 | 30/140 | 20/105 | 0/473 | 50/127 | 16/281 |
| 2000 | 2000 / 2000 | (b+) hash + harfli kimlikler | 0/600 | 0.0 | 0/355 | 0/140 | 0/105 | 0/473 | 0/127 | 0/281 |
| 10000 | 10000 / 10000 | (a) cap 1024 | 574/600 | 95.7 | 336/362 | 129/129 | 109/109 | 450/473 | 124/127 | 555/555 |
| 10000 | 10000 / 10000 | (a) cap 4096 | 445/600 | 74.2 | 207/362 | 129/129 | 109/109 | 346/473 | 99/127 | 426/555 |
| 10000 | 10000 / 10000 | (b) hash, cap'siz (SPEC §10-B3 onerisi) | 91/600 | 15.2 | 45/362 | 24/129 | 22/109 | 0/473 | 91/127 | 87/555 |
| 10000 | 10000 / 10000 | (b+) hash + harfli kimlikler | 0/600 | 0.0 | 0/362 | 0/129 | 0/109 | 0/473 | 0/127 | 0/555 |

### Zayif turler (JP My Number / KR RRN / Aadhaar; 1. turda baglamli, 2. turda baglamsiz)

| N | vault / dokumdeki deger (ort.) | strateji | maskesiz kalan / yerlestirilen | % | duz | bosluklu | tireli | rakamli deger | harfli deger | 1024. siradan sonraki |
|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 500 / 500 | (a) cap 1024 | 266/600 | 44.3 | 0/334 | 149/149 | 117/117 | 266/600 | 0/0 | 0/0 |
| 500 | 500 / 500 | (a) cap 4096 | 266/600 | 44.3 | 0/334 | 149/149 | 117/117 | 266/600 | 0/0 | 0/0 |
| 500 | 500 / 500 | (b) hash, cap'siz (SPEC §10-B3 onerisi) | 0/600 | 0.0 | 0/334 | 0/149 | 0/117 | 0/600 | 0/0 | 0/0 |
| 500 | 500 / 500 | (b+) hash + harfli kimlikler | 0/600 | 0.0 | 0/334 | 0/149 | 0/117 | 0/600 | 0/0 | 0/0 |
| 1500 | 1500 / 1500 | (a) cap 1024 | 379/600 | 63.2 | 133/354 | 119/119 | 127/127 | 379/600 | 0/0 | 199/199 |
| 1500 | 1500 / 1500 | (a) cap 4096 | 246/600 | 41.0 | 0/354 | 119/119 | 127/127 | 246/600 | 0/0 | 66/199 |
| 1500 | 1500 / 1500 | (b) hash, cap'siz (SPEC §10-B3 onerisi) | 0/600 | 0.0 | 0/354 | 0/119 | 0/127 | 0/600 | 0/0 | 0/199 |
| 1500 | 1500 / 1500 | (b+) hash + harfli kimlikler | 0/600 | 0.0 | 0/354 | 0/119 | 0/127 | 0/600 | 0/0 | 0/199 |

Okuma: `maskesiz kalan` = 2. turda acik giden deger; (a)'da `beyond` sutunu ve bosluk/tire sutunlari cap'ten ve literal eslesmesinden gelir.

## D10. B4 — anahtar kurali: iyi huylu ad havuzu x gizli ad havuzu x uc kural

Havuzlar `gen.BENIGN_NAMES` (74 iyi huylu, gercekci zararsiz ad) ve `gen.SECRET_NAMES` (80 gizli ad). Her ad icin `ad = "<16-32 alnum>"` satiri, 200 rastgele deger; yalniz ADIN etkisi olculur (iyi huylu adlarin gercek degerleri cogu kez kisa/enum'dur; bu sonda her adi sabit rastgele degerle denedigi icin iyi huylu havuzdaki maske orani ust sinirdir). Maske = deger span'inin SECRET_ASSIGNED olarak tam eslesmesi; ad 'maskelendi' sayilir: >= %50 deger maskelendi. Kurallar: **spec** = SPEC §3.8 tam kural (`passw pwd secret` + tam parca `pass` + `api_key apikey private_key access_token auth_token credential` + BUYUK env `_TOKEN`/`_KEY`); **old** = ref'in eski kurali (ad parcalari `token auth private key`(yalniz `api`+`key` cifti) `credential` ... dahil, `BENIGN` son ek listesiyle); **bare** = old + cipli `key` parcasi; **specn** = spec + ad normalizasyonu (OLCUM ADAYI, SPEC degil): literal listesi eslesmeden once ad snake_case yapilir (`-` `.` -> `_`, camelCase siniri -> `_`: `signingKey`, `accessToken`, `x-api-key`).

| kural | iyi huylu ad maskelendi (yanlis maske) | iyi huylu deger-bazli maske % | gizli ad maskelendi | gizli deger-bazli maske % |
|---|---|---|---|---|
| spec | 15/74 (%20.3) | %20.18 | 64/80 (%80.0) | %78.97 |
| old | 18/74 (%24.3) | %24.32 | 63/80 (%78.8) | %78.75 |
| bare | 36/74 (%48.6) | %48.64 | 77/80 (%96.2) | %96.25 |
| specn | 15/74 (%20.3) | %20.18 | 68/80 (%85.0) | %83.85 |

- **spec** — yanlis maskelenen iyi huylu adlar (15): `secretary`, `secret_name`, `secret_manager_region`, `password_policy`, `password_min_length`, `password_field`, `password_reset_url`, `show_password`, `forgot_password_link`, `passwordless`, `credentials_path`, `credential_provider`, `OLDPWD`, `PWD`, `api_key_header`
- **spec** — atlanan (maskelenmeyen) gizli adlar (16): `encryption_key`, `signingKey`, `license_key`, `passphrase`, `PASSPHRASE`, `apiToken`, `accessToken`, `authToken`, `x-api-key`, `privateKey`, `bearer_token`, `refresh_token`, `deploy_key`, `master_key`, `hmac_key`, `session_key`
- **old** — yanlis maskelenen iyi huylu adlar (18): `pageToken`, `nextPageToken`, `next_page_token`, `csrfToken`, `bypassAuth`, `auth_mode`, `auth_provider`, `auth_method`, `private_ip`, `private_subnet`, `privateNetwork`, `secret_manager_region`, `password_policy`, `show_password`, `forgot_password_link`, `credential_provider`, `PWD`, `private_registry`
- **old** — atlanan (maskelenmeyen) gizli adlar (17): `ENCRYPTION_KEY`, `encryption_key`, `SIGNING_KEY`, `signingKey`, `license_key`, `LICENSE_KEY`, `passphrase`, `PASSPHRASE`, `passwort`, `deploy_key`, `DEPLOY_KEY`, `master_key`, `MASTER_KEY`, `hmac_key`, `HMAC_KEY`, `session_key`, `SESSION_KEY`
- **bare** — yanlis maskelenen iyi huylu adlar (36): `primary_key`, `foreign_key`, `sort_key`, `cache_key`, `partition_key`, `shard_key`, `lookup_key`, `idempotency_key`, `group_key`, `hash_key`, `range_key`, `object_key`, `s3_key`, `row_key`, `map_key`, `i18n_key`, `translation_key`, `route_key`, `pageToken`, `nextPageToken`, `next_page_token`, `csrfToken`, `bypassAuth`, `auth_mode`, `auth_provider`, `auth_method`, `private_ip`, `private_subnet`, `privateNetwork`, `secret_manager_region`, `password_policy`, `show_password`, `forgot_password_link`, `credential_provider`, `PWD`, `private_registry`
- **bare** — atlanan (maskelenmeyen) gizli adlar (3): `passphrase`, `PASSPHRASE`, `passwort`
- **specn** — yanlis maskelenen iyi huylu adlar (15): `secretary`, `secret_name`, `secret_manager_region`, `password_policy`, `password_min_length`, `password_field`, `password_reset_url`, `show_password`, `forgot_password_link`, `passwordless`, `credentials_path`, `credential_provider`, `OLDPWD`, `PWD`, `api_key_header`
- **specn** — atlanan (maskelenmeyen) gizli adlar (12): `encryption_key`, `signingKey`, `license_key`, `passphrase`, `PASSPHRASE`, `apiToken`, `bearer_token`, `refresh_token`, `deploy_key`, `master_key`, `hmac_key`, `session_key`

Ad bazinda maske % (200 deger; `*` = iyi huylu havuz):

| ad | havuz | spec % | old % | bare % | specn % |
|---|---|---|---|---|---|
| primary_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| foreign_key | iyi huylu | 0.0 | 0.0 | 99.5 | 0.0 |
| sort_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| cache_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| partition_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| shard_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| lookup_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| idempotency_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| group_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| hash_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| range_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| object_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| s3_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| row_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| map_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| i18n_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| translation_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| route_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 |
| keyboard | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| keymap | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| keycode | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| keyword | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| monkey | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| donkey | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| turkey | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| hockey | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| tokenizer | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| tokenizer_path | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| token_count | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| max_tokens | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| num_tokens | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| token_type | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| token_endpoint | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| tokens_per_second | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| pageToken | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| nextPageToken | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| next_page_token | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| csrfToken | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| passenger_count | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| passage_id | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| passthrough | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| bypass_cache | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| bypassAuth | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| compass_heading | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| trespass_count | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| author | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| author_name | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| authors | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| authority | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| authorization_header | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| auth_mode | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| auth_provider | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| auth_url | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| auth_method | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| private_ip | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| private_subnet | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| privateNetwork | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| secretary | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 |
| secret_name | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 |
| secret_manager_region | iyi huylu | 100.0 | 100.0 | 100.0 | 100.0 |
| password_policy | iyi huylu | 100.0 | 100.0 | 100.0 | 100.0 |
| password_min_length | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 |
| password_field | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 |
| password_reset_url | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 |
| show_password | iyi huylu | 100.0 | 100.0 | 100.0 | 100.0 |
| forgot_password_link | iyi huylu | 100.0 | 100.0 | 100.0 | 100.0 |
| passwordless | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 |
| credentials_path | iyi huylu | 97.0 | 0.0 | 0.0 | 97.0 |
| credential_provider | iyi huylu | 97.5 | 100.0 | 100.0 | 97.5 |
| OLDPWD | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 |
| PWD | iyi huylu | 100.0 | 100.0 | 100.0 | 100.0 |
| cwd | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 |
| api_key_header | iyi huylu | 98.5 | 0.0 | 0.0 | 98.5 |
| private_registry | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 |
| ENCRYPTION_KEY | gizli | 94.5 | 0.0 | 100.0 | 94.5 |
| encryption_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 |
| SIGNING_KEY | gizli | 96.0 | 0.0 | 100.0 | 96.0 |
| signingKey | gizli | 0.0 | 0.0 | 100.0 | 0.0 |
| license_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 |
| LICENSE_KEY | gizli | 99.0 | 0.0 | 100.0 | 99.0 |
| passphrase | gizli | 0.0 | 0.0 | 0.0 | 0.0 |
| PASSPHRASE | gizli | 0.0 | 0.0 | 0.0 | 0.0 |
| apiToken | gizli | 0.0 | 100.0 | 100.0 | 0.0 |
| API_TOKEN | gizli | 98.5 | 100.0 | 100.0 | 98.5 |
| ACCESS_TOKEN | gizli | 97.0 | 100.0 | 100.0 | 97.0 |
| accessToken | gizli | 0.0 | 100.0 | 100.0 | 96.0 |
| access_token | gizli | 98.0 | 100.0 | 100.0 | 98.0 |
| auth_token | gizli | 97.0 | 100.0 | 100.0 | 97.0 |
| AUTH_TOKEN | gizli | 98.0 | 100.0 | 100.0 | 98.0 |
| authToken | gizli | 0.0 | 100.0 | 100.0 | 97.5 |
| GITHUB_TOKEN | gizli | 98.0 | 100.0 | 100.0 | 98.0 |
| GH_TOKEN | gizli | 96.0 | 100.0 | 100.0 | 96.0 |
| NPM_TOKEN | gizli | 98.5 | 100.0 | 100.0 | 98.5 |
| SLACK_BOT_TOKEN | gizli | 97.0 | 100.0 | 100.0 | 97.0 |
| SENTRY_AUTH_TOKEN | gizli | 96.5 | 100.0 | 100.0 | 96.5 |
| DISCORD_TOKEN | gizli | 98.0 | 100.0 | 100.0 | 98.0 |
| TELEGRAM_BOT_TOKEN | gizli | 98.5 | 100.0 | 100.0 | 98.5 |
| HF_TOKEN | gizli | 96.0 | 100.0 | 100.0 | 96.0 |
| STRIPE_API_KEY | gizli | 98.5 | 100.0 | 100.0 | 98.5 |
| STRIPE_SECRET_KEY | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| OPENAI_API_KEY | gizli | 97.0 | 100.0 | 100.0 | 97.0 |
| ANTHROPIC_API_KEY | gizli | 98.0 | 100.0 | 100.0 | 98.0 |
| SENDGRID_API_KEY | gizli | 99.0 | 100.0 | 100.0 | 99.0 |
| api_key | gizli | 98.0 | 100.0 | 100.0 | 98.0 |
| apiKey | gizli | 97.0 | 100.0 | 100.0 | 97.0 |
| API_KEY | gizli | 98.0 | 100.0 | 100.0 | 98.0 |
| x-api-key | gizli | 0.0 | 100.0 | 100.0 | 99.5 |
| X_API_KEY | gizli | 96.0 | 100.0 | 100.0 | 96.0 |
| private_key | gizli | 98.5 | 100.0 | 100.0 | 98.5 |
| privateKey | gizli | 0.0 | 100.0 | 100.0 | 97.0 |
| PRIVATE_KEY | gizli | 98.5 | 100.0 | 100.0 | 98.5 |
| secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| SECRET | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| secret_key | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| SECRET_KEY | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| client_secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| clientSecret | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| CLIENT_SECRET | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| app_secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| jwt_secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| JWT_SECRET | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| webhook_secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| session_secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| SMTP_PASS | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| SMTP_PASSWORD | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| smtp_pass | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| db_pass | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| DB_PASSWORD | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| db_password | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| dbPassword | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| REDIS_PASSWORD | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| MYSQL_PWD | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| ldapPwd | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| root_password | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| admin_pass | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| passwd | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| password | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| passwort | gizli | 100.0 | 0.0 | 0.0 | 100.0 |
| user_password | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| credentials | gizli | 99.0 | 100.0 | 100.0 | 99.0 |
| DB_CREDENTIALS | gizli | 96.0 | 100.0 | 100.0 | 96.0 |
| aws_secret_access_key | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| AWS_SECRET_ACCESS_KEY | gizli | 100.0 | 100.0 | 100.0 | 100.0 |
| bearer_token | gizli | 0.0 | 100.0 | 100.0 | 0.0 |
| refresh_token | gizli | 0.0 | 100.0 | 100.0 | 0.0 |
| REFRESH_TOKEN | gizli | 98.0 | 100.0 | 100.0 | 98.0 |
| deploy_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 |
| DEPLOY_KEY | gizli | 98.5 | 0.0 | 100.0 | 98.5 |
| master_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 |
| MASTER_KEY | gizli | 98.5 | 0.0 | 100.0 | 98.5 |
| hmac_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 |
| HMAC_KEY | gizli | 96.0 | 0.0 | 100.0 | 96.0 |
| session_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 |
| SESSION_KEY | gizli | 97.0 | 0.0 | 100.0 | 97.0 |


### Gercekci degerlerle: SPEC kuralinda yanlis maskelenen adlar

Yukaridaki sonda her ada 16-32 rastgele alnum verir (ust sinir). Burada spec kuralinin yanlis maskeledigi adlar icin **elle secilmis tipik deger kumeleri** (tasarim varsayimi, rastgele degil; ayni agirlik) denenir: `ad = "deger"` (BUYUK harfli adlarda `AD=deger`). Maske = deger tam span.

| ad | tipik degerler | maskelenen |
|---|---|---|
| secretary | Jane Smith, Ayse Demir, J. Doe, Max Muster | 3/4 |
| secret_name | prod-db-secret, stripe-key, app/secret-1 | 3/3 |
| secret_manager_region | us-east-1, eu-west-1, eu-central-1, ap-northeast-2 | 4/4 |
| password_policy | strict, relaxed, default, nist-800-63b, enterprise | 2/5 |
| password_min_length | 8, 10, 12, 14, 16 | 0/5 |
| password_field | password, pwd_input, passwd | 1/3 |
| password_reset_url | https://app.example.org/reset, /account/password/reset, https://id.example.net/pw-reset | 3/3 |
| show_password | true, false | 0/2 |
| forgot_password_link | /forgot, https://app.example.org/forgot-password | 1/2 |
| passwordless | true, false, enabled | 0/3 |
| credentials_path | ~/.aws/credentials, /etc/secrets/creds.json, ./config/credentials.yml | 0/3 |
| credential_provider | aws-iam, env, instance-profile, azure-cli, gcloud | 0/5 |
| OLDPWD | /home/dev/app, /Users/ali/projects/api, /srv/www | 3/3 |
| PWD | /home/dev/app/src, /Users/ali/projects/api, /workspace | 3/3 |
| api_key_header | X-Api-Key, Authorization, x-goog-api-key | 0/3 |

Toplam 23/51 tipik deger maskelendi (ad etkisi + deger >= 8 karakter; grup A'da rastgelelik testi yok: yollar, URL'ler, bolge adlari maskelenir).
## D11. B5 — iki kat JSON kacisi (`detect_escaped` re-entrant) ve yapilandirilmis yaprak (`detect_leaf`)

### (a) Iki kat kacis: `corpus(5001, n)` ilk 5,000 belge, 14,973 etiketli span

Tek kat = `json.dumps(x)` ic metni (D7' ile ayni). Iki kat = `tool_result` icinde JSON string olarak gomulu JSON: `s1 = '{"stdout": "' + json.dumps(x)[1:-1] + '"}'`, ham metin = `json.dumps(s1)[1:-1]`. `ref.detect_escaped(ham)` (depth cap 2): dis metin decode edilir ve duz metin olarak taranir; decode edilmis metin `{`/`[` ile basliyor ve gecerli JSON ise her string DEGERI re-entrant taranir, span'ler ofset haritasi bilesimiyle ham ofsetlere donulur. `union` = SPEC §3.2 + §3.9 (iki taramanin span'leri kismi kesisimde BIRLESIR); `inner` = OLCUM ADAYI (SPEC degil): ic yaprak span'iyle kesisen dis span atilir. Beklenen kume = `ref.detect(x)` span'lerinin kacis uzunluklariyla (bagimsiz hesap `len(json.dumps(onek)[1:-1])`) ham ofsete tasinmasi. 'Maskeli JSON bozuk' = span'ler sabit bicimli placeholder (`[[SECRET_aaaaaaaaaa]]`) ile degistirilince ham metin (iki kat: iki kez) `json.loads` ile cozulemiyor: span bir kacis dizisini boluyor demektir (SPEC invariant 2: maskeleme JSON'u bozamaz).

| kat / birlesim | varyant | belge | kume farki (belge) | beklenenden FAZLA span | beklenenden EKSIK span | maskeli JSON bozuk (belge) | etiketli recall % (kacissiz) | etiketli recall % (kacisli) |
|---|---|---|---|---|---|---|---|---|
| tek kat ('detect_escaped') | ensure_ascii=True | 5,000 | 0 | - | - | 0 | 92.48 | 92.48 |
| tek kat ('detect_escaped') | ensure_ascii=False | 5,000 | 0 | - | - | 0 | 92.48 | 92.48 |
| iki kat, union | ensure_ascii=True | 5,000 | 254 | 283 | 322 | 92 | 92.48 | 90.33 |
| iki kat, union | ensure_ascii=False | 5,000 | 254 | 283 | 322 | 92 | 92.48 | 90.33 |
| iki kat, inner | ensure_ascii=True | 5,000 | 0 | 0 | 0 | 0 | 92.48 | 92.48 |
| iki kat, inner | ensure_ascii=False | 5,000 | 0 | 0 | 0 | 0 | 92.48 | 92.48 |

- iki kat `union` fark ornegi: varyant True, belge 45: [(43, 67, 'EMAIL'), (44, 67, 'EMAIL')]
- iki kat `union` fark ornegi: varyant False, belge 45: [(43, 67, 'EMAIL'), (44, 67, 'EMAIL')]

### (b) Yapilandirilmis yaprak: anahtar adi ayri yaprak, deger ayri yaprak (`{"password": "..."}`, `{"my_number": "..."}`)

Pozitif: `gen.leaf_cases` (4,000 yaprak; tur basina anahtar adi havuzu: `password`, `db_password`, `client_secret`, `GITHUB_TOKEN`, `my_number`, `マイナンバー`, `rrn`, `주민등록번호`, `aadhaar`, `uid`, `vkn`, `vergi_no`, `pan`, `tc_kimlik_no`...). Bugun = `ref.detect(deger)` (anahtar adi taranmaz); oneri = `ref.detect_leaf(deger, anahtar)`: yapragin kendi JSON anahtar adi o yaprak icin (1) baglam kelimesi (`my_number` -> `my number`, camelCase bolunur, `<anahtar>: ` oneki) ve (2) SPEC §3.8 atama anahtari (grup A/B kurallari) sayilir. Recall = yaprak degerinin TAMAMININ tek span ile maskelenmesi.

| tur | yaprak | bugun kacan | bugun kacak % | oneriyle kacan | oneriyle kacak % | oneri recall %95 GA |
|---|---|---|---|---|---|---|
| IN_AADHAAR | 560 | 560 | 100.0 | 0 | 0.0 | [99.32, 100.00] |
| IN_PAN | 587 | 587 | 100.0 | 0 | 0.0 | [99.35, 100.00] |
| JP_MY_NUMBER | 595 | 595 | 100.0 | 0 | 0.0 | [99.36, 100.00] |
| KR_RRN | 565 | 561 | 99.3 | 0 | 0.0 | [99.32, 100.00] |
| SECRET_ASSIGNED | 565 | 565 | 100.0 | 6 | 1.1 | [97.70, 99.51] |
| TCKN | 571 | 0 | 0.0 | 0 | 0.0 | [99.33, 100.00] |
| TR_VKN | 557 | 557 | 100.0 | 0 | 0.0 | [99.32, 100.00] |
| TOPLAM | 4000 | 3425 | 85.6 | 6 | 0.1 | [99.67, 99.93] |

Negatif: `gen.leaf_negatives` (20,000 yaprak, 388,400 bayt): iyi huylu anahtar adi + hassas olmayan tek satirlik deger (rakam dizisi 8-16, UUID, hex40, zaman damgasi, ad, surum). Oranlar anahtar-adi sinifina gore verilir (yaprak karisimi gen'in secimidir; sinif ici oran karisimdan bagimsizdir, yalniz deger dagilimina baglidir).

| anahtar adi sinifi | yaprak | bugun maskelenen | oneriyle maskelenen | oneri % | oneri %95 GA | oneriyle yanlis maskelenen turler |
|---|---|---|---|---|---|---|
| tetiklemeyen iyi huylu ad ('primary_key', 'max_tokens', 'author'...) | 11117 | 27 | 27 | 0.24 | [0.17, 0.35] | CREDIT_CARD 20, DE_STEUER_ID 1, TCKN 6 |
| iyi huylu ama SPEC §3.8 anahtar kuralini tetikleyen ad ('password_policy', 'secretary', 'credentials_path', 'OLDPWD'...) | 2839 | 4 | 1998 | 70.38 | [68.67, 72.03] | DE_STEUER_ID 1, SECRET_ASSIGNED 1997 |
| spec baglam kelimesi tasiyan iyi huylu ad ('uid', 'pan', 'cell', 'mobile', 'phone_type'...) | 6044 | 9 | 168 | 2.78 | [2.39, 3.23] | CREDIT_CARD 8, DE_STEUER_ID 1, IN_AADHAAR 1, PHONE_E164 158 |

Ornekler (tetiklemeyen ve baglam kelimeli siniflardan): tel_ext=9183803980 -> PHONE_E164; phone_type=6505635716 -> PHONE_E164; cell=6915437518 -> PHONE_E164; cep_no=7817715791 -> PHONE_E164; mobile_os=8016325508 -> PHONE_E164; tel_ext=7112653207 -> PHONE_E164; cep_no=793489485 -> PHONE_E164; cep_no=7755926807 -> PHONE_E164.

## D12. B6-a — SECRET_PREFIXED kural bazinda recall ve negatifler

Veri: `gen.corpus(5001, 20,000)` (D5 ile ayni); gen belgeye `secret_rule` yan alani ekliyor (span turu degismedi). Recall = tam span eslesmesi; SPEC §7 kapisi: kural basina >= %99.5.

| kural | n | tam | kismi | kacan | recall % | %95 GA (Wilson) | holdout tam/n | holdout % | kapi >= %99.5 |
|---|---|---|---|---|---|---|---|---|---|
| sk-ant | 602 | 602 | 0 | 0 | 100.00 | [99.37, 100.00] | 214/214 | 100.00 | GECIYOR |
| sk-proj | 623 | 623 | 0 | 0 | 100.00 | [99.39, 100.00] | 206/206 | 100.00 | GECIYOR |
| ghp | 617 | 617 | 0 | 0 | 100.00 | [99.38, 100.00] | 210/210 | 100.00 | GECIYOR |
| github_pat | 615 | 615 | 0 | 0 | 100.00 | [99.38, 100.00] | 243/243 | 100.00 | GECIYOR |
| AKIA | 646 | 646 | 0 | 0 | 100.00 | [99.41, 100.00] | 267/267 | 100.00 | GECIYOR |
| xoxb | 661 | 661 | 0 | 0 | 100.00 | [99.42, 100.00] | 229/229 | 100.00 | GECIYOR |
| AIza | 667 | 667 | 0 | 0 | 100.00 | [99.43, 100.00] | 249/249 | 100.00 | GECIYOR |
| glpat | 650 | 650 | 0 | 0 | 100.00 | [99.41, 100.00] | 235/235 | 100.00 | GECIYOR |
| npm | 630 | 630 | 0 | 0 | 100.00 | [99.39, 100.00] | 226/226 | 100.00 | GECIYOR |
| hf | 624 | 624 | 0 | 0 | 100.00 | [99.39, 100.00] | 220/220 | 100.00 | GECIYOR |
| sk_live | 669 | 669 | 0 | 0 | 100.00 | [99.43, 100.00] | 243/243 | 100.00 | GECIYOR |
| JWT | 603 | 603 | 0 | 0 | 100.00 | [99.37, 100.00] | 219/219 | 100.00 | GECIYOR |
| PEM | 670 | 670 | 0 | 0 | 100.00 | [99.43, 100.00] | 247/247 | 100.00 | GECIYOR |

### Negatifler: kural basina yanlis maske

(1) Kod negatifleri (`gen.negatives`, 5,114,696 bayt = 49.9 x 100 KB, dosya = leaf; secret icermez): kural bazinda isabet 0 (kural: yok); FP / 100 KB = 0.000. (2) Near-miss (gen: kisa govde, dusuk entropi `xxxx`, kisa onekte sol sinir ihlali `Z`+AKIA..., alg'siz JWT basligi, PUBLIC KEY / CERTIFICATE bloku): kural basina maskelenen oran (SPEC §7: 'sahte-secret'ta 0 maske').

| kural (gen) | ref kural id | near-miss n | yanlis maske | % | negatif korpus isabeti (FP/100 KB) |
|---|---|---|---|---|---|
| sk-ant | sk-ant- | 40 | 0 | 0.0 | 0 (0.000) |
| sk-proj | sk-proj- | 40 | 0 | 0.0 | 0 (0.000) |
| ghp | ghp_ | 40 | 0 | 0.0 | 0 (0.000) |
| github_pat | github_pat_ | 40 | 0 | 0.0 | 0 (0.000) |
| AKIA | AKIA | 40 | 0 | 0.0 | 0 (0.000) |
| xoxb | xoxb- | 40 | 0 | 0.0 | 0 (0.000) |
| AIza | AIza | 40 | 0 | 0.0 | 0 (0.000) |
| glpat | glpat- | 40 | 0 | 0.0 | 0 (0.000) |
| npm | npm_ | 40 | 0 | 0.0 | 0 (0.000) |
| hf | hf_ | 40 | 0 | 0.0 | 0 (0.000) |
| sk_live | sk_live_ | 40 | 0 | 0.0 | 0 (0.000) |
| JWT | JWT | 40 | 0 | 0.0 | 0 (0.000) |
| PEM | PEM | 40 | 0 | 0.0 | 0 (0.000) |


## D13. B6-b — ulusal cep numaralari (SPEC §4: desen once, baglam sonra)

Veri: `gen.nat_phone_docs` (3,000 belge x 2 tasiyici); ulke basina gecerli numara (TR `05xx`, DE `01[567]x`, ES `[67]xxxxxxxx`, JP `0[789]0`, KR `010`, IN `[6-9]xxxxxxxxx`, US `(NXX) NXX-XXXX`; duz ve ayracli yazim). **Baglamli** tasiyici: numaranin yaninda SPEC §4 baglam kelimesi (`tel`, `teléfono`, `電話`, `전화`, `mobile`, `phone`); **baglamsiz**: yok. Recall = numara span'inin tam eslesmesi (tur PHONE_E164). DE SPEC §4'te yoktur; gorev geregi olculur.

| ulke | baglamli n | maskelenen | recall % | %95 GA | baglamsiz n | maskelenen | % |
|---|---|---|---|---|---|---|---|
| TR | 419 | 419 | 100.00 | [99.09, 100.00] | 439 | 0 | 0.00 |
| DE | 439 | 221 | 50.34 | [45.68, 55.00] | 436 | 0 | 0.00 |
| ES | 421 | 421 | 100.00 | [99.10, 100.00] | 413 | 0 | 0.00 |
| JP | 424 | 424 | 100.00 | [99.10, 100.00] | 438 | 0 | 0.00 |
| KR | 460 | 460 | 100.00 | [99.17, 100.00] | 449 | 0 | 0.00 |
| IN | 416 | 416 | 100.00 | [99.08, 100.00] | 453 | 0 | 0.00 |
| US | 421 | 421 | 100.00 | [99.10, 100.00] | 372 | 0 | 0.00 |

DE haric baglamli toplam recall: 2561/2561 = %100.00 (SPEC hedefi >= %95, hedef, olculmedi -> bu olcum).

### Negatifler: FP / 100 KB (SPEC kapisi <= 0.1)

| korpus | boyut | ulusal mobil FP | FP / 100 KB | SPEC kapisi <= 0.1 |
|---|---|---|---|---|
| H1 (D4 korpusu, 'gen.negatives'; baglam kelimesi yok) | 5,115,834 B | 0 | 0.000 | GECIYOR |
| stres: 'gen.phone_negatives' (satirlarin ~%25'i 'phone/mobile/cell/tel/gsm/cep' + 9-11 haneli rastgele sayi; 21,229 baglamli satir) | 5,115,834 B | 4652 | 93.116 | GECMIYOR |

Stres korpusunda baglam kelimeli rastgele sayi satiri basina yanlis maske: 4652/21229 = %21.91; desen kirilimi: ES 1433, IN 2919, JP 23, KR 180, TR 97. Tarama artisi <= %5 kapisi Python'da OLCULMEDI (sure bayt-ozdesligi bozar; M2 Rust olcumu).

## D14. B6-c — `terms.txt` (`terms` parametresi: mask/allow, <= 8 varyant)

Veri: `gen.name_terms(seed, 200)` — 200 kurgusal isim terimi (TR/DE/ES/JA/KO/HI; yaygin ad/soyad havuzlarindan rastgele eslesme; gercek kisi yok). Hepsi ayni anda `terms={'mask': [...]}` olarak yuklenir. Her terim icin tasiyici metinde gen'in KENDI yazdigi bicimler (yazildigi gibi, TR/genel BUYUK, TR/genel kucuk, ASCII katlama, DE `ae/oe/ue`, TR apostrofla ek `Ahmet'in`/`Ayse'ye`) ve bilincli kacak (apostrofsuz cekim `Ahmetin`). Recall = terimin beklenen span'inin tam eslesmesi (tur TERM). Son sutun: `terms={'lower': False}` (OLCUM ADAYI, SPEC degil: kucuk harf varyantlari uretilmez).

| bicim | n | maskelenen (tam span) | recall % | %95 GA | bilincli kacak: yine de maskelenen | recall %, kucuk harf varyanti yok |
|---|---|---|---|---|---|---|
| written | 200 | 200 | 100.00 | [98.12, 100.00] | - | 100.00 |
| tr_upper | 104 | 104 | 100.00 | [96.44, 100.00] | - | 100.00 |
| upper | 29 | 29 | 100.00 | [88.30, 100.00] | - | 100.00 |
| tr_lower | 104 | 104 | 100.00 | [96.44, 100.00] | - | 0.00 |
| lower | 20 | 20 | 100.00 | [83.89, 100.00] | - | 0.00 |
| ascii | 99 | 99 | 100.00 | [96.26, 100.00] | - | 100.00 |
| de_ascii | 30 | 30 | 100.00 | [88.65, 100.00] | - | 100.00 |
| apos | 35 | 35 | 100.00 | [90.11, 100.00] | - | 100.00 |
| miss_noapos | 35 | - | - | - | 0 | - |

| dil | terim | bicim n | maskelenen | recall % |
|---|---|---|---|---|
| tr | 35 | 189 | 189 | 100.00 |
| de | 34 | 174 | 174 | 100.00 |
| es | 35 | 162 | 162 | 100.00 |
| ja | 21 | 21 | 21 | 100.00 |
| ko | 40 | 40 | 40 | 100.00 |
| hi | 35 | 35 | 35 | 100.00 |

Tum beklenen bicimler: 621/621 = %100.00 (SPEC hedefi %100, hedef, olculmedi -> bu olcum); kucuk harf varyanti uretilmezse 497/621 = %80.03.

### Sozluk kelimesiyle cakisan terimler (`Deniz`, `Can`, `Will`, `May`, ...): duz metinde yanlis maske

Veri: `gen.collision_prose(seed, 100)` = 102,433 bayt, 18,490 kelime; gercek isim iceren cumle YOK (can/will/may modal fiilleri, `deniz` = deniz, mark/bill/rose/grace/hope/art sozluk anlamlariyla; `Cancel/Canada/Mayor/Willow` alt-dizi tuzaklari). Terimler: Deniz, Can, Will, May, Bill, Mark, Rose, Grace, Hope, Art. Bu metinde her TERM maskesi yanlis maskedir. Metin 30 cumlelik bir kumeden secildigi ve cumlelerin cogu bu kelimeleri icerdigi icin 'kelime basina' oran **stres** degeridir; yorumlanacak olan terim-kelime esleslerindeki (gecis) orandir.

| terim | metinde sozcuk sayisi (buyuk/kucuk harf fark etmez) | maske: tum varyantlar | % | maske: kucuk harf varyanti yok | % |
|---|---|---|---|---|---|
| Deniz | 310 | 310 | 100.0 | 98 | 31.6 |
| Can | 463 | 463 | 100.0 | 122 | 26.3 |
| Will | 308 | 308 | 100.0 | 0 | 0.0 |
| May | 435 | 435 | 100.0 | 124 | 28.5 |
| Bill | 90 | 90 | 100.0 | 0 | 0.0 |
| Mark | 213 | 213 | 100.0 | 117 | 54.9 |
| Rose | 99 | 99 | 100.0 | 0 | 0.0 |
| Grace | 114 | 114 | 100.0 | 0 | 0.0 |
| Hope | 114 | 114 | 100.0 | 114 | 100.0 |
| Art | 123 | 123 | 100.0 | 0 | 0.0 |
| TOPLAM | 2269 | 2269 | 100.0 | 575 | 25.3 |

Alt-dizi tuzagi (`Can` ⊂ `Cancel`...): 18 tuzak kelimenin (Cancel, Canada, Mayor, Willow, Market, Marketing...) 0'i maskelendi (SPEC kapisi 0).

## OZET

| iddia | konsey/SPEC sayisi | olculen | karar |
|---|---|---|---|
| 11 haneli rastgele ~%1.4 TCKN/Steuer'den gecer (birlesim okumasi) | ~%1.4 | TCKN %0.91, Steuer %0.30, birlesim %1.20 | KISMEN |
| VKN rastgele gecis ~1/10 | ~%10 | %9.98 | DOGRULANDI |
| kart rastgele gecis ~%10 ve yogun-kural turlerinin en yuksegi (SPEC §3.7) | ~%10 (en yuksek) | kart %2.90; yogun-kural turlerinde en yuksek: ES_NIE %3.89 | YANLISLANDI |
| uretec/dedektor ayni kurali okur (bagimsizlik) | %100 | 16/16 tur %100 | DOGRULANDI |
| %30 esik: gercek sutun + 2 rastgele sutun (1/3) yakalanir | yakalar (FN~0) | FN %0 | DOGRULANDI |
| %50 esik ayni senaryoyu kacirir | kacirir | FN %100 | DOGRULANDI |
| %30 esik kacagi yalniz 'onlarca rastgele arasinda tek gercek' (vf=.05/.1/.3) | bilincli kacak: yalniz tek gercek | ort. FN %100 / %100 / %0 | YANLISLANDI (kacak iddiadan genis) |
| n_runs < 8: kural kapali (FN 0), FP = dogal taban | - | FP (vf=0): esik 0.1 %2.01, esik 0.2 %2.01, esik 0.3 %2.01, esik 0.5 %2.01 \| kural acikken %0.68, %0.18, %0.00, %0.00 | OLCULDU (iddia yok) |
| kodda <= 3.2 FP / 100 KB ve A = B (SPEC §7 H1) | <= 3.2; A = B | A (dosya=leaf) 2.703; B (satir=leaf) 2.703 | DOGRULANDI |
| recall guclu >= %99 (holdout) | >= %99 | sinif %100.00 (n=15783); en kotu CREDIT_CARD %100.0; gate alti hucre/satir: 0 | DOGRULANDI |
| recall zayif+baglam >= %97 (holdout) | >= %97 | sinif %100.00 (n=1497); en kotu IN_AADHAAR %100.0; gate alti hucre/satir: 0 | DOGRULANDI |
| recall anahtar-atama (yalniz keyed=True span'ler) >= %95 (holdout) | >= %95 | sinif %99.45 (n=1451); en kotu SECRET_ASSIGNED %99.4; gate alti hucre/satir: 0 | DOGRULANDI |
| recall anahtar-atama, TUM etiketli span'ler (gen etiketi) | >= %95 | %73.12 (n=6172); anahtarsiz 1644 span'in 0'i maskelendi | YANLISLANDI |
| restore(redact(x)) == x | her belge | 0 ihlal | DOGRULANDI |
| redact deterministik (bayt-ozdes) | her belge | 0 ihlal | DOGRULANDI |
| redact sonrasi ozgun deger kalmaz | 0 sizinti | 0 (tam tespit edilmis halde kalan) + 4542 (D5 kaciklari) | KISMEN |
| StreamRestorer her bolunmede dogru | 0 ihlal | 0 (2-parca + rastgele), 0 (karakter karakter) | DOGRULANDI |
| max_holdback <= L_MAX (<= 25) | <= 21 (SPEC tavani 25) | 20 bayt; ref placeholder en uzunu 21 bayt; L_MAX = 21 | DOGRULANDI |
| bozulmus placeholder restore edilmez | dokunmaz | 0 ihlal / 1000 mutasyon | DOGRULANDI |
| kacisli HAM metin decode edilmeden eslesmez (decode sart) | eslesmez | taban %92.48 -> ascii=True %77.97, ascii=False %83.28 | DOGRULANDI |
| tam genislik rakamli kimlikler fold ile yakalanir | fold (§3.3) | recall %87.56 (taban %87.56) | DOGRULANDI |

### Tur-10 kural onerileri

| kural onerisi | olculen FN/FP | karar |
|---|---|---|
| fixed30 (SPEC §3.7: gecen orani < %30 ise baglam) | FN ort. (vf<=.1, n>=20) dense %100.0 / mixed %100.0; FN(n=100,vf=.05) %100 / %100; rastgele-only FP dense %0.00 / mixed %0.12; kod FP/100 KB A 0.000, B 2.703; perf C4 (FN<=%10, n>=30, vf<=.1): gecmedi | RED (C1 FN(n=100,vf=.05)>%5; C3 H1: A != B veya > 3.2) |
| excess (sec: gecen >= 2 ve oran > 3 x p) | FN ort. (vf<=.1, n>=20) dense %51.9 / mixed %53.2; FN(n=100,vf=.05) %52 / %52; rastgele-only FP dense %0.33 / mixed %0.44; kod FP/100 KB A 0.320, B 2.703; perf C4 (FN<=%10, n>=30, vf<=.1): gecmedi | RED (C1 FN(n=100,vf=.05)>%5; C2 rastgele-only FP>%0.3; C3 H1: A != B veya > 3.2) |
| binom (detect: binom ust kuyrugu < 0.001) | FN ort. (vf<=.1, n>=20) dense %56.8 / mixed %57.5; FN(n=100,vf=.05) %63 / %64; rastgele-only FP dense %0.00 / mixed %0.09; kod FP/100 KB A 0.000, B 2.703; perf C4 (FN<=%10, n>=30, vf<=.1): gecmedi | RED (C1 FN(n=100,vf=.05)>%5; C3 H1: A != B veya > 3.2) |
| always (yogunluk kurali yok; taban) | FN ort. (vf<=.1, n>=20) dense %0.0 / mixed %0.0; FN(n=100,vf=.05) %0 / %0; rastgele-only FP dense %2.49 / mixed %2.80; kod FP/100 KB A 2.703, B 2.703; perf C4 (FN<=%10, n>=30, vf<=.1): gecti | RED (C2 rastgele-only FP>%0.3) |
| atama anahtari: SPEC §3.8 tam kural (spec) — r10 'pass' + '_TOKEN'/'_KEY' dahil | recall keyed %99.67 (spec) / %100.00 (old) / %100.00 (bare); tumu %73.12 / %73.36 / %73.36; negatif FP/100 KB 0.000 / 0.000 / 0.000; iyi huylu ad havuzu yanlis maske 15 / 18 / 36 (/74); gizli ad atlanan 16 / 17 / 3 (/80) | KABUL (spec); tumu payda %73.1 < %95 (anahtarsiz atama kapsam disi, gate degil) |
| placeholder kisa TYPE kodu; L_MAX tablodan (r10-detect/proto/perf/sec) | L_MAX 21; en uzun placeholder 21 bayt; max_holdback 20 | KABUL |
| decode + ofset haritasi: 'detect_escaped' (r10-proto D3, r10-advocate) | kume farki 0 belge-varyanti (ensure_ascii=True: 0; ensure_ascii=False: 0; ensure_ascii=True + emoji onek (surrogate cifti): 0); etiketli recall duz %92.48 -> kacisli %92.48 | KABUL |
| VKN ve PAN baglam sartli (konsey karari) | baglamsiz maske VKN 0/2000, PAN 0/2000; baglamli VKN 2000/2000, PAN 2000/2000 | KABUL |
| '%s' alt dizgisi artik degeri reddetmez (yalniz tam sablon) | D2 SECRET_ASSIGNED basarisiz 0/20000 | KABUL |

### B3-B6: SPEC §10'da 'olculmedi' kalan maddeler

| madde | olculen | karar |
|---|---|---|
| B3 vault-pass, cap sonrası sızıntı (SPEC §10-B3: 'ölçülmedi') | 2. turda maskesiz kalan / yerlestirilen (guclu kimlikler, N=500/2000/10000): (a) cap 1024 266/600 / 416/600 / 574/600; (a) cap 4096 266/600 / 245/600 / 445/600; (b) hash 59/600 / 50/600 / 91/600 (kalanin tamami harfli kimlik: IBAN/DNI, N=10000'de 91/127); (b+) 0/600 / 0/600 / 0/600. Bosluk/tire ayracli yazim (a)'da cap'ten bagimsiz 749/749 sizdi. Zayif turler vault'taysa (N=500/1500): (a) 1024 266/600 / 379/600, (b) 0/600 / 0/600 -> baglamsiz yakalaniyor (yalniz cap/literal engeli). | KURAL DEĞİŞMELİ: §10-B3 önerisi (b) tek başına yetmez: rakam-dizisi sızıntısı 0 ama harfli kimlikler (IBAN/DNI/NIE) AC literal'i kalıp cap sonrası sızıyor; alnum kimlikler de HashMap'e alınınca (b+) tüm N'de 0 |
| B4 anahtar listesi: SPEC §3.8 tam kural (ölçülmedi) | ad havuzu (74 iyi huylu / 80 gizli; yalniz ad etkisi): spec yanlis maske 15/74, atlanan gizli 16/80; old 18/74, 17/80; bare 36/74, 3/80; specn(aday) 15/74, 12/80. Etiketli korpus recall keyed (n=4528) spec %99.67 (holdout %99.45), old %100.00, bare %100.00; tumu spec %73.12; negatif FP/100 KB spec 0.000, old 0.000, bare 0.000. SPEC'in turetimi (§3.8 'iyi huylu 0/14, kacan yalniz license_key'): havuzdaki 11 eski iyi huylu adin 0'i, 8 eski gizli adin kacani: license_key. | SPEC'E GİRSİN (kapı tutuyor: keyed ≥ %95, negatif 0); SPEC SAYILARI DÜZELTİLMELİ (keyed %100 → %99.67; iyi huylu havuzda 15/74 yanlış maske, hepsi 'passw'/'pwd'/'secret'/'credential'/'api_key' alt dizisinden); KURAL DEĞİŞMELİ (küçük): ad snake_case normalizasyonu 4 gizli adı daha yakalıyor, yeni yanlış maske 0 |
| B5 iki kat JSON + yapılandırılmış yaprak (SPEC §10-B5: 'ölçülmedi') | (a) iki kat JSON (5000 belge x 2 kacis): tek kat span kumesi farki 0; iki kat 'union' 508 belge-varyantinda fark, 184'inde maskeli JSON bozuk, kacisli recall %90.33 (kacissiz %92.48); 'inner' 0 fark, 0 bozuk, recall %92.48. (b) yapilandirilmis yaprak (4,000 pozitif): bugun kacan 3425 (%85.6; zayif turler+atama 3425/3429), oneriyle 6 (%0.15); negatif: tetiklemeyen ad 27/11117 (bugun 27), baglam kelimeli ad 168/6044 (%2.78), SPEC §3.8'i tetikleyen iyi huylu ad 1998/2839 (%70.4). | KURAL DEĞİŞMELİ: (a) §3.2 birleşimi 'union' JSON'u bozuyor → iç span'le kesişen dış span atılmalı ('inner': 0 fark, 0 bozuk); (b) SPEC'E GİRSİN (kaçak %85.6 → %0.15); bedel B4 ile aynı: anahtar adı §3.8'i tetikleyen iyi huylu yaprakların %70'ı, baglam kelimeli adlarda %2.78 maskelenir |
| B6-a SECRET_PREFIXED kural bazında recall (SPEC §7/§10-B6: tek sınıf ölçüldü) | 13 kural, n=602-670/kural, en dusuk recall %100.00 (gate >= %99.5; gate alti kural: yok); near-miss 0/520 maskelendi; negatif korpus 0 isabet (0.000 / 100 KB) | SPEC'E GİRSİN (kural başına kapı tutuyor) |
| B6-b ulusal cep numaraları, kapı ≤ 0.1 FP/100 KB (SPEC §4/§7: 'gate'e bağlı') | baglamli recall (DE haric 6 ulke): 2561/2561 = %100.00 (ulke basina n>=416); DE (SPEC'te desen yok) %50.3 (yalniz 11 haneli '015x', KO deseninden); baglamsiz maske 0/3000. FP/100 KB: H1 0.000 (kapi <= 0.1: gecer, ama H1'de baglam kelimesi yok = bos gecis); baglam kelimeli rastgele-sayi stres korpusu 93.1 (ulke: ES 28.68, IN 58.43, JP 0.46, KR 3.60, TR 1.94); baglam kelimeli rastgele sayi satirinda yanlis maske %21.9 | KURAL DEĞİŞMELİ (kapı tanımı): H1'de geçiyor ama boş; bağlam kelimeli negatiflerle hiçbir ülke ≤ 0.1 tutmuyor → kapı kuralıyla v0.1'de OFF; recall bağlamlı %100 (karar sahibi: OFF mu, bağlam-kelimesi yakınlığı sıkılaştırması mı) |
| B6-c terms.txt varyantları (SPEC §7: 'hedef, ölçülmedi') | 200 terim x TR/DE/ES/JA/KO/HI, 621 beklenen bicim: recall 621/621 = %100.00; apostrofsuz cekim (bilincli kacak) 0 maskelendi; alt-dizi tuzagi 0/18 maskelendi. Sozluk kelimesiyle cakisan 10 terimde (2269 sozcuk / 18,490 kelime) duz metinde yanlis maske: tum varyantlar 2269 (%100.0 sozcuk), kucuk harf varyanti yok 575 (%25.3); kucuk harf varyantsiz recall %80.03 (kucuk harf bicimleri 0/124) | SPEC'E GİRSİN (varyant recall %100, tuzak 0); KURAL DEĞİŞMELİ: sözlük kelimesi terimlerde küçük harf varyantı |

## SPEC↔REF FARKI

Kapatilan farklar (ref SPEC'e cekildi):

- §3.7: `ref.detect` varsayilani yogunluk kurali YOK (`always`); `fixed30/excess/binom` yalniz `density_rule=` ile, verify.py karsilastirmasi icin.
- §3.8 anahtar kurali: AC-B altdizileri (`passw pwd secret` | `api_key apikey private_key access_token auth_token credential`), tam parca `pass` (`_ - .` ve camelCase siniri, rakam siniri bolmez), BUYUK harfli env `_TOKEN`/`_KEY` soneki; cipli `token`/`key`/`auth`/`private` parcalari ve `BENIGN` son ek listesi (`id name url hash ...`) kalkti. Eski kurallar `key_rule='old'|'bare'` ile durur.
- §3.8 deger kurali: grup A (`passw|pwd|secret|pass`) >= 8, rastgelelik yok; grup B >= 16 + rakam + Shannon >= 3.5 (yalniz-hex 3.0); <= 150; 5 tam-bicim sablon + `process.env.`/`os.environ[`; tek-karakter tekrari, ardisik dizi, `changeme`/`password`/`example`, UUID; hash baglami (satirda `integrity checksum digest hash commit rev etag nonce resolved`, `sha1-/sha256-/sha512-`, kelime sinirli). Spec kuralindan kalkan ref-only korumalar (old/bare kuralinda duruyor): `(` `)` `]` ile biten deger, `://` iceren (`@`'siz) deger, `null none undefined true false redacted xxx *** your_ change_me getenv`, 40/64 hex'in her zaman reddi, `%s` sablonu.
- §3.5 onek secret'lar: uzun (>= 6 karakter) onekte sol sinir aranmaz; `sk_live_` ailesi ve `github_pat_` icin min govde 20.
- §3.3 fold: U+FF01-FF5E tamami ASCII'ye (eskiden yalniz rakam ve U+FF0D); `ー ‐ ‑ –` -> `-`.
- §3.4 rakam-dizisi ayraclari: U+00A0, U+202F, U+3000 eklendi (eskiden yalniz bosluk ve tire).
- §4 zayif turlerin baglam listeleri (VKN, PAN, JP, KR, Aadhaar, ulusal mobil) SPEC listeleriyle birebir (ref'te genisti: `kimlik`, `identity`, `whatsapp`...).
- §4 ulusal mobil: desen once (TR `05xx`, ES `[67]x`, JA `0[789]0`, KO `01x`, IN `[6-9]x`, US `(NXX) NXX-XXXX`), baglam sonra; eskiden 10-11 haneli her sayi + baglam; `+CC` telefon alt siniri 8 -> 7 hane.
- §8 `terms`: `mask`/`allow`, <= 8 varyant (`term_variants`), Latin icin alnum-olmayan sinir, Han/Kana/Hangul/Devanagari sinirsiz >= 2, Latin < 3 harf ve > 512 satir hatasi.
- §3.2/§3.9: `detect_escaped` re-entrant (derinlik cap 2, ofset haritasi bilesimi, birlesim).

KALAN farklar (neden ile; kapatilmadi):

- §3.4 `.` rakam ayraci ve zero-width (U+200B/C/D, FEFF) yoksayma ref'te YOK. Neden: `.` ondalik/us komsuluk kuralina (§3.5) cakisir ve oncelik belirsiz; zero-width ofset haritasini degistirir. Etkisi olculmedi.
- §3.8 '<= ~25 byte icinde operator': ref ad belirtecinin hemen ardindan operator ister (araya kelime girmez). Neden: 25 byte penceresi duz yazida `secretary of state: ...` gibi eslesir; olculmedi. SPEC'e 'AC-B hit'ini iceren ad belirtecinden hemen sonra' yazilmasi onerilir (olculmeden).
- §3.8 hash baglami iki cumlesi tek kural (baglam = listedeki kelimeler, kelime sinirli); `rev` alt-dizi degil kelime olarak aranir (`prev_password` reddedilmez). SPEC belirsiz; yorum.
- §3.5 belge degerleri allowlist'i (~50 kayit) ref'te YOK: `AKIAIOSFODNN7EXAMPLE`, `12345678950` maskelenir ve ref oz-testleri bu vektorlere dayanir. Neden: rastgele veride tetiklenmez; eklemek test vektorlerini kirar.
- §3.5 ~45 prefix kurali / Shannon tabani kural basina 2.0-3.0: ref 30 onek literal'i + JWT/PEM/DB-URL/Bearer, tek Shannon tabani 2.5; base64 literal hit'i, yuruyus cap'leri (512 B / 256 B / 8 KB / 16 KB) ve validator is butcesi (8 x) yok.
- §3.5 sinir: hex run >= 16, base64 run >= 24 ve us/`0x` komsulugu ref'te yok (ref: 40/64 hex, UUID, `sha*-` ve ondalik komsulugu). H1 kapisini etkilemedi (D4: 135 isabet, A = B).
- §3.6 pencere ref'te karakter (spec: byte); ASCII baglam kelimeleri kelime-sinirli (spec yalniz 'case-insensitive' der).
- §3.4 rakam-dizisi uzunlugu 8-19 / ref 9-19 (9 yalniz ES mobil icin); IBAN/DNI/NIE/GSTIN/PAN spec'te run'in sol/sag 1-5 buyuk harfine bakilarak, ref'te belirtec tabanli (`iban_end`, 9 karakterlik DNI/NIE belirteci).
- §3.9 overlap: `ref.resolve` kismi kesisimde dusuk oncelikliyi atar (spec: birlesim); birlesim yalniz `merge_spans` ile (`detect_leaf`, `detect_escaped`).
- §3.10 vault-pass: `ref.redact` her vault degerini tam eslestirir; birim/`first_unit`, yayilim sarti (>= 8 byte, SECRET icin rakam + 2 sinif), cap 1024, turev formlar (base64/percent) ref'te yok. B3 olcumu `ref.vault_spans` (cap'li / hash) ile ayri yapilir.
- §3.1-§3.2 walker ve leaf siniflari: ref tek duz metin tarar; JSON key'leri ref'te duz metindir (spec: key taranmaz). `detect_leaf` spec onerisini (B5) olcer, spec metni degil.
- §4 IBAN ~80 ulke / ref 55 ulke uzunluk tablosu; SSN (NATID) ref'te YOK; KR RRN spec'te 'tireli', ref tiresiz 13 haneyi de baglamla kabul eder; DE ulusal mobil spec'te yok (D13 olcer: yalniz KO desenine uyan 11 haneliler).

## BULGULAR

1. DUZELTILDI (gen.py): `gen.dense_leaf(..., 9, ..., 'ES_DNI')` eskiden ValueError veriyordu (isdigit kosulu); simdi 200 satirlik leaf'te 100 gecerli DNI, ES_NIE icin 100 span uretiyor; D3/D3' dogrudan gen.dense_leaf kullanir.
2. DUZELTILDI (ref.py): SPEC §4 VKN ve PAN'i baglama baglar; ref artik bunlari baglamsiz maskelemiyor: baglamsiz cumlede gecerli VKN 0/2000, gecerli PAN 0/2000 maskelendi (eskiden 2000/2000); baglamla (`vergi no:` / `PAN`) VKN 2000/2000, PAN 2000/2000 maskelendi.
3. D2: 16 turun hepsi %100 (20,000/tur); SECRET_ASSIGNED 0/20000 sapma (SPEC §3.8 degerlendirmesi, grup A kurali).
4. SECRET_ASSIGNED recall'u (D5') SPEC §3.8 tam kuraliyla: keyed %99.67 (n=4528; eski kural %100.00), holdout %99.45; tumu %73.12 (n=6172); anahtarsiz 1644 span'in 0'i maskelendi. Kacan keyed span'ler B grubu anahtarlarda (`AUTH_TOKEN`) rakamsiz ya da dusuk entropili degerlerdir (SPEC §3.8: >= 16 + rakam + Shannon >= 3.5).
5. ref.py placeholder'i SPEC §3.11'e cekili (TYPE kodu tablosu, base32lower id): L_MAX = 21 (tablodan turetilir), korpusta en uzun placeholder 21 bayt, max_holdback 20 bayt.
6. Redact sizintisi: 4542 etiketli deger D5'te tam tespit edilemedigi icin cikista kaldi (ayrinti D5 hucreleri); tam tespit edilmis degerlerde sizinti 0.
7. Decode adimi SART: kacisli ham metinde recall %92.48 -> %77.97 (ensure_ascii=True) / %83.28 (False); 1318 belgede span kumesi tabandan farkli (D7). `detect_escaped` ile (D7') 0 belge-varyantinda fark kaldi.
8. H1 negatiflerinde FP/100 KB (D4): dosya=leaf 2.703, satir=leaf 2.703 (SPEC §7: A = B ve <= 3.2); D4' dort kuralda A/B: fixed30 0.000/2.703; excess 0.320/2.703; binom 0.000/2.703; always 2.703/2.703. Yaprak bolunmesinden bagimsiz tek kural `always`.
9. Yogunluk kurali (D3, fixed30 esik taramasi): FN adim fonksiyonu; ort. FN vf=.1'de esik 0.1 %0, esik 0.2 %98, esik 0.3 %100, esik 0.5 %100; vf=.3'te esik 0.1 %0, esik 0.2 %0, esik 0.3 %0, esik 0.5 %100; 1/3 senaryosunda 0.1 %0, 0.2 %0, 0.3 %0, 0.5 %100.
10. Yogunluk kurallari (D3'): gercek orani <= %10 sutunlarda ort. FN (dense / mixed): fixed30 %100.0 / %100.0; excess %51.9 / %53.2; binom %56.8 / %57.5; always %0.0 / %0.0; rastgele-only FP (dense / mixed): fixed30 %0.00 / %0.12; excess %0.33 / %0.44; binom %0.00 / %0.09; always %2.49 / %2.80.
11. Davranis degisiklikleri (sayi icermez): `ref.detect` varsayilani SPEC §3.7 (yogunluk kurali yok); anahtar kurali SPEC §3.8 tam kural (`key_rule`); weak baglam listeleri ve ulusal mobil deseni SPEC §4; `terms`, `detect_leaf`, re-entrant `detect_escaped`, `vault_spans` eklendi; ayrinti 'SPEC↔REF FARKI' bolumunde.
12. Etiket-turu uyusmazligi (span ayni, tur farkli): 35 adet (TCKN/Steuer-ID cakisimi tipik).

SPEC §3.7 KARARI (olcumle uyumlu): yogunluk kurali YOK (`always`). FN: n=100, vf=.05 sutununda always dense %0 / mixed %0 (fixed30 %100 / %100; excess %52 / %52; binom %63 / %64); gercek orani <= %10 sutunlarda ortalama FN always %0.0 (fixed30 %100.0; excess %52.5; binom %57.2). Bedel: rastgele-only FP dense %2.49 / mixed %2.80; kod FP A 2.703 = B 2.703 / 100 KB; yaprak bolunmesinden bagimsiz tek kural always (fixed30 A 0.000 / B 2.703; excess A 0.320 / B 2.703; binom A 0.000 / B 2.703); tur kirilimi (dense, n=100, vf=.05): dusuk-p turlerde (TCKN, Steuer-ID) FN %0, yuksek-p turlerde (kart, DNI, NIE) FN %0.

## SPEC'E ONERILEN DEGISIKLIKLER

Her madde: SPEC yeri, TAM degistirme cumlesi, dayandigi sayi (SONUC.md bolumu). Hepsi Python referansinda olculmustur; Rust urunu icin kanit degildir.

1. **§3.10 (yayılım cap'i cümlesi, B3)** — "Yayılan değer cap'i (1024) yalnız Aho-Corasick'e giren secret ve terim literal'leri içindir; rakamlı ve harfli (alnum, ≤ 34 karakter) strong-checksum kimlik değerleri ve context'li kimlik değerleri vault'ta normalize edilmiş biçimleriyle (ayraç ve fold atılmış) bir `HashMap`'te tutulur, leaf'teki aday run'ları bu sözlükte O(1) aranır ve sayıca sınırlanmaz (serve vault cap'i 65 536 geçerli kalır)." — dayanak: D9: (a) cap 1024 N=2000/10000'de 416/600 ve 574/600 sızar, cap 4096 245/600 ve 445/600; yalnız rakam-dizisi hash'i (b) 91/600 (hepsi harfli kimlik), alnum hash (b+) her N'de 0/600; ayraçlı yazımda (a) cap'siz bile 749/749 sızar
2. **§10-B3 son cümlesi ('Ölçülmedi.')** — "Ölçüldü (SONUC.md D9): cap 1024 ile N=2000 geçerli kimlikli dökümde 2. turda açık yazılan 600 değerin 416'ü, N=10000'de 574'ü maskesiz gider; zayıf türlerde (JP/KR/Aadhaar) vault'taysa bağlamsız yakalanır, cap'ten sonra yakalanmaz; karar: hash araması alnum kimlikleri de kapsar (§3.10)." — dayanak: D9 zayıf türler N=1500: (a) 379/600, (b) 0/600
3. **§3.8 (son iki cümle: 'Ölçüm (...D5')...' ve 'Ad sondası: ...')** — "Ölçüm (ölçüldü, Python referansı, experiments/SONUC.md D5', D10): anahtar adı değerden önce gelen span'lerde recall %99.67 (n=4528; hold-out %99.45, n=1451; kaçanlar `AUTH_TOKEN` gibi B grubu adlarda rakamsız ya da düşük entropili değerler); tüm etiketli atanmış secret'larda %73.12 (n=6172); negatif korpusta FP 0.000 / 100 KB. Ad havuzu: 74 iyi huylu adın 15'i maskelenir (`secretary`, `secret_name`, `secret_manager_region`, `password_policy`, `password_min_length`, `password_field`, `password_reset_url`, `show_password`, `forgot_password_link`, `passwordless`, `credentials_path`, `credential_provider`, `OLDPWD`, `PWD`, `api_key_header`); 80 gizli adın 16'ı atlanır (`encryption_key`, `signingKey`, `license_key`, `passphrase`, `PASSPHRASE`, `apiToken`, `accessToken`, `authToken`, `x-api-key`, `privateKey`, `bearer_token`, `refresh_token`, `deploy_key`, `master_key`, `hmac_key`, `session_key`). Çıplak `key`/`token`/`auth` alınırsa iyi huylu 36/74 maskelenir, eski `token`/`auth`/`private` parçalarıyla 18/74." — dayanak: D5', D10 (spec/old/bare, aynı havuzlar)
4. **§3.4 AC-B ve §3.8 (anahtar adı eşleşmesi)** — "AC-B eşleşmesinden önce anahtar adı küçük harfli snake_case'e normalize edilir (`-` ve `.` → `_`, camelCase sınırı → `_`): `privateKey`, `accessToken`, `authToken`, `x-api-key` tetikler; `passw`/`pwd`/`secret` ve büyük harfli env `_TOKEN`/`_KEY` kuralları değişmez." — dayanak: D10: atlanan gizli ad 16 → 12/80, yanlış maske 15 → 15/74; D5' keyed recall %99.67 → %99.67; negatif FP 0.000
5. **§3.2 (JSON-in-string maddesi; 'İkinci kat çözme ölçülmedi' ve 'span'leri §3.9 ile birleşir')** — "İç JSON metnindeki her string value'nun taranması re-entrant sürer (derinlik cap 2); iç taramanın span'iyle kesişen dış (düz metin) taraması span'i atılır, kesişmeyen dış span'ler korunur, birleşim (§3.9) yalnız iç span'ler arasında kalır. İkinci kat çözme ölçüldü: iki kat gömülü JSON'da recall tek katla aynıdır." — dayanak: D11: 5000 belge x ensure_ascii True/False; `union` (SPEC bugün) 508/10000 belge-varyantında span kümesi farkı, 184'inde maskelenmiş JSON bozuk (kaçış dizisi bölünüyor), recall %92.48 → %90.33; `inner` 0 fark, 0 bozuk, recall %92.48
6. **§3.2 / §3.6 / §3.8 (yapılandırılmış leaf; §10-B5 önerisinin hükmü)** — "Bir string value'nun kendi JSON key adı o leaf için atama anahtarı (§3.8 kuralı: `passw`/`pwd`/`secret`/`pass` değer ≥ 8; diğer anahtarlar ≥ 16 + rakam + Shannon) ve bağlam kelimesi (§3.6: key adında `_`, `-`, `.` ve camelCase sınırı boşluğa çevrilir) sayılır; key adı başka bir leaf'e taşınmaz. Gemini'de zorunlu, diğer dialect'lerde `tool_use.input` / `function.arguments` için geçerlidir." — dayanak: D11 (b): bugün kaçak %85.6 (zayıf türler ve atama %100, TCKN %0) → %0.15; bedel: §3.8'i tetikleyen iyi huylu key adlarında %70.4 (B4 ile aynı ad kümesi), baglam kelimeli adlarda (`uid`, `pan`, `cell`, `mobile`...) %2.78 (PHONE 158, Aadhaar 1), diğer iyi huylu adlarda sayı tabanı %0.24
7. **§7 tespit gate tablosu, 'Prefix secret' satırı, Referans ve Negatif sütunları** — "Referans: kural başına %100 (13 kural, n=602–670, en düşük Wilson alt sınırı %99.37); Negatif gate'i: sahte-secret'ta 0 maske (referans 0/520 near-miss, kod korpusunda 0 isabet)." — dayanak: D12: sk-ant, sk-proj, ghp, github_pat, AKIA, xoxb, AIza, glpat, npm, hf, sk_live, JWT, PEM; kısa gövde, düşük entropi, sol sınır ihlali, alg'siz JWT, PUBLIC KEY/CERTIFICATE
8. **§7 tespit gate tablosu, 'Ulusal mobil' satırı (Negatif gate'i) ve §4 'Ulusal mobil' Default sütunu** — "Negatif gate'i: H1 **ve** bağlam kelimesi (`tel`, `phone`, `mobile`, `cell`, `gsm`, `cep`...) taşıyan 9–11 haneli rastgele sayı satırları içeren korpusta ülke başına ≤ 0.1 FP / 100 KB; H1 tek başına yeterli değildir (bağlam kelimesi içermediği için boş geçer). Referans: bağlamlı recall %100.0 (TR/ES/JA/KO/IN/US); stres korpusunda ülke başına FP/100 KB ES 28.68, IN 58.43, JP 0.46, KR 3.60, TR 1.94 (hepsi > 0.1) → Default: v0.1'de OFF." — dayanak: D13: H1 0.000; stres 93.1/100 KB (4652/21229 bağlamlı satır); tarama artışı ≤ %5 Python'da ölçülmedi
9. **§8 `terms.txt` (varyant cümlesi)** — "Yüklemede literal başına ≤ 8 deterministik varyant: yazıldığı gibi; BÜYÜK harf (TR ve genel kuralla: `Deniz` → `DENİZ`, `DENIZ`); ASCII katlama (`Ayse Yilmaz`; DE için `Mueller`). Büyük harfle başlayan Latin terim için küçük harf varyantı üretilmez (`Deniz` → `deniz` yok); küçük harfli yazımı da isteyen kullanıcı terimi küçük harfle ayrı satır olarak yazar." — dayanak: D14: sözlük kelimesi çakışmasında yanlış maske 2269 → 575 (2269 sözcükte; %100.0 → %25.3); bedel: küçük harf biçimlerinin recall'u 124/124 → 0/124, diğer tüm biçimler %100 kalır; ölçülmedi: gerçek metinde sözlük kelimesi olmayan adların küçük harf yazımı
10. **§7 tespit gate tablosu, `terms.txt` satırı (Referans sütunu)** — "Referans: üretilen tüm varyantlarda %100 (621/621; 200 terim, TR/DE/ES/JA/KO/HI, apostrofla ek dahil); apostrofsuz çekim bilinçli kaçak (0/35 maskelendi); alt-dizi tuzağında 0 maske (0/18)." — dayanak: D14
11. **§1 ('Tanımadığını gizleyemez' paragrafı), §3.3 ve §11 sayıları (ref SPEC'e hizalanınca değişti)** — "Aynı 20,000 belgede 59,885 etiketli değerin 4542'i maskelenmeden kaldı; tam tespit edilmiş değerlerde sızıntı 0. Kalanlar: anahtar adı olmayan atanmış secret 1644, §3.8 B grubu değer kuralıyla (≥ 16 + rakam + Shannon) kaçan anahtarlı atanmış secret 15, yanında tetikleyici olmayan My Number 1260, RRN 497, PAN 394, VKN 384, Aadhaar 348. Decode edilmeden taranınca recall %92.48 → %77.97 (`ensure_ascii=True`). Keyword-assignment: anahtarlıda %99.67 (n=4528), tümünde %73.12 (n=6172)." — dayanak: D5, D6-c, D7, D5' (aynı korpus corpus(5001, 20000); eski değerler: 4525, %92.50 → %77.70, %100 / %73.4)
