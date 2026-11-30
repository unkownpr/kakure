# OLCUM-M1 — kakure M1 ilk gerçek ölçüm tablosu

Üretici: `tools/olc_m1.sh` (bu dosyayı betik yazar; elle düzenleme). Ürün ikilisi ölçüldü (`spike/` değil).
Makine: nproc=12, Intel(R) Xeon(R) CPU E5-2699C v4 @ 2.20GHz, çekirdek 6.8.0-147-generic, MemTotal: 14309832 kB, rustc 1.100.0 (0ef1bc386 2026-11-09), CLK_TCK=100.
**Makine paylaşımlı ve yüklü** (başlangıç yükü ve satır başına `/proc/loadavg` aşağıda): **gecikmeler ÜST SINIRDIR**, boyutlar ve sayaçlar kesindir. Sayılar yuvarlanmadı/gizlenmedi; satırlar medyan [min, max] (n tekrar).
Gövde: `tests/data/bench_negatives_200k.txt` (kod-benzeri) metni, ~10 KB'lık user mesajları; sahte upstream gövdeyi 4096 B'lık `text_delta` event'lerine bölüp geri yollar (echo SSE; spike ile aynı yük şekli). Sıcak bağlantı, istek başına 200 ölçüm (+20 ısınma), 5 tekrar; doğrudan/maskesiz vekil/vekil istekleri sırası döndürülerek aynı döngüde (yük kayması tek moda yazılmasın).
Yük (betik sonu): 2.18 2.25 3.01 1/1538 501

## Bütçe tablosu (SPEC §7)

