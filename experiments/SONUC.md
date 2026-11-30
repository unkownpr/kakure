# SONUC — tasarim konseyi sayisal iddialarinin rastgele veriyle olcumu (tur-11: referans <-> SPEC hizalama ve turetim olcumleri dahil)

Uretici: `experiments/verify.py` (sabit seed'ler, stdlib). Hiz/bellek OLCULMEDI. Bu dosyadaki her sayi verify.py ciktisidir. Ornek sayilari: D1 200,000/tur, D2 20,000/tur, D3 50 seed/hucre, D3' 50 seed/hucre, D4 ve D4' 100x50 KB, D5 ve D5' 20,000 belge, D6 20,000 belge (stream 2,000, mutasyon 1,000), D7 ve D7' 5,000 belge, D9 3 seed x N (her seferinde 200 yerlestirme), D10 74+80 ad x 200 deger, D11 5,000 belge x 2 kacis ve 4,000+20,000 yaprak, D12 20,000 belge, D13 3,000 belge x 2 tasiyici ve 100x50 KB, D14 200 terim. Tur-11: D10b 168+261 ad, D12b 43 kural x 100, D15 1,500/hucre, D16 2 seed x N, D17 1,666 belge, D18 20,000 JSON, D19 400 oturum x 4 tur, D20 1,000/tur.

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

Veri: `gen.corpus(5001, 20,000)` (D5 ile ayni), yalniz SECRET_ASSIGNED etiketli span'ler; tam span eslesmesi. **keyed** payda = gen `assigned_keyed` True (anahtar adi degerden once yazilmis, KEYS = DB_PASSWORD, API_SECRET, SECRET_KEY, AUTH_TOKEN, REDIS_PASSWORD, JWT_SECRET, SMTP_PASS, CLIENT_SECRET); **tumu** = keyed + anahtarsiz/deger-sonrasi anahtarli. Kurallar: **spec** = SPEC §3.8 tam kural (ref varsayilani); **old** = eski ref kurali (ad parcalari `pass passwd password pwd secret token key(yalniz api+key) apikey auth credential(s) private`, BENIGN son ekleri); **bare** = old + cipli `key` parcasi; **nonorm** = spec eksi ad normalizasyonu (SPEC §3.4: literal listesi eslesmeden once ad snake_case yapilir; `signingKey`, `accessToken`, `x-api-key`); **nosuffix** = spec eksi BUYUK harfli env `_TOKEN`/`_KEY` soneki.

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
| nonorm | keyed | 4528 | 4513 | 99.67 | [99.45, 99.80] |
| nonorm | tumu | 6172 | 4513 | 73.12 | [72.00, 74.21] |
| nonorm | keyed-holdout | 1451 | 1443 | 99.45 | [98.92, 99.72] |
| nosuffix | keyed | 4528 | 4513 | 99.67 | [99.45, 99.80] |
| nosuffix | tumu | 6172 | 4513 | 73.12 | [72.00, 74.21] |
| nosuffix | keyed-holdout | 1451 | 1443 | 99.45 | [98.92, 99.72] |
| narrow | keyed | 4528 | 4500 | 99.38 | [99.11, 99.57] |
| narrow | tumu | 6172 | 4500 | 72.91 | [71.79, 74.00] |
| narrow | keyed-holdout | 1451 | 1441 | 99.31 | [98.74, 99.63] |

- keyed kacan ornegi (spec): code `AUTH_TOKEN = "<<QEz-fXfVc*FNZHod-.O%>>"<NL>const queue = "DE629347`
- keyed kacan ornegi (spec): json_log `e","data":{"AUTH_TOKEN":"<<UqDJQEZgnh^zBU^SR>>"},"ts":79964}<NL>{"event":"`
- keyed kacan ornegi (spec): json_log `g":"login","AUTH_TOKEN":"<<Ti^GTnTLmj^j^%xugEYQnHqmBQ>>","req":"queue"}<NL>{"level"`
- keyed kacan ornegi (nonorm): code `AUTH_TOKEN = "<<QEz-fXfVc*FNZHod-.O%>>"<NL>const queue = "DE629347`
- keyed kacan ornegi (nonorm): json_log `e","data":{"AUTH_TOKEN":"<<UqDJQEZgnh^zBU^SR>>"},"ts":79964}<NL>{"event":"`
- keyed kacan ornegi (nonorm): json_log `g":"login","AUTH_TOKEN":"<<Ti^GTnTLmj^j^%xugEYQnHqmBQ>>","req":"queue"}<NL>{"level"`
- keyed kacan ornegi (nosuffix): code `AUTH_TOKEN = "<<QEz-fXfVc*FNZHod-.O%>>"<NL>const queue = "DE629347`
- keyed kacan ornegi (nosuffix): json_log `e","data":{"AUTH_TOKEN":"<<UqDJQEZgnh^zBU^SR>>"},"ts":79964}<NL>{"event":"`
- keyed kacan ornegi (nosuffix): json_log `g":"login","AUTH_TOKEN":"<<Ti^GTnTLmj^j^%xugEYQnHqmBQ>>","req":"queue"}<NL>{"level"`
- keyed kacan ornegi (narrow): code `AUTH_TOKEN = "<<QEz-fXfVc*FNZHod-.O%>>"<NL>const queue = "DE629347`
- keyed kacan ornegi (narrow): json_log `e","data":{"AUTH_TOKEN":"<<UqDJQEZgnh^zBU^SR>>"},"ts":79964}<NL>{"event":"`
- keyed kacan ornegi (narrow): json_log `,"ts":2291,"SECRET_KEY":"<<OWr^m-X_%DTBjXGa.B>>"}`

Negatiflerde (D4 korpusu, dosya = yaprak) SECRET_ASSIGNED yanlis pozitifi (FP / 100 KB): spec 0.000 (0 isabet), old 0.000 (0 isabet), bare 0.000 (0 isabet), nonorm 0.000 (0 isabet), nosuffix 0.000 (0 isabet), narrow 0.000 (0 isabet) (SPEC H1: sinif disi her sinifta 0).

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
| SECRET_PREFIXED | 2032 | 100.00 | 93.50 | 93.50 | -6.50 | -6.50 |
| SECRET_ASSIGNED | 1598 | 72.97 | 9.64 | 9.64 | -63.33 | -63.33 |
| TOPLAM | 14973 | 92.48 | 77.96 | 83.27 | -14.52 | -9.21 |

Carrier'a gore (tum turler):

| carrier | n | taban % | ascii=True ham % | ascii=False ham % |
|---|---|---|---|---|
| env | 2186 | 98.81 | 77.45 | 77.45 |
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
| US_SSN | NATID |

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

Havuzlar `gen.BENIGN_NAMES` (74 iyi huylu, gercekci zararsiz ad) ve `gen.SECRET_NAMES` (80 gizli ad). Her ad icin `ad = "<16-32 alnum>"` satiri, 200 rastgele deger; yalniz ADIN etkisi olculur (iyi huylu adlarin gercek degerleri cogu kez kisa/enum'dur; bu sonda her adi sabit rastgele degerle denedigi icin iyi huylu havuzdaki maske orani ust sinirdir). Maske = deger span'inin SECRET_ASSIGNED olarak tam eslesmesi; ad 'maskelendi' sayilir: >= %50 deger maskelendi. Kurallar: **spec** = SPEC §3.8 tam kural (`passw pwd secret` + tam parca `pass` + `api_key apikey private_key access_token auth_token credential` + BUYUK env `_TOKEN`/`_KEY`); **old** = ref'in eski kurali (ad parcalari `token auth private key`(yalniz `api`+`key` cifti) `credential` ... dahil, `BENIGN` son ek listesiyle); **bare** = old + cipli `key` parcasi; **nonorm** = spec eksi ad normalizasyonu (SPEC §3.4: literal listesi eslesmeden once ad snake_case yapilir; `signingKey`, `accessToken`, `x-api-key`); **nosuffix** = spec eksi BUYUK harfli env `_TOKEN`/`_KEY` soneki.

| kural | iyi huylu ad maskelendi (yanlis maske) | iyi huylu deger-bazli maske % | gizli ad maskelendi | gizli deger-bazli maske % |
|---|---|---|---|---|
| spec | 15/74 (%20.3) | %20.18 | 68/80 (%85.0) | %83.85 |
| old | 18/74 (%24.3) | %24.32 | 63/80 (%78.8) | %78.75 |
| bare | 36/74 (%48.6) | %48.64 | 77/80 (%96.2) | %96.25 |
| nonorm | 15/74 (%20.3) | %20.18 | 64/80 (%80.0) | %78.97 |
| nosuffix | 15/74 (%20.3) | %20.18 | 52/80 (%65.0) | %64.38 |
| narrow | 15/74 (%20.3) | %19.83 | 68/80 (%85.0) | %83.67 |

- **spec** — yanlis maskelenen iyi huylu adlar (15): `secretary`, `secret_name`, `secret_manager_region`, `password_policy`, `password_min_length`, `password_field`, `password_reset_url`, `show_password`, `forgot_password_link`, `passwordless`, `credentials_path`, `credential_provider`, `OLDPWD`, `PWD`, `api_key_header`
- **spec** — atlanan (maskelenmeyen) gizli adlar (12): `encryption_key`, `signingKey`, `license_key`, `passphrase`, `PASSPHRASE`, `apiToken`, `bearer_token`, `refresh_token`, `deploy_key`, `master_key`, `hmac_key`, `session_key`
- **old** — yanlis maskelenen iyi huylu adlar (18): `pageToken`, `nextPageToken`, `next_page_token`, `csrfToken`, `bypassAuth`, `auth_mode`, `auth_provider`, `auth_method`, `private_ip`, `private_subnet`, `privateNetwork`, `secret_manager_region`, `password_policy`, `show_password`, `forgot_password_link`, `credential_provider`, `PWD`, `private_registry`
- **old** — atlanan (maskelenmeyen) gizli adlar (17): `ENCRYPTION_KEY`, `encryption_key`, `SIGNING_KEY`, `signingKey`, `license_key`, `LICENSE_KEY`, `passphrase`, `PASSPHRASE`, `passwort`, `deploy_key`, `DEPLOY_KEY`, `master_key`, `MASTER_KEY`, `hmac_key`, `HMAC_KEY`, `session_key`, `SESSION_KEY`
- **bare** — yanlis maskelenen iyi huylu adlar (36): `primary_key`, `foreign_key`, `sort_key`, `cache_key`, `partition_key`, `shard_key`, `lookup_key`, `idempotency_key`, `group_key`, `hash_key`, `range_key`, `object_key`, `s3_key`, `row_key`, `map_key`, `i18n_key`, `translation_key`, `route_key`, `pageToken`, `nextPageToken`, `next_page_token`, `csrfToken`, `bypassAuth`, `auth_mode`, `auth_provider`, `auth_method`, `private_ip`, `private_subnet`, `privateNetwork`, `secret_manager_region`, `password_policy`, `show_password`, `forgot_password_link`, `credential_provider`, `PWD`, `private_registry`
- **bare** — atlanan (maskelenmeyen) gizli adlar (3): `passphrase`, `PASSPHRASE`, `passwort`
- **nonorm** — yanlis maskelenen iyi huylu adlar (15): `secretary`, `secret_name`, `secret_manager_region`, `password_policy`, `password_min_length`, `password_field`, `password_reset_url`, `show_password`, `forgot_password_link`, `passwordless`, `credentials_path`, `credential_provider`, `OLDPWD`, `PWD`, `api_key_header`
- **nonorm** — atlanan (maskelenmeyen) gizli adlar (16): `encryption_key`, `signingKey`, `license_key`, `passphrase`, `PASSPHRASE`, `apiToken`, `accessToken`, `authToken`, `x-api-key`, `privateKey`, `bearer_token`, `refresh_token`, `deploy_key`, `master_key`, `hmac_key`, `session_key`
- **nosuffix** — yanlis maskelenen iyi huylu adlar (15): `secretary`, `secret_name`, `secret_manager_region`, `password_policy`, `password_min_length`, `password_field`, `password_reset_url`, `show_password`, `forgot_password_link`, `passwordless`, `credentials_path`, `credential_provider`, `OLDPWD`, `PWD`, `api_key_header`
- **nosuffix** — atlanan (maskelenmeyen) gizli adlar (28): `ENCRYPTION_KEY`, `encryption_key`, `SIGNING_KEY`, `signingKey`, `license_key`, `LICENSE_KEY`, `passphrase`, `PASSPHRASE`, `apiToken`, `API_TOKEN`, `GITHUB_TOKEN`, `GH_TOKEN`, `NPM_TOKEN`, `SLACK_BOT_TOKEN`, `DISCORD_TOKEN`, `TELEGRAM_BOT_TOKEN`, `HF_TOKEN`, `bearer_token`, `refresh_token`, `REFRESH_TOKEN`, `deploy_key`, `DEPLOY_KEY`, `master_key`, `MASTER_KEY`, `hmac_key`, `HMAC_KEY`, `session_key`, `SESSION_KEY`
- **narrow** — yanlis maskelenen iyi huylu adlar (15): `secretary`, `secret_name`, `secret_manager_region`, `password_policy`, `password_min_length`, `password_field`, `password_reset_url`, `show_password`, `forgot_password_link`, `passwordless`, `credentials_path`, `credential_provider`, `OLDPWD`, `PWD`, `api_key_header`
- **narrow** — atlanan (maskelenmeyen) gizli adlar (12): `encryption_key`, `signingKey`, `license_key`, `passphrase`, `PASSPHRASE`, `apiToken`, `bearer_token`, `refresh_token`, `deploy_key`, `master_key`, `hmac_key`, `session_key`

Ad bazinda maske % (200 deger; `*` = iyi huylu havuz):

| ad | havuz | spec % | old % | bare % | nonorm % | nosuffix % | narrow % |
|---|---|---|---|---|---|---|---|
| primary_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| foreign_key | iyi huylu | 0.0 | 0.0 | 99.5 | 0.0 | 0.0 | 0.0 |
| sort_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| cache_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| partition_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| shard_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| lookup_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| idempotency_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| group_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| hash_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| range_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| object_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| s3_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| row_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| map_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| i18n_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| translation_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| route_key | iyi huylu | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| keyboard | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| keymap | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| keycode | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| keyword | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| monkey | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| donkey | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| turkey | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hockey | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| tokenizer | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| tokenizer_path | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| token_count | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| max_tokens | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| num_tokens | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| token_type | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| token_endpoint | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| tokens_per_second | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| pageToken | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| nextPageToken | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| next_page_token | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| csrfToken | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| passenger_count | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| passage_id | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| passthrough | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| bypass_cache | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| bypassAuth | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| compass_heading | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| trespass_count | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| author | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| author_name | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| authors | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| authority | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| authorization_header | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| auth_mode | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| auth_provider | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| auth_url | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| auth_method | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| private_ip | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| private_subnet | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| privateNetwork | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| secretary | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 | 100.0 | 98.0 |
| secret_name | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 | 100.0 | 97.0 |
| secret_manager_region | iyi huylu | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 97.5 |
| password_policy | iyi huylu | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 98.0 |
| password_min_length | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 | 100.0 | 98.0 |
| password_field | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 | 100.0 | 96.0 |
| password_reset_url | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 | 100.0 | 98.5 |
| show_password | iyi huylu | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| forgot_password_link | iyi huylu | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 96.5 |
| passwordless | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 | 100.0 | 98.0 |
| credentials_path | iyi huylu | 97.0 | 0.0 | 0.0 | 97.0 | 97.0 | 97.0 |
| credential_provider | iyi huylu | 97.5 | 100.0 | 100.0 | 97.5 | 97.5 | 97.5 |
| OLDPWD | iyi huylu | 100.0 | 0.0 | 0.0 | 100.0 | 100.0 | 97.0 |
| PWD | iyi huylu | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| cwd | iyi huylu | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| api_key_header | iyi huylu | 98.5 | 0.0 | 0.0 | 98.5 | 98.5 | 98.5 |
| private_registry | iyi huylu | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| ENCRYPTION_KEY | gizli | 94.5 | 0.0 | 100.0 | 94.5 | 0.0 | 94.5 |
| encryption_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| SIGNING_KEY | gizli | 96.0 | 0.0 | 100.0 | 96.0 | 0.0 | 96.0 |
| signingKey | gizli | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| license_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| LICENSE_KEY | gizli | 99.0 | 0.0 | 100.0 | 99.0 | 0.0 | 99.0 |
| passphrase | gizli | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| PASSPHRASE | gizli | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| apiToken | gizli | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| API_TOKEN | gizli | 98.5 | 100.0 | 100.0 | 98.5 | 0.0 | 98.5 |
| ACCESS_TOKEN | gizli | 97.0 | 100.0 | 100.0 | 97.0 | 97.0 | 97.0 |
| accessToken | gizli | 96.0 | 100.0 | 100.0 | 0.0 | 96.0 | 96.0 |
| access_token | gizli | 98.0 | 100.0 | 100.0 | 98.0 | 98.0 | 98.0 |
| auth_token | gizli | 97.0 | 100.0 | 100.0 | 97.0 | 97.0 | 97.0 |
| AUTH_TOKEN | gizli | 98.0 | 100.0 | 100.0 | 98.0 | 98.0 | 98.0 |
| authToken | gizli | 97.5 | 100.0 | 100.0 | 0.0 | 97.5 | 97.5 |
| GITHUB_TOKEN | gizli | 98.0 | 100.0 | 100.0 | 98.0 | 0.0 | 98.0 |
| GH_TOKEN | gizli | 96.0 | 100.0 | 100.0 | 96.0 | 0.0 | 96.0 |
| NPM_TOKEN | gizli | 98.5 | 100.0 | 100.0 | 98.5 | 0.0 | 98.5 |
| SLACK_BOT_TOKEN | gizli | 97.0 | 100.0 | 100.0 | 97.0 | 0.0 | 97.0 |
| SENTRY_AUTH_TOKEN | gizli | 96.5 | 100.0 | 100.0 | 96.5 | 96.5 | 96.5 |
| DISCORD_TOKEN | gizli | 98.0 | 100.0 | 100.0 | 98.0 | 0.0 | 98.0 |
| TELEGRAM_BOT_TOKEN | gizli | 98.5 | 100.0 | 100.0 | 98.5 | 0.0 | 98.5 |
| HF_TOKEN | gizli | 96.0 | 100.0 | 100.0 | 96.0 | 0.0 | 96.0 |
| STRIPE_API_KEY | gizli | 98.5 | 100.0 | 100.0 | 98.5 | 98.5 | 98.5 |
| STRIPE_SECRET_KEY | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 97.5 |
| OPENAI_API_KEY | gizli | 97.0 | 100.0 | 100.0 | 97.0 | 97.0 | 97.0 |
| ANTHROPIC_API_KEY | gizli | 98.0 | 100.0 | 100.0 | 98.0 | 98.0 | 98.0 |
| SENDGRID_API_KEY | gizli | 99.0 | 100.0 | 100.0 | 99.0 | 99.0 | 99.0 |
| api_key | gizli | 98.0 | 100.0 | 100.0 | 98.0 | 98.0 | 98.0 |
| apiKey | gizli | 97.0 | 100.0 | 100.0 | 97.0 | 97.0 | 97.0 |
| API_KEY | gizli | 98.0 | 100.0 | 100.0 | 98.0 | 98.0 | 98.0 |
| x-api-key | gizli | 99.5 | 100.0 | 100.0 | 0.0 | 99.5 | 99.5 |
| X_API_KEY | gizli | 96.0 | 100.0 | 100.0 | 96.0 | 96.0 | 96.0 |
| private_key | gizli | 98.5 | 100.0 | 100.0 | 98.5 | 98.5 | 98.5 |
| privateKey | gizli | 97.0 | 100.0 | 100.0 | 0.0 | 97.0 | 97.0 |
| PRIVATE_KEY | gizli | 98.5 | 100.0 | 100.0 | 98.5 | 98.5 | 98.5 |
| secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| SECRET | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| secret_key | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 98.0 |
| SECRET_KEY | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 97.0 |
| client_secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| clientSecret | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| CLIENT_SECRET | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| app_secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| jwt_secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| JWT_SECRET | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| webhook_secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| session_secret | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| SMTP_PASS | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| SMTP_PASSWORD | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| smtp_pass | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| db_pass | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| DB_PASSWORD | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| db_password | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| dbPassword | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| REDIS_PASSWORD | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| MYSQL_PWD | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| ldapPwd | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| root_password | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| admin_pass | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| passwd | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| password | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| passwort | gizli | 100.0 | 0.0 | 0.0 | 100.0 | 100.0 | 100.0 |
| user_password | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| credentials | gizli | 99.0 | 100.0 | 100.0 | 99.0 | 99.0 | 99.0 |
| DB_CREDENTIALS | gizli | 96.0 | 100.0 | 100.0 | 96.0 | 96.0 | 96.0 |
| aws_secret_access_key | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 99.0 |
| AWS_SECRET_ACCESS_KEY | gizli | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 94.5 |
| bearer_token | gizli | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| refresh_token | gizli | 0.0 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| REFRESH_TOKEN | gizli | 98.0 | 100.0 | 100.0 | 98.0 | 0.0 | 98.0 |
| deploy_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| DEPLOY_KEY | gizli | 98.5 | 0.0 | 100.0 | 98.5 | 0.0 | 98.5 |
| master_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| MASTER_KEY | gizli | 98.5 | 0.0 | 100.0 | 98.5 | 0.0 | 98.5 |
| hmac_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| HMAC_KEY | gizli | 96.0 | 0.0 | 100.0 | 96.0 | 0.0 | 96.0 |
| session_key | gizli | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |
| SESSION_KEY | gizli | 97.0 | 0.0 | 100.0 | 97.0 | 0.0 | 97.0 |


### Gercekci degerlerle: SPEC kuralinda yanlis maskelenen adlar

Yukaridaki sonda her ada 16-32 rastgele alnum verir (ust sinir). Burada spec kuralinin yanlis maskeledigi adlar icin **elle secilmis tipik deger kumeleri** (tasarim varsayimi, rastgele degil; ayni agirlik) denenir: `ad = "deger"` (BUYUK harfli adlarda `AD=deger`). Maske = deger tam span.

| ad | tipik degerler | maskelenen (spec) | maskelenen (narrow: A grubu yalniz son parca) |
|---|---|---|---|
| secretary | Jane Smith, Ayse Demir, J. Doe, Max Muster | 3/4 | 0/4 |
| secret_name | prod-db-secret, stripe-key, app/secret-1 | 3/3 | 0/3 |
| secret_manager_region | us-east-1, eu-west-1, eu-central-1, ap-northeast-2 | 4/4 | 0/4 |
| password_policy | strict, relaxed, default, nist-800-63b, enterprise | 2/5 | 0/5 |
| password_min_length | 8, 10, 12, 14, 16 | 0/5 | 0/5 |
| password_field | password, pwd_input, passwd | 1/3 | 0/3 |
| password_reset_url | https://app.example.org/reset, /account/password/reset, https://id.example.net/pw-reset | 3/3 | 0/3 |
| show_password | true, false | 0/2 | 0/2 |
| forgot_password_link | /forgot, https://app.example.org/forgot-password | 1/2 | 0/2 |
| passwordless | true, false, enabled | 0/3 | 0/3 |
| credentials_path | ~/.aws/credentials, /etc/secrets/creds.json, ./config/credentials.yml | 0/3 | 0/3 |
| credential_provider | aws-iam, env, instance-profile, azure-cli, gcloud | 0/5 | 0/5 |
| OLDPWD | /home/dev/app, /Users/ali/projects/api, /srv/www | 3/3 | 0/3 |
| PWD | /home/dev/app/src, /Users/ali/projects/api, /workspace | 3/3 | 3/3 |
| api_key_header | X-Api-Key, Authorization, x-goog-api-key | 0/3 | 0/3 |

Toplam 23/51 tipik deger maskelendi (spec: ad etkisi + deger >= 8 karakter; grup A'da rastgelelik testi yok: yollar, URL'ler, bolge adlari maskelenir); **narrow** (SPEC §10-5 adayi: duz metinde de A grubu yalniz son parca ise) 3/51.
## D10b. Anahtar kurali: genisletilmis ad havuzlari (168 iyi huylu, 261 gizli; gercekci env / JSON / YAML adlari)

D10 ile ayni yontem (ad basina 200 rastgele 16-32 alnum deger, ad 'maskelendi' = >= %50 deger maskelendi; yalniz ADIN etkisi, iyi huylu havuz icin ust sinir); havuz = D10 havuzu + 50 servis x (`_TOKEN`, `_API_KEY`, `_SECRET` veya `_PASSWORD`) env adlari + elle yazilmis adlar (camelCase, tireli, YAML, tuzak iyi huylu adlar). Kurallar: **spec** = SPEC §3.4/§3.8 tam kural (normalizasyon + `passw pwd secret` + `pass` parcasi + `api_key apikey private_key access_token auth_token credential` + BUYUK env `_TOKEN`/`_KEY`); **nonorm** = spec eksi snake_case normalizasyonu; **nosuffix** = spec eksi `_TOKEN`/`_KEY` soneki; **narrow** = spec + A grubu yalniz son parca ise (SPEC §10-5 adayi; SPEC degil); **old/bare** = eski ref kurallari.

| kural | iyi huylu ad maskelendi (yanlis maske) | gizli ad maskelendi | gizli ad KACTI |
|---|---|---|---|
| spec | 76/168 (%45.2) | 243/261 (%93.1) | 18/261 (%6.9) |
| old | 40/168 (%23.8) | 239/261 (%91.6) | 22/261 (%8.4) |
| bare | 78/168 (%46.4) | 255/261 (%97.7) | 6/261 (%2.3) |
| nonorm | 73/168 (%43.5) | 236/261 (%90.4) | 25/261 (%9.6) |
| nosuffix | 57/168 (%33.9) | 174/261 (%66.7) | 87/261 (%33.3) |
| narrow | 76/168 (%45.2) | 243/261 (%93.1) | 18/261 (%6.9) |

- **`_TOKEN`/`_KEY` soneki (spec vs nosuffix)**: kuralla 76/168 yanlis maske, 18/261 gizli kacak; kuralsiz 57/168, 87/261. Kuralin marjinal etkisi: +19 yanlis maske (`PRIMARY_KEY`, `FOREIGN_KEY`, `NEXT_PAGE_TOKEN`, `CONTINUATION_TOKEN`, `PAGINATION_TOKEN`, `SYNC_TOKEN`, `RESUME_TOKEN`, `CURSOR_TOKEN`, `IDEMPOTENCY_KEY`, `PARTITION_KEY`), 69 gizli ad kurtarildi (`ENCRYPTION_KEY`, `SIGNING_KEY`, `LICENSE_KEY`, `API_TOKEN`, `GITHUB_TOKEN`, `GH_TOKEN`, `NPM_TOKEN`, `SLACK_BOT_TOKEN`, `DISCORD_TOKEN`, `TELEGRAM_BOT_TOKEN`).
- **snake_case normalizasyonu (spec vs nonorm)**: kuralla 76/168 yanlis maske, 18/261 gizli kacak; kuralsiz 73/168, 25/261. Kuralin marjinal etkisi: +3 yanlis maske (`privateKeyPath`, `privateKeyId`, `authTokenType`), 7 gizli ad kurtarildi (`accessToken`, `authToken`, `x-api-key`, `privateKey`, `x-auth-token`, `x-access-token`, `X-Api-Key`).
- **A grubu 'son parca' daraltmasi, duz metin (narrow vs spec)**: yanlis maske 76 -> 76/168 (kurtarilan iyi huylu ad 0: ); kacan gizli ad 18 -> 18/261 (yeni kacak 0: ).

spec kuralinda kacan gizli adlar (18): `encryption_key`, `signingKey`, `license_key`, `passphrase`, `PASSPHRASE`, `apiToken`, `bearer_token`, `refresh_token`, `deploy_key`, `master_key`, `hmac_key`, `session_key`, `kubeconfig_token`, `ssh_passphrase`, `gpg_passphrase`, `githubToken`, `slackBotToken`, `vpn_psk`.

## D11. B5 — iki kat JSON kacisi (`detect_escaped` re-entrant) ve yapilandirilmis yaprak (`detect_leaf`)

### (a) Iki kat kacis: `corpus(5001, n)` ilk 5,000 belge, 14,973 etiketli span

Tek kat = `json.dumps(x)` ic metni (D7' ile ayni). Iki kat = `tool_result` icinde JSON string olarak gomulu JSON: `s1 = '{"stdout": "' + json.dumps(x)[1:-1] + '"}'`, ham metin = `json.dumps(s1)[1:-1]`. `ref.detect_escaped(ham)` (depth cap 2): dis metin decode edilir ve duz metin olarak taranir; decode edilmis metin `{`/`[` ile basliyor ve gecerli JSON ise her string DEGERI re-entrant taranir, span'ler ofset haritasi bilesimiyle ham ofsetlere donulur. `union` = SPEC §3.2 + §3.9 (iki taramanin span'leri kismi kesisimde BIRLESIR); `inner` = OLCUM ADAYI (SPEC degil): ic yaprak span'iyle kesisen dis span atilir. Beklenen kume = `ref.detect(x)` span'lerinin kacis uzunluklariyla (bagimsiz hesap `len(json.dumps(onek)[1:-1])`) ham ofsete tasinmasi. 'Maskeli JSON bozuk' = span'ler sabit bicimli placeholder (`[[SECRET_aaaaaaaaaa]]`) ile degistirilince ham metin (iki kat: iki kez) `json.loads` ile cozulemiyor: span bir kacis dizisini boluyor demektir (SPEC invariant 2: maskeleme JSON'u bozamaz).

| kat / birlesim | varyant | belge | kume farki (belge) | beklenenden FAZLA span | beklenenden EKSIK span | maskeli JSON bozuk (belge) | etiketli recall % (kacissiz) | etiketli recall % (kacisli) |
|---|---|---|---|---|---|---|---|---|
| tek kat ('detect_escaped') | ensure_ascii=True | 5,000 | 0 | - | - | 0 | 92.48 | 92.48 |
| tek kat ('detect_escaped') | ensure_ascii=False | 5,000 | 0 | - | - | 0 | 92.48 | 92.48 |
| iki kat, union | ensure_ascii=True | 5,000 | 255 | 284 | 324 | 92 | 92.48 | 90.32 |
| iki kat, union | ensure_ascii=False | 5,000 | 255 | 284 | 324 | 92 | 92.48 | 90.32 |
| iki kat, inner | ensure_ascii=True | 5,000 | 0 | 0 | 0 | 0 | 92.48 | 92.48 |
| iki kat, inner | ensure_ascii=False | 5,000 | 0 | 0 | 0 | 0 | 92.48 | 92.48 |

- iki kat `union` fark ornegi: varyant True, belge 45: [(43, 67, 'EMAIL'), (44, 67, 'EMAIL')]
- iki kat `union` fark ornegi: varyant False, belge 45: [(43, 67, 'EMAIL'), (44, 67, 'EMAIL')]

### (b) Yapilandirilmis yaprak: anahtar adi ayri yaprak, deger ayri yaprak (`{"password": "..."}`, `{"my_number": "..."}`)

Pozitif: `gen.leaf_cases` (4,000 yaprak; tur basina anahtar adi havuzu: `password`, `db_password`, `client_secret`, `GITHUB_TOKEN`, `my_number`, `マイナンバー`, `rrn`, `주민등록번호`, `aadhaar`, `uid`, `vkn`, `vergi_no`, `pan`, `tc_kimlik_no`...). Bugun = `ref.detect(deger)` (anahtar adi taranmaz); oneri = `ref.detect_leaf(deger, anahtar)`: yapragin kendi JSON anahtar adi o yaprak icin (1) baglam kelimesi (`my_number` -> `my number`, camelCase bolunur, `<anahtar>: ` oneki) ve (2) SPEC §3.8 atama anahtari (grup A/B kurallari) sayilir. Recall = yaprak degerinin TAMAMININ tek span ile maskelenmesi.

| tur | yaprak | anahtarsiz kacan | anahtarsiz kacak % | daraltmasiz kacan | daraltmasiz kacak % | SPEC daraltilmis kacan | SPEC daraltilmis kacak % | daraltilmis recall %95 GA |
|---|---|---|---|---|---|---|---|---|
| IN_AADHAAR | 560 | 560 | 100.0 | 0 | 0.0 | 0 | 0.0 | [99.32, 100.00] |
| IN_PAN | 587 | 587 | 100.0 | 0 | 0.0 | 0 | 0.0 | [99.35, 100.00] |
| JP_MY_NUMBER | 595 | 595 | 100.0 | 0 | 0.0 | 0 | 0.0 | [99.36, 100.00] |
| KR_RRN | 565 | 561 | 99.3 | 0 | 0.0 | 0 | 0.0 | [99.32, 100.00] |
| SECRET_ASSIGNED | 565 | 565 | 100.0 | 6 | 1.1 | 6 | 1.1 | [97.70, 99.51] |
| TCKN | 571 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | [99.33, 100.00] |
| TR_VKN | 557 | 557 | 100.0 | 0 | 0.0 | 0 | 0.0 | [99.32, 100.00] |
| TOPLAM | 4000 | 3425 | 85.6 | 6 | 0.1 | 6 | 0.1 | [99.67, 99.93] |

Negatif: `gen.leaf_negatives` (20,000 yaprak, 388,400 bayt): iyi huylu anahtar adi + hassas olmayan tek satirlik deger (rakam dizisi 8-16, UUID, hex40, zaman damgasi, ad, surum). Oranlar anahtar-adi sinifina gore verilir (yaprak karisimi gen'in secimidir; sinif ici oran karisimdan bagimsizdir, yalniz deger dagilimina baglidir).

| anahtar adi sinifi | yaprak | anahtarsiz maskelenen | daraltmasiz maskelenen | daraltmasiz % | SPEC daraltilmis maskelenen | daraltilmis % | daraltilmis %95 GA | daraltilmis yanlis maskelenen turler |
|---|---|---|---|---|---|---|---|---|
| tetiklemeyen iyi huylu ad ('primary_key', 'max_tokens', 'author'...) | 11117 | 27 | 27 | 0.24 | 27 | 0.24 | [0.17, 0.35] | CREDIT_CARD 20, DE_STEUER_ID 1, TCKN 6 |
| iyi huylu ama SPEC §3.8 anahtar kuralini tetikleyen ad ('password_policy', 'secretary', 'credentials_path', 'OLDPWD'...) | 2839 | 4 | 1998 | 70.38 | 661 | 23.28 | [21.76, 24.87] | CREDIT_CARD 1, DE_STEUER_ID 1, SECRET_ASSIGNED 658, TCKN 1 |
| spec baglam kelimesi tasiyan iyi huylu ad ('uid', 'pan', 'cell', 'mobile', 'phone_type'...) | 6044 | 9 | 168 | 2.78 | 168 | 2.78 | [2.39, 3.23] | CREDIT_CARD 8, DE_STEUER_ID 1, IN_AADHAAR 1, PHONE_E164 158 |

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


## D12b. 43 onek kurali (SPEC §3.4/§3.5): kural basina recall, kisa govde negatifi, base64 sarmali

`gen.prefix_docs` (generator `research/02 §3` sekillerinden bagimsiz yazildi; tasiyici: duz cumle / `export X_CRED=` / JSON / kod): her kural icin 100 deger; recall = deger span'inin SECRET olarak TAMAMEN kapsanmasi. Kisa govde: onek + 5 karakter (maskelenmemeli). Kapi (SPEC §7): kural basina >= %99.5.

| kural | n | maskelenen | recall % | %95 GA (Wilson) | kisa govde yanlis maske | kapi >= %99.5 |
|---|---|---|---|---|---|---|
| sk-ant-api03- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| sk-ant-admin01- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| sk-ant-oat01- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| sk-proj- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| sk-svcacct- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| sk-admin- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| sk- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| ghp_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| gho_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| ghu_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| ghs_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| ghr_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| github_pat_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| AKIA | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| ASIA | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| ABIA | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| ACCA | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| A3T | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| xoxb- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| xoxp- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| xoxa- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| xoxr- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| xoxs- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| xapp- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| hooks.slack.com/services/ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| hooks.slack.com/workflows/ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| hooks.slack.com/triggers/ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| AIza | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| glpat- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| glrt- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| npm_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| hf_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| sk_live_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| rk_live_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| sk_test_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| rk_test_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| whsec_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| sq0atp- | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| SG. | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| dop_v1_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| shpat_ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| pypi-AgEIcHlwaS5vcmc | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |
| discord.com/api/webhooks/ | 100 | 100 | 100.00 | [96.30, 100.00] | 0/8 | GECIYOR |

En dusuk recall %100.00; en dusuk Wilson alt siniri %96.30; kapi alti kural: yok; kisa govdede toplam yanlis maske 0/344.

### base64 sarmali secret (`Authorization: Basic <b64>`, `token=<b64>`, `{"auth": "<b64>"}`; onek baytlari ile 3 hizalama)

| ic secret | hizalama (onek bayt % 3) | n | tum run maskelendi | % |
|---|---|---|---|---|
| AKIA | 0 | 12 | 12 | 100.0 |
| AKIA | 1 | 12 | 12 | 100.0 |
| AKIA | 2 | 12 | 12 | 100.0 |
| ghp_ | 0 | 12 | 12 | 100.0 |
| ghp_ | 1 | 12 | 12 | 100.0 |
| ghp_ | 2 | 12 | 12 | 100.0 |
| github_pat_ | 0 | 12 | 12 | 100.0 |
| github_pat_ | 1 | 12 | 12 | 100.0 |
| github_pat_ | 2 | 12 | 12 | 100.0 |
| sk-ant-api03- | 0 | 12 | 12 | 100.0 |
| sk-ant-api03- | 1 | 12 | 12 | 100.0 |
| sk-ant-api03- | 2 | 12 | 12 | 100.0 |
| xoxb- | 0 | 12 | 12 | 100.0 |
| xoxb- | 1 | 12 | 12 | 100.0 |
| xoxb- | 2 | 12 | 12 | 100.0 |

Toplam 180/180 (100.0%); secret icermeyen base64 blob'larda yanlis maske: 0/160.

## D13. B6-b — ulusal cep numaralari (SPEC §4: desen once, baglam sonra)

Veri: `gen.nat_phone_docs` (3,000 belge x 2 tasiyici); ulke basina gecerli numara (TR `05xx`, ES `[67]xxxxxxxx`, JP `0[789]0`, KR `010`, IN `[6-9]xxxxxxxxx`, US `(NXX) NXX-XXXX`; duz ve ayracli yazim). **Baglamli** tasiyici: numaranin yaninda SPEC §4 baglam kelimesi (`tel`, `teléfono`, `電話`, `전화`, `mobile`, `phone`); **baglamsiz**: yok. Recall = numara span'inin tam eslesmesi (tur PHONE_E164).

| ulke | baglamli n | maskelenen | recall % | %95 GA | baglamsiz n | maskelenen | % |
|---|---|---|---|---|---|---|---|
| TR | 419 | 419 | 100.00 | [99.09, 100.00] | 439 | 0 | 0.00 |
| ES | 421 | 421 | 100.00 | [99.10, 100.00] | 413 | 0 | 0.00 |
| JP | 424 | 424 | 100.00 | [99.10, 100.00] | 438 | 0 | 0.00 |
| KR | 460 | 460 | 100.00 | [99.17, 100.00] | 449 | 0 | 0.00 |
| IN | 416 | 416 | 100.00 | [99.08, 100.00] | 453 | 0 | 0.00 |
| US | 421 | 421 | 100.00 | [99.10, 100.00] | 372 | 0 | 0.00 |

Baglamli toplam recall (6 ulke; DE SPEC'te yok, olcumden kaldirildi): 2561/2561 = %100.00 (SPEC hedefi >= %95, hedef, olculmedi -> bu olcum).

### Negatifler: FP / 100 KB (SPEC kapisi <= 0.1)

| korpus | boyut | ulusal mobil FP | FP / 100 KB | SPEC kapisi <= 0.1 |
|---|---|---|---|---|
| H1 (D4 korpusu, 'gen.negatives'; baglam kelimesi yok) | 5,115,834 B | 0 | 0.000 | GECIYOR |
| stres: 'gen.phone_negatives' (satirlarin ~%25'i 'phone/mobile/cell/tel/gsm/cep' + 9-11 haneli rastgele sayi; 21,229 baglamli satir) | 5,115,834 B | 4652 | 93.116 | GECMIYOR |

Stres korpusunda baglam kelimeli rastgele sayi satiri basina yanlis maske: 4652/21229 = %21.91; desen kirilimi: ES 1433, IN 2919, JP 23, KR 180, TR 97. Tarama artisi <= %5 kapisi Python'da OLCULMEDI (sure bayt-ozdesligi bozar; M2 Rust olcumu).

## D14. B6-c — `terms.txt` (`terms` parametresi: mask/allow, <= 8 varyant)

Veri: `gen.name_terms(seed, 200)` — 200 kurgusal isim terimi (TR/DE/ES/JA/KO/HI; yaygin ad/soyad havuzlarindan rastgele eslesme; gercek kisi yok). Hepsi ayni anda `terms={'mask': [...]}` olarak yuklenir. Her terim icin tasiyici metinde gen'in KENDI yazdigi bicimler (yazildigi gibi, TR/genel BUYUK, TR/genel kucuk, ASCII katlama, DE `ae/oe/ue`, TR apostrofla ek `Ahmet'in`/`Ayse'ye`) ve bilincli kacak (apostrofsuz cekim `Ahmetin`). Recall = terimin beklenen span'inin tam eslesmesi (tur TERM). Son sutun: `terms={'lower': False}` (OLCUM ADAYI, SPEC degil: kucuk harf varyantlari uretilmez).

| bicim | n | maskelenen (tam span, tum varyantlar) | recall % | %95 GA | bilincli kacak: yine de maskelenen | recall %, kucuk harf varyanti yok | recall %, SPEC kurali (yalniz cok kelimeli) |
|---|---|---|---|---|---|---|---|
| written | 200 | 200 | 100.00 | [98.12, 100.00] | - | 100.00 | 100.00 |
| tr_upper | 104 | 104 | 100.00 | [96.44, 100.00] | - | 100.00 | 100.00 |
| upper | 29 | 29 | 100.00 | [88.30, 100.00] | - | 100.00 | 100.00 |
| tr_lower | 104 | 104 | 100.00 | [96.44, 100.00] | - | 0.00 | 100.00 |
| lower | 20 | 20 | 100.00 | [83.89, 100.00] | - | 0.00 | 100.00 |
| ascii | 99 | 99 | 100.00 | [96.26, 100.00] | - | 100.00 | 100.00 |
| de_ascii | 30 | 30 | 100.00 | [88.65, 100.00] | - | 100.00 | 100.00 |
| apos | 35 | 35 | 100.00 | [90.11, 100.00] | - | 100.00 | 100.00 |
| miss_noapos | 35 | - | - | - | 0 | - | - |

| dil | terim | bicim n | maskelenen | recall % |
|---|---|---|---|---|
| tr | 35 | 189 | 189 | 100.00 |
| de | 34 | 174 | 174 | 100.00 |
| es | 35 | 162 | 162 | 100.00 |
| ja | 21 | 21 | 21 | 100.00 |
| ko | 40 | 40 | 40 | 100.00 |
| hi | 35 | 35 | 35 | 100.00 |

Tum beklenen bicimler: 621/621 = %100.00 (SPEC hedefi %100, hedef, olculmedi -> bu olcum); kucuk harf varyanti hic uretilmezse 497/621 = %80.03; SPEC kurali (yalniz cok kelimeli terimde kucuk harf) 621/621 = %100.00.

### Sozluk kelimesiyle cakisan terimler (`Deniz`, `Can`, `Will`, `May`, ...): duz metinde yanlis maske

Veri: `gen.collision_prose(seed, 100)` = 102,433 bayt, 18,490 kelime; gercek isim iceren cumle YOK (can/will/may modal fiilleri, `deniz` = deniz, mark/bill/rose/grace/hope/art sozluk anlamlariyla; `Cancel/Canada/Mayor/Willow` alt-dizi tuzaklari). Terimler: Deniz, Can, Will, May, Bill, Mark, Rose, Grace, Hope, Art. Bu metinde her TERM maskesi yanlis maskedir. Metin 30 cumlelik bir kumeden secildigi ve cumlelerin cogu bu kelimeleri icerdigi icin 'kelime basina' oran **stres** degeridir; yorumlanacak olan terim-kelime esleslerindeki (gecis) orandir.

| terim | metinde sozcuk sayisi (buyuk/kucuk harf fark etmez) | maske: tum varyantlar | % | maske: kucuk harf varyanti yok | % | maske: SPEC kurali | % |
|---|---|---|---|---|---|---|---|
| Deniz | 310 | 310 | 100.0 | 98 | 31.6 | 98 | 31.6 |
| Can | 463 | 463 | 100.0 | 122 | 26.3 | 122 | 26.3 |
| Will | 308 | 308 | 100.0 | 0 | 0.0 | 0 | 0.0 |
| May | 435 | 435 | 100.0 | 124 | 28.5 | 124 | 28.5 |
| Bill | 90 | 90 | 100.0 | 0 | 0.0 | 0 | 0.0 |
| Mark | 213 | 213 | 100.0 | 117 | 54.9 | 117 | 54.9 |
| Rose | 99 | 99 | 100.0 | 0 | 0.0 | 0 | 0.0 |
| Grace | 114 | 114 | 100.0 | 0 | 0.0 | 0 | 0.0 |
| Hope | 114 | 114 | 100.0 | 114 | 100.0 | 114 | 100.0 |
| Art | 123 | 123 | 100.0 | 0 | 0.0 | 0 | 0.0 |
| TOPLAM | 2269 | 2269 | 100.0 | 575 | 25.3 | 575 | 25.3 |

Alt-dizi tuzagi (`Can` ⊂ `Cancel`...): 18 tuzak kelimenin (Cancel, Canada, Mayor, Willow, Market, Marketing...) 0'i maskelendi (SPEC kapisi 0).

## D14m. `terms.txt` kucuk harf varyanti: cok kelimeli sozluk-kelimesi terimleri (SPEC §8 'cok kelimeli terim istisnasi ölçülmedi' maddesinin olcumu)

| kural | bigram-stres metni: TERM maskesi (yanlis) | % (kelime basina) | dogal sozluk metni (`collision_prose`): TERM maskesi (yanlis) | % (kelime basina) | kucuk harfli yazim yakalandi |
|---|---|---|---|---|---|
| tum varyantlar (lower=True) | 3650 | 17.98 | 0 | 0.00 | 6/6 |
| kucuk harf varyanti yok (lower=False) | 0 | 0.00 | 0 | 0.00 | 0/6 |
| SPEC kurali (cok kelimeli: kucuk harf VAR) | 3650 | 17.98 | 0 | 0.00 | 6/6 |

Veri: `gen.collision_multi` = 102,409 bayt, 20,296 kelime; terimler: Will Mark, May Hope, Will Grace, Bill May, Art Will, Mark May; metinde `will mark`, `may hope`, `will grace`, `bill may`... gibi dogal kucuk harfli bigramlar vardir (gercek isim yok; her maske yanlistir).

## D15. SPEC §3.4 / §3.5 / §3.6 / §4 tarama kurallari (referans <-> SPEC farklarinin olcumu)

### (a) Ayrac bicimleri (SPEC §3.4: bosluk, `-`, `.`, U+00A0, U+202F, U+3000; zero-width yok sayilir)

| ayrac bicimi (kart) | n | tam span maskelendi | % |
|---|---|---|---|
| bitisik | 1500 | 1500 | 100.00 |
| bosluk | 1500 | 1500 | 100.00 |
| tire | 1500 | 1500 | 100.00 |
| nokta | 1500 | 1500 | 100.00 |
| NBSP | 1500 | 1500 | 100.00 |
| NNBSP | 1500 | 1500 | 100.00 |
| U+3000 | 1500 | 1500 | 100.00 |
| zero-width (her 4 rakamda) | 1500 | 1500 | 100.00 |
| nokta + zero-width | 1500 | 1500 | 100.00 |
| FEFF bitisik (rakam arasi) | 1500 | 1500 | 100.00 |

Ondalik sayi (`d.ddd...`, tam kisim 1-5 hane, toplam 7-19 rakam; `.` artik ayrac): 6000 sayinin 95'i (1.58%) kimlik/kart olarak maskelendi; karsilastirma: ayni sayida duz 11 haneli rastgele sayi 86/6000 (1.43%). Ondalik/us komsuluk kurali (§3.5) yalniz adayin DISINDAKI komsulara bakar; ondalik sayinin kendisi `.` ayracli bir run'dir.

### (b) hex run >= 16 ve base64 run >= 24 (SPEC §3.5)

| olcum | SPEC kurali (base64 run >= 24; alfabe A-Za-z0-9+/, sondaki = dolgu) | kural kapali | oneri: alfabe `/` haric (A-Za-z0-9+) |
|---|---|---|---|
| URL yolundaki kimlik ('GET /api/v1/customers/<kimlik>/profile', n=1500): maskelenen | 0 | 1500 | 1500 |
| secret/kimlik icermeyen base64 blob (1500 adet): yanlis maske | 0 | 0 | 0 |
| H1 kod negatifleri (10.0 x 100 KB): FP / 100 KB | 2.803 | 2.803 | 2.803 |

hex run: `abcdef0123456789` + zero-width + kart numarasi onunde (16 hex + ZW) 200/200 maskelenmedi (SPEC: hex run >= 16 icindeki rakam adayi atlanir; zero-width yok sayilir).

### (c) Belge degerleri allowlist'i (SPEC §3.5)

SPEC'te adi gecen 21 belge degerinden maskelenen: 0 (hedef 0). Allowlist'e GIRMEYEN yakin degerlerden (`sk_test_`/`rk_test_`, alt alan/ek alan e-postalari, son hanesi bozuk test karti/SSN, EXAMPLF) maskelenen: 9/9 (hedef: 9). Allowlist kayit sayisi ref'te: 4 dize + 25 rakam-tabanli deger + e-posta kurallari (SPEC '~50 kayit').

### (d) SSN (US_SSN, NATID; SPEC §4)

`ssn:`/`SSN`/`social security number` baglamiyla gecerli SSN: 1500/1500 (100.00%); baglamsiz: 0/1500 maskelendi; gecersiz (area 000/666/9xx, group 00, serial 0000) + baglam: 0/1500 maskelendi.

### (e) IBAN ulke tablosu (SPEC §4: ~80 ulke)

Ref 87 ulke; her ulke icin 10 rastgele (yalniz rakamli BBAN, mod-97 gecerli, 4'lu gruplu) IBAN: tamami maskelenen ulke 87/87. Yalniz uzunluk tablosu + mod-97 olculur; harfli BBAN'lar bu testte yok.

### (f) Context penceresi bayt tabanli (SPEC §3.6: [-64, +32] bayt)

| dolgu (My Number baglam kelimesinden sonra) | 10 karakter | 20 | 21 | 22 | 40 | 60 | 64 | 70 |
|---|---|---|---|---|---|---|---|---|
| ASCII (1 bayt/karakter) | 100% | 100% | 100% | 100% | 100% | 0% | 0% | 0% |
| CJK (3 bayt/karakter) | 100% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |

Baglam kelimesi `マイナンバー` (18 bayt) adayin SOLUNDA; pencere sol = 64 bayt. ASCII dolguda sinir ~46 karakter, CJK dolguda 15 karakter (46 bayt) olmali; karakter tabanli pencere her ikisinde 64 olurdu.

### (g) H1 kapisi (i) sinif basina FP ve (ii) aday basina yanlis maske orani (D4 korpusu, dosya = leaf)

5,114,696 bayt (49.9 x 100 KB); sinif basina isabet: CREDIT_CARD 69, DE_STEUER_ID 17, TCKN 49 (toplam 135 = 2.703 / 100 KB).

| sayisal tur | aday (sinif icinde) | validator'i gecen = yanlis maske | aday basina % | SPEC §7 H1 (ii) tavani |
|---|---|---|---|---|
| TCKN | 6093 | 49 | 0.80 | <= 1.1 |
| DE_STEUER_ID | 6093 | 17 | 0.28 | <= 0.5 |
| CREDIT_CARD | 12079 | 69 | 0.57 | <= 3.1 |
| ES_DNI | 0 | 0 | - | <= 4.1 |
| ES_NIE | 0 | 0 | - | <= 4.1 |


## D16. SPEC §3.10 vault tasarimi: birim / `first_unit`, Yol 1 (aday + sozluk, sayi siniri yok), Yol 2 (automaton, cap 256, turev formlar)

Gercek `ref.redact_request` (Anthropic govdesi: user dokum -> assistant turu -> user; her istek sifirdan kurulur). 1. tur: N gecerli kimlik iceren dokum (`gen.id_dump`, `weak`: JP/KR/Aadhaar baglamli); 2. tur 'asistan' metni (`gen.assistant_turn`): vault'taki degerlerden rastgele 200 tanesi **acik**, baglam kelimesi OLMADAN (%60 duz, %20 bosluklu, %20 tireli yazim); ASSISTANT sinifi: taze tespit yok, yalniz vault-pass. Olcu: asistan metninde BIREBIR kalan (maskesiz) yerlestirme. 2 seed x N. Karsilastirma icin D9 tablosu (eski cap'li literal arama: 266 / 416 / 574 sizinti; ayracli 749/749).

| tur | N | vault (ort.) | maskesiz kalan / yerlestirilen | % | duz | bosluklu | tireli | rakamli | harfli | LATE-DETECT (2. istekte) |
|---|---|---|---|---|---|---|---|---|---|---|
| strong | 500 | 500 | 0/400 | 0.0 | 0/227 | 0/99 | 0/74 | 0/311 | 0/89 | 0 |
| strong | 2000 | 2000 | 0/400 | 0.0 | 0/229 | 0/101 | 0/70 | 0/312 | 0/88 | 0 |
| strong | 10000 | 10000 | 0/400 | 0.0 | 0/247 | 0/87 | 0/66 | 0/310 | 0/90 | 0 |
| weak | 500 | 500 | 0/400 | 0.0 | 0/227 | 0/99 | 0/74 | 0/400 | 0/0 | 0 |
| weak | 1500 | 1500 | 0/400 | 0.0 | 0/242 | 0/78 | 0/80 | 0/400 | 0/0 | 0 |

Toplam maskesiz kalan: 0/2000 (hedef 0). Ayracli yazimlar (bosluk/tire) dahil: 0/828 (eski cap'li arama: 749/749).

### Automaton cap'i (Yol 2): keyword-assignment secret'lari

1. turda 400 satir `USER<i>_PASSWORD=<rastgele 16-40 karakter>`; her biri 1. turda yerinde maskelenir. 2. tur: bunlardan 200 tanesi anahtarsiz, acik yazilir. Yol 2 sarti (>= 8 B, rakam + >= 2 sinif) gecen degerler automaton slotlarina ilk gorulme sirasiyla girer; cap asilirsa yayilmaz.

| cap | satir | yayilma sartini gecen | cap icindeki yerlestirme | cap icinde sizan | cap disindaki yerlestirme | cap disinda sizan | 'yayilamadi' sayaci | toplam yerlestirme | toplam sizan |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 400 | 389 | 128 | 0 | 72 | 72 | 133 | 200 | 72 |
| 1024 | 400 | 389 | 194 | 0 | 6 | 6 | 0 | 200 | 6 |


## D17. SPEC §3.2 `inner` birlesimi: iki ve UC kat gomulu JSON (derinlik cap 2)

`corpus(5001, n)` ilk 1,666 belge; k kat = metin `{"r": "..."}` icine k-1 kez gomulur, ham metin son kacis. Beklenen kume = `ref.detect(x)` span'lerinin kacis uzunluklariyla ham ofsete tasinmasi. `depth` = `ref.detect_escaped(depth=)`: SPEC cap'i 2; 3 = karsilastirma. 'maskeli JSON bozuk' = span'ler sabit bicimli placeholder ile degistirilince k kat `json.loads` ile cozulemiyor.

| gomulu kat | derinlik cap | kacis | belge | kume farki (belge) | EKSIK span | maskeli JSON bozuk (belge) |
|---|---|---|---|---|---|---|
| 2 | 2 | ensure_ascii=True | 1666 | 0 | 0 | 0 |
| 2 | 2 | ensure_ascii=False | 1666 | 0 | 0 | 0 |
| 2 | 3 | ensure_ascii=True | 1666 | 0 | 0 | 0 |
| 2 | 3 | ensure_ascii=False | 1666 | 0 | 0 | 0 |
| 3 | 2 | ensure_ascii=True | 1666 | 461 | 752 | 25 |
| 3 | 2 | ensure_ascii=False | 1666 | 355 | 469 | 25 |
| 3 | 3 | ensure_ascii=True | 1666 | 0 | 0 | 0 |
| 3 | 3 | ensure_ascii=False | 1666 | 0 | 0 | 0 |


## D18. SPEC §3.1 byte-preserving walker + `redact_request` bayt-ozdes gecis

`gen.random_json(seed)` ile 20,000 rastgele JSON (kok nesne, derinlik <= 10, tanınan key'ler nesne basina bir kez; bosluk bicimleri, `\uXXXX`/vekil cifti/`\/` kacislari, ham UTF-8, sayi/literal/bos kapsayici; hassas veri YOK). (i) `ref.redact_request(govde)` ciktisi girdiyle bayt-ozdes mi; (ii) walker'in string DEGER listesi `json.loads` agaciyla ayni sirada ayni mi (anahtarlar sayilmaz); (iii) `walk` leaf'leri bu kumenin altkumesi mi; (iv) 2,000 belgede ayni nesnede tanınan key iki kez -> reddedilmeli; (v) 2,000 kesik belge -> reddedilmeli; (vi) derinlik 128 kabul / 129 ret.

| olcum | sonuc | hedef |
|---|---|---|
| bayt-ozdes passthrough | 20000/20000 (hata 0) | tamami |
| walker string listesi == json.loads | 20000/20000 (129,122 string) | tamami |
| walk leaf'leri altkume | 20000/20000 | tamami |
| yinelenen tanınan key reddi | 2000/2000 | tamami |
| kesik belge reddi | 2000/2000 | tamami |
| derinlik 128 reddedilen / 129 reddedilen | False / True | False / True |


## D19. Uctan uca: Anthropic Messages govdesi (`gen.anthropic_session` -> `ref.redact_request` -> `ref.restore_body`)

400 oturum x 4 tur = 1,600 istek govdesi (system [attribution entry + metin, `cache_control`], 5 tool tanimi, cok turlu mesajlar: user text / `thinking`+`signature` / assistant text / `tool_use` / `tool_result` (duz, `[].text`, JSON-in-string); etiketli degerler `gen.corpus` belgelerinden; asistan metni ve `tool_use.input` daha once gecmis degerleri tekrarlar; thinking blogu da eski bir degeri anar). Her istek yeni bir vault ile islenir (client orijinalleri geri yollar). **Tespit edilebilir** = degerin kendi leaf'inin duz metninde `ref.detect` onu kapsiyor (anahtarsiz atama, baglamsiz zayif kimlik tasarim geregi kacar); asistan/tool_use tekrari = ilk gectigi yerde tespit edildiyse beklenen maske.

| etiket turu | etiketli deger | tespit edilebilir | son govdede acik kalan (tumu) | tespit edilebilir olup acik kalan | bunlardan: SPEC §3.10 yayilma sarti disi (rakamsiz/tek sinif atama degeri, asistan tekrari; tasarim) | tasarim disi acik kalan | tasarim disi kacak % |
|---|---|---|---|---|---|---|---|
| CREDIT_CARD | 968 | 968 | 0 | 0 | 0 | 0 | 0.00 |
| DE_STEUER_ID | 230 | 230 | 0 | 0 | 0 | 0 | 0.00 |
| EMAIL | 1291 | 1291 | 0 | 0 | 0 | 0 | 0.00 |
| ES_DNI | 179 | 179 | 0 | 0 | 0 | 0 | 0.00 |
| ES_NIE | 186 | 186 | 0 | 0 | 0 | 0 | 0.00 |
| IBAN | 529 | 529 | 0 | 0 | 0 | 0 | 0.00 |
| IN_AADHAAR | 143 | 95 | 48 | 0 | 0 | 0 | 0.00 |
| IN_GSTIN | 166 | 166 | 0 | 0 | 0 | 0 | 0.00 |
| IN_PAN | 183 | 135 | 48 | 0 | 0 | 0 | 0.00 |
| JP_MY_NUMBER | 319 | 176 | 143 | 0 | 0 | 0 | 0.00 |
| KR_RRN | 296 | 232 | 64 | 0 | 0 | 0 | 0.00 |
| PHONE_E164 | 1111 | 1111 | 0 | 0 | 0 | 0 | 0.00 |
| SECRET_ASSIGNED | 782 | 588 | 197 | 3 | 3 | 0 | 0.00 |
| SECRET_PREFIXED | 977 | 977 | 0 | 0 | 0 | 0 | 0.00 |
| TCKN | 188 | 188 | 0 | 0 | 0 | 0 | 0.00 |
| TR_VKN | 175 | 126 | 49 | 0 | 0 | 0 | 0.00 |
| TOPLAM | 7723 | 7177 | 549 | 3 | 3 | 0 | 0.00 |

- thinking/signature bayt-ozdesligi: 5187 (blok x govde) karsilastirmada 0 fark (hedef 0); thinking'de salt-okunur tarama isabeti: 1221.
- onek determinizmi (govde N redakte hali, kapanis `]}` haric, govde N+1'in bayt oneki mi): 1200 ciftte 0 ihlal (hedef 0); system+tools bolumu tum turlerde bayt-ozdes degil: 0 oturum (hedef 0).
- `restore_body` gidis-donus (`json.loads(restore(redact(x))) == json.loads(x)`): 1600 govdede 0 ihlal (hedef 0); fail-closed hata: 0 oturum (hedef 0).
- tur bazinda maske sayisi (TYPE kodu): CARD 2301, EMAIL 3270, IBAN 1329, NATID 4167, PHONE 2745, SECRET 3778; LATE-DETECT sayaci toplam 0.

## D20. Strong-checksum near-miss: gecerli degerin TEK rakami bozulur (SPEC §7: 'near-miss'lerin %100'u reddedilir')

Tur basina 1,000 deger (`gen.VALID`), rastgele bir rakam konumu baska bir rakamla degistirilir (checksum'u bozar); ayni TURLE maskelenen oran (baska bir turun validator'unun rastgele gecmesi ayri sutunda: D1 rastgele gecis orani). Tek rakam degisimi Luhn / mod-97 / mod-23'te her zaman gecersiz kilar; TCKN / Steuer-ID / GSTIN'de her zaman degil.

| tur | n | ayni turle maskelenen (near-miss reddedilmedi) | % | baska turle maskelenen (rastgele gecis) | % |
|---|---|---|---|---|---|
| TCKN | 1000 | 0 | 0.00 | 2 | 0.20 |
| DE_STEUER_ID | 1000 | 0 | 0.00 | 11 | 1.10 |
| CREDIT_CARD | 1000 | 0 | 0.00 | 0 | 0.00 |
| IBAN | 1000 | 0 | 0.00 | 0 | 0.00 |
| ES_DNI | 1000 | 0 | 0.00 | 0 | 0.00 |
| ES_NIE | 1000 | 0 | 0.00 | 0 | 0.00 |
| IN_GSTIN | 1000 | 0 | 0.00 | 0 | 0.00 |


## D21. SPEC §7 tespit kapilari: hold-out sonucu, tek tablo

Sentetik regresyon kapisidir, dogruluk iddiasi degildir (generator ve dedektor ayni spesifikasyondan yazildi; validator kodu paylasilmaz). Referans = Python; Rust urunu icin kapi sutunu gecerlidir. Hold-out = carrier sablonlarinin %30'u (gen `holdout` bayragi).

| kapi | esik | olculen | karar |
|---|---|---|---|
| Prefix secret: kural basina recall (43 kural, bagimsiz tasiyici) | >= %99.5; canary %100 | en dusuk %100.00 (n=100/kural; en dusuk Wilson alt siniri %96.30); kapi alti: yok | GECTI |
| Prefix secret: 13 kural, gen.corpus holdout | >= %99.5 | en dusuk %100.00 (n=8277) | GECTI |
| Prefix secret: negatif (near-miss, kisa govde, kod korpusu) | 0 maske | near-miss 0/520; kisa govde 0/344; kod korpusu 0 isabet | GECTI |
| Strong-checksum + email: satir basina recall (hold-out) | >= %99 | sinif %100.00 (n=15783); en kotu CREDIT_CARD %100.00 | GECTI |
| Strong-checksum + email: carrier x kodlama hucresi | >= %97 her hucre | gate alti hucre/satir: 0 | GECTI |
| Strong-checksum: near-miss reddi | %100 reddedilir | TCKN 0/1000, DE_STEUER_ID 0/1000, CREDIT_CARD 0/1000, IBAN 0/1000, ES_DNI 0/1000, ES_NIE 0/1000, IN_GSTIN 0/1000 ayni turle maskelendi (baska turle: TCKN 2, DE_STEUER_ID 11, CREDIT_CARD 0, IBAN 0, ES_DNI 0, ES_NIE 0, IN_GSTIN 0) | GECTI |
| Weak + context: tetikleyici pencerede recall (hold-out) | >= %98 | sinif %100.00 (n=1497); en kotu IN_AADHAAR %100.00; gate alti hucre/satir 0 | GECTI |
| Weak: tetikleyicisiz maske | 0 maske | VKN 0/2000, PAN 0/2000 | GECTI |
| Keyword-assignment: anahtar adi degerden once (hold-out) | >= %95 (gate) | %99.45 (n=1451); tumunde %73.12 (n=6172; gate degil, README'de yayinlanir) | GECTI |
| H1 (i): context'siz sayisal tipler disindaki her sinifta FP | 0 | tum siniflarda 0 | GECTI |
| H1 (ii): sayisal tiplerde aday basina yanlis maske | TCKN <= 1.1, Steuer <= 0.5, kart <= 3.1, DNI/NIE <= 4.1 | TCKN %0.80 (49/6093) <= 1.1; DE_STEUER_ID %0.28 (17/6093) <= 0.5; CREDIT_CARD %0.57 (69/12079) <= 3.1; ES_DNI %0.00 (0/0) <= 4.1; ES_NIE %0.00 (0/0) <= 4.1 | GECTI |
| H1 (iii): toplam FP / 100 KB ve A = B (dosya = leaf, satir = leaf) | <= 3.2 ve A = B | A 2.703; B 2.703 | GECTI |
| H2 (sayi-yogun): yalniz (ii); rastgele gecis oranlari tavan altinda | TCKN <= 1.1, Steuer <= 0.5, kart <= 3.1, DNI/NIE <= 4.1 | TCKN %0.91; DE_STEUER_ID %0.30; CREDIT_CARD %2.90; ES_DNI %3.85; ES_NIE %3.89 | GECTI |
| Escape esitligi: ham ve \uXXXX belgede span kumesi birebir | fark 0 | fark 0 belge-varyanti | GECTI |
| terms.txt: uretilen tum varyantlar (SPEC kurali) | %100 | 621/621 (%100.00); alt-dizi tuzagi 0/18 maskelendi (hedef 0) | GECTI |
| Ulusal mobil: ON'a gecis sarti (baglam kelimeli stres korpusu, ulke basina) | <= 0.1 FP / 100 KB | H1 0.000; stres en kotu ulke 58.43 (toplam 93.1) -> v0.1'de OFF kalir | KALDI |
| Regresyon: onceki referansa (SPEC'te alintilanan) gore recall dususu | <= 0.5 puan her hucrede | strong: 100.00 -> 100.00; weak: 100.00 -> 100.00; keyed hold-out: 99.45 -> 99.45; prefix (13 kural, en dusuk): 100.00 -> 100.00 | GECTI |

Gecen 16 / 17.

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
| kacisli HAM metin decode edilmeden eslesmez (decode sart) | eslesmez | taban %92.48 -> ascii=True %77.96, ascii=False %83.27 | DOGRULANDI |
| tam genislik rakamli kimlikler fold ile yakalanir | fold (§3.3) | recall %87.56 (taban %87.56) | DOGRULANDI |

### Tur-10 kural onerileri

| kural onerisi | olculen FN/FP | karar |
|---|---|---|
| fixed30 (SPEC §3.7: gecen orani < %30 ise baglam) | FN ort. (vf<=.1, n>=20) dense %100.0 / mixed %100.0; FN(n=100,vf=.05) %100 / %100; rastgele-only FP dense %0.00 / mixed %0.12; kod FP/100 KB A 0.000, B 2.703; perf C4 (FN<=%10, n>=30, vf<=.1): gecmedi | RED (C1 FN(n=100,vf=.05)>%5; C3 H1: A != B veya > 3.2) |
| excess (sec: gecen >= 2 ve oran > 3 x p) | FN ort. (vf<=.1, n>=20) dense %51.9 / mixed %53.2; FN(n=100,vf=.05) %52 / %52; rastgele-only FP dense %0.33 / mixed %0.44; kod FP/100 KB A 0.320, B 2.703; perf C4 (FN<=%10, n>=30, vf<=.1): gecmedi | RED (C1 FN(n=100,vf=.05)>%5; C2 rastgele-only FP>%0.3; C3 H1: A != B veya > 3.2) |
| binom (detect: binom ust kuyrugu < 0.001) | FN ort. (vf<=.1, n>=20) dense %56.8 / mixed %57.5; FN(n=100,vf=.05) %63 / %64; rastgele-only FP dense %0.00 / mixed %0.09; kod FP/100 KB A 0.000, B 2.703; perf C4 (FN<=%10, n>=30, vf<=.1): gecmedi | RED (C1 FN(n=100,vf=.05)>%5; C3 H1: A != B veya > 3.2) |
| always (yogunluk kurali yok; taban) | FN ort. (vf<=.1, n>=20) dense %0.0 / mixed %0.0; FN(n=100,vf=.05) %0 / %0; rastgele-only FP dense %2.49 / mixed %2.80; kod FP/100 KB A 2.703, B 2.703; perf C4 (FN<=%10, n>=30, vf<=.1): gecti | RED (C2 rastgele-only FP>%0.3) |
| atama anahtari: SPEC §3.8 tam kural (spec) — r10 'pass' + '_TOKEN'/'_KEY' dahil | recall keyed %99.67 (spec) / %100.00 (old) / %100.00 (bare); tumu %73.12 / %73.36 / %73.36; negatif FP/100 KB 0.000 / 0.000 / 0.000; iyi huylu ad havuzu yanlis maske 15 / 18 / 36 (/74); gizli ad atlanan 12 / 17 / 3 (/80) | KABUL (spec); tumu payda %73.1 < %95 (anahtarsiz atama kapsam disi, gate degil) |
| placeholder kisa TYPE kodu; L_MAX tablodan (r10-detect/proto/perf/sec) | L_MAX 21; en uzun placeholder 21 bayt; max_holdback 20 | KABUL |
| decode + ofset haritasi: 'detect_escaped' (r10-proto D3, r10-advocate) | kume farki 0 belge-varyanti (ensure_ascii=True: 0; ensure_ascii=False: 0; ensure_ascii=True + emoji onek (surrogate cifti): 0); etiketli recall duz %92.48 -> kacisli %92.48 | KABUL |
| VKN ve PAN baglam sartli (konsey karari) | baglamsiz maske VKN 0/2000, PAN 0/2000; baglamli VKN 2000/2000, PAN 2000/2000 | KABUL |
| '%s' alt dizgisi artik degeri reddetmez (yalniz tam sablon) | D2 SECRET_ASSIGNED basarisiz 0/20000 | KABUL |

### Tur-11: SPEC §10 'olculmedi' turetimleri ve referans<->SPEC hizalamasi (B1-B9)

| madde | olculen | karar |
|---|---|---|
| (1) yapılandırılmış leaf, key adı kuralı: A grubu yalnız SON parça (SPEC §3.2) | kaçak (n=4,000 leaf): daraltmasız %0.15 → daraltılmış %0.15 (6 leaf); yanlış maske, SPEC §3.8'i tetikleyen iyi huylu adlarda: daraltmasız 1998/2839 (%70.4) → daraltılmış 661/2839 (%23.3); bağlam kelimeli adlarda 168/6044 (%2.78); tetiklemeyen adlarda 27/11117 (anahtarsız taban 27) | ÖLÇÜLDÜ → SPEC'te 'daraltılmış biçim ölçülmedi' cümlesi yeni sayılarla değişmeli (öneri 1) |
| (2) BÜYÜK harfli '_TOKEN'/'_KEY' soneki (SPEC §3.4/§3.8) | havuz 168 iyi huylu / 261 gizli (≥150'şer): kuralla yanlış maske 76/168, kaçan gizli 18/261; kuralsız 57/168 ve 87/261; marjinal: +19 yanlış maske, 69 gizli ad kurtarıldı | KABUL (kural kaldırılırsa gizli kaçak %33.3'e çıkar) |
| (3) anahtar adı snake_case normalizasyonu (SPEC §3.4) | normalizasyonlu 76/168 yanlış maske, 18/261 kaçan; normalizasyonsuz 73/168, 25/261; marjinal: +3 yanlış maske, 7 gizli ad kurtarıldı (74/80 havuzunda: spec 15/74, kaçan 12/80) | KABUL (SPEC'e girdi; sayılar güncellenir) |
| (4) vault tasarımı (SPEC §3.10): 2. turda açık yazılan değerler; automaton cap 256 | kaçak 0/2000 (ayraçlı yazımlar 0/828; önceki cap'li arama 749/749); cap 256: 400 atama değerinden yayılma şartını geçen 389, cap içindeki 128 yerleştirmeden sızan 0, cap dışındaki 72'ten sızan 72 ('133 değer yayılamadı' sayacı); cap 1024'te sızan 6/200 (yayılma şartını geçemeyen: rakamsız/tek sınıf) | HEDEF TUTTU (0/2000); cap aşımı atama secret'ı sızdırıyor → bilinen/ölçülen |
| (5) JSON-in-string 'inner' birleşim; üç kat (SPEC §3.2) | iki kat: fark 0/3332 belge-varyantı, bozuk JSON 0; üç kat (cap 2): fark 816, eksik span 1221, bozuk JSON 50; üç kat (cap 3): fark 0, bozuk 0 | HEDEF TUTTU: iki katta fark 0, bozuk 0; üç katta cap 2 TUTMUYOR (bozuk JSON 50), cap 3 tutuyor |
| (6) walker: bayt-özdeş passthrough, leaf eşitliği, yinelenen key | 20,000 rastgele JSON: bayt-özdeş 20000, 'json.loads' leaf eşitliği 20000, yinelenen key reddi 2000/2000, kesik belge reddi 2000/2000, derinlik 128/129: (False, True) | HEDEF TUTTU |
| (7) uçtan uca Anthropic Messages gövdesi | 1,600 gövde: tespit edilebilir etiketli değerden açık kalan 3/7177 (bunlardan 3 SPEC §3.10 yayılma şartı dışı: rakamsız atama değerinin asistan tekrarı; tasarım dışı 0; türe göre D19); thinking/signature fark 0/5187; önek determinizmi ihlali 0/1200; system+tools sabit kısım farkı 0; restore gidiş-dönüş ihlali 0/1600; fail-closed 0 | HEDEF TUTTU (tasarım dışı sızıntı 0; yayılma şartı dışı 3 tasarım gereği) |
| (8) 'terms.txt' küçük harf varyantı (SPEC §8) | tek kelimeli sözlük-kelimesi terimler (10 terim, 2269 sözcük): tüm varyantlar 2269 yanlış maske, küçük harf kapalı 575, SPEC kuralı 575; küçük harfli yazım recall'u kapalıyken 0/124, SPEC kuralında 124/124; çok kelimeli sözlük-kelimesi terimler (bigram-stres metni): lower=True 3650, kapalı 0, SPEC kuralı 3650 yanlış maske; doğal metinde 0 / 0 / 0 | ÖLÇÜLDÜ; SPEC §8 çok kelimeli istisna: sözlük-kelimesi bigram terimlerde FP var (bkz. D14m) |
| (9) SPEC §7 tespit kapıları (hold-out) tek tabloda | 16/17 kapı geçti (D21) | KALDI: Ulusal mobil: ON'a gecis sarti (baglam kelimeli stres korpusu, ulke basina) |

### SPEC YANLIŞ / TUTARSIZ (olcumun SPEC kuralini yanlisladigi yerler)

- SPEC YANLIŞ: §3.5 'base64 run ≥ 24 içindeki digit adayı atlanır' (alfabe `/` içerirse): URL yolundaki kimlik 0/1500 maskelendi (kural kapalıyken 1500/1500; `/` hariç alfabede 1500/1500); base64 blob yanlış maskesi kuralla 0, kuralsız 0, `/` hariç 0/1500.
- SPEC YANLIŞ (ölçüme göre): §3.4 '`.` ayraç' ondalık sayıyı kimlik adayı yapıyor: toplam 7–19 haneli ondalık sayıların 95/6000'i (%1.58) maskelendi (düz 11 haneli rastgele sayı: 86/6000); §3.5 ondalık-komşu kuralı yalnız adayın dışındaki komşulara bakar.
- SPEC TUTARSIZ: §3.4 'AC-A ≤ 64 literal' ile '~45 prefix' birlikte tutmaz: 45 + 5 (`-----BEGIN eyJ :// Bearer Basic`) + 16 base64 literal'i = 66 > 64; ref 43 prefix kuralı kullanır (43 + 5 + 16 = 64).
- SPEC YANLIŞ: §3.2 'derinlik cap 2' + 'bozuk JSON 0': üç kat gömülü JSON'da cap 2 ile 50/3332 belge-varyantında maskelenmiş JSON bozuk, 816 varyantta span kümesi farklı (1221 eksik span); cap 3'te fark 0, bozuk 0 (dördüncü kat ölçülmedi).

## SPEC↔REF FARKI

SPEC↔REF FARKI: kalan 0 (KAPSAM DIŞI: 6 madde)

Kapatilan farklar (ref SPEC'e cekildi):

- §3.4 `.` ayracı ve zero-width (U+200B/C/D, FEFF) yok sayma: `SEPD`, `ZW`, `_dwin` (rakamlar arası ZW belirteç birleştirir); ölçüm D15(a), öz-test `§3.4 `.` ayraci + zero-width`.
- §3.8 '≤ ~25 B içinde operatör': SPEC metni ölçülen kurala (ad belirtecinden hemen sonra operatör) çekildi; ref zaten uyumlu, fark kalmadı.
- §3.5 belge değerleri allowlist'i: `ALLOW`/`ALLOWD`/e-posta kuralları/açık materyal (`ssh-rsa`, PUBLIC KEY, CERTIFICATE, `pk_live_`); ölçüm D15(c). SECRET_PREFIXED ve EMAIL davranışı değişti.
- §3.4/§3.5 prefix kuralları: 43 kural (SPEC '~45'; AC-A ≤ 64 literal sınırı için 43), kural başına Shannon tabanı (2.0–3.0), base64 literal hit'i (5 secret × 3 hizalama + PEM, run ≤ 8 KB, iç validator), yürüyüş cap'leri (512 B / 256 B / 8 KB / 16 KB), validator iş bütçesi (8 × gövde, aşım = `BudgetExceeded`); ölçüm D12b.
- §3.5 hex run ≥ 16 / base64 run ≥ 24 ve ondalık/üs/`0x` komşuluğu: `_nb_bad`, `RUNS`; ölçüm D15(b) (SPEC YANLIŞ bulgusu: bkz. aşağıda).
- §3.6 bayt tabanlı pencere: `_win` (UTF-8, [-64, +32] bayt); ölçüm D15(f).
- §3.9 `resolve`: kısmi kesişimde birleşim (tip = yüksek öncelikli), öncelik sırası PEM > DB-URL > prefix > JWT > atama > checksum ID > email > context'li > vault/terms, girdideki `[[TYPE_id]]` ile çakışan span reddi.
- §3.10 vault tasarımının güncel hali: `Vault` (Yol 1: normalize `HashMap`, cap'siz, aday üreticileri digit-run/≤34 alnum belirteç/`@`/AC-A/+CC; Yol 2: yalnız atama secret'ları + türev formlar [base64 × 3 hizalama, percent], cap 256, yayılma şartı), birim/`first_unit`/LATE-DETECT, terms birim 0; ölçüm D16.
- §3.1/§3.2 byte-preserving JSON walker + leaf sınıfları + `redact_request(body_bytes) -> bytes` (eşleşme yoksa girdi nesnesi aynen döner) + `restore_body`; ölçüm D18, D19.
- §3.2 `inner` birleşim: `detect_escaped` varsayılanı `inner`, `union` yalnız ölçüm için; üç kat ölçümü D17.
- §3.2 yapılandırılmış leaf key-adı kuralının daraltılmış hali: `spec_group(narrow=True)`, `detect_leaf(narrow=True)` (varsayılan); daraltmasız `narrow=False` ölçüm için; ölçüm D11-b.
- §3.4 AC-B: anahtar adı snake_case normalizasyonu ve `_TOKEN`/`_KEY` son eki ref varsayılanı; `nonorm`/`nosuffix` ölçüm içindir; ölçüm D10b.
- §4 SSN (US_SSN → NATID): tireli, area/group/serial kuralları, bağlam `ssn`/`social security`; ölçüm D15(d).
- §4 IBAN: ülke tablosu 55 → 87 (SPEC ~80); ölçüm D15(e).
- §4 DE ulusal mobil: SPEC'te yok; ref'te DE deseni hiç olmadı, D13'ten DE satırı ve metni kaldırıldı.
- §4 KR RRN: SPEC 'tireli'; ref artık tiresiz 13 haneyi kabul etmez.
- §3.4 rakam-dizisi uzunluğu 8–19 (ref 9–19 idi): 8 haneli aday türü yok, davranış değişmedi (aday türleri 9+).
- §8 `terms.txt`: küçük harf varyantı yalnız çok kelimeli terimde (`term_variants(lower='spec')` varsayılan), ASCII küçük harf varyantı; ölçüm D14, D14m.

KAPSAM DIŞI (Rust'a ozgu ya da SPEC'in yazmadigi ayrinti; ref'te kapatilacak fark yok):

- §3.4 IBAN/DNI/NIE/GSTIN/PAN'ın 'aynı digit-run geçişinden, run'ın sol/sağındaki 1–5 büyük harfe bakarak' türetilmesi: KAPSAM DIŞI: Rust'a özgü aday-türetme yöntemi; ref aynı kümeyi belirteç tabanlı bulur (D2 çapraz doğrulama 16/16, D5 recall); davranış farkı ölçülmedi (iki yöntemin aynı geçiş sayısı hedefi Rust performans konusu).
- §3.1 walker'ın veri yapıları (`frame[depth]` bitmask, 16 B leaf kaydı, sorted-slice key tablosu, `memchr2`, `u32` ofsetler) ve §3.3 sparse offset map: KAPSAM DIŞI: Rust'a özgü bellek/hız ayrıntısı; ref aynı semantiği (leaf kümesi, sınıflar, fail-closed) Python ağacıyla uygular ve D18 `json.loads` ile doğrular.
- §3.4 AC-A / AC-B / vault automaton'u 'Teddy' ve Aho-Corasick: KAPSAM DIŞI: ref `str.find` döngüsüyle aynı eşleşme kümesini verir; cap 256 ve literal sayısı (64) davranış olarak uygulanır ve assert edilir.
- §8 'tek kelimelik terim için yüklemede uyarı basılır' ve `Latin < 3 harf / > 512 satır = child başlamadan hata`: KAPSAM DIŞI (uyarı kısmı): CLI davranışı, Python referansında CLI yok; hata kısmı ref'te `ValueError`.
- §3.6 ASCII bağlam kelimelerinin 'kelime sınırlı' aranması ve §3.8 hash bağlamında kelime sınırı (`rev` alt-dizi değil): KAPSAM DIŞI: SPEC bu ayrıntıyı yazmıyor ('ASCII case-insensitive', 'aynı satırda ... rev'); ref kelime sınırlı okur; Rust'un alt-dizi okuması farklı sonuç verirdi → SPEC'e yazılmalı (öneri 9).
- §3.11 HMAC (`ring::hmac`), `Zeroizing`, `Debug` yok, `forbid(unsafe_code)`: KAPSAM DIŞI: Rust tipleri; ref `hmac` stdlib ve aynı girdi kuralıyla (TYPE ‖ 0x00 ‖ decoded bayt) id üretir.

## BULGULAR

1. DUZELTILDI (gen.py): `gen.dense_leaf(..., 9, ..., 'ES_DNI')` eskiden ValueError veriyordu (isdigit kosulu); simdi 200 satirlik leaf'te 100 gecerli DNI, ES_NIE icin 100 span uretiyor; D3/D3' dogrudan gen.dense_leaf kullanir.
2. DUZELTILDI (ref.py): SPEC §4 VKN ve PAN'i baglama baglar; ref artik bunlari baglamsiz maskelemiyor: baglamsiz cumlede gecerli VKN 0/2000, gecerli PAN 0/2000 maskelendi (eskiden 2000/2000); baglamla (`vergi no:` / `PAN`) VKN 2000/2000, PAN 2000/2000 maskelendi.
3. D2: 16 turun hepsi %100 (20,000/tur); SECRET_ASSIGNED 0/20000 sapma (SPEC §3.8 degerlendirmesi, grup A kurali).
4. SECRET_ASSIGNED recall'u (D5') SPEC §3.8 tam kuraliyla: keyed %99.67 (n=4528; eski kural %100.00), holdout %99.45; tumu %73.12 (n=6172); anahtarsiz 1644 span'in 0'i maskelendi. Kacan keyed span'ler B grubu anahtarlarda (`AUTH_TOKEN`) rakamsiz ya da dusuk entropili degerlerdir (SPEC §3.8: >= 16 + rakam + Shannon >= 3.5).
5. ref.py placeholder'i SPEC §3.11'e cekili (TYPE kodu tablosu, base32lower id): L_MAX = 21 (tablodan turetilir), korpusta en uzun placeholder 21 bayt, max_holdback 20 bayt.
6. Redact sizintisi: 4542 etiketli deger D5'te tam tespit edilemedigi icin cikista kaldi (ayrinti D5 hucreleri); tam tespit edilmis degerlerde sizinti 0.
7. Decode adimi SART: kacisli ham metinde recall %92.48 -> %77.96 (ensure_ascii=True) / %83.27 (False); 1318 belgede span kumesi tabandan farkli (D7). `detect_escaped` ile (D7') 0 belge-varyantinda fark kaldi.
8. H1 negatiflerinde FP/100 KB (D4): dosya=leaf 2.703, satir=leaf 2.703 (SPEC §7: A = B ve <= 3.2); D4' dort kuralda A/B: fixed30 0.000/2.703; excess 0.320/2.703; binom 0.000/2.703; always 2.703/2.703. Yaprak bolunmesinden bagimsiz tek kural `always`.
9. Yogunluk kurali (D3, fixed30 esik taramasi): FN adim fonksiyonu; ort. FN vf=.1'de esik 0.1 %0, esik 0.2 %98, esik 0.3 %100, esik 0.5 %100; vf=.3'te esik 0.1 %0, esik 0.2 %0, esik 0.3 %0, esik 0.5 %100; 1/3 senaryosunda 0.1 %0, 0.2 %0, 0.3 %0, 0.5 %100.
10. Yogunluk kurallari (D3'): gercek orani <= %10 sutunlarda ort. FN (dense / mixed): fixed30 %100.0 / %100.0; excess %51.9 / %53.2; binom %56.8 / %57.5; always %0.0 / %0.0; rastgele-only FP (dense / mixed): fixed30 %0.00 / %0.12; excess %0.33 / %0.44; binom %0.00 / %0.09; always %2.49 / %2.80.
11. Davranis degisiklikleri (sayi icermez; ayrinti 'SPEC↔REF FARKI'): tur-10: `ref.detect` varsayilani SPEC §3.7, anahtar kurali SPEC §3.8, weak baglam listeleri ve ulusal mobil deseni SPEC §4, `terms`/`detect_leaf`/re-entrant `detect_escaped`/`vault_spans` eklendi. tur-11: **SECRET_PREFIXED ve EMAIL DAVRANISI DEGISTI** (Rust diferansiyel testi icin): (a) belge degeri allowlist'i (`AKIAIOSFODNN7EXAMPLE`, AWS dokuman secret'i, jwt.io ornegi, test kartlari, `12345678950`, SSN ornekleri maskelenmez; e-posta: `example.com/.org/.net`, `.test/.example/.invalid/.localhost`, local-part `noreply|no-reply|git`, `users.noreply.github.com` maskelenmez; `pk_live_/pk_test_`, `ssh-rsa`, PUBLIC KEY, CERTIFICATE icindeki adaylar atlanir; `sk_test_`/`rk_test_` maskelenir); (b) prefix tablosu 30 -> 43 kural (yeni: `sk-ant-admin01-`, `sk-ant-oat01-`, `sk-svcacct-`/`sk-admin-` ayri, `A3T`, `xoxr-`/`xoxs-`, `hooks.slack.com/workflows|triggers/`, `glrt-`, `whsec_`, `sq0atp-`, `SG.`, `dop_v1_`, `shpat_`, `pypi-AgEIcHlwaS5vcmc`, `discord.com/api/webhooks/`); `sk-ant-` genel onek yerine yalniz `api03-/admin01-/oat01-`; (c) kural basina Shannon tabani (hex govdeli `dop_v1_`/`shpat_` 2.0, digerleri 2.5; once tek 2.5); (d) yuruyus cap'leri: onek govdesi <= 512 B, DB-URL <= 256 B, JWT <= 8 KB, PEM END <= 16 KB; basarili eslesme cursor'i ilerletir; validator is butcesi 8 x govde (asim = `BudgetExceeded`); (e) base64 sarmali secret (5 secret x 3 hizalama + PEM) tum run olarak maskelenir; (f) kismi kesisimde BIRLESIM (eskiden dusuk oncelikli atiliyordu): span genisleyebilir; EMAIL ve SECRET_PREFIXED SPEC §3.9 onceligiyle (PEM > DB-URL > prefix > JWT > atama > checksum ID > EMAIL > baglamli > vault/terms); (g) girdide zaten bulunan `[[TYPE_id]]` ile cakisan span reddedilir; (h) vault-pass: onceki turdaki degerler ayracli/base64/percent bicimleriyle de maskelenir (EMAIL/SECRET_PREFIXED Yol 1 sozlugu).
12. Etiket-turu uyusmazligi (span ayni, tur farkli): 35 adet (TCKN/Steuer-ID cakisimi tipik).

SPEC §3.7 KARARI (olcumle uyumlu): yogunluk kurali YOK (`always`). FN: n=100, vf=.05 sutununda always dense %0 / mixed %0 (fixed30 %100 / %100; excess %52 / %52; binom %63 / %64); gercek orani <= %10 sutunlarda ortalama FN always %0.0 (fixed30 %100.0; excess %52.5; binom %57.2). Bedel: rastgele-only FP dense %2.49 / mixed %2.80; kod FP A 2.703 = B 2.703 / 100 KB; yaprak bolunmesinden bagimsiz tek kural always (fixed30 A 0.000 / B 2.703; excess A 0.320 / B 2.703; binom A 0.000 / B 2.703); tur kirilimi (dense, n=100, vf=.05): dusuk-p turlerde (TCKN, Steuer-ID) FN %0, yuksek-p turlerde (kart, DNI, NIE) FN %0.

## SPEC'E ONERILEN DEGISIKLIKLER

Her madde: SPEC yeri, TAM degistirme cumlesi, dayandigi sayi (SONUC.md bolumu). Hepsi Python referansinda olculmustur; Rust urunu icin kanit degildir.

1. **§3.2 'Yapılandırılmış leaf'in key adı' maddesinin son cümlesi ('**daraltılmış biçim ölçülmedi** (§10-5)') ve §10-5 ilk öğesi** — "Daraltılmış biçim ölçüldü (ölçüldü, Python referansı, experiments/SONUC.md D11-b): kaçak daraltmasız %0.15 → daraltılmış %0.15 (n=4,000); SPEC §3.8'i tetikleyen iyi huylu adların altındaki leaf'lerde yanlış maske %70.4 → %23.3, bağlam kelimeli adlarda %2.78, tetiklemeyen adlarda %0.24." — dayanak: D11-b (daraltmasız / daraltılmış sütunları aynı leaf'lerde)
2. **§3.8 'Ad havuzu' cümlesi (74/80 sayıları) ve §3.4 AC-B normalizasyon cümlesi** — "Ad havuzu (yalnız adın etkisi, üst sınır): 74 iyi huylu adın 15'i maskelenir, 80 gizli adın 12'i kaçar (snake_case normalizasyonu artık kuralın parçasıdır; normalizasyonsuz 16); genişletilmiş havuzda (168 iyi huylu / 261 gizli, env/JSON/YAML adları) yanlış maske 76/168, kaçan gizli 18/261; BÜYÜK harfli `_TOKEN`/`_KEY` soneki kaldırılırsa kaçan gizli 87/261'e, yanlış maske 57/168'e değişir; normalizasyon kaldırılırsa kaçan 25/261." — dayanak: D10, D10b
3. **§3.5 'Sınır' maddesi (base64 run ≥ 24) — SPEC YANLIŞ** — "Digit adayı hex run ≥ 16 (zero-width yok sayılır) veya **`/` içermeyen** base64 run (alfabe `A-Za-z0-9+`) ≥ 24 içindeyse ya da ondalık/üs/`0x` komşusuysa atlanır; `/` ile ayrılmış yol parçaları base64 sayılmaz. Ölçüm: `/` dahil alfabede URL yolundaki kimlik 0/1500 maskelendi, `/` hariçte 1500/1500; secret içermeyen base64 blob'larda yanlış maske ikisinde 0 / 0; H1 FP/100 KB 2.803 / 2.803." — dayanak: D15(b)
4. **§3.4 'Digit-run tarayıcı' (`.` ayracı) ve §3.5 ondalık-komşu kuralı** — "`.` ayraç olarak yalnız ardışık ≥ 3 haneli gruplar (en az iki `.` ayracı) arasında geçerlidir; tek `.` içeren `d.ddd` biçimi ondalık sayıdır ve aday olmaz. Ölçüm (bugünkü SPEC): toplam 7–19 haneli ondalık sayıların %1.58'i (95/6000) kimlik/kart sayıldı; düz 11 haneli rastgele sayılarda %1.43." — dayanak: D15(a) (öneri cümlesi ölçülmedi: yalnız bugünkü kuralın FP'si ölçüldü)
5. **§3.10 'Neden (ölçüm)' maddesi son cümleleri** — "Gerçek vault-pass ile ölçüldü (ölçüldü, Python referansı, experiments/SONUC.md D16): 2. turda açık yazılan değerlerin maskesiz kalanı 0/2000 (bosluklu/tireli yazımlar dahil; D9'daki cap'li literal aramada 266 / 416 / 574 ve ayraçlı 749/749); automaton cap 256'da 400 atama değerinden yayılma şartını geçen 389'nin 133 tanesi yayılamadı, cap dışı yerleştirmelerin 72/72'i 2. turda açık gitti (cap içindekilerden 0/128)." — dayanak: D16
6. **§3.2 'JSON-in-string' maddesi: '(derinlik cap 2, offset map bileşimi)' ve 'Ölçüm' cümlesi** — "(derinlik cap 3, offset map bileşimi). Ölçüm (ölçüldü, Python referansı, experiments/SONUC.md D11-a, D17): iki kat gömülü JSON'da `inner` ile span kümesi farkı 0, bozuk JSON 0; üç kat gömülüde derinlik cap'i 2 ile 816/3332 belge-varyantında span eksik (1221 span), bozuk JSON 50; cap 3 ile fark 0." — dayanak: D17
7. **§3.4 AC-A maddesi ve §4 'Prefix secret' satırı ('~45 kural')** — "AC-A (case-sensitive, ≤ 64 literal): 43 secret prefix'i, `-----BEGIN`, `eyJ`, `://`, `Bearer `, `Basic `, 16 base64 literal'i (43 + 5 + 16 = 64). Referansta 43 kural tek tek ölçüldü: en düşük recall %100.00 (n=100/kural, bağımsız taşıyıcı), kısa gövdede yanlış maske 0/344; base64 sarmalı (3 hizalama) 180/180." — dayanak: D12b
8. **§3.5 'Belge değerleri' maddesi ('~50 kayıt')** — "Belge değerleri (tam eşleşme; referansta 4 dize ve 25 rakam-tabanlı değer, ayrıca e-posta ve açık materyal kuralları) maskelenmez: <§3.5'teki mevcut liste aynen>. Ölçüm: SPEC'te adı geçen 21 değerden 0 maskelendi; listeye girmeyen 9 yakın değerden (`sk_test_`, alt alan e-postası, bozuk SSN, EXAMPLF) 9 maskelendi." — dayanak: D15(c); kayıt sayısı '~50' yerine SPEC listesinin açık sayısı yazılmalı
9. **§3.6 ve §3.8 (bağlam kelimesi ve hash bağlamı)** — "ASCII bağlam kelimeleri ve §3.8 hash-bağlam kelimeleri **kelime sınırlıdır** (kelimenin iki yanı ASCII alnum değil); alt-dizi eşleşmesi yapılmaz (`prev_password` içindeki `rev` hash bağlamı sayılmaz)." — dayanak: ref davranışı; SPEC'teki mevcut ifade ('ASCII case-insensitive') yetmiyor — Rust ile ref'in ayrışmaması için
10. **§8 `terms.txt` küçük harf varyantı cümlesi ve §10-5 ('çok kelimeli terimde ... ölçülmedi')** — "Çok kelimeli terim istisnası ölçüldü (ölçüldü, Python referansı, experiments/SONUC.md D14m): sözlük kelimelerinden oluşan 6 çok kelimeli terimde (`Will Mark`, `May Hope`...) bigram-stres metninde (3650 / 0 / 3650 yanlış maske: tüm varyantlar / küçük harf kapalı / SPEC kuralı) küçük harf varyantı yanlış maske üretir; doğal metinde 0 / 0 / 0; gerçek ad+soyad çiftleri sözlük bigram'ı olmadığında bedel ölçülmedi. Karar: istisna korunur ve README'ye 'sözlük kelimelerinden oluşan çok kelimeli terimde küçük harf yazımı da maskelenir' yazılır." — dayanak: D14m
11. **§3.3 / §7 'Escape eşitliği' ve §1 sayıları (referans SPEC'e hizalanınca değişen sayılar)** — "Aynı 20,000 belgede (corpus(5001, n)) yeni referansla: strong+email hold-out %100.00, weak+context hold-out %100.00; etiketli değerlerden maskelenmeden kalan 4542; keyword-assignment keyed hold-out %99.45, tümü %73.12; kod negatiflerinde FP/100 KB A 2.703, B 2.703." — dayanak: D5, D5', D6, D4 (SPEC §1'deki sayılar bu değerlerle yeniden kontrol edilmeli)
