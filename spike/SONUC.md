# SONUC — donanım bütçesi spike'ı (ürün değil)

Bu dosya `spike/olc.sh` tarafından üretilir (ölçüm: `./olc.sh measure`, bu rapor: `./olc.sh report`). Sayıların hepsi `spike/out/*.txt` ham çıktısındandır. Tablo hücreleri: medyan [min, max], 5 tekrar. MB = 10^6 bayt, MiB = 2^20 bayt (RSS karşılaştırmaları MiB). Binary bütçesi 5.0 MB = 5 000 000 B alındı (muhafazakâr).

## Makine / araç
```
nproc: 12
cpu:  Intel(R) Xeon(R) CPU E5-2699C v4 @ 2.20GHz
kernel: 6.8.0-147-generic
mem: MemTotal:       14309832 kB
CLK_TCK: 100
rustc 1.100.0 (0ef1bc386 2026-11-09)
cargo 1.100.0 (3acc79c0c 2026-11-05)
```

## Bütçe tablosu (SPEC §7)

| Bütçe (SPEC §7) | Ölçülen | Karar | Not |
|---|---|---|---|
| M1 binary glibc-opt3-tls (≤ 5.0 MB = 5 000 000 B) | 2431608 B (2.43 MB) | GEÇTİ | tek ölçüm (build deterministik; tekrar anlamsız) |
| M1 binary glibc-opt3-notls (≤ 5.0 MB = 5 000 000 B) | 1174528 B (1.17 MB) | GEÇTİ | tek ölçüm (build deterministik; tekrar anlamsız) |
| M1 binary glibc-optz-tls (≤ 5.0 MB = 5 000 000 B) | 1908328 B (1.91 MB) | GEÇTİ | tek ölçüm (build deterministik; tekrar anlamsız) |
| M1 binary glibc-optz-notls (≤ 5.0 MB = 5 000 000 B) | 960736 B (0.96 MB) | GEÇTİ | tek ölçüm (build deterministik; tekrar anlamsız) |
| M1 binary musl-opt3-tls (≤ 5.0 MB = 5 000 000 B) | 2552712 B (2.55 MB) | GEÇTİ | tek ölçüm (build deterministik; tekrar anlamsız) |
| M1 binary musl-opt3-notls (≤ 5.0 MB = 5 000 000 B) | 1299336 B (1.30 MB) | GEÇTİ | tek ölçüm (build deterministik; tekrar anlamsız) |
| M1 binary musl-optz-tls (≤ 5.0 MB = 5 000 000 B) | 2028424 B (2.03 MB) | GEÇTİ | tek ölçüm (build deterministik; tekrar anlamsız) |
| M1 binary musl-optz-notls (≤ 5.0 MB = 5 000 000 B) | 1082248 B (1.08 MB) | GEÇTİ | tek ölçüm (build deterministik; tekrar anlamsız) |
| M2 RSS açılış, opt3 (≤ 6 MiB) | 3400 [3336, 3448] kB; HWM 3400 [3336, 3448] kB | GEÇTİ | 5 sn bekleme, istek yok; med [min, max] |
| M2 RSS ilk request sonrası idle, opt3 (≤ 10 MiB) | 3504 [3472, 3552] kB | GEÇTİ | 10 KB gövde, 1 sn sonra |
| M2 RSS 100×10KB sonrası, opt3 | 3532 [3500, 3580] kB; HWM 3532 [3500, 3580] kB | (bütçe yok) |  |
| M7 RSS 2 MB gövde tepesi (VmHWM), opt3 (≤ 20 MiB) | 7712 [7676, 7736] kB | GEÇTİ | 1 istek sonrası; tüm 100 istek sonrası HWM: 12388 [12156, 13052] kB |
| M7 RSS 100×2MB sonrası idle, opt3 (≤ 14 MiB) | 4732 [4560, 12644] kB | GEÇTİ |  |
| M3 idle 30 sn: CPU, opt3 (bütçe 0 ms / 60 sn) | 0 [0, 0] tick (×10 ms) | GEÇTİ | pencere 30 sn (spec 60 sn); 10 ms çözünürlük |
| M3 idle 30 sn: uyanma vekili (ctxt switch), opt3 (bütçe 0) | gönüllü 0 [0, 0], gönülsüz 0 [0, 0] | GEÇTİ | tüm thread'ler toplamı; iş parçacığı sayısı: 1 [1, 1] |
| M2 RSS açılış, optz (≤ 6 MiB) | 3120 [3012, 3164] kB; HWM 3120 [3012, 3164] kB | GEÇTİ | 5 sn bekleme, istek yok; med [min, max] |
| M2 RSS ilk request sonrası idle, optz (≤ 10 MiB) | 3208 [3052, 3240] kB | GEÇTİ | 10 KB gövde, 1 sn sonra |
| M2 RSS 100×10KB sonrası, optz | 3236 [3080, 3268] kB; HWM 3236 [3080, 3268] kB | (bütçe yok) |  |
| M7 RSS 2 MB gövde tepesi (VmHWM), optz (≤ 20 MiB) | 7452 [7316, 7608] kB | GEÇTİ | 1 istek sonrası; tüm 100 istek sonrası HWM: 12400 [12148, 12856] kB |
| M7 RSS 100×2MB sonrası idle, optz (≤ 14 MiB) | 4480 [4368, 7496] kB | GEÇTİ |  |
| M3 idle 30 sn: CPU, optz (bütçe 0 ms / 60 sn) | 0 [0, 0] tick (×10 ms) | GEÇTİ | pencere 30 sn (spec 60 sn); 10 ms çözünürlük |
| M3 idle 30 sn: uyanma vekili (ctxt switch), optz (bütçe 0) | gönüllü 0 [0, 0], gönülsüz 0 [0, 0] | GEÇTİ | tüm thread'ler toplamı; iş parçacığı sayısı: 1 [1, 1] |
| M6 eklenen gecikme p50 / p99, 10240 B, opt3 (≤ 0.2 / 1 ms) | Δp50 0.2947 [0.1678, 0.3802] ms; Δp99 0.8138 [-0.2362, 3.4614] ms | KALDI | toplam süre farkı (proxy − doğrudan), 5 tekrar × 200 istek; mutlak: doğrudan p50 0.1403, proxy p50 0.435 ms |
| M6 eklenen gecikme p50 / p99, 10240 B, optz (≤ 0.2 / 1 ms) | Δp50 0.3239 [0.2699, 0.4288] ms; Δp99 0.0664 [-1.8603, 4.6813] ms | KALDI | toplam süre farkı (proxy − doğrudan), 5 tekrar × 200 istek; mutlak: doğrudan p50 0.2193, proxy p50 0.5542 ms |
| M6 eklenen gecikme p50 / p99, 204800 B, opt3 (≤ 2 / 5 ms) | Δp50 3.4342 [3.1355, 5.9393] ms; Δp99 13.7344 [9.3508, 22.5495] ms | KALDI | toplam süre farkı (proxy − doğrudan), 5 tekrar × 200 istek; mutlak: doğrudan p50 0.6749, proxy p50 4.005 ms |
| M6 eklenen gecikme p50 / p99, 204800 B, optz (≤ 2 / 5 ms) | Δp50 4.2023 [3.2115, 5.1211] ms; Δp99 10.8663 [0.6808, 15.136] ms | KALDI | toplam süre farkı (proxy − doğrudan), 5 tekrar × 200 istek; mutlak: doğrudan p50 0.6637, proxy p50 4.8289 ms |
| M6 eklenen gecikme p50 / p99, 2097152 B, opt3 (≤ 22 / 35 ms) | Δp50 38.8171 [37.0952, 48.4858] ms; Δp99 83.9356 [67.0959, 136.654] ms | KALDI | toplam süre farkı (proxy − doğrudan), 5 tekrar × 200 istek; mutlak: doğrudan p50 5.962, proxy p50 46.2917 ms |
| M6 eklenen gecikme p50 / p99, 2097152 B, optz (≤ 22 / 35 ms) | Δp50 56.9157 [52.7864, 70.5959] ms; Δp99 104.56 [55.1283, 221.637] ms | KALDI | toplam süre farkı (proxy − doğrudan), 5 tekrar × 200 istek; mutlak: doğrudan p50 6.3977, proxy p50 62.4078 ms |
| M6 (isabet-yoğun gövde: corpus metni) 200 KB, opt3 (bütçe 2 / 5 ms) | Δp50 5.654 [5.2983, 6.5657] ms; Δp99 14.065 [11.0063, 19.4094] ms | (bilgi) | gen.py corpus metinleri; echo == istek doğrulandı |
| M6 (isabet-yoğun gövde: corpus metni) 200 KB, optz (bütçe 2 / 5 ms) | Δp50 9.8659 [7.1822, 15.0041] ms; Δp99 24.6991 [13.9378, 69.8795] ms | (bilgi) | gen.py corpus metinleri; echo == istek doğrulandı |
| M6 TTFT eki p50 / p99 (ilk gövde baytı), 10 KB, opt3 (≤ 0.1 / 1 ms) | Δp50 0.2568 [0.1462, 0.3584] ms; Δp99 0.8126 [-0.2374, 3.4594] ms | KALDI | spike'ta istek gövdesi tamamen tamponlanır; ilk bayt = istek maskeleme + upstream + ilk parça |
| M6 TTFT eki p50 / p99 (ilk gövde baytı), 10 KB, optz (≤ 0.1 / 1 ms) | Δp50 0.3025 [0.2473, 0.3991] ms; Δp99 -0.0351 [-1.8602, 3.8998] ms | KALDI | spike'ta istek gövdesi tamamen tamponlanır; ilk bayt = istek maskeleme + upstream + ilk parça |
| M4 tarama ≤ 0.85 ms/100 KB (redact, soğuk vault), neg200k, opt3 | 0.6615 ms/100KB; 154.8 MB/s | GEÇTİ | walker yok; SPEC kapsamı geniş |
| M4 boş vault ≥ 150 MB/s (neg2m redact), opt3 | 150.4 MB/s | GEÇTİ |  |
| M5 dolu vault (1024 değer, AC hazır) ≥ 110 MB/s, opt3 | 165.7 MB/s = 0.6179 ms/100KB | GEÇTİ | spec'in 256+512×8 yerine 1024 değer (spec: cap 1024); AC yeniden kurulumu dahil: 6.6644 ms/100KB; yalnız kurulum 16.3403 ms |
| M4 tarama ≤ 0.85 ms/100 KB (redact, soğuk vault), neg200k, optz | 0.6190 ms/100KB; 165.4 MB/s | GEÇTİ | walker yok; SPEC kapsamı geniş |
| M4 boş vault ≥ 150 MB/s (neg2m redact), optz | 105.4 MB/s | KALDI |  |
| M5 dolu vault (1024 değer, AC hazır) ≥ 110 MB/s, optz | 141.5 MB/s = 0.7235 ms/100KB | GEÇTİ | spec'in 256+512×8 yerine 1024 değer (spec: cap 1024); AC yeniden kurulumu dahil: 11.0589 ms/100KB; yalnız kurulum 21.6981 ms |
| M6 ayrıştırma (204800 B, opt3, bilgi): mimari yükü = passthrough − doğrudan | Δp50 1.9418 [1.5289, 4.1007] ms; Δp99 5.5291 [3.9053, 16.9986] ms | (bilgi) | maskesiz/restore'suz vekil: tamponlama + ekstra hop + hyper |
| M6 ayrıştırma (204800 B, opt3, bilgi): maske+restore yükü = vekil − passthrough | Δp50 1.7889 [1.411, 2.2414] ms; Δp99 5.4222 [0.041, 17.0204] ms | (bilgi) | redact + vault AC + restore |
| M6 ayrıştırma (2097152 B, opt3, bilgi): mimari yükü = passthrough − doğrudan | Δp50 16.9553 [12.4927, 23.2082] ms; Δp99 38.3624 [19.0719, 50.6527] ms | (bilgi) | maskesiz/restore'suz vekil: tamponlama + ekstra hop + hyper |
| M6 ayrıştırma (2097152 B, opt3, bilgi): maske+restore yükü = vekil − passthrough | Δp50 24.3291 [21.048, 25.2776] ms; Δp99 48.024 [33.2829, 88.8905] ms | (bilgi) | redact + vault AC + restore |
| M4 tanı: neg2m redact, glibc malloc eşikleri yükseltilmiş (opt3, bilgi) | 149.5 MB/s (varsayılan malloc: 150.4 MB/s) | (bilgi) | MALLOC_TRIM_THRESHOLD_/MALLOC_MMAP_THRESHOLD_ = 1 GiB; fark = tahsis/sayfa-hatası payı |
| Doğrudan crate (≤ 14) | 11 | GEÇTİ | çekirdek kilit listesinin ruzstd/flate2/zeroize/libc'si YOK (spike'ta kullanılmadı) |
| Toplam crate, Cargo.lock (≤ 70) | 50 | GEÇTİ | ruzstd/flate2/zeroize/libc eklenince artar; lock tüm platformları sayar |
| Base64 atlama ≥ 1 GB/s; lineerlik; başlangıç; Detection verisi ≤ 40 KB | ÖLÇÜLMEDİ | — | görev kapsamı dışı (walker yok) |
| M5 vault/terms AC kurulumu (1024 değer) ≤ 5 ms (SPEC §7 'ilk request'te automaton'), opt3 | 16.3403 ms | KALDI | spec'in 5 ms'i kendi vault boyutu için; burada cap'teki 1024 değer (aşağı sınır değil, üst sınır senaryosu) |
| M5 vault/terms AC kurulumu (1024 değer) ≤ 5 ms (SPEC §7 'ilk request'te automaton'), optz | 21.6981 ms | KALDI | spec'in 5 ms'i kendi vault boyutu için; burada cap'teki 1024 değer (aşağı sınır değil, üst sınır senaryosu) |

## M4 / M5 özet

| opt | girdi | işlem | MB/s (medyan) | ms/100 KB (medyan) |
|---|---|---|---|---|
| 3 | data/neg200k.txt | scan_only | 144.1 | 0.7107 |
| 3 | data/neg200k.txt | redact_cold_vault | 154.8 | 0.6615 |
| 3 | data/corpus2000.bin | scan_only | 133.0 | 0.7700 |
| 3 | data/corpus2000.bin | redact_cold_vault | 43.7 | 2.3411 |
| 3 | data/neg2m.txt | scan_only | 209.5 | 0.4888 |
| 3 | data/neg2m.txt | redact_cold_vault | 150.4 | 0.6808 |
| 3 | data/neg200k.txt (M5) | redact_empty_vault | 133.6 | 0.7667 |
| 3 | data/neg200k.txt (M5) | redact_full_vault_prebuilt_ac | 165.7 | 0.6179 |
| 3 | data/neg200k.txt (M5) | redact_full_vault_rebuild_ac | 15.4 | 6.6644 |
| z | data/neg200k.txt | scan_only | 199.7 | 0.5128 |
| z | data/neg200k.txt | redact_cold_vault | 165.4 | 0.6190 |
| z | data/corpus2000.bin | scan_only | 119.0 | 0.8603 |
| z | data/corpus2000.bin | redact_cold_vault | 37.7 | 2.7157 |
| z | data/neg2m.txt | scan_only | 131.8 | 0.7772 |
| z | data/neg2m.txt | redact_cold_vault | 105.4 | 0.9718 |
| z | data/neg200k.txt (M5) | redact_empty_vault | 100.8 | 1.0160 |
| z | data/neg200k.txt (M5) | redact_full_vault_prebuilt_ac | 141.5 | 0.7235 |
| z | data/neg200k.txt (M5) | redact_full_vault_rebuild_ac | 9.3 | 11.0589 |

## Bağımlılıklar (`cargo tree`)
```
$ cargo tree --depth 1 -e normal,build --prefix none
spike v0.0.0 (/w)
aho-corasick v1.1.5
bytes v1.12.2
http-body-util v0.1.5
hyper v1.13.0
hyper-util v0.1.21
memchr v2.8.3
ring v0.17.14
rustls v0.23.46
tokio v1.54.1
tokio-rustls v0.26.6
webpki-roots v1.0.12

$ cargo tree --depth 1 -e normal,build --prefix none --no-default-features
spike v0.0.0 (/w)
aho-corasick v1.1.5
bytes v1.12.2
http-body-util v0.1.5
hyper v1.13.0
hyper-util v0.1.21
memchr v2.8.3
ring v0.17.14
tokio v1.54.1

direkt (tls): 11
direkt (tls'siz): 8
toplam benzersiz crate, cargo tree (tls, normal+build): 44 (kök dahil)
toplam benzersiz crate, cargo tree (tls'siz): 33 (kök dahil)
Cargo.lock [[package]] sayısı: 50 (kök dahil; tüm platformlar)

$ cargo tree -e all --prefix none | grep -E <yasak listesi>
(eşleşme yok)
$ grep -E "^name = (yasak)" Cargo.lock
(eşleşme yok)
```

## Test (`cargo test --release`)
```
running 5 tests
test tests::masks_known ... ok
test tests::vault_pass_catches_bare_value ... ok
test tests::split_restore_every_offset ... ok
test tests::roundtrip_samples ... ok
test tests::roundtrip_corpus500 ... ok
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 1.77s
```

## M1 binary boyutları
```
SIZE variant=glibc-optz-tls bytes=1908328
-rwxr-xr-x 2 root root 1908328 Nov 30 12:34 target/z-tls/release/spike
SIZE variant=glibc-optz-notls bytes=960736
-rwxr-xr-x 2 root root 960736 Nov 30 12:35 target/z-notls/release/spike
SIZE variant=glibc-opt3-tls bytes=2431608
-rwxr-xr-x 2 root root 2431608 Nov 30 12:36 target/3-tls/release/spike
SIZE variant=glibc-opt3-notls bytes=1174528
-rwxr-xr-x 2 root root 1174528 Nov 30 12:37 target/3-notls/release/spike
SIZE variant=musl-optz-tls bytes=2028424
-rwxr-xr-x 2 root root 2028424 Nov 30 12:38 target/z-tls-musl/x86_64-unknown-linux-musl/release/spike
SIZE variant=musl-optz-notls bytes=1082248
-rwxr-xr-x 2 root root 1082248 Nov 30 12:39 target/z-notls-musl/x86_64-unknown-linux-musl/release/spike
SIZE variant=musl-opt3-tls bytes=2552712
-rwxr-xr-x 2 root root 2552712 Nov 30 12:40 target/3-tls-musl/x86_64-unknown-linux-musl/release/spike
SIZE variant=musl-opt3-notls bytes=1299336
-rwxr-xr-x 2 root root 1299336 Nov 30 12:41 target/3-notls-musl/x86_64-unknown-linux-musl/release/spike
```

## M2 / M7 RSS ham (kB)
```
M2 bin=3 rep=1 open_rss_kB=3336 open_hwm_kB=3336 after1_rss_kB=3504 after1_hwm_kB=3504 after100x10KB_rss_kB=3532 after100x10KB_hwm_kB=3532
M2 bin=3 rep=2 open_rss_kB=3436 open_hwm_kB=3436 after1_rss_kB=3472 after1_hwm_kB=3472 after100x10KB_rss_kB=3500 after100x10KB_hwm_kB=3500
M2 bin=3 rep=3 open_rss_kB=3448 open_hwm_kB=3448 after1_rss_kB=3552 after1_hwm_kB=3552 after100x10KB_rss_kB=3580 after100x10KB_hwm_kB=3580
M2 bin=3 rep=4 open_rss_kB=3392 open_hwm_kB=3392 after1_rss_kB=3496 after1_hwm_kB=3496 after100x10KB_rss_kB=3524 after100x10KB_hwm_kB=3524
M2 bin=3 rep=5 open_rss_kB=3400 open_hwm_kB=3400 after1_rss_kB=3504 after1_hwm_kB=3504 after100x10KB_rss_kB=3532 after100x10KB_hwm_kB=3532
M7 bin=3 rep=1 after1x2MB_rss_kB=4256 after1x2MB_hwm_kB=7676 after100x2MB_idle_rss_kB=12644 after100x2MB_hwm_kB=12644
M7 bin=3 rep=2 after1x2MB_rss_kB=4204 after1x2MB_hwm_kB=7680 after100x2MB_idle_rss_kB=4560 after100x2MB_hwm_kB=12156
M7 bin=3 rep=3 after1x2MB_rss_kB=3968 after1x2MB_hwm_kB=7736 after100x2MB_idle_rss_kB=4732 after100x2MB_hwm_kB=13052
M7 bin=3 rep=4 after1x2MB_rss_kB=3892 after1x2MB_hwm_kB=7724 after100x2MB_idle_rss_kB=4656 after100x2MB_hwm_kB=12376
M7 bin=3 rep=5 after1x2MB_rss_kB=4252 after1x2MB_hwm_kB=7712 after100x2MB_idle_rss_kB=4736 after100x2MB_hwm_kB=12388
M2 bin=z rep=1 open_rss_kB=3072 open_hwm_kB=3072 after1_rss_kB=3116 after1_hwm_kB=3116 after100x10KB_rss_kB=3144 after100x10KB_hwm_kB=3144
M2 bin=z rep=2 open_rss_kB=3132 open_hwm_kB=3132 after1_rss_kB=3240 after1_hwm_kB=3240 after100x10KB_rss_kB=3268 after100x10KB_hwm_kB=3268
M2 bin=z rep=3 open_rss_kB=3120 open_hwm_kB=3120 after1_rss_kB=3228 after1_hwm_kB=3228 after100x10KB_rss_kB=3256 after100x10KB_hwm_kB=3256
M2 bin=z rep=4 open_rss_kB=3164 open_hwm_kB=3164 after1_rss_kB=3208 after1_hwm_kB=3208 after100x10KB_rss_kB=3236 after100x10KB_hwm_kB=3236
M2 bin=z rep=5 open_rss_kB=3012 open_hwm_kB=3012 after1_rss_kB=3052 after1_hwm_kB=3052 after100x10KB_rss_kB=3080 after100x10KB_hwm_kB=3080
M7 bin=z rep=1 after1x2MB_rss_kB=3604 after1x2MB_hwm_kB=7484 after100x2MB_idle_rss_kB=4368 after100x2MB_hwm_kB=12148
M7 bin=z rep=2 after1x2MB_rss_kB=3612 after1x2MB_hwm_kB=7316 after100x2MB_idle_rss_kB=7496 after100x2MB_hwm_kB=12400
M7 bin=z rep=3 after1x2MB_rss_kB=3656 after1x2MB_hwm_kB=7452 after100x2MB_idle_rss_kB=4420 after100x2MB_hwm_kB=12420
M7 bin=z rep=4 after1x2MB_rss_kB=3592 after1x2MB_hwm_kB=7388 after100x2MB_idle_rss_kB=6996 after100x2MB_hwm_kB=12236
M7 bin=z rep=5 after1x2MB_rss_kB=3736 after1x2MB_hwm_kB=7608 after100x2MB_idle_rss_kB=4480 after100x2MB_hwm_kB=12856
```

## M3 idle ham
```
M3 bin=3 rep=1 window_s=30 threads=1 cpu_ticks_delta=0 ctxt_voluntary_delta=0 ctxt_nonvoluntary_delta=0
M3 bin=3 rep=2 window_s=30 threads=1 cpu_ticks_delta=0 ctxt_voluntary_delta=0 ctxt_nonvoluntary_delta=0
M3 bin=3 rep=3 window_s=30 threads=1 cpu_ticks_delta=0 ctxt_voluntary_delta=0 ctxt_nonvoluntary_delta=0
M3 bin=3 rep=4 window_s=30 threads=1 cpu_ticks_delta=0 ctxt_voluntary_delta=0 ctxt_nonvoluntary_delta=0
M3 bin=3 rep=5 window_s=30 threads=1 cpu_ticks_delta=0 ctxt_voluntary_delta=0 ctxt_nonvoluntary_delta=0
M3 bin=z rep=1 window_s=30 threads=1 cpu_ticks_delta=0 ctxt_voluntary_delta=0 ctxt_nonvoluntary_delta=0
M3 bin=z rep=2 window_s=30 threads=1 cpu_ticks_delta=0 ctxt_voluntary_delta=0 ctxt_nonvoluntary_delta=0
M3 bin=z rep=3 window_s=30 threads=1 cpu_ticks_delta=0 ctxt_voluntary_delta=0 ctxt_nonvoluntary_delta=0
M3 bin=z rep=4 window_s=30 threads=1 cpu_ticks_delta=0 ctxt_voluntary_delta=0 ctxt_nonvoluntary_delta=0
M3 bin=z rep=5 window_s=30 threads=1 cpu_ticks_delta=0 ctxt_voluntary_delta=0 ctxt_nonvoluntary_delta=0
```

## M4 / M5 tarama ham (komut: `spike --bench-scan|--bench-vault <girdi> 200`; opt3 sonra optz)
```
# opt-level 3
$ spike --bench-scan data/neg200k.txt 200
RESULT input=data/neg200k.txt op=scan_only iters=200 reps=5 MBps_med=144.1 min=95.8 max=206.4 ms100KB_med=0.7107 min=0.4961 max=1.0694
RESULT input=data/neg200k.txt op=redact_cold_vault iters=200 reps=5 MBps_med=154.8 min=142.0 max=191.6 ms100KB_med=0.6615 min=0.5345 max=0.7210
$ spike --bench-scan data/corpus2000.bin 200
RESULT input=data/corpus2000.bin op=scan_only iters=200 reps=5 MBps_med=133.0 min=123.6 max=153.5 ms100KB_med=0.7700 min=0.6669 max=0.8285
RESULT input=data/corpus2000.bin op=redact_cold_vault iters=200 reps=5 MBps_med=43.7 min=37.3 max=47.3 ms100KB_med=2.3411 min=2.1648 max=2.7423
$ spike --bench-scan data/neg2m.txt 200
RESULT input=data/neg2m.txt op=scan_only iters=200 reps=5 MBps_med=209.5 min=84.2 max=239.7 ms100KB_med=0.4888 min=0.4273 max=1.2168
RESULT input=data/neg2m.txt op=redact_cold_vault iters=200 reps=5 MBps_med=150.4 min=100.0 max=166.0 ms100KB_med=0.6808 min=0.6169 max=1.0237
$ spike --bench-vault data/neg200k.txt 200
RESULT input=data/neg200k.txt op=redact_empty_vault iters=200 reps=5 MBps_med=133.6 min=107.6 max=204.6 ms100KB_med=0.7667 min=0.5005 max=0.9518
INFO vault_entries=1024 (hedef 1024 + girdiden gelen FP'ler)
RESULT input=data/neg200k.txt op=redact_full_vault_prebuilt_ac iters=200 reps=5 MBps_med=165.7 min=144.2 max=169.2 ms100KB_med=0.6179 min=0.6052 max=0.7101
RESULT input=data/neg200k.txt op=redact_full_vault_rebuild_ac iters=200 reps=5 MBps_med=15.4 min=9.2 max=18.4 ms100KB_med=6.6644 min=5.5656 max=11.1411
RESULT input=data/neg200k.txt op=ac_rebuild_only iters=200 ms_per_rebuild=16.3403
$ MALLOC_TRIM_THRESHOLD_=1073741824 MALLOC_MMAP_THRESHOLD_=1073741824 spike --bench-scan data/neg2m.txt 200
RESULT input=data/neg2m.txt op=scan_only iters=200 reps=5 MBps_med=137.0 min=117.3 max=189.0 ms100KB_med=0.7474 min=0.5419 max=0.8729
RESULT input=data/neg2m.txt op=redact_cold_vault iters=200 reps=5 MBps_med=149.5 min=124.4 max=189.1 ms100KB_med=0.6848 min=0.5415 max=0.8232
# opt-level z
$ spike --bench-scan data/neg200k.txt 200
RESULT input=data/neg200k.txt op=scan_only iters=200 reps=5 MBps_med=199.7 min=152.8 max=211.7 ms100KB_med=0.5128 min=0.4836 max=0.6701
RESULT input=data/neg200k.txt op=redact_cold_vault iters=200 reps=5 MBps_med=165.4 min=112.8 max=197.1 ms100KB_med=0.6190 min=0.5194 max=0.9076
$ spike --bench-scan data/corpus2000.bin 200
RESULT input=data/corpus2000.bin op=scan_only iters=200 reps=5 MBps_med=119.0 min=95.5 max=138.8 ms100KB_med=0.8603 min=0.7375 max=1.0721
RESULT input=data/corpus2000.bin op=redact_cold_vault iters=200 reps=5 MBps_med=37.7 min=32.2 max=49.7 ms100KB_med=2.7157 min=2.0624 max=3.1849
$ spike --bench-scan data/neg2m.txt 200
RESULT input=data/neg2m.txt op=scan_only iters=200 reps=5 MBps_med=131.8 min=94.5 max=170.1 ms100KB_med=0.7772 min=0.6019 max=1.0835
RESULT input=data/neg2m.txt op=redact_cold_vault iters=200 reps=5 MBps_med=105.4 min=91.6 max=125.9 ms100KB_med=0.9718 min=0.8136 max=1.1182
$ spike --bench-vault data/neg200k.txt 200
RESULT input=data/neg200k.txt op=redact_empty_vault iters=200 reps=5 MBps_med=100.8 min=92.0 max=147.1 ms100KB_med=1.0160 min=0.6959 max=1.1136
INFO vault_entries=1024 (hedef 1024 + girdiden gelen FP'ler)
RESULT input=data/neg200k.txt op=redact_full_vault_prebuilt_ac iters=200 reps=5 MBps_med=141.5 min=92.8 max=150.7 ms100KB_med=0.7235 min=0.6797 max=1.1032
RESULT input=data/neg200k.txt op=redact_full_vault_rebuild_ac iters=200 reps=5 MBps_med=9.3 min=7.9 max=13.0 ms100KB_med=11.0589 min=7.8752 max=13.0020
RESULT input=data/neg200k.txt op=ac_rebuild_only iters=200 ms_per_rebuild=21.6981
$ MALLOC_TRIM_THRESHOLD_=1073741824 MALLOC_MMAP_THRESHOLD_=1073741824 spike --bench-scan data/neg2m.txt 200
RESULT input=data/neg2m.txt op=scan_only iters=200 reps=5 MBps_med=116.5 min=99.5 max=130.8 ms100KB_med=0.8792 min=0.7827 max=1.0292
RESULT input=data/neg2m.txt op=redact_cold_vault iters=200 reps=5 MBps_med=94.6 min=58.7 max=113.7 ms100KB_med=1.0820 min=0.9002 max=1.7459
```

## M6 gecikme ham (komut: `spike --bench-client <port> <boyut> 200 20 <dosya>`; direct=sahte upstream, proxy=vekil)
```
LATRAW bin=3 mode=direct rep=1 LAT size=10240 n=200 p50_total_ms=0.1514 p99_total_ms=1.1887 p50_first_ms=0.1421 p99_first_ms=1.1799
LATRAW bin=3 mode=pass rep=1 LAT size=10240 n=200 p50_total_ms=0.3339 p99_total_ms=1.5282 p50_first_ms=0.3041 p99_first_ms=1.4813
LATRAW bin=3 mode=proxy rep=1 LAT size=10240 n=200 p50_total_ms=0.3601 p99_total_ms=0.9525 p50_first_ms=0.3278 p99_first_ms=0.9425
LATRAW bin=3 mode=direct rep=2 LAT size=10240 n=200 p50_total_ms=0.1297 p99_total_ms=0.7900 p50_first_ms=0.1211 p99_first_ms=0.7816
LATRAW bin=3 mode=pass rep=2 LAT size=10240 n=200 p50_total_ms=0.4714 p99_total_ms=6.7592 p50_first_ms=0.4333 p99_first_ms=6.7473
LATRAW bin=3 mode=proxy rep=2 LAT size=10240 n=200 p50_total_ms=0.4496 p99_total_ms=2.7241 p50_first_ms=0.4083 p99_first_ms=2.7137
LATRAW bin=3 mode=direct rep=3 LAT size=10240 n=200 p50_total_ms=0.1806 p99_total_ms=0.8737 p50_first_ms=0.1718 p99_first_ms=0.8639
LATRAW bin=3 mode=pass rep=3 LAT size=10240 n=200 p50_total_ms=0.3617 p99_total_ms=2.5631 p50_first_ms=0.3260 p99_first_ms=2.5534
LATRAW bin=3 mode=proxy rep=3 LAT size=10240 n=200 p50_total_ms=0.3484 p99_total_ms=1.0639 p50_first_ms=0.3180 p99_first_ms=0.9899
LATRAW bin=3 mode=direct rep=4 LAT size=10240 n=200 p50_total_ms=0.1403 p99_total_ms=0.7152 p50_first_ms=0.1318 p99_first_ms=0.7063
LATRAW bin=3 mode=pass rep=4 LAT size=10240 n=200 p50_total_ms=0.3340 p99_total_ms=2.2228 p50_first_ms=0.3084 p99_first_ms=2.2026
LATRAW bin=3 mode=proxy rep=4 LAT size=10240 n=200 p50_total_ms=0.4350 p99_total_ms=1.5290 p50_first_ms=0.3886 p99_first_ms=1.5189
LATRAW bin=3 mode=direct rep=5 LAT size=10240 n=200 p50_total_ms=0.1382 p99_total_ms=0.5793 p50_first_ms=0.1291 p99_first_ms=0.5708
LATRAW bin=3 mode=pass rep=5 LAT size=10240 n=200 p50_total_ms=0.3669 p99_total_ms=2.1082 p50_first_ms=0.3303 p99_first_ms=2.0946
LATRAW bin=3 mode=proxy rep=5 LAT size=10240 n=200 p50_total_ms=0.5184 p99_total_ms=4.0407 p50_first_ms=0.4875 p99_first_ms=4.0302
LATRAW bin=3 mode=direct rep=1 LAT size=204800 n=200 p50_total_ms=0.5575 p99_total_ms=3.6414 p50_first_ms=0.3344 p99_first_ms=3.5095
LATRAW bin=3 mode=pass rep=1 LAT size=204800 n=200 p50_total_ms=2.2820 p99_total_ms=8.8765 p50_first_ms=1.2366 p99_first_ms=8.4332
LATRAW bin=3 mode=proxy rep=1 LAT size=204800 n=200 p50_total_ms=3.6930 p99_total_ms=12.9922 p50_first_ms=2.3418 p99_first_ms=10.0781
LATRAW bin=3 mode=direct rep=2 LAT size=204800 n=200 p50_total_ms=0.6872 p99_total_ms=4.8873 p50_first_ms=0.4402 p99_first_ms=2.2185
LATRAW bin=3 mode=pass rep=2 LAT size=204800 n=200 p50_total_ms=2.2161 p99_total_ms=8.7926 p50_first_ms=1.1838 p99_first_ms=5.3628
LATRAW bin=3 mode=proxy rep=2 LAT size=204800 n=200 p50_total_ms=4.0050 p99_total_ms=14.3161 p50_first_ms=2.4477 p99_first_ms=10.8586
LATRAW bin=3 mode=direct rep=3 LAT size=204800 n=200 p50_total_ms=0.4785 p99_total_ms=1.3827 p50_first_ms=0.2758 p99_first_ms=1.0302
LATRAW bin=3 mode=pass rep=3 LAT size=204800 n=200 p50_total_ms=2.4203 p99_total_ms=9.6949 p50_first_ms=1.3352 p99_first_ms=7.5562
LATRAW bin=3 mode=proxy rep=3 LAT size=204800 n=200 p50_total_ms=3.9127 p99_total_ms=15.1171 p50_first_ms=2.5217 p99_first_ms=13.3722
LATRAW bin=3 mode=direct rep=4 LAT size=204800 n=200 p50_total_ms=0.6749 p99_total_ms=6.7705 p50_first_ms=0.4268 p99_first_ms=5.7259
LATRAW bin=3 mode=pass rep=4 LAT size=204800 n=200 p50_total_ms=3.0344 p99_total_ms=12.2996 p50_first_ms=1.7021 p99_first_ms=11.1336
LATRAW bin=3 mode=proxy rep=4 LAT size=204800 n=200 p50_total_ms=5.2758 p99_total_ms=29.3200 p50_first_ms=3.3353 p99_first_ms=22.5875
LATRAW bin=3 mode=direct rep=5 LAT size=204800 n=200 p50_total_ms=0.8263 p99_total_ms=10.0796 p50_first_ms=0.5027 p99_first_ms=9.3829
LATRAW bin=3 mode=pass rep=5 LAT size=204800 n=200 p50_total_ms=4.9270 p99_total_ms=27.0782 p50_first_ms=3.0920 p99_first_ms=21.2918
LATRAW bin=3 mode=proxy rep=5 LAT size=204800 n=200 p50_total_ms=6.7656 p99_total_ms=27.1192 p50_first_ms=4.7480 p99_first_ms=25.8633
LATRAW bin=3 mode=direct rep=1 LAT size=2097152 n=200 p50_total_ms=5.9620 p99_total_ms=19.4874 p50_first_ms=2.6174 p99_first_ms=14.5113
LATRAW bin=3 mode=pass rep=1 LAT size=2097152 n=200 p50_total_ms=29.1702 p99_total_ms=70.1401 p50_first_ms=13.8588 p99_first_ms=39.9119
LATRAW bin=3 mode=proxy rep=1 LAT size=2097152 n=200 p50_total_ms=54.4478 p99_total_ms=103.4230 p50_first_ms=35.5909 p99_first_ms=82.4878
LATRAW bin=3 mode=direct rep=2 LAT size=2097152 n=200 p50_total_ms=5.8487 p99_total_ms=20.1657 p50_first_ms=2.6153 p99_first_ms=13.8470
LATRAW bin=3 mode=pass rep=2 LAT size=2097152 n=200 p50_total_ms=26.8117 p99_total_ms=67.9287 p50_first_ms=12.9598 p99_first_ms=54.4334
LATRAW bin=3 mode=proxy rep=2 LAT size=2097152 n=200 p50_total_ms=51.1408 p99_total_ms=156.8192 p50_first_ms=33.5905 p99_first_ms=106.4401
LATRAW bin=3 mode=direct rep=3 LAT size=2097152 n=200 p50_total_ms=6.0283 p99_total_ms=17.3047 p50_first_ms=2.6690 p99_first_ms=11.0930
LATRAW bin=3 mode=pass rep=3 LAT size=2097152 n=200 p50_total_ms=21.2407 p99_total_ms=54.1576 p50_first_ms=8.5433 p99_first_ms=30.1217
LATRAW bin=3 mode=proxy rep=3 LAT size=2097152 n=200 p50_total_ms=44.8454 p99_total_ms=88.1790 p50_first_ms=30.6019 p99_first_ms=74.6041
LATRAW bin=3 mode=direct rep=4 LAT size=2097152 n=200 p50_total_ms=9.1965 p99_total_ms=38.0539 p50_first_ms=3.6318 p99_first_ms=27.6141
LATRAW bin=3 mode=pass rep=4 LAT size=2097152 n=200 p50_total_ms=21.6892 p99_total_ms=57.1258 p50_first_ms=8.0596 p99_first_ms=31.3205
LATRAW bin=3 mode=proxy rep=4 LAT size=2097152 n=200 p50_total_ms=46.2917 p99_total_ms=105.1498 p50_first_ms=31.1861 p99_first_ms=71.3573
LATRAW bin=3 mode=direct rep=5 LAT size=2097152 n=200 p50_total_ms=5.8226 p99_total_ms=19.0786 p50_first_ms=2.5467 p99_first_ms=11.6700
LATRAW bin=3 mode=pass rep=5 LAT size=2097152 n=200 p50_total_ms=22.7779 p99_total_ms=57.4410 p50_first_ms=9.4343 p99_first_ms=33.2729
LATRAW bin=3 mode=proxy rep=5 LAT size=2097152 n=200 p50_total_ms=43.8259 p99_total_ms=138.2837 p50_first_ms=28.8859 p99_first_ms=121.1120
LATRAW bin=3 mode=direct rep=1 corpus LAT size=200000 n=200 p50_total_ms=0.5002 p99_total_ms=1.6353 p50_first_ms=0.2956 p99_first_ms=1.1423
LATRAW bin=3 mode=proxy rep=1 corpus LAT size=200000 n=200 p50_total_ms=7.0659 p99_total_ms=21.0447 p50_first_ms=5.0464 p99_first_ms=16.5749
LATRAW bin=3 mode=direct rep=2 corpus LAT size=200000 n=200 p50_total_ms=0.6316 p99_total_ms=2.4876 p50_first_ms=0.3790 p99_first_ms=2.0601
LATRAW bin=3 mode=proxy rep=2 corpus LAT size=200000 n=200 p50_total_ms=5.9299 p99_total_ms=16.3566 p50_first_ms=4.1886 p99_first_ms=12.8015
LATRAW bin=3 mode=direct rep=3 corpus LAT size=200000 n=200 p50_total_ms=0.7066 p99_total_ms=2.8740 p50_first_ms=0.4319 p99_first_ms=2.7112
LATRAW bin=3 mode=proxy rep=3 corpus LAT size=200000 n=200 p50_total_ms=6.3606 p99_total_ms=16.9390 p50_first_ms=4.4635 p99_first_ms=11.2375
LATRAW bin=3 mode=direct rep=4 corpus LAT size=200000 n=200 p50_total_ms=0.7001 p99_total_ms=5.4356 p50_first_ms=0.4401 p99_first_ms=3.2572
LATRAW bin=3 mode=proxy rep=4 corpus LAT size=200000 n=200 p50_total_ms=6.0817 p99_total_ms=16.4419 p50_first_ms=4.2904 p99_first_ms=12.0389
LATRAW bin=3 mode=direct rep=5 corpus LAT size=200000 n=200 p50_total_ms=0.7301 p99_total_ms=4.1136 p50_first_ms=0.4659 p99_first_ms=3.9577
LATRAW bin=3 mode=proxy rep=5 corpus LAT size=200000 n=200 p50_total_ms=6.8508 p99_total_ms=20.8556 p50_first_ms=4.9561 p99_first_ms=17.0115
LATRAW bin=z mode=direct rep=1 LAT size=10240 n=200 p50_total_ms=0.2193 p99_total_ms=3.6758 p50_first_ms=0.2067 p99_first_ms=3.6647
LATRAW bin=z mode=pass rep=1 LAT size=10240 n=200 p50_total_ms=0.4583 p99_total_ms=2.3883 p50_first_ms=0.4221 p99_first_ms=2.3555
LATRAW bin=z mode=proxy rep=1 LAT size=10240 n=200 p50_total_ms=0.5542 p99_total_ms=2.8465 p50_first_ms=0.5208 p99_first_ms=2.8354
LATRAW bin=z mode=direct rep=2 LAT size=10240 n=200 p50_total_ms=0.2437 p99_total_ms=4.5250 p50_first_ms=0.2291 p99_first_ms=4.5133
LATRAW bin=z mode=pass rep=2 LAT size=10240 n=200 p50_total_ms=0.6078 p99_total_ms=4.3462 p50_first_ms=0.5739 p99_first_ms=4.3346
LATRAW bin=z mode=proxy rep=2 LAT size=10240 n=200 p50_total_ms=0.5136 p99_total_ms=2.6647 p50_first_ms=0.4764 p99_first_ms=2.6531
LATRAW bin=z mode=direct rep=3 LAT size=10240 n=200 p50_total_ms=0.1759 p99_total_ms=0.8224 p50_first_ms=0.1661 p99_first_ms=0.8120
LATRAW bin=z mode=pass rep=3 LAT size=10240 n=200 p50_total_ms=0.5392 p99_total_ms=4.7604 p50_first_ms=0.4831 p99_first_ms=4.7445
LATRAW bin=z mode=proxy rep=3 LAT size=10240 n=200 p50_total_ms=0.6047 p99_total_ms=5.5037 p50_first_ms=0.5652 p99_first_ms=4.7118
LATRAW bin=z mode=direct rep=4 LAT size=10240 n=200 p50_total_ms=0.1857 p99_total_ms=2.3007 p50_first_ms=0.1762 p99_first_ms=2.2898
LATRAW bin=z mode=pass rep=4 LAT size=10240 n=200 p50_total_ms=0.4880 p99_total_ms=2.7484 p50_first_ms=0.4654 p99_first_ms=2.7370
LATRAW bin=z mode=proxy rep=4 LAT size=10240 n=200 p50_total_ms=0.5090 p99_total_ms=2.3671 p50_first_ms=0.4752 p99_first_ms=2.2547
LATRAW bin=z mode=direct rep=5 LAT size=10240 n=200 p50_total_ms=0.2491 p99_total_ms=2.3423 p50_first_ms=0.2389 p99_first_ms=2.3317
LATRAW bin=z mode=pass rep=5 LAT size=10240 n=200 p50_total_ms=0.4158 p99_total_ms=2.8776 p50_first_ms=0.3801 p99_first_ms=2.8653
LATRAW bin=z mode=proxy rep=5 LAT size=10240 n=200 p50_total_ms=0.5730 p99_total_ms=5.8991 p50_first_ms=0.5414 p99_first_ms=5.8847
LATRAW bin=z mode=direct rep=1 LAT size=204800 n=200 p50_total_ms=0.8146 p99_total_ms=8.6731 p50_first_ms=0.4893 p99_first_ms=7.3256
LATRAW bin=z mode=pass rep=1 LAT size=204800 n=200 p50_total_ms=2.5324 p99_total_ms=8.2802 p50_first_ms=1.3397 p99_first_ms=6.5950
LATRAW bin=z mode=proxy rep=1 LAT size=204800 n=200 p50_total_ms=4.0261 p99_total_ms=9.3539 p50_first_ms=2.5777 p99_first_ms=7.8108
LATRAW bin=z mode=direct rep=2 LAT size=204800 n=200 p50_total_ms=0.6266 p99_total_ms=2.1972 p50_first_ms=0.3886 p99_first_ms=1.8359
LATRAW bin=z mode=pass rep=2 LAT size=204800 n=200 p50_total_ms=3.4635 p99_total_ms=18.0561 p50_first_ms=1.9236 p99_first_ms=15.7336
LATRAW bin=z mode=proxy rep=2 LAT size=204800 n=200 p50_total_ms=4.8289 p99_total_ms=17.3332 p50_first_ms=3.1235 p99_first_ms=11.9339
LATRAW bin=z mode=direct rep=3 LAT size=204800 n=200 p50_total_ms=0.6637 p99_total_ms=2.4456 p50_first_ms=0.3799 p99_first_ms=2.1547
LATRAW bin=z mode=pass rep=3 LAT size=204800 n=200 p50_total_ms=3.4018 p99_total_ms=14.4492 p50_first_ms=1.9963 p99_first_ms=12.0358
LATRAW bin=z mode=proxy rep=3 LAT size=204800 n=200 p50_total_ms=5.7848 p99_total_ms=15.4204 p50_first_ms=3.8954 p99_first_ms=13.0752
LATRAW bin=z mode=direct rep=4 LAT size=204800 n=200 p50_total_ms=1.0015 p99_total_ms=6.3767 p50_first_ms=0.6287 p99_first_ms=5.9286
LATRAW bin=z mode=pass rep=4 LAT size=204800 n=200 p50_total_ms=2.7139 p99_total_ms=10.0894 p50_first_ms=1.4771 p99_first_ms=8.5050
LATRAW bin=z mode=proxy rep=4 LAT size=204800 n=200 p50_total_ms=4.5487 p99_total_ms=12.6296 p50_first_ms=3.0524 p99_first_ms=9.0856
LATRAW bin=z mode=direct rep=5 LAT size=204800 n=200 p50_total_ms=0.6032 p99_total_ms=4.5666 p50_first_ms=0.3460 p99_first_ms=4.2894
LATRAW bin=z mode=pass rep=5 LAT size=204800 n=200 p50_total_ms=2.4160 p99_total_ms=8.2247 p50_first_ms=1.2102 p99_first_ms=5.7613
LATRAW bin=z mode=proxy rep=5 LAT size=204800 n=200 p50_total_ms=5.1131 p99_total_ms=15.4329 p50_first_ms=3.2634 p99_first_ms=10.6280
LATRAW bin=z mode=direct rep=1 LAT size=2097152 n=200 p50_total_ms=6.1852 p99_total_ms=18.6220 p50_first_ms=2.4209 p99_first_ms=11.3046
LATRAW bin=z mode=pass rep=1 LAT size=2097152 n=200 p50_total_ms=33.0577 p99_total_ms=86.1497 p50_first_ms=16.4002 p99_first_ms=54.8147
LATRAW bin=z mode=proxy rep=1 LAT size=2097152 n=200 p50_total_ms=70.4794 p99_total_ms=240.2593 p50_first_ms=51.5771 p99_first_ms=181.0231
LATRAW bin=z mode=direct rep=2 LAT size=2097152 n=200 p50_total_ms=6.3977 p99_total_ms=17.2907 p50_first_ms=2.7100 p99_first_ms=13.0475
LATRAW bin=z mode=pass rep=2 LAT size=2097152 n=200 p50_total_ms=21.5238 p99_total_ms=44.2418 p50_first_ms=7.9542 p99_first_ms=29.1712
LATRAW bin=z mode=proxy rep=2 LAT size=2097152 n=200 p50_total_ms=61.4965 p99_total_ms=121.8511 p50_first_ms=46.1517 p99_first_ms=93.5825
LATRAW bin=z mode=direct rep=3 LAT size=2097152 n=200 p50_total_ms=6.9994 p99_total_ms=35.3066 p50_first_ms=3.3465 p99_first_ms=20.6051
LATRAW bin=z mode=pass rep=3 LAT size=2097152 n=200 p50_total_ms=23.9889 p99_total_ms=52.7969 p50_first_ms=11.7257 p99_first_ms=32.4187
LATRAW bin=z mode=proxy rep=3 LAT size=2097152 n=200 p50_total_ms=77.5953 p99_total_ms=189.3195 p50_first_ms=54.3949 p99_first_ms=143.7844
LATRAW bin=z mode=direct rep=4 LAT size=2097152 n=200 p50_total_ms=8.1734 p99_total_ms=43.8258 p50_first_ms=3.4360 p99_first_ms=22.1320
LATRAW bin=z mode=pass rep=4 LAT size=2097152 n=200 p50_total_ms=27.4359 p99_total_ms=57.2006 p50_first_ms=14.0895 p99_first_ms=38.8956
LATRAW bin=z mode=proxy rep=4 LAT size=2097152 n=200 p50_total_ms=60.9598 p99_total_ms=98.9541 p50_first_ms=44.6999 p99_first_ms=74.1719
LATRAW bin=z mode=direct rep=5 LAT size=2097152 n=200 p50_total_ms=5.4921 p99_total_ms=15.1863 p50_first_ms=2.3052 p99_first_ms=9.1084
LATRAW bin=z mode=pass rep=5 LAT size=2097152 n=200 p50_total_ms=24.2817 p99_total_ms=66.6997 p50_first_ms=11.8985 p99_first_ms=30.5127
LATRAW bin=z mode=proxy rep=5 LAT size=2097152 n=200 p50_total_ms=62.4078 p99_total_ms=106.7419 p50_first_ms=46.3939 p99_first_ms=78.0286
LATRAW bin=z mode=direct rep=1 corpus LAT size=200000 n=200 p50_total_ms=0.6190 p99_total_ms=2.2615 p50_first_ms=0.3560 p99_first_ms=1.6109
LATRAW bin=z mode=proxy rep=1 corpus LAT size=200000 n=200 p50_total_ms=7.8012 p99_total_ms=17.9710 p50_first_ms=5.7302 p99_first_ms=11.8754
LATRAW bin=z mode=direct rep=2 corpus LAT size=200000 n=200 p50_total_ms=0.6149 p99_total_ms=2.5994 p50_first_ms=0.3535 p99_first_ms=1.9824
LATRAW bin=z mode=proxy rep=2 corpus LAT size=200000 n=200 p50_total_ms=7.8761 p99_total_ms=16.5372 p50_first_ms=5.9397 p99_first_ms=12.5658
LATRAW bin=z mode=direct rep=3 corpus LAT size=200000 n=200 p50_total_ms=0.8515 p99_total_ms=5.5322 p50_first_ms=0.5111 p99_first_ms=3.9607
LATRAW bin=z mode=proxy rep=3 corpus LAT size=200000 n=200 p50_total_ms=14.5564 p99_total_ms=48.2473 p50_first_ms=10.8051 p99_first_ms=40.4174
LATRAW bin=z mode=direct rep=4 corpus LAT size=200000 n=200 p50_total_ms=0.8963 p99_total_ms=5.3328 p50_first_ms=0.5519 p99_first_ms=5.0735
LATRAW bin=z mode=proxy rep=4 corpus LAT size=200000 n=200 p50_total_ms=10.7622 p99_total_ms=30.0319 p50_first_ms=8.0277 p99_first_ms=21.0572
LATRAW bin=z mode=direct rep=5 corpus LAT size=200000 n=200 p50_total_ms=0.8250 p99_total_ms=7.1723 p50_first_ms=0.5193 p99_first_ms=6.9988
LATRAW bin=z mode=proxy rep=5 corpus LAT size=200000 n=200 p50_total_ms=15.8291 p99_total_ms=77.0518 p50_first_ms=12.4219 p99_first_ms=66.0610
```

## SINIRLAR

- **Bu bir spike, ürün değil.** Gövde TEK metin yaprağıdır: JSON walker, decode/fold (`\uXXXX`, full-width), offset map, leaf sınıfları, context gate, keyword-assignment, belge-değeri allowlist'i (`example.com`, test kartları…), IBAN/DNI/GSTIN, öncelik/overlap kuralları YOK. Tarama hızları bu yüzden SPEC'in walker'lı hattından **iyimser** olabilir; gerçek hat daha yavaştır.
- ~40 secret öneki + gövde doğrulayıcı (karakter sınıfı + uzunluk), rakam geçişi (TCKN + Luhn), e-posta, vault geçişi (AC, cap 1024) vardır. Doğruluk (recall/FP) ölçülmedi; yalnız `restore(redact(x)) == x` testlidir (28 örnek + gen.py corpus'tan 500 belge + her bayt ofsetinde bölünmüş restore).
- Yanıt yönü: upstream gövdesi 4 KB'lık ham parçalar (gerçek SSE çerçevelemesi/olay semantiği, tool block tutma, JSON-escape YOK). `restore` yalnız `[[TYPE_id]]` gramerini carry ile çözer.
- **TLS:** `rustls`+`ring`+`webpki-roots` linklendi, gerçek `ClientConfig` kuruluyor (açılış RSS'ine dahil), el sıkışma kodu derlendi ama **hiç çalıştırılmadı** (upstream TLS bağlı değil). Ağ yolunda TLS'in gecikme/RSS maliyeti ölçülmedi.
- **Linklenmeyen crate'ler:** `ruzstd`, `flate2`, `zeroize`, `libc` (SPEC §6 çekirdek listesi). Binary boyutu ve crate sayısı bu yüzden **alt sınırdır**; ingress decompress yok. `tokio` `time` özelliği yok (periyodik timer/pool-idle zamanlayıcısı yok) → idle uyanma sonucu zamanlayıcılı gerçek üründe geçerli olmayabilir.
- macOS/arm64 ölçülmedi. musl yalnız **boyut** için derlendi (RSS/hız/gecikme glibc üzerinde). Windows yok.
- Ortam: paylaşımlı, sanallaştırılmış Xeon E5-2699C v4, Docker; istemci + vekil + sahte upstream aynı makinede loopback. Koşular arası gürültü büyük: tekrarlar arası min/max ham çıktıdadır (ör. neg2m redact min 100.0 / max 166.0 MB/s). **opt-level z ile 3 arasındaki hız farkı bu gürültünün içindedir; hız için z/3 ayrımı yapılamaz** (boyut farkı ise kesin).
- M3 pencere 30 sn (SPEC 60 sn); CPU çözünürlüğü 10 ms (CLK_TCK=100); "uyanma" = `/proc/<pid>/task/*/status` ctxt switch farkı (vekil değerdir, strace/perf yok). Ölçüm, 1 istek sonrası havuzda keep-alive upstream bağlantısı varken yapıldı.
- M1: build deterministik varsayıldı, tek ölçüm (çift-derleme sha karşılaştırması yapılmadı). RSS bütçe karşılaştırması MiB, boyut bütçesi 5 000 000 B.
- M6 gövdesi: `gen.py negatives` metni (isabetsiz) + bir satır corpus metni (isabet-yoğun). Sahte upstream 2 MB'ı 512 çerçeveye bölüyor — gerçek bir model yanıtından çok daha fazla çerçeve; bu yüzden büyük gövdede "mimari yükü" şişkin olabilir. Gecikme = istemcinin tam yanıtı alma süresi farkı; "ilk bayt" = ilk gövde çerçevesi (yanıt başlığı değil).
- Çalıştırılmayanlar: lineerlik (`süre(2n) ≤ 2.3×`), kötü durum ≤ 4×, base64 atlama ≥ 1 GB/s, `run` → child exec ≤ 10 ms, tespit verisi ≤ 40 KB.

## SPEC'E ÖNERİLEN DEĞİŞİKLİKLER (yalnız yukarıdaki ölçümlere dayanır; bu makine, tek koşu seti)

1. **Binary ≤ 5.0 MB gerçekçi, hatta bol.** TLS'li opt3 2.43 MB, opt-z 1.91 MB, TLS'siz 1.17 / 0.96 MB, musl TLS'li +%5, TLS'siz +%11 (2.55 / 2.03 MB TLS'li). Eksik crate'ler (ruzstd/flate2) ve walker eklenince büyüyecek; kapıyı **M1 sonrası, tam bağımlılıkla** yeniden ölç. Boyut için `z` ≈ %21 küçük; hız farkı gürültüde → opt-level seçimi (s/3) sessiz bir makinede yeniden ölçülmeden verilmemeli.
2. **RSS bütçeleri tutuyor:** açılış 3.3 MiB (≤ 6), ilk istek sonrası 3.4 MiB (≤ 10), 2 MB tepe 7.5 MiB (≤ 20), 100×2 MB sonrası HWM 11.9–12.7 MiB. Bu kapı **zayıf noktadır:** "100×2 MB sonrası idle" 5 koşudan 4'ünde ~4.5 MiB, birinde 12.35 MiB (allocator bırakmadı) → bütçe 14 MiB'a %88 yakın. Walker, decode kopyaları, `Zeroizing` vault'u ve 65 536 kayıt eklenince aşabilir; bu satır için allocator trim stratejisi (ör. `malloc_trim`/ayrı arena) ya da bütçeyi "HWM ≤ 16" gibi yeniden tanımlamak gerekir. Sıkılaştırma önerisi yok (spike eksik).
3. **Idle 0 wakeup / 0 ms CPU:** 30 sn'de 0 tick, 0 ctxt switch, 1 thread (zamanlayıcısız). Bu satır tutuyor **ama** gerçek ürün `time` özelliği ve pool-idle 60 sn / header-okuma 10 sn zamanlayıcıları ekleyecek; SPEC §2'deki "periyodik timer yok" ile §6'daki "idle 60 s" çelişmeden nasıl uygulanacağı (istek-başına timer, havuz bağlantısı kapanışı lazy) ölçülmeden "0 wakeup" iddiası README'ye girmemeli.
4. **Gecikme bütçeleri bu mimaride tutmuyor (tamponla → maskele → ikinci hop).** opt3, medyan Δp50 / Δp99: 10 KB 0.29 / 0.81 ms (bütçe 0.2 / 1), 200 KB 3.4 / 13.7 ms (2 / 5), 2 MB 38.8 / 83.9 ms (22 / 35). Ayrışma (200 KB | 2 MB): maskesiz passthrough vekil bile +1.9 | +17.0 ms (tamponlama + ekstra hop + hyper), maske+restore +1.8 | +24.3 ms. 2 MB için yalnız tarama (~150 MB/s) ≈ 14 ms; 22 ms p50 bütçesi tarama + vault geçişi + restore + hop ile birlikte gerçekçi değil. Öneri: mutlak ms kapılarını **passthrough'a göre oran** kapısına çevirmek (SPEC §7 `make qa` satırı zaten "gecikme oranı" diyor) ve mutlak değerleri ölçülen düzeye gevşetmek (ör. p50: 10 KB ≤ 0.4, 200 KB ≤ 4, 2 MB ≤ 45 ms; p99 yalnız oran/rapor, çünkü p99 koşular arası ±3 ms oynuyor). Gevşetme olduğu için gerekçeli commit gerekir. İyileştirme adayı (denenmedi): isteği tamponlarken `to_bytes` kopyasını ve `Vec` tahsislerini azaltmak.
5. **TTFT eki ≤ 0.1 ms p50 gerçekçi değil:** 10 KB'da Δp50 0.26 ms, Δp99 0.81 ms. (Not: spike'ta ilk bayt, istek maskelemesi + upstream'e ikinci hop'u da içerir; "yalnız yanıt olayı geçişi" bütçesi ayrıca ve süreç-içi ölçülmeli: SPEC'teki "[ içermeyen event ≤ 2 µs" satırı burada ölçülmedi.)
6. **Tarama bütçeleri:** isabetsiz kod metni için 0.85 ms/100 KB tutuyor (redact 0.66; yalnız aday geçişi 0.71 koşu gürültüsü içinde) ve boş vault ≥ 150 MB/s sınırda (neg200k 154.8, neg2m 150.4; min 100.0). **İsabet-yoğun** girdide (gen.py corpus) redact 2.34 ms/100 KB, 43.7 MB/s: yalnız aday geçişi 0.77 ms/100 KB iken maliyet isabet başına işlemden (HashMap, HMAC, tahsis) geliyor → SPEC §7 tarama kapısı hangi girdide ölçüleceğini belirtmeli (kod-benzeri negatif mi, isabet-yoğun mu); yoğun girdi için ayrı, daha gevşek satır (≥ 40 MB/s) gerekir.
7. **Vault geçişi:** dolu vault (1024 değer, AC hazır) 165.7 MB/s ≥ 110 → tutuyor (cap 1024 makul). **Asıl sorun AC kurulumu:** 1024 değer için 16.3 ms (opt3) / 21.7 ms (z); SPEC "ilk request'te automaton ≤ 5 ms" satırı bu boyutta KALDI. `serve` modunda vault kalıcı olduğundan yeniden kurulum yalnız yeni değer geldiğinde olur, ama her turda yeni değer gelen ajan oturumunda her istek +16 ms öder (kurulum dahil 6.7 ms/100 KB). Öneri: kurulum bütçesini vault boyutuna bağla (ör. ≤ 5 ms @ 256 değer) ve artımlı strateji (yeni değerler için küçük ikinci AC, eşikte birleştir) ya da cap'i 1024'ten düşür; DFA tipi ölçülmedi.
8. **Bağımlılık kapısı:** spike 11 doğrudan crate (≤ 14), Cargo.lock 50 (≤ 70) ile tutuyor, ama SPEC §6 çekirdek listesi kendi içinde **15 doğrudan crate** sayıyor (tokio, hyper, hyper-util, http-body-util, bytes, rustls, tokio-rustls, webpki-roots, ring, aho-corasick, memchr, ruzstd, flate2, zeroize, libc) → "direct ≤ 14" ile çelişiyor. Ya sınır 15–16'ya çıkmalı ya bir crate (ör. `zeroize` ya da `libc`) çıkarılmalı. Yasak crate yok (cargo tree ve Cargo.lock grep'i: eşleşme yok).