| Bütçe | Gate | Ölçülen | Karar | loadavg |
|---|---|---|---|---|
| Binary, stripped, glibc, opt-level 3 (ürün varsayılanı) | ≤ 5.0 MB | 2687576 B = 2.69 MB (2.56 MiB) | GEÇTİ | 2.18 2.25 3.01 1/1538 502 |
| Binary, stripped, glibc, opt-level z | ≤ 5.0 MB | 2156568 B = 2.16 MB (2.06 MiB) | GEÇTİ | 2.18 2.25 3.01 1/1538 502 |
| Binary, stripped, musl statik, opt-level 3 | ≤ 5.0 MB | 2814952 B = 2.81 MB (2.68 MiB) | GEÇTİ | 2.18 2.25 3.01 1/1538 502 |
| Binary, stripped, musl statik, opt-level z | ≤ 5.0 MB | 2290664 B = 2.29 MB (2.18 MiB) | GEÇTİ | 2.18 2.25 3.01 1/1538 502 |
| (bilgi) Binary, maskesiz vekil ölçüm ikilisi (opt 3, özellik `bench-passthrough`) | — | 2687640 B = 2.69 MB (2.56 MiB) | — | 2.18 2.25 3.01 1/1538 502 |
| RSS açılış (VmRSS) | ≤ 6 MiB | 3.64 MiB [min 3.55, max 3.69] (n=5) | GEÇTİ | 1.57 2.40 3.30 2/1527 281 |
| RSS ilk istek (10 KB) sonrası boşta (VmRSS) | ≤ 10 MiB | 3.95 MiB [min 3.88, max 4.03] (n=5) | GEÇTİ | 1.57 2.40 3.30 3/1527 281 |
| RSS 2 MB gövde tepesi (VmHWM) | ≤ 20 MiB | 6.00 MiB [min 5.88, max 6.12] (n=5) | GEÇTİ | 1.57 2.40 3.30 3/1527 281 |
| RSS 100 × 2 MB sonrası HWM (VmHWM) | ≤ 16 MiB | 6.76 MiB [min 6.68, max 6.86] (n=5) | GEÇTİ | 1.57 2.40 3.30 2/1527 281 |
| (bilgi) 100 × 2 MB sonrası boşta (VmRSS) | — (idle ≤ 14 eski) | 6.76 MiB [min 6.68, max 6.86] (n=5) | GEÇTİ | 1.57 2.40 3.30 2/1527 281 |
| (bilgi) açılış tepe (VmHWM) | — | 3.64 MiB [min 3.55, max 3.69] (n=5) | GEÇTİ | 1.57 2.40 3.30 2/1527 281 |
| Boşta 60 sn CPU tick Δ, taze (istek yok) (CLK_TCK=100) | 0 ms CPU | 0.00 tick [min 0.00, max 0.00] (n=5) | GEÇTİ | 1.18 2.10 3.13 1/1543 325 |
| Boşta 60 sn context switch Δ (gönüllü), taze (istek yok) | 0 wakeup | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 1.18 2.10 3.13 1/1543 325 |
| Boşta 60 sn context switch Δ (zorunlu), taze (istek yok) | (bilgi) | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 1.18 2.10 3.13 1/1543 325 |
| Thread sayısı, taze (istek yok) | (bilgi; hedef 1) | 1.00 adet [min 1.00, max 1.00] (n=5) | GEÇTİ | 1.18 2.10 3.13 1/1543 325 |
| Boşta 60 sn CPU tick Δ, sıcak (1 istek sonrası, havuzda bağlantı) (CLK_TCK=100) | 0 ms CPU | 0.00 tick [min 0.00, max 0.00] (n=5) | GEÇTİ | 1.18 2.10 3.13 1/1543 325 |
| Boşta 60 sn context switch Δ (gönüllü), sıcak (1 istek sonrası, havuzda bağlantı) | 0 wakeup | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 1.18 2.10 3.13 1/1543 325 |
| Boşta 60 sn context switch Δ (zorunlu), sıcak (1 istek sonrası, havuzda bağlantı) | (bilgi) | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 1.18 2.10 3.13 1/1543 325 |
| Thread sayısı, sıcak (1 istek sonrası, havuzda bağlantı) | (bilgi; hedef 1) | 1.00 adet [min 1.00, max 1.00] (n=5) | GEÇTİ | 1.18 2.10 3.13 1/1543 325 |
| (bilgi) Eklenen gecikme Δp50 (proxy − doğrudan), 10 KB (10352 B gövde) | — (eski ≤ 0.4 ms) | 0.42 ms [min 0.35, max 0.48] (n=5) | GEÇTİ | 2.46 2.31 3.07 3/1533 389 |
| (bilgi) Eklenen gecikme Δp99, 10 KB (10352 B gövde) | — (eski ≤ 1 ms) | 1.22 ms [min 0.80, max 2.24] (n=5) | GEÇTİ | 2.46 2.31 3.07 3/1533 389 |
| (bilgi) TTFT eki Δp50, 10 KB (10352 B gövde) | — (eski ≤ 0.4 ms) | 0.35 ms [min 0.26, max 0.39] (n=5) | GEÇTİ | 2.46 2.31 3.07 3/1533 389 |
| (bilgi) TTFT eki Δp99, 10 KB (10352 B gövde) | — (eski ≤ 1 ms) | 1.21 ms [min 0.46, max 1.74] (n=5) | GEÇTİ | 2.46 2.31 3.07 3/1533 389 |
| (bilgi) doğrudan p50, 10 KB (10352 B gövde) | — | 0.35 ms [min 0.29, max 0.40] (n=5) | GEÇTİ | 2.46 2.31 3.07 3/1533 389 |
| Oran p50(proxy)/p50(maskesiz vekil), 10 KB (10352 B gövde) | ≤ 1.35 | 1.17 × [min 1.12, max 1.21] (n=5) | GEÇTİ | 2.46 2.31 3.07 5/1533 389 |
| (bilgi) maskesiz vekil Δp50 (mimari yük), 10 KB (10352 B gövde) | — | 0.32 ms [min 0.23, max 0.35] (n=5) | GEÇTİ | 2.46 2.31 3.07 4/1533 389 |
| (bilgi) maskesiz vekil Δp99 (mimari yük), 10 KB (10352 B gövde) | — | 0.58 ms [min 0.45, max 2.13] (n=5) | GEÇTİ | 2.46 2.31 3.07 4/1533 389 |
| Eklenen gecikme Δp50 (proxy − doğrudan), 200 KB (209889 B gövde) | ≤ 4 ms | 3.31 ms [min 3.24, max 3.89] (n=5) | GEÇTİ | 2.46 2.31 3.07 4/1533 389 |
| Eklenen gecikme Δp99, 200 KB (209889 B gövde) | ≤ 14 ms | 7.17 ms [min 5.06, max 24.89] (n=5) | GEÇTİ | 2.46 2.31 3.07 3/1533 389 |
| (bilgi) TTFT eki Δp50, 200 KB (209889 B gövde) | — | 2.21 ms [min 2.10, max 2.64] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| (bilgi) TTFT eki Δp99, 200 KB (209889 B gövde) | — | 5.33 ms [min 3.12, max 13.71] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| (bilgi) doğrudan p50, 200 KB (209889 B gövde) | — | 2.91 ms [min 2.67, max 3.65] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| Oran p50(proxy)/p50(maskesiz vekil), 200 KB (209889 B gövde) | ≤ 1.75 | 1.39 × [min 1.32, max 1.45] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| (bilgi) maskesiz vekil Δp50 (mimari yük), 200 KB (209889 B gövde) | — | 1.72 ms [min 1.51, max 1.74] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| (bilgi) maskesiz vekil Δp99 (mimari yük), 200 KB (209889 B gövde) | — | 3.71 ms [min 2.97, max 8.81] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| Eklenen gecikme Δp50 (proxy − doğrudan), 2 MB (2148201 B gövde) | ≤ 40 ms | 22.37 ms [min 20.83, max 32.89] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| Eklenen gecikme Δp99, 2 MB (2148201 B gövde) | ≤ 85 ms | 29.02 ms [min 27.80, max 40.48] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| (bilgi) TTFT eki Δp50, 2 MB (2148201 B gövde) | — | 14.78 ms [min 13.61, max 25.19] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| (bilgi) TTFT eki Δp99, 2 MB (2148201 B gövde) | — | 19.14 ms [min 16.83, max 25.81] (n=5) | GEÇTİ | 2.46 2.31 3.07 3/1533 389 |
| (bilgi) doğrudan p50, 2 MB (2148201 B gövde) | — | 21.56 ms [min 19.51, max 29.57] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| Oran p50(proxy)/p50(maskesiz vekil), 2 MB (2148201 B gövde) | ≤ 2.25 | 1.48 × [min 1.09, max 1.99] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| (bilgi) maskesiz vekil Δp50 (mimari yük), 2 MB (2148201 B gövde) | — | 7.87 ms [min 5.99, max 17.96] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |
| (bilgi) maskesiz vekil Δp99 (mimari yük), 2 MB (2148201 B gövde) | — | 19.05 ms [min 5.13, max 34.41] (n=5) | GEÇTİ | 2.46 2.31 3.07 2/1533 389 |

