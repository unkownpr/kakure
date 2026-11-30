# OLCUM-M1 — kakure M1 ilk gerçek ölçüm tablosu

Üretici: `tools/olc_m1.sh` (bu dosyayı betik yazar; elle düzenleme). Ürün ikilisi ölçüldü (`spike/` değil).
Makine: nproc=12, Intel(R) Xeon(R) CPU E5-2699C v4 @ 2.20GHz, çekirdek 6.8.0-147-generic, MemTotal: 14309832 kB, rustc 1.100.0 (0ef1bc386 2026-11-09), CLK_TCK=100.
**Makine paylaşımlı ve yüklü** (başlangıç yükü ve satır başına `/proc/loadavg` aşağıda): **gecikmeler ÜST SINIRDIR**, boyutlar ve sayaçlar kesindir. Sayılar yuvarlanmadı/gizlenmedi; satırlar medyan [min, max] (n tekrar).
Gövde: `tests/data/bench_negatives_200k.txt` (kod-benzeri) metni, ~10 KB'lık user mesajları; sahte upstream gövdeyi 4096 B'lık `text_delta` event'lerine bölüp geri yollar (echo SSE; spike ile aynı yük şekli). Sıcak bağlantı, istek başına 200 ölçüm (+20 ısınma), 5 tekrar; doğrudan/maskesiz vekil/vekil istekleri sırası döndürülerek aynı döngüde (yük kayması tek moda yazılmasın).
Yük (betik sonu): 2.80 3.17 3.47 1/1605 500

## Bütçe tablosu (SPEC §7)

