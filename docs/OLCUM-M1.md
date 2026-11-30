# OLCUM-M1 — kakure M1 ilk gerçek ölçüm tablosu

Üretici: `tools/olc_m1.sh` (bu dosyayı betik yazar; elle düzenleme). Ürün ikilisi ölçüldü (`spike/` değil).
Makine: nproc=12, Intel(R) Xeon(R) CPU E5-2699C v4 @ 2.20GHz, çekirdek 6.8.0-147-generic, MemTotal: 14309832 kB, rustc 1.100.0 (0ef1bc386 2026-11-09), CLK_TCK=100.
**Makine paylaşımlı ve yüklü** (başlangıç yükü ve satır başına `/proc/loadavg` aşağıda): **gecikmeler ÜST SINIRDIR**, boyutlar ve sayaçlar kesindir. Sayılar yuvarlanmadı/gizlenmedi; satırlar medyan [min, max] (n tekrar).
Gövde: `tests/data/bench_negatives_200k.txt` (kod-benzeri) metni, ~10 KB'lık user mesajları; sahte upstream gövdeyi 4096 B'lık `text_delta` event'lerine bölüp geri yollar (echo SSE; spike ile aynı yük şekli). Sıcak bağlantı, istek başına 200 ölçüm (+20 ısınma), 5 tekrar; doğrudan/maskesiz vekil/vekil istekleri sırası döndürülerek aynı döngüde (yük kayması tek moda yazılmasın).
Yük (betik sonu): 3.40 4.02 5.98 1/1593 621

## Bütçe tablosu (SPEC §7)