### Tarama hızı (süreç-içi, `cargo test --release --test bench -- --ignored`, 5 çalıştırma; her çalıştırma 300 örnek medyanı)

| Girdi | Gate | Ölçülen: soğuk vault ms/100 KB medyan-of-5 [min, max] / sıcak vault medyan-of-5 | Karar (soğuk vault, tutucu) | loadavg |
|---|---|---|---|---|
|  kod-benzeri (gen.py negatives) , 211274 B  | ≤ 0.85 ms/100 KB | soğuk 0.428 [0.426, 0.432] / sıcak 0.432 (n=5) | GEÇTİ | 2.18 2.25 3.01 1/1538 502 |
|  isabet-yogun (Rust uretimi) , 209313 B  | ≤ 2 µs/isabet (taban 0.85 ms/100 KB üstüne) | soğuk 2.731 [2.726, 2.931] ms/100 KB / sıcak 2.368 (n=5); 1549.4 isabet/100 KB → 1.214 µs/isabet | GEÇTİ | 2.18 2.25 3.01 1/1538 502 |
|  corpus metni (gen.py corpus) , 219451 B  | ≤ 2.5 ms/100 KB | soğuk 1.137 [1.136, 1.140] / sıcak 1.074 (n=5) | GEÇTİ | 2.18 2.25 3.01 1/1538 502 |