| Bütçe | Gate | Ölçülen | Karar | loadavg |
|---|---|---|---|---|
| Binary, stripped, glibc, opt-level 3 (ürün varsayılanı) | ≤ 5.0 MB | 2650400 B = 2.65 MB (2.53 MiB) | GEÇTİ | 2.80 3.17 3.47 2/1605 501 |
| Binary, stripped, glibc, opt-level z | ≤ 5.0 MB | 2133720 B = 2.13 MB (2.03 MiB) | GEÇTİ | 2.80 3.17 3.47 2/1605 501 |
| Binary, stripped, musl statik, opt-level 3 | ≤ 5.0 MB | 2778088 B = 2.78 MB (2.65 MiB) | GEÇTİ | 2.80 3.17 3.47 2/1605 501 |
| Binary, stripped, musl statik, opt-level z | ≤ 5.0 MB | 2257896 B = 2.26 MB (2.15 MiB) | GEÇTİ | 2.80 3.17 3.47 2/1605 501 |
| (bilgi) Binary, maskesiz vekil ölçüm ikilisi (opt 3, özellik `bench-passthrough`) | — | 2654624 B = 2.65 MB (2.53 MiB) | — | 2.80 3.17 3.47 2/1605 501 |
| RSS açılış (VmRSS) | ≤ 6 MiB | 3.61 MiB [min 3.58, max 3.63] (n=5) | GEÇTİ | 2.42 3.78 3.73 14/1538 280 |
| RSS ilk istek (10 KB) sonrası boşta (VmRSS) | ≤ 10 MiB | 3.85 MiB [min 3.76, max 3.88] (n=5) | GEÇTİ | 2.42 3.78 3.73 13/1538 280 |
| RSS 2 MB gövde tepesi (VmHWM) | ≤ 20 MiB | 5.88 MiB [min 5.75, max 5.88] (n=5) | GEÇTİ | 2.42 3.78 3.73 11/1538 280 |
| RSS 100 × 2 MB sonrası HWM (VmHWM) | ≤ 16 MiB | 6.67 MiB [min 6.58, max 6.70] (n=5) | GEÇTİ | 2.42 3.78 3.73 10/1538 280 |
| (bilgi) 100 × 2 MB sonrası boşta (VmRSS) | — (idle ≤ 14 eski) | 6.67 MiB [min 6.58, max 6.70] (n=5) | GEÇTİ | 2.42 3.78 3.73 10/1538 280 |
| (bilgi) açılış tepe (VmHWM) | — | 3.61 MiB [min 3.58, max 3.63] (n=5) | GEÇTİ | 2.42 3.78 3.73 14/1538 280 |
| Boşta 60 sn CPU tick Δ, taze (istek yok) (CLK_TCK=100) | 0 ms CPU | 0.00 tick [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.19 3.47 3.62 1/1701 324 |
| Boşta 60 sn context switch Δ (gönüllü), taze (istek yok) | 0 wakeup | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.19 3.47 3.62 2/1701 324 |
| Boşta 60 sn context switch Δ (zorunlu), taze (istek yok) | (bilgi) | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.19 3.47 3.62 2/1701 324 |
| Thread sayısı, taze (istek yok) | (bilgi; hedef 1) | 1.00 adet [min 1.00, max 1.00] (n=5) | GEÇTİ | 2.19 3.47 3.62 2/1701 324 |
| Boşta 60 sn CPU tick Δ, sıcak (1 istek sonrası, havuzda bağlantı) (CLK_TCK=100) | 0 ms CPU | 0.00 tick [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.19 3.47 3.62 2/1701 324 |
| Boşta 60 sn context switch Δ (gönüllü), sıcak (1 istek sonrası, havuzda bağlantı) | 0 wakeup | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.19 3.47 3.62 1/1701 324 |
| Boşta 60 sn context switch Δ (zorunlu), sıcak (1 istek sonrası, havuzda bağlantı) | (bilgi) | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.19 3.47 3.62 1/1701 324 |
| Thread sayısı, sıcak (1 istek sonrası, havuzda bağlantı) | (bilgi; hedef 1) | 1.00 adet [min 1.00, max 1.00] (n=5) | GEÇTİ | 2.19 3.47 3.62 1/1701 324 |
| Eklenen gecikme Δp50 (proxy − doğrudan), 10 KB (10352 B gövde) | ≤ 0.4 ms | 0.68 ms [min 0.47, max 1.15] (n=5) | KALDI | 3.06 3.31 3.54 1/1587 388 |
| Eklenen gecikme Δp99, 10 KB (10352 B gövde) | ≤ 1 ms | 4.00 ms [min 1.55, max 9.71] (n=5) | KALDI | 3.06 3.31 3.54 2/1587 388 |
| TTFT eki Δp50, 10 KB (10352 B gövde) | ≤ 0.4 ms | 0.54 ms [min 0.40, max 1.00] (n=5) | KALDI | 3.06 3.31 3.54 1/1587 388 |
| TTFT eki Δp99, 10 KB (10352 B gövde) | ≤ 1 ms | 3.88 ms [min 1.10, max 9.67] (n=5) | KALDI | 3.06 3.31 3.54 1/1587 388 |
| (bilgi) doğrudan p50, 10 KB (10352 B gövde) | — | 0.43 ms [min 0.32, max 0.65] (n=5) | GEÇTİ | 3.06 3.31 3.54 1/1587 388 |
| (bilgi) oran p50(proxy)/p50(maskesiz vekil), 10 KB (10352 B gövde) | — (kapı yalnız 200 KB/2 MB) | 1.10 × [min 1.04, max 1.25] (n=5) | GEÇTİ | 3.06 3.31 3.54 1/1587 388 |
| (bilgi) maskesiz vekil Δp50 (mimari yük), 10 KB (10352 B gövde) | — | 0.63 ms [min 0.36, max 0.79] (n=5) | GEÇTİ | 3.06 3.31 3.54 1/1587 388 |
| (bilgi) maskesiz vekil Δp99 (mimari yük), 10 KB (10352 B gövde) | — | 4.58 ms [min 0.14, max 4.93] (n=5) | GEÇTİ | 3.06 3.31 3.54 1/1587 388 |
| Eklenen gecikme Δp50 (proxy − doğrudan), 200 KB (209889 B gövde) | ≤ 4 ms | 3.58 ms [min 3.38, max 4.43] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| Eklenen gecikme Δp99, 200 KB (209889 B gövde) | ≤ 14 ms | 11.00 ms [min 4.86, max 19.52] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| (bilgi) TTFT eki Δp50, 200 KB (209889 B gövde) | — | 2.48 ms [min 2.30, max 3.03] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| (bilgi) TTFT eki Δp99, 200 KB (209889 B gövde) | — | 8.22 ms [min 4.41, max 10.13] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| (bilgi) doğrudan p50, 200 KB (209889 B gövde) | — | 3.14 ms [min 3.00, max 3.51] (n=5) | GEÇTİ | 3.06 3.31 3.54 1/1587 388 |
| Oran p50(proxy)/p50(maskesiz vekil), 200 KB (209889 B gövde) | ≤ 1.75 | 1.37 × [min 1.32, max 1.52] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| (bilgi) maskesiz vekil Δp50 (mimari yük), 200 KB (209889 B gövde) | — | 1.70 ms [min 1.63, max 1.87] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| (bilgi) maskesiz vekil Δp99 (mimari yük), 200 KB (209889 B gövde) | — | 5.73 ms [min 2.35, max 11.94] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| Eklenen gecikme Δp50 (proxy − doğrudan), 2 MB (2148201 B gövde) | ≤ 40 ms | 25.09 ms [min 22.44, max 42.86] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| Eklenen gecikme Δp99, 2 MB (2148201 B gövde) | ≤ 85 ms | 70.29 ms [min 24.30, max 82.84] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| (bilgi) TTFT eki Δp50, 2 MB (2148201 B gövde) | — | 16.25 ms [min 15.02, max 32.54] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| (bilgi) TTFT eki Δp99, 2 MB (2148201 B gövde) | — | 41.46 ms [min 20.56, max 60.05] (n=5) | GEÇTİ | 3.06 3.31 3.54 3/1587 388 |
| (bilgi) doğrudan p50, 2 MB (2148201 B gövde) | — | 26.32 ms [min 22.87, max 35.53] (n=5) | GEÇTİ | 3.06 3.31 3.54 2/1587 388 |
| Oran p50(proxy)/p50(maskesiz vekil), 2 MB (2148201 B gövde) | ≤ 2.25 | 1.48 × [min 1.07, max 2.02] (n=5) | GEÇTİ | 3.06 3.31 3.54 4/1587 388 |
| (bilgi) maskesiz vekil Δp50 (mimari yük), 2 MB (2148201 B gövde) | — | 8.16 ms [min 7.66, max 21.80] (n=5) | GEÇTİ | 3.06 3.31 3.54 3/1587 388 |
| (bilgi) maskesiz vekil Δp99 (mimari yük), 2 MB (2148201 B gövde) | — | 24.29 ms [min 5.03, max 55.85] (n=5) | GEÇTİ | 3.06 3.31 3.54 3/1587 388 |

### Tarama hızı (süreç-içi, `cargo test --release --test bench -- --ignored`, 5 çalıştırma; her çalıştırma 300 örnek medyanı)

| Girdi | Gate (ms/100 KB) | Ölçülen: soğuk vault medyan-of-5 [min, max] / sıcak vault medyan-of-5 | Karar (soğuk vault, tutucu) | loadavg |
|---|---|---|---|---|
|  kod-benzeri (gen.py negatives) , 211274 B  | ≤ 0.85 | soğuk 0.434 [0.429, 0.483] / sıcak 0.469 (n=5) | GEÇTİ | 2.80 3.17 3.47 2/1605 501 |
|  isabet-yogun (Rust uretimi) , 209313 B  | ≤ 2.5 | soğuk 2.711 [2.698, 2.862] / sıcak 2.451 (n=5) | KALDI | 2.80 3.17 3.47 2/1605 501 |
|  corpus metni (gen.py corpus) , 219451 B  | ≤ 2.5 | soğuk 1.107 [1.090, 1.163] / sıcak 1.040 (n=5) | GEÇTİ | 2.80 3.17 3.47 2/1605 501 |

### opt-level z ile gecikme (200 KB; maskesiz vekil ikilisi yok → oran satırı yok)

| Metrik | Gate | Ölçülen | Karar | loadavg |
|---|---|---|---|---|
| [opt-z] Eklenen gecikme Δp50 (proxy − doğrudan), 200 KB (209889 B gövde) | ≤ 4 ms | 6.15 ms [min 3.82, max 6.65] (n=5) | KALDI | 2.66 3.21 3.50 2/1586 426 |
| [opt-z] Eklenen gecikme Δp99, 200 KB (209889 B gövde) | ≤ 14 ms | 13.68 ms [min -2.75, max 20.67] (n=5) | GEÇTİ | 2.66 3.21 3.50 1/1586 426 |
| [opt-z] (bilgi) TTFT eki Δp50, 200 KB (209889 B gövde) | — | 4.34 ms [min 2.19, max 4.84] (n=5) | GEÇTİ | 2.66 3.21 3.50 1/1586 426 |
| [opt-z] (bilgi) TTFT eki Δp99, 200 KB (209889 B gövde) | — | 11.35 ms [min 3.84, max 20.23] (n=5) | GEÇTİ | 2.66 3.21 3.50 1/1586 426 |
| [opt-z] (bilgi) doğrudan p50, 200 KB (209889 B gövde) | — | 3.47 ms [min 3.04, max 4.83] (n=5) | GEÇTİ | 2.66 3.21 3.50 1/1586 426 |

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
RAW rss rep=0 open=3.59 open_hwm=3.59 after1_10KB=3.85 hwm=3.85 after1x2MB=4.49 hwm=5.88 after100x2MB=6.67 hwm=6.67 bodyKB=2097 load=2.00 3.92 3.77 1/1593 268
RAW rss rep=1 open=3.63 open_hwm=3.63 after1_10KB=3.88 hwm=3.88 after1x2MB=4.52 hwm=5.88 after100x2MB=6.70 hwm=6.70 bodyKB=2097 load=2.22 3.91 3.77 1/1595 271
RAW rss rep=2 open=3.61 open_hwm=3.61 after1_10KB=3.85 hwm=3.85 after1x2MB=4.48 hwm=5.88 after100x2MB=6.65 hwm=6.65 bodyKB=2097 load=2.20 3.85 3.75 1/1562 274
RAW rss rep=3 open=3.58 open_hwm=3.58 after1_10KB=3.76 hwm=3.76 after1x2MB=4.34 hwm=5.75 after100x2MB=6.58 hwm=6.58 bodyKB=2097 load=2.59 3.85 3.75 1/1535 277
RAW rss rep=4 open=3.61 open_hwm=3.61 after1_10KB=3.87 hwm=3.87 after1x2MB=4.51 hwm=5.88 after100x2MB=6.69 hwm=6.69 bodyKB=2097 load=2.42 3.78 3.73 8/1542 280
RAW idle inst=0 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=2.30 3.73 3.71 5/1605 324 load1=2.19 3.47 3.62 1/1701 324
RAW idle inst=1 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=2.30 3.73 3.71 5/1605 324 load1=2.19 3.47 3.62 1/1701 324
RAW idle inst=2 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=2.30 3.73 3.71 5/1605 324 load1=2.19 3.47 3.62 1/1701 324
RAW idle inst=3 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=2.30 3.73 3.71 5/1605 324 load1=2.19 3.47 3.62 1/1701 324
RAW idle inst=4 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=2.30 3.73 3.71 5/1605 324 load1=2.19 3.47 3.62 1/1701 324
RAW idle inst=5 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=2.30 3.73 3.71 5/1605 324 load1=2.19 3.47 3.62 1/1701 324
RAW idle inst=6 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=2.30 3.73 3.71 5/1605 324 load1=2.19 3.47 3.62 1/1701 324
RAW idle inst=7 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=2.30 3.73 3.71 5/1605 324 load1=2.19 3.47 3.62 1/1701 324
RAW idle inst=8 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=2.30 3.73 3.71 5/1605 324 load1=2.19 3.47 3.62 1/1701 324
RAW idle inst=9 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=2.30 3.73 3.71 5/1605 324 load1=2.19 3.47 3.62 1/1701 324
RAW lat rep=0 size=10352 direct_p50=0.586 direct_p99=5.059 proxy_p50=1.264 proxy_p99=7.622 ttft_direct_p50=0.413 ttft_proxy_p50=0.962 pass_p50=1.215 pass_p99=9.988 ratio=1.040 load=2.19 3.47 3.62 3/1657 350
RAW lat rep=0 size=209889 direct_p50=3.434 direct_p99=9.682 proxy_p50=7.011 proxy_p99=15.193 ttft_direct_p50=2.041 ttft_proxy_p50=4.463 pass_p50=5.308 pass_p99=15.412 ratio=1.321 load=2.26 3.46 3.62 2/1677 351
RAW lat rep=0 size=2148201 direct_p50=35.534 direct_p99=87.443 proxy_p50=59.833 proxy_p99=122.230 ttft_direct_p50=25.100 ttft_proxy_p50=41.352 pass_p50=43.689 pass_p99=112.671 ratio=1.370 load=2.97 3.49 3.63 5/1678 352
RAW lat rep=1 size=10352 direct_p50=0.650 direct_p99=6.582 proxy_p50=1.799 proxy_p99=10.586 ttft_direct_p50=0.463 ttft_proxy_p50=1.459 pass_p50=1.440 pass_p99=10.538 ratio=1.249 load=3.05 3.50 3.63 2/1677 359
RAW lat rep=1 size=209889 direct_p50=3.107 direct_p99=9.133 proxy_p50=6.642 proxy_p99=20.418 ttft_direct_p50=1.624 ttft_proxy_p50=4.126 pass_p50=4.733 pass_p99=21.069 ratio=1.403 load=3.05 3.50 3.63 2/1693 360
RAW lat rep=1 size=2148201 direct_p50=22.874 direct_p99=42.941 proxy_p50=45.314 proxy_p99=67.243 ttft_direct_p50=11.976 ttft_proxy_p50=26.996 pass_p50=30.537 pass_p99=52.526 ratio=1.484 load=3.06 3.46 3.61 1/1688 361
RAW lat rep=2 size=10352 direct_p50=0.323 direct_p99=3.880 proxy_p50=0.793 proxy_p99=5.434 ttft_direct_p50=0.204 ttft_proxy_p50=0.606 pass_p50=0.679 pass_p99=4.016 ratio=1.169 load=3.06 3.46 3.61 1/1693 368
RAW lat rep=2 size=209889 direct_p50=3.001 direct_p99=9.452 proxy_p50=6.377 proxy_p99=20.450 ttft_direct_p50=1.559 ttft_proxy_p50=3.856 pass_p50=4.705 pass_p99=14.229 ratio=1.356 load=2.97 3.43 3.60 1/1653 369
RAW lat rep=2 size=2148201 direct_p50=26.532 direct_p99=108.904 proxy_p50=51.627 proxy_p99=191.741 ttft_direct_p50=14.759 ttft_proxy_p50=30.396 pass_p50=48.336 pass_p99=164.754 ratio=1.068 load=2.86 3.35 3.57 4/1620 370
RAW lat rep=3 size=10352 direct_p50=0.434 direct_p99=9.384 proxy_p50=1.163 proxy_p99=19.093 ttft_direct_p50=0.305 ttft_proxy_p50=0.849 pass_p50=1.074 pass_p99=14.014 ratio=1.083 load=2.86 3.35 3.57 3/1611 377
RAW lat rep=3 size=209889 direct_p50=3.514 direct_p99=14.089 proxy_p50=7.947 proxy_p99=33.610 ttft_direct_p50=1.749 ttft_proxy_p50=4.783 pass_p50=5.219 pass_p99=23.290 ratio=1.523 load=2.87 3.35 3.57 2/1605 378
RAW lat rep=3 size=2148201 direct_p50=25.519 direct_p99=54.996 proxy_p50=68.382 proxy_p99=125.286 ttft_direct_p50=14.081 ttft_proxy_p50=46.623 pass_p50=33.811 pass_p99=79.288 ratio=2.022 load=2.92 3.33 3.55 2/1600 379
RAW lat rep=4 size=10352 direct_p50=0.387 direct_p99=4.943 proxy_p50=0.910 proxy_p99=13.238 ttft_direct_p50=0.255 ttft_proxy_p50=0.718 pass_p50=0.831 pass_p99=9.527 ratio=1.095 load=2.92 3.33 3.55 2/1596 386
RAW lat rep=4 size=209889 direct_p50=3.144 direct_p99=12.090 proxy_p50=6.783 proxy_p99=16.950 ttft_direct_p50=1.798 ttft_proxy_p50=4.280 pass_p50=4.939 pass_p99=14.444 ratio=1.373 load=2.85 3.31 3.54 1/1595 387
RAW lat rep=4 size=2148201 direct_p50=26.317 direct_p99=70.520 proxy_p50=66.110 proxy_p99=147.587 ttft_direct_p50=14.485 ttft_proxy_p50=45.116 pass_p50=34.119 pass_p99=75.547 ratio=1.938 load=3.06 3.31 3.54 1/1592 388
RAW latZ rep=0 size=209889 direct_p50=4.830 direct_p99=28.002 proxy_p50=10.770 proxy_p99=25.254 ttft_direct_p50=3.363 ttft_proxy_p50=7.309 load=3.13 3.32 3.54 2/1598 410
RAW latZ rep=1 size=209889 direct_p50=3.106 direct_p99=11.885 proxy_p50=9.474 proxy_p99=28.475 ttft_direct_p50=1.713 ttft_proxy_p50=6.077 load=2.96 3.28 3.53 3/1587 414
RAW latZ rep=2 size=209889 direct_p50=3.469 direct_p99=14.088 proxy_p50=10.120 proxy_p99=34.759 ttft_direct_p50=2.022 ttft_proxy_p50=6.861 load=2.80 3.24 3.51 2/1587 418
RAW latZ rep=3 size=209889 direct_p50=3.748 direct_p99=14.817 proxy_p50=7.570 proxy_p99=19.165 ttft_direct_p50=2.392 ttft_proxy_p50=4.580 load=2.80 3.24 3.51 3/1605 422
RAW latZ rep=4 size=209889 direct_p50=3.037 direct_p99=9.813 proxy_p50=9.184 proxy_p99=23.493 ttft_direct_p50=1.651 ttft_proxy_p50=5.988 load=2.66 3.21 3.50 1/1589 426
```