| Bütçe | Gate | Ölçülen | Karar | loadavg |
|---|---|---|---|---|
| Binary, stripped, glibc, opt-level 3 (ürün varsayılanı) | ≤ 5.0 MB | 2687576 B = 2.69 MB (2.56 MiB) | GEÇTİ | 3.40 4.02 5.98 6/1593 622 |
| Binary, stripped, glibc, opt-level z | ≤ 5.0 MB | 2156568 B = 2.16 MB (2.06 MiB) | GEÇTİ | 3.40 4.02 5.98 6/1593 622 |
| Binary, stripped, musl statik, opt-level 3 | ≤ 5.0 MB | 2814952 B = 2.81 MB (2.68 MiB) | GEÇTİ | 3.40 4.02 5.98 6/1593 622 |
| Binary, stripped, musl statik, opt-level z | ≤ 5.0 MB | 2290664 B = 2.29 MB (2.18 MiB) | GEÇTİ | 3.40 4.02 5.98 6/1593 622 |
| (bilgi) Binary, maskesiz vekil ölçüm ikilisi (opt 3, özellik `bench-passthrough`) | — | 2687640 B = 2.69 MB (2.56 MiB) | — | 3.40 4.02 5.98 6/1593 622 |
| RSS açılış (VmRSS) | ≤ 6 MiB | 3.63 MiB [min 3.53, max 3.73] (n=5) | GEÇTİ | 4.43 5.68 7.07 2/1542 401 |
| RSS ilk istek (10 KB) sonrası boşta (VmRSS) | ≤ 10 MiB | 3.98 MiB [min 3.95, max 4.04] (n=5) | GEÇTİ | 4.43 5.68 7.07 1/1541 401 |
| RSS 2 MB gövde tepesi (VmHWM) | ≤ 20 MiB | 6.00 MiB [min 5.88, max 6.12] (n=5) | GEÇTİ | 4.43 5.68 7.07 1/1541 401 |
| RSS 100 × 2 MB sonrası HWM (VmHWM) | ≤ 16 MiB | 6.79 MiB [min 6.75, max 6.84] (n=5) | GEÇTİ | 4.43 5.68 7.07 1/1541 401 |
| (bilgi) 100 × 2 MB sonrası boşta (VmRSS) | — (idle ≤ 14 eski) | 6.79 MiB [min 6.75, max 6.84] (n=5) | GEÇTİ | 4.43 5.68 7.07 1/1541 401 |
| (bilgi) açılış tepe (VmHWM) | — | 3.63 MiB [min 3.53, max 3.73] (n=5) | GEÇTİ | 4.43 5.68 7.07 1/1541 401 |
| Boşta 60 sn CPU tick Δ, taze (istek yok) (CLK_TCK=100) | 0 ms CPU | 0.00 tick [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.41 4.85 6.69 1/1568 445 |
| Boşta 60 sn context switch Δ (gönüllü), taze (istek yok) | 0 wakeup | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.41 4.85 6.69 1/1568 445 |
| Boşta 60 sn context switch Δ (zorunlu), taze (istek yok) | (bilgi) | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.41 4.85 6.69 2/1568 445 |
| Thread sayısı, taze (istek yok) | (bilgi; hedef 1) | 1.00 adet [min 1.00, max 1.00] (n=5) | GEÇTİ | 2.41 4.85 6.69 2/1568 445 |
| Boşta 60 sn CPU tick Δ, sıcak (1 istek sonrası, havuzda bağlantı) (CLK_TCK=100) | 0 ms CPU | 0.00 tick [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.41 4.85 6.69 2/1568 445 |
| Boşta 60 sn context switch Δ (gönüllü), sıcak (1 istek sonrası, havuzda bağlantı) | 0 wakeup | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.41 4.85 6.69 2/1568 445 |
| Boşta 60 sn context switch Δ (zorunlu), sıcak (1 istek sonrası, havuzda bağlantı) | (bilgi) | 0.00 adet [min 0.00, max 0.00] (n=5) | GEÇTİ | 2.41 4.85 6.69 2/1568 445 |
| Thread sayısı, sıcak (1 istek sonrası, havuzda bağlantı) | (bilgi; hedef 1) | 1.00 adet [min 1.00, max 1.00] (n=5) | GEÇTİ | 2.41 4.85 6.69 2/1568 445 |
| Eklenen gecikme Δp50 (proxy − doğrudan), 10 KB (10352 B gövde) | ≤ 0.4 ms | 0.42 ms [min 0.37, max 0.63] (n=5) | KALDI | 2.05 3.83 6.04 4/1564 509 |
| Eklenen gecikme Δp99, 10 KB (10352 B gövde) | ≤ 1 ms | 1.38 ms [min 0.90, max 1.98] (n=5) | KALDI | 2.05 3.83 6.04 4/1564 509 |
| TTFT eki Δp50, 10 KB (10352 B gövde) | ≤ 0.4 ms | 0.32 ms [min 0.28, max 0.50] (n=5) | GEÇTİ | 2.05 3.83 6.04 4/1564 509 |
| TTFT eki Δp99, 10 KB (10352 B gövde) | ≤ 1 ms | 1.75 ms [min 0.75, max 3.32] (n=5) | KALDI | 2.05 3.83 6.04 4/1564 509 |
| (bilgi) doğrudan p50, 10 KB (10352 B gövde) | — | 0.32 ms [min 0.29, max 0.47] (n=5) | GEÇTİ | 2.05 3.83 6.04 4/1564 509 |
| (bilgi) oran p50(proxy)/p50(maskesiz vekil), 10 KB (10352 B gövde) | — (kapı yalnız 200 KB/2 MB) | 1.15 × [min 1.11, max 1.21] (n=5) | GEÇTİ | 2.05 3.83 6.04 4/1564 509 |
| (bilgi) maskesiz vekil Δp50 (mimari yük), 10 KB (10352 B gövde) | — | 0.33 ms [min 0.26, max 0.45] (n=5) | GEÇTİ | 2.05 3.83 6.04 5/1564 509 |
| (bilgi) maskesiz vekil Δp99 (mimari yük), 10 KB (10352 B gövde) | — | 1.44 ms [min 0.87, max 4.32] (n=5) | GEÇTİ | 2.05 3.83 6.04 5/1564 509 |
| Eklenen gecikme Δp50 (proxy − doğrudan), 200 KB (209889 B gövde) | ≤ 4 ms | 3.04 ms [min 2.69, max 3.28] (n=5) | GEÇTİ | 2.05 3.83 6.04 5/1564 509 |
| Eklenen gecikme Δp99, 200 KB (209889 B gövde) | ≤ 14 ms | 6.24 ms [min 3.05, max 20.20] (n=5) | GEÇTİ | 2.05 3.83 6.04 5/1564 509 |
| (bilgi) TTFT eki Δp50, 200 KB (209889 B gövde) | — | 2.12 ms [min 1.71, max 2.26] (n=5) | GEÇTİ | 2.05 3.83 6.04 5/1564 509 |
| (bilgi) TTFT eki Δp99, 200 KB (209889 B gövde) | — | 5.09 ms [min 2.78, max 15.27] (n=5) | GEÇTİ | 2.05 3.83 6.04 5/1564 509 |
| (bilgi) doğrudan p50, 200 KB (209889 B gövde) | — | 2.79 ms [min 2.41, max 3.07] (n=5) | GEÇTİ | 2.05 3.83 6.04 5/1564 509 |
| Oran p50(proxy)/p50(maskesiz vekil), 200 KB (209889 B gövde) | ≤ 1.75 | 1.44 × [min 1.31, max 1.45] (n=5) | GEÇTİ | 2.05 3.83 6.04 5/1564 509 |
| (bilgi) maskesiz vekil Δp50 (mimari yük), 200 KB (209889 B gövde) | — | 1.32 ms [min 1.15, max 1.47] (n=5) | GEÇTİ | 2.05 3.83 6.04 5/1564 509 |
| (bilgi) maskesiz vekil Δp99 (mimari yük), 200 KB (209889 B gövde) | — | 4.52 ms [min 1.50, max 27.67] (n=5) | GEÇTİ | 2.05 3.83 6.04 5/1564 509 |
| Eklenen gecikme Δp50 (proxy − doğrudan), 2 MB (2148201 B gövde) | ≤ 40 ms | 21.13 ms [min 20.22, max 23.63] (n=5) | GEÇTİ | 2.05 3.83 6.04 4/1564 509 |
| Eklenen gecikme Δp99, 2 MB (2148201 B gövde) | ≤ 85 ms | 33.90 ms [min 32.19, max 84.03] (n=5) | GEÇTİ | 2.05 3.83 6.04 4/1564 509 |
| (bilgi) TTFT eki Δp50, 2 MB (2148201 B gövde) | — | 14.27 ms [min 13.62, max 15.67] (n=5) | GEÇTİ | 2.05 3.83 6.04 3/1564 509 |
| (bilgi) TTFT eki Δp99, 2 MB (2148201 B gövde) | — | 32.42 ms [min 27.41, max 72.94] (n=5) | GEÇTİ | 2.05 3.83 6.04 3/1564 509 |
| (bilgi) doğrudan p50, 2 MB (2148201 B gövde) | — | 22.26 ms [min 20.98, max 31.10] (n=5) | GEÇTİ | 2.05 3.83 6.04 3/1564 509 |
| Oran p50(proxy)/p50(maskesiz vekil), 2 MB (2148201 B gövde) | ≤ 2.25 | 1.51 × [min 1.41, max 1.55] (n=5) | GEÇTİ | 2.05 3.83 6.04 3/1564 509 |
| (bilgi) maskesiz vekil Δp50 (mimari yük), 2 MB (2148201 B gövde) | — | 6.23 ms [min 5.88, max 7.95] (n=5) | GEÇTİ | 2.05 3.83 6.04 3/1564 509 |
| (bilgi) maskesiz vekil Δp99 (mimari yük), 2 MB (2148201 B gövde) | — | 18.59 ms [min -13.81, max 89.80] (n=5) | GEÇTİ | 2.05 3.83 6.04 3/1564 509 |

### Tarama hızı (süreç-içi, `cargo test --release --test bench -- --ignored`, 5 çalıştırma; her çalıştırma 300 örnek medyanı)

| Girdi | Gate (ms/100 KB) | Ölçülen: soğuk vault medyan-of-5 [min, max] / sıcak vault medyan-of-5 | Karar (soğuk vault, tutucu) | loadavg |
|---|---|---|---|---|
|  kod-benzeri (gen.py negatives) , 211274 B  | ≤ 0.85 | soğuk 0.429 [0.427, 0.478] / sıcak 0.435 (n=5) | GEÇTİ | 3.40 4.02 5.98 6/1593 622 |
|  isabet-yogun (Rust uretimi) , 209313 B  | ≤ 2.5 | soğuk 2.797 [2.761, 3.602] / sıcak 2.407 (n=5) | KALDI | 3.40 4.02 5.98 6/1593 622 |
|  corpus metni (gen.py corpus) , 219451 B  | ≤ 2.5 | soğuk 1.203 [1.148, 1.227] / sıcak 1.096 (n=5) | GEÇTİ | 3.40 4.02 5.98 6/1593 622 |

### opt-level z ile gecikme (200 KB; maskesiz vekil ikilisi yok → oran satırı yok)

| Metrik | Gate | Ölçülen | Karar | loadavg |
|---|---|---|---|---|
| [opt-z] Eklenen gecikme Δp50 (proxy − doğrudan), 200 KB (209889 B gövde) | ≤ 4 ms | 4.34 ms [min 3.90, max 5.17] (n=5) | KALDI | 4.87 4.31 6.15 29/1606 547 |
| [opt-z] Eklenen gecikme Δp99, 200 KB (209889 B gövde) | ≤ 14 ms | 12.95 ms [min 5.02, max 20.45] (n=5) | GEÇTİ | 4.87 4.31 6.15 23/1606 547 |
| [opt-z] (bilgi) TTFT eki Δp50, 200 KB (209889 B gövde) | — | 2.61 ms [min 2.08, max 3.45] (n=5) | GEÇTİ | 4.87 4.31 6.15 22/1606 547 |
| [opt-z] (bilgi) TTFT eki Δp99, 200 KB (209889 B gövde) | — | 12.85 ms [min -0.63, max 19.07] (n=5) | GEÇTİ | 4.87 4.31 6.15 22/1606 547 |
| [opt-z] (bilgi) doğrudan p50, 200 KB (209889 B gövde) | — | 3.67 ms [min 2.68, max 4.27] (n=5) | GEÇTİ | 4.87 4.31 6.15 22/1606 547 |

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
RAW rss rep=0 open=3.69 open_hwm=3.69 after1_10KB=3.95 hwm=3.95 after1x2MB=4.57 hwm=6.00 after100x2MB=6.75 hwm=6.75 bodyKB=2097 load=3.33 5.67 7.13 6/1547 389
RAW rss rep=1 open=3.73 open_hwm=3.73 after1_10KB=4.00 hwm=4.00 after1x2MB=4.64 hwm=6.00 after100x2MB=6.80 hwm=6.80 bodyKB=2097 load=3.61 5.65 7.11 16/1618 392
RAW rss rep=2 open=3.59 open_hwm=3.59 after1_10KB=3.98 hwm=3.98 after1x2MB=4.61 hwm=5.88 after100x2MB=6.78 hwm=6.78 bodyKB=2097 load=4.88 5.83 7.15 2/1632 395
RAW rss rep=3 open=3.53 open_hwm=3.53 after1_10KB=4.04 hwm=4.04 after1x2MB=4.66 hwm=6.12 after100x2MB=6.84 hwm=6.84 bodyKB=2097 load=4.95 5.82 7.13 1/1646 398
RAW rss rep=4 open=3.63 open_hwm=3.63 after1_10KB=3.95 hwm=3.95 after1x2MB=4.56 hwm=6.00 after100x2MB=6.79 hwm=6.79 bodyKB=2097 load=4.43 5.68 7.07 1/1543 401
RAW idle inst=0 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=4.07 5.58 7.03 4/1579 445 load1=2.41 4.85 6.69 1/1568 445
RAW idle inst=1 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=4.07 5.58 7.03 4/1579 445 load1=2.41 4.85 6.69 1/1568 445
RAW idle inst=2 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=4.07 5.58 7.03 4/1579 445 load1=2.41 4.85 6.69 1/1568 445
RAW idle inst=3 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=4.07 5.58 7.03 4/1579 445 load1=2.41 4.85 6.69 1/1568 445
RAW idle inst=4 warm=0 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=4.07 5.58 7.03 4/1579 445 load1=2.41 4.85 6.69 1/1568 445
RAW idle inst=5 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=4.07 5.58 7.03 4/1579 445 load1=2.41 4.85 6.69 1/1568 445
RAW idle inst=6 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=4.07 5.58 7.03 4/1579 445 load1=2.41 4.85 6.69 2/1568 445
RAW idle inst=7 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=4.07 5.58 7.03 4/1579 445 load1=2.41 4.85 6.69 1/1568 445
RAW idle inst=8 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=4.07 5.58 7.03 4/1579 445 load1=2.41 4.85 6.69 1/1568 445
RAW idle inst=9 warm=1 window_s=60 ticks_delta=0 vol_ctxt_delta=0 nonvol_ctxt_delta=0 threads=1 load0=4.07 5.58 7.03 4/1579 445 load1=2.41 4.85 6.69 1/1568 445
RAW lat rep=0 size=10352 direct_p50=0.470 direct_p99=10.062 proxy_p50=1.104 proxy_p99=11.990 ttft_direct_p50=0.373 ttft_proxy_p50=0.878 pass_p50=0.915 pass_p99=10.932 ratio=1.206 load=2.30 4.79 6.65 1/1560 471
RAW lat rep=0 size=209889 direct_p50=3.074 direct_p99=9.272 proxy_p50=5.926 proxy_p99=15.511 ttft_direct_p50=1.734 ttft_proxy_p50=3.858 pass_p50=4.540 pass_p99=10.773 ratio=1.305 load=2.30 4.79 6.65 4/1583 472
RAW lat rep=0 size=2148201 direct_p50=31.103 direct_p99=75.123 proxy_p50=52.229 proxy_p99=109.024 ttft_direct_p50=21.466 ttft_proxy_p50=35.740 pass_p50=36.984 pass_p99=61.317 ratio=1.412 load=3.02 4.70 6.56 2/1568 473
RAW lat rep=1 size=10352 direct_p50=0.292 direct_p99=1.024 proxy_p50=0.664 proxy_p99=2.409 ttft_direct_p50=0.175 ttft_proxy_p50=0.453 pass_p50=0.552 pass_p99=2.184 ratio=1.203 load=3.02 4.70 6.56 2/1570 480
RAW lat rep=1 size=209889 direct_p50=2.410 direct_p99=5.244 proxy_p50=5.097 proxy_p99=9.329 ttft_direct_p50=1.232 ttft_proxy_p50=2.938 pass_p50=3.562 pass_p99=7.680 ratio=1.431 load=2.86 4.64 6.53 2/1571 481
RAW lat rep=1 size=2148201 direct_p50=20.979 direct_p99=33.894 proxy_p50=41.198 proxy_p99=67.423 ttft_direct_p50=11.055 ttft_proxy_p50=24.674 pass_p50=27.204 pass_p99=39.771 ratio=1.514 load=2.76 4.50 6.45 1/1562 482
RAW lat rep=2 size=10352 direct_p50=0.328 direct_p99=3.113 proxy_p50=0.751 proxy_p99=4.059 ttft_direct_p50=0.214 ttft_proxy_p50=0.531 pass_p50=0.656 pass_p99=7.435 ratio=1.144 load=2.76 4.50 6.45 1/1564 489
RAW lat rep=2 size=209889 direct_p50=2.819 direct_p99=10.717 proxy_p50=5.994 proxy_p99=13.767 ttft_direct_p50=1.432 ttft_proxy_p50=3.688 pass_p50=4.137 pass_p99=17.118 ratio=1.449 load=2.62 4.44 6.42 1/1564 490
RAW lat rep=2 size=2148201 direct_p50=22.038 direct_p99=67.442 proxy_p50=42.641 proxy_p99=99.634 ttft_direct_p50=11.417 ttft_proxy_p50=25.978 pass_p50=28.066 pass_p99=86.037 ratio=1.519 load=2.48 4.26 6.30 3/1564 491
RAW lat rep=3 size=10352 direct_p50=0.322 direct_p99=2.251 proxy_p50=0.690 proxy_p99=3.153 ttft_direct_p50=0.205 ttft_proxy_p50=0.501 pass_p50=0.599 pass_p99=3.690 ratio=1.152 load=2.48 4.26 6.30 1/1566 498
RAW lat rep=3 size=209889 direct_p50=2.708 direct_p99=7.286 proxy_p50=5.753 proxy_p99=15.865 ttft_direct_p50=1.391 ttft_proxy_p50=3.380 pass_p50=3.959 pass_p99=11.808 ratio=1.453 load=2.48 4.26 6.30 1/1566 499
RAW lat rep=3 size=2148201 direct_p50=22.701 direct_p99=44.540 proxy_p50=46.333 proxy_p99=96.555 ttft_direct_p50=12.184 ttft_proxy_p50=27.851 pass_p50=30.652 pass_p99=134.344 ratio=1.512 load=2.09 4.03 6.17 1/1564 500
RAW lat rep=4 size=10352 direct_p50=0.297 direct_p99=0.933 proxy_p50=0.717 proxy_p99=2.908 ttft_direct_p50=0.190 ttft_proxy_p50=0.538 pass_p50=0.646 pass_p99=3.421 ratio=1.110 load=2.09 4.03 6.17 1/1566 507
RAW lat rep=4 size=209889 direct_p50=2.791 direct_p99=10.731 proxy_p50=6.066 proxy_p99=30.928 ttft_direct_p50=1.347 ttft_proxy_p50=3.532 pass_p50=4.212 pass_p99=38.396 ratio=1.440 load=2.08 3.99 6.15 1/1567 508
RAW lat rep=4 size=2148201 direct_p50=22.258 direct_p99=66.037 proxy_p50=44.392 proxy_p99=150.062 ttft_direct_p50=11.857 ttft_proxy_p50=25.956 pass_p50=28.702 pass_p99=112.120 ratio=1.547 load=2.05 3.83 6.04 1/1566 509
RAW latZ rep=0 size=209889 direct_p50=3.673 direct_p99=16.719 proxy_p50=7.572 proxy_p99=29.667 ttft_direct_p50=2.450 ttft_proxy_p50=4.857 load=2.04 3.80 6.02 2/1572 531
RAW latZ rep=1 size=209889 direct_p50=2.721 direct_p99=17.307 proxy_p50=7.580 proxy_p99=37.760 ttft_direct_p50=1.428 ttft_proxy_p50=4.786 load=2.28 3.82 6.01 4/1572 535
RAW latZ rep=2 size=209889 direct_p50=3.941 direct_p99=21.490 proxy_p50=8.159 proxy_p99=34.300 ttft_direct_p50=2.485 ttft_proxy_p50=5.099 load=2.28 3.82 6.01 1/1576 539
RAW latZ rep=3 size=209889 direct_p50=2.676 direct_p99=10.512 proxy_p50=7.843 proxy_p99=28.246 ttft_direct_p50=1.408 ttft_proxy_p50=4.863 load=2.34 3.81 5.99 2/1589 543
RAW latZ rep=4 size=209889 direct_p50=4.269 direct_p99=24.311 proxy_p50=8.612 proxy_p99=29.329 ttft_direct_p50=2.360 ttft_proxy_p50=4.444 load=4.87 4.31 6.15 27/1607 547
```