### opt-level z ile gecikme (200 KB; maskesiz vekil ikilisi yok → oran satırı yok)

| Metrik | Gate | Ölçülen | Karar | loadavg |
|---|---|---|---|---|
| [opt-z] Eklenen gecikme Δp50 (proxy − doğrudan), 200 KB (209889 B gövde) | ≤ 4 ms | 4.66 ms [min 3.10, max 5.05] (n=5) | KALDI | 2.44 2.31 3.05 2/1543 427 |
| [opt-z] Eklenen gecikme Δp99, 200 KB (209889 B gövde) | ≤ 14 ms | 8.41 ms [min 6.63, max 37.82] (n=5) | GEÇTİ | 2.44 2.31 3.05 2/1543 427 |
| [opt-z] (bilgi) TTFT eki Δp50, 200 KB (209889 B gövde) | — | 2.83 ms [min 1.66, max 3.34] (n=5) | GEÇTİ | 2.44 2.31 3.05 1/1542 427 |
| [opt-z] (bilgi) TTFT eki Δp99, 200 KB (209889 B gövde) | — | 6.03 ms [min 4.89, max 26.69] (n=5) | GEÇTİ | 2.44 2.31 3.05 1/1542 427 |
| [opt-z] (bilgi) doğrudan p50, 200 KB (209889 B gövde) | — | 3.49 ms [min 2.81, max 4.62] (n=5) | GEÇTİ | 2.44 2.31 3.05 1/1542 427 |

## Bağımlılık kapısı (SPEC §6)

```
doğrudan bağımlılık: 14 (kapı ≤ 15): aho-corasick bytes flate2 http-body-util hyper hyper-util libc memchr ring rustls tokio tokio-rustls webpki-roots zeroize 
Cargo.lock [[package]]: 66 (kapı ≤ 70; kök, dev-dep ve tüm platformlar dahil)
cargo tree -e normal benzersiz crate: 41
yasaklı crate: yok
unsafe: 0 satır src/sys.rs dışında; src/sys.rs unsafe bloğu satırları: 15
```

