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