## Ham satırlar
```
RAW rss rep=0 open=3.61 open_hwm=3.61 after1_10KB=3.93 hwm=3.93 after1x2MB=4.53 hwm=6.00 after100x2MB=6.76 hwm=6.76 bodyKB=2097 load=1.96 2.59 3.40 1/1527 269
RAW rss rep=1 open=3.64 open_hwm=3.64 after1_10KB=4.03 hwm=4.03 after1x2MB=4.62 hwm=6.12 after100x2MB=6.86 hwm=6.86 bodyKB=2097 load=1.82 2.54 3.37 2/1532 272
RAW rss rep=2 open=3.69 open_hwm=3.69 after1_10KB=3.95 hwm=3.95 after1x2MB=4.59 hwm=5.88 after100x2MB=6.76 hwm=6.76 bodyKB=2097 load=1.78 2.50 3.35 1/1521 275
RAW rss rep=3 open=3.67 open_hwm=3.67 after1_10KB=3.99 hwm=3.99 after1x2MB=4.59 hwm=6.00 after100x2MB=6.82 hwm=6.82 bodyKB=2097 load=1.58 2.44 3.32 2/1537 278
RAW rss rep=4 open=3.55 open_hwm=3.55 after1_10KB=3.88 hwm=3.88 after1x2MB=4.52 hwm=5.88 after100x2MB=6.68 hwm=6.68 bodyKB=2097 load=1.57 2.40 3.30 2/1528 281
RAW idle inst=0 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=1.56 2.37 3.28 1/1543 325 load1=1.18 2.10 3.13 1/1543 325
RAW idle inst=1 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=1.56 2.37 3.28 1/1543 325 load1=1.18 2.10 3.13 2/1543 325
RAW idle inst=2 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=1.56 2.37 3.28 1/1543 325 load1=1.18 2.10 3.13 1/1543 325
RAW idle inst=3 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=1.56 2.37 3.28 1/1543 325 load1=1.18 2.10 3.13 1/1543 325
RAW idle inst=4 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=1.56 2.37 3.28 1/1543 325 load1=1.18 2.10 3.13 1/1543 325
RAW idle inst=5 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=1.56 2.37 3.28 1/1543 325 load1=1.18 2.10 3.13 1/1543 325
RAW idle inst=6 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=1.56 2.37 3.28 1/1543 325 load1=1.18 2.10 3.13 2/1543 325
RAW idle inst=7 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=1.56 2.37 3.28 1/1543 325 load1=1.18 2.10 3.13 1/1543 325
RAW idle inst=8 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=1.56 2.37 3.28 1/1543 325 load1=1.18 2.10 3.13 1/1543 325
RAW idle inst=9 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=1.56 2.37 3.28 1/1543 325 load1=1.18 2.10 3.13 1/1543 325
RAW lat rep=0 size=10352 direct_p50=0.396 direct_p99=3.381 proxy_p50=0.813 proxy_p99=4.179 ttft_direct_p50=0.255 ttft_proxy_p50=0.618 pass_p50=0.695 pass_p99=3.830 ratio=1.169 load=1.18 2.10 3.13 1/1536 351
RAW lat rep=0 size=209889 direct_p50=3.646 direct_p99=11.330 proxy_p50=6.956 proxy_p99=17.386 ttft_direct_p50=2.343 ttft_proxy_p50=4.551 pass_p50=5.259 pass_p99=14.878 ratio=1.323 load=1.18 2.10 3.13 2/1545 352
RAW lat rep=0 size=2148201 direct_p50=29.572 direct_p99=41.826 proxy_p50=50.403 proxy_p99=69.626 ttft_direct_p50=20.606 ttft_proxy_p50=34.215 pass_p50=35.565 pass_p99=46.960 ratio=1.417 load=1.98 2.20 3.13 1/1534 353
RAW lat rep=1 size=10352 direct_p50=0.292 direct_p99=1.040 proxy_p50=0.639 proxy_p99=3.281 ttft_direct_p50=0.177 ttft_proxy_p50=0.438 pass_p50=0.526 pass_p99=3.172 ratio=1.215 load=1.98 2.20 3.13 1/1536 360
RAW lat rep=1 size=209889 direct_p50=3.138 direct_p99=20.954 proxy_p50=7.026 proxy_p99=45.845 ttft_direct_p50=1.678 ttft_proxy_p50=4.321 pass_p50=4.855 pass_p99=27.861 ratio=1.447 load=2.22 2.25 3.14 1/1543 361
RAW lat rep=1 size=2148201 direct_p50=21.562 direct_p99=38.460 proxy_p50=44.311 proxy_p99=67.376 ttft_direct_p50=11.888 ttft_proxy_p50=27.109 pass_p50=29.855 pass_p99=63.849 ratio=1.484 load=2.21 2.25 3.12 1/1531 362
RAW lat rep=2 size=10352 direct_p50=0.367 direct_p99=3.269 proxy_p50=0.850 proxy_p99=4.489 ttft_direct_p50=0.272 ttft_proxy_p50=0.665 pass_p50=0.704 pass_p99=3.847 ratio=1.207 load=2.21 2.25 3.12 1/1533 369
RAW lat rep=2 size=209889 direct_p50=2.911 direct_p99=6.327 proxy_p50=6.151 proxy_p99=11.385 ttft_direct_p50=1.541 ttft_proxy_p50=3.714 pass_p50=4.419 pass_p99=9.300 ratio=1.392 load=2.11 2.23 3.11 1/1533 370
RAW lat rep=2 size=2148201 direct_p50=21.604 direct_p99=36.012 proxy_p50=43.099 proxy_p99=76.495 ttft_direct_p50=11.850 ttft_proxy_p50=26.596 pass_p50=39.563 pass_p99=70.420 ratio=1.089 load=2.24 2.26 3.09 2/1531 371
RAW lat rep=3 size=10352 direct_p50=0.325 direct_p99=2.017 proxy_p50=0.761 proxy_p99=3.225 ttft_direct_p50=0.206 ttft_proxy_p50=0.554 pass_p50=0.674 pass_p99=2.789 ratio=1.129 load=2.24 2.26 3.09 1/1533 378
RAW lat rep=3 size=209889 direct_p50=2.910 direct_p99=8.213 proxy_p50=6.549 proxy_p99=17.135 ttft_direct_p50=1.538 ttft_proxy_p50=3.886 pass_p50=4.650 pass_p99=11.922 ratio=1.408 load=2.24 2.26 3.09 1/1534 379
RAW lat rep=3 size=2148201 direct_p50=19.509 direct_p99=32.975 proxy_p50=52.402 proxy_p99=70.584 ttft_direct_p50=10.152 ttft_proxy_p50=35.345 pass_p50=26.390 pass_p99=42.154 ratio=1.986 load=2.33 2.27 3.07 4/1531 380
RAW lat rep=4 size=10352 direct_p50=0.346 direct_p99=3.398 proxy_p50=0.744 proxy_p99=4.778 ttft_direct_p50=0.214 ttft_proxy_p50=0.537 pass_p50=0.665 pass_p99=3.910 ratio=1.118 load=2.33 2.27 3.07 1/1533 387
RAW lat rep=4 size=209889 direct_p50=2.668 direct_p99=6.632 proxy_p50=5.930 proxy_p99=13.799 ttft_direct_p50=1.349 ttft_proxy_p50=3.451 pass_p50=4.385 pass_p99=15.445 ratio=1.353 load=2.54 2.32 3.08 2/1534 388
RAW lat rep=4 size=2148201 direct_p50=20.700 direct_p99=31.752 proxy_p50=43.074 proxy_p99=60.775 ttft_direct_p50=11.264 ttft_proxy_p50=26.047 pass_p50=28.574 pass_p99=50.802 ratio=1.507 load=2.46 2.31 3.07 1/1536 389
RAW latZ rep=0 size=209889 direct_p50=3.795 direct_p99=8.730 proxy_p50=7.546 proxy_p99=15.358 ttft_direct_p50=2.518 ttft_proxy_p50=4.945 load=2.43 2.31 3.06 2/1535 411
RAW latZ rep=1 size=209889 direct_p50=2.836 direct_p99=5.777 proxy_p50=7.492 proxy_p99=13.302 ttft_direct_p50=1.431 ttft_proxy_p50=4.689 load=2.43 2.31 3.06 2/1550 415
RAW latZ rep=2 size=209889 direct_p50=3.494 direct_p99=7.024 proxy_p50=6.594 proxy_p99=19.375 ttft_direct_p50=2.140 ttft_proxy_p50=3.797 load=2.39 2.30 3.05 2/1537 419
RAW latZ rep=3 size=209889 direct_p50=2.806 direct_p99=7.210 proxy_p50=7.788 proxy_p99=15.620 ttft_direct_p50=1.435 ttft_proxy_p50=4.773 load=2.39 2.30 3.05 2/1537 423
RAW latZ rep=4 size=209889 direct_p50=4.624 direct_p99=16.776 proxy_p50=9.670 proxy_p99=54.599 ttft_direct_p50=3.029 ttft_proxy_p50=5.860 load=2.44 2.31 3.05 2/1545 427
```
