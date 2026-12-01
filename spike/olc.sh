#!/bin/bash
# Ölçüm betiği. Host'ta: ./olc.sh [all|measure|report]  (kendini Docker içinde yeniden başlatır).
# Docker içinde /w = spike/. Portlar 18080-18099. Ham çıktılar out/, özet SONUC.md.
set -eo pipefail
if [ "$1" != --inner ]; then
  S="$(cd "$(dirname "$0")" && pwd)"
  "$S/../tools/gen_data.sh"   # data/corpus2000.bin izlenmez; yoksa uretir
  exec docker run --rm -v "$S":/w -w /w -v spike-cargo-cache:/usr/local/cargo/registry rust:1-slim-bookworm bash /w/olc.sh --inner "${1:-all}"
fi
PHASE=${2:-all}
cd /w; mkdir -p out
UP=18080; PX=18081
export CARGO_TERM_COLOR=never
bin() { echo "/w/target/$1-$2/release/spike"; }   # $1=z|3 $2=tls|notls

waitport() { for _ in $(seq 200); do grep -qi "0100007F:$(printf %04X "$1") .* 0A " /proc/net/tcp && return 0; sleep 0.05; done; echo "port $1 açılmadı"; return 1; }
stop() { kill "$1" 2>/dev/null || true; wait "$1" 2>/dev/null || true; }
rss() { awk '/^VmRSS/{r=$2}/^VmHWM/{h=$2}END{print r, h}' /proc/"$1"/status; }   # kB
ctxt() { cat /proc/"$1"/task/*/status | awk '/^voluntary_ctxt/{v+=$2}/^nonvoluntary_ctxt/{n+=$2}END{print v, n}'; }
ticks() { awk '{print $14+$15}' /proc/"$1"/stat; }

measure() {
  { echo "nproc: $(nproc)"; echo "cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2)"; echo "kernel: $(uname -r)"
    echo "mem: $(grep MemTotal /proc/meminfo)"; echo "CLK_TCK: $(getconf CLK_TCK)"; rustc -V; cargo -V; } > out/env.txt

  # ---- testler + bağımlılıklar
  cargo test --release 2>&1 | grep -E '^(test |running)|test result' > out/test.txt
  { echo '$ cargo tree --depth 1 -e normal,build --prefix none'; cargo tree --depth 1 -e normal,build --prefix none
    echo; echo '$ cargo tree --depth 1 -e normal,build --prefix none --no-default-features'; cargo tree --depth 1 -e normal,build --prefix none --no-default-features
    echo; echo "direkt (tls): $(cargo tree --depth 1 -e normal,build --prefix none | tail -n +2 | sort -u | wc -l)"
    echo "direkt (tls'siz): $(cargo tree --depth 1 -e normal,build --prefix none --no-default-features | tail -n +2 | sort -u | wc -l)"
    echo "toplam benzersiz crate, cargo tree (tls, normal+build): $(cargo tree -e normal,build --prefix none | sort -u | wc -l) (kök dahil)"
    echo "toplam benzersiz crate, cargo tree (tls'siz): $(cargo tree -e normal,build --prefix none --no-default-features | sort -u | wc -l) (kök dahil)"
    echo "Cargo.lock [[package]] sayısı: $(grep -c '^name = ' Cargo.lock) (kök dahil; tüm platformlar)"
    echo; echo '$ cargo tree -e all --prefix none | grep -E <yasak listesi>'
    cargo tree -e all --prefix none | grep -E '^(regex|regex-[a-z-]+|serde|serde_json|toml|clap|h2|openssl|openssl-sys|native-tls|tracing|log|reqwest|axum|tower|chrono|anyhow|phf|zstd|flate2) v' || echo "(eşleşme yok)"
    echo '$ grep -E "^name = (yasak)" Cargo.lock'
    grep -E '^name = "(regex|regex-[a-z-]+|serde|serde_json|toml|clap|h2|openssl|openssl-sys|native-tls|tracing|log|reqwest|axum|tower|chrono|anyhow|phf)"' Cargo.lock || echo "(eşleşme yok)"
  } > out/deps.txt 2>&1

  # ---- M1: build'ler (glibc)
  : > out/sizes.txt
  for opt in z 3; do for f in tls notls; do
    flags=(); [ $f = notls ] && flags=(--no-default-features)
    CARGO_TARGET_DIR=/w/target/$opt-$f CARGO_PROFILE_RELEASE_OPT_LEVEL=$opt cargo build --release "${flags[@]}" 2>&1 | tail -1
    echo "SIZE variant=glibc-opt$opt-$f bytes=$(stat -c %s "$(bin $opt $f)")" >> out/sizes.txt
    ls -l "$(bin $opt $f)" | sed 's|/w/||' >> out/sizes.txt
  done; done
  # ---- M1: musl (statik)
  set +e
  { rustup target add x86_64-unknown-linux-musl && apt-get update -qq && apt-get install -y -qq musl-tools; } > out/musl-setup.txt 2>&1
  if [ $? -ne 0 ]; then echo "MUSL ÖLÇÜLEMEDİ: kurulum hatası: $(tail -1 out/musl-setup.txt)" >> out/sizes.txt
  else for opt in z 3; do for f in tls notls; do
    flags=(); [ $f = notls ] && flags=(--no-default-features)
    CC_x86_64_unknown_linux_musl=musl-gcc CARGO_TARGET_DIR=/w/target/$opt-$f-musl CARGO_PROFILE_RELEASE_OPT_LEVEL=$opt cargo build --release --target x86_64-unknown-linux-musl "${flags[@]}" > out/musl-build-$opt-$f.txt 2>&1
    rc=$?; M=/w/target/$opt-$f-musl/x86_64-unknown-linux-musl/release/spike
    if [ $rc -eq 0 ] && [ -f $M ]; then echo "SIZE variant=musl-opt$opt-$f bytes=$(stat -c %s $M)" >> out/sizes.txt; ls -l $M | sed 's|/w/||' >> out/sizes.txt
    else echo "MUSL-opt$opt-$f ÖLÇÜLEMEDİ: $(grep -m1 -E '^error' out/musl-build-$opt-$f.txt)" >> out/sizes.txt; fi
  done; done; fi
  set -e

  # ---- M4/M5: süreç-içi tarama
  for opt in z 3; do B=$(bin $opt tls)
    { for f in data/neg200k.txt data/corpus2000.bin data/neg2m.txt; do echo "\$ spike --bench-scan $f 200"; $B --bench-scan $f 200; done; } > out/scan-$opt.txt
    { echo "\$ MALLOC_TRIM_THRESHOLD_=1073741824 MALLOC_MMAP_THRESHOLD_=1073741824 spike --bench-scan data/neg2m.txt 200"; MALLOC_TRIM_THRESHOLD_=1073741824 MALLOC_MMAP_THRESHOLD_=1073741824 $B --bench-scan data/neg2m.txt 200; } > out/scan-malloc-$opt.txt
    { echo "\$ spike --bench-vault data/neg200k.txt 200"; $B --bench-vault data/neg200k.txt 200; } > out/vault-$opt.txt
  done

  # ---- M2, M3, M6, M7 (her iki opt-level, TLS'li glibc)
  for opt in z 3; do B=$(bin $opt tls); L=$opt
    $B --fake-upstream $UP & FU=$!; waitport $UP
    : > out/m2-$L.txt; : > out/m7-$L.txt; : > out/lat-$L.txt; : > out/m3-$L.txt
    for r in 1 2 3 4 5; do   # M2
      $B --proxy $PX $UP & P=$!; waitport $PX; sleep 5
      read -r a1 a2 <<<"$(rss $P)"
      $B --bench-client $PX 10240 1 0 data/neg200k.txt >/dev/null; sleep 1; read -r b1 b2 <<<"$(rss $P)"
      $B --bench-client $PX 10240 99 0 data/neg200k.txt >/dev/null; sleep 1; read -r c1 c2 <<<"$(rss $P)"
      echo "M2 bin=$L rep=$r open_rss_kB=$a1 open_hwm_kB=$a2 after1_rss_kB=$b1 after1_hwm_kB=$b2 after100x10KB_rss_kB=$c1 after100x10KB_hwm_kB=$c2" >> out/m2-$L.txt
      stop $P
    done
    for r in 1 2 3 4 5; do   # M7
      $B --proxy $PX $UP & P=$!; waitport $PX; sleep 1
      $B --bench-client $PX 2097152 1 0 data/neg2m.txt >/dev/null; sleep 1; read -r a1 a2 <<<"$(rss $P)"
      $B --bench-client $PX 2097152 99 0 data/neg2m.txt >/dev/null; sleep 2; read -r b1 b2 <<<"$(rss $P)"
      echo "M7 bin=$L rep=$r after1x2MB_rss_kB=$a1 after1x2MB_hwm_kB=$a2 after100x2MB_idle_rss_kB=$b1 after100x2MB_hwm_kB=$b2" >> out/m7-$L.txt
      stop $P
    done
    PS=(); for i in 0 1 2 3 4; do $B --proxy $((18082+i)) $UP & PS+=($!); done   # M3: 5 örnek paralel
    for i in 0 1 2 3 4; do waitport $((18082+i)); $B --bench-client $((18082+i)) 1024 1 0 data/neg200k.txt >/dev/null; done
    sleep 5
    for i in 0 1 2 3 4; do T0[$i]=$(ticks ${PS[$i]}); C0[$i]=$(ctxt ${PS[$i]}); done
    sleep 30
    for i in 0 1 2 3 4; do p=${PS[$i]}; T1=$(ticks $p); read -r v1 n1 <<<"$(ctxt $p)"; read -r v0 n0 <<<"${C0[$i]}"
      echo "M3 bin=$L rep=$((i+1)) window_s=30 threads=$(ls /proc/$p/task | wc -l) cpu_ticks_delta=$((T1-T0[i])) ctxt_voluntary_delta=$((v1-v0)) ctxt_nonvoluntary_delta=$((n1-n0))" >> out/m3-$L.txt
      stop $p; done
    $B --proxy $PX $UP & PXP=$!; waitport $PX   # M6: sıcak bağlantı, aynı vekil süreci
    $B --proxy 18090 $UP passthrough & PTP=$!; waitport 18090   # tanı: maskesiz vekil (mimari yükü)
    for s in 10240 204800 2097152; do for r in 1 2 3 4 5; do
      for mode in direct pass proxy; do p=$UP; [ $mode = proxy ] && p=$PX; [ $mode = pass ] && p=18090
        echo "LATRAW bin=$L mode=$mode rep=$r $($B --bench-client $p $s 200 20 data/neg2m.txt)" >> out/lat-$L.txt
      done; done; done
    for r in 1 2 3 4 5; do for mode in direct proxy; do p=$UP; [ $mode = proxy ] && p=$PX
      echo "LATRAW bin=$L mode=$mode rep=$r corpus $($B --bench-client $p 200000 200 20 data/corpus2000.bin)" >> out/lat-$L.txt
    done; done
    stop $PXP; stop $PTP; stop $FU
  done
}

# ---------------- rapor
mmm() { sort -g | awk '{a[NR]=$1}END{m=(NR%2)?a[(NR+1)/2]:(a[NR/2]+a[NR/2+1])/2; printf "%.6g [%.6g, %.6g]", m, a[1], a[NR]}'; }
med() { mmm | awk '{print $1}'; }
le() { awk -v v="$1" -v l="$2" 'BEGIN{print (v+0<=l+0)?"GEÇTİ":"KALDI"}'; }
ge() { awk -v v="$1" -v l="$2" 'BEGIN{print (v+0>=l+0)?"GEÇTİ":"KALDI"}'; }
kv() { sed -E "s/.* $2=([0-9.]+).*/\1/" <<<"$1"; }                      # satırdan anahtar
col() { grep -h "^M$1 bin=$2 " out/m$1-$2.txt | sed -E "s/.* $3=([0-9.]+).*/\1/"; }   # M2/M3/M7 sütunu
mb() { awk -v k="$1" 'BEGIN{printf "%.2f", k/1024}'; }
res() { grep -h "input=$2 op=$3 " out/$1.txt | sed -E "s/.* $4=([0-9.]+).*/\1/"; }
lat() { grep -h "LATRAW bin=$1 mode=$2 rep=[0-9]* $5LAT size=$3 " out/lat-$1.txt | sed -E "s/.* $4=([0-9.]+).*/\1/"; }
dlat() { paste -d" " <(lat "$1" ${FROM:-direct} "$2" "$3" "$4" "$5") <(lat "$1" ${TO:-proxy} "$2" "$3" "$4" "$5") | awk '{print $2-$1}'; }

report() {
  local O=3 R=out/rows.md; : > $R
  row() { echo "| $1 | $2 | $3 | $4 |" >> $R; }
  local MIB=5000000
  for L in glibc-opt3-tls glibc-opt3-notls glibc-optz-tls glibc-optz-notls musl-opt3-tls musl-opt3-notls musl-optz-tls musl-optz-notls; do
    b=$(grep -h "^SIZE variant=$L " out/sizes.txt | sed -E 's/.*bytes=//')
    if [ -n "$b" ]; then row "M1 binary $L (≤ 5.0 MB = 5 000 000 B)" "$b B ($(awk -v b=$b 'BEGIN{printf "%.2f MB", b/1e6}'))" "$(le $b $MIB)" "tek ölçüm (build deterministik; tekrar anlamsız)"
    else row "M1 binary $L" "ÖLÇÜLEMEDİ" "—" "$(grep -h "^MUSL-${L#musl-}\|^MUSL " out/sizes.txt | head -1)"; fi
  done
  local m2o m2a m2b m2c m7a m7b
  for L in 3 z; do
    row "M2 RSS açılış, opt$L (≤ 6 MiB)" "$(col 2 $L open_rss_kB | mmm) kB; HWM $(col 2 $L open_hwm_kB | mmm) kB" "$(le "$(mb "$(col 2 $L open_rss_kB | med)")" 6)" "5 sn bekleme, istek yok; med [min, max]"
    row "M2 RSS ilk request sonrası idle, opt$L (≤ 10 MiB)" "$(col 2 $L after1_rss_kB | mmm) kB" "$(le "$(mb "$(col 2 $L after1_rss_kB | med)")" 10)" "10 KB gövde, 1 sn sonra"
    row "M2 RSS 100×10KB sonrası, opt$L" "$(col 2 $L after100x10KB_rss_kB | mmm) kB; HWM $(col 2 $L after100x10KB_hwm_kB | mmm) kB" "(bütçe yok)" ""
    row "M7 RSS 2 MB gövde tepesi (VmHWM), opt$L (≤ 20 MiB)" "$(col 7 $L after1x2MB_hwm_kB | mmm) kB" "$(le "$(mb "$(col 7 $L after1x2MB_hwm_kB | med)")" 20)" "1 istek sonrası; tüm 100 istek sonrası HWM: $(col 7 $L after100x2MB_hwm_kB | mmm) kB"
    row "M7 RSS 100×2MB sonrası idle, opt$L (≤ 14 MiB)" "$(col 7 $L after100x2MB_idle_rss_kB | mmm) kB" "$(le "$(mb "$(col 7 $L after100x2MB_idle_rss_kB | med)")" 14)" ""
    row "M3 idle 30 sn: CPU, opt$L (bütçe 0 ms / 60 sn)" "$(col 3 $L cpu_ticks_delta | mmm) tick (×10 ms)" "$(le "$(col 3 $L cpu_ticks_delta | med)" 0)" "pencere 30 sn (spec 60 sn); 10 ms çözünürlük"
    row "M3 idle 30 sn: uyanma vekili (ctxt switch), opt$L (bütçe 0)" "gönüllü $(col 3 $L ctxt_voluntary_delta | mmm), gönülsüz $(col 3 $L ctxt_nonvoluntary_delta | mmm)" "$(le "$(( $(col 3 $L ctxt_voluntary_delta | med | cut -d. -f1) + $(col 3 $L ctxt_nonvoluntary_delta | med | cut -d. -f1) ))" 0)" "tüm thread'ler toplamı; iş parçacığı sayısı: $(col 3 $L threads | mmm)"
  done
  for s in 10240:0.2:1 204800:2:5 2097152:22:35; do IFS=: read -r sz b50 b99 <<<"$s"
    for L in 3 z; do
      d50=$(dlat $L $sz p50_total_ms | med); d99=$(dlat $L $sz p99_total_ms | med)
      v=GEÇTİ; [ "$(le $d50 $b50)" = KALDI ] || [ "$(le $d99 $b99)" = KALDI ] && v=KALDI
      row "M6 eklenen gecikme p50 / p99, $sz B, opt$L (≤ $b50 / $b99 ms)" "Δp50 $(dlat $L $sz p50_total_ms | mmm) ms; Δp99 $(dlat $L $sz p99_total_ms | mmm) ms" "$v" "toplam süre farkı (proxy − doğrudan), 5 tekrar × 200 istek; mutlak: doğrudan p50 $(lat $L direct $sz p50_total_ms | med), proxy p50 $(lat $L proxy $sz p50_total_ms | med) ms"
    done
  done
  for L in 3 z; do
    row "M6 (isabet-yoğun gövde: corpus metni) 200 KB, opt$L (bütçe 2 / 5 ms)" "Δp50 $(dlat $L 200000 p50_total_ms "corpus " | mmm) ms; Δp99 $(dlat $L 200000 p99_total_ms "corpus " | mmm) ms" "(bilgi)" "gen.py corpus metinleri; echo == istek doğrulandı"
  done
  for L in 3 z; do
    f50=$(dlat $L 10240 p50_first_ms | med); f99=$(dlat $L 10240 p99_first_ms | med)
    v=GEÇTİ; [ "$(le $f50 0.1)" = KALDI ] || [ "$(le $f99 1)" = KALDI ] && v=KALDI
    row "M6 TTFT eki p50 / p99 (ilk gövde baytı), 10 KB, opt$L (≤ 0.1 / 1 ms)" "Δp50 $(dlat $L 10240 p50_first_ms | mmm) ms; Δp99 $(dlat $L 10240 p99_first_ms | mmm) ms" "$v" "spike'ta istek gövdesi tamamen tamponlanır; ilk bayt = istek maskeleme + upstream + ilk parça"
  done
  for L in 3 z; do
    row "M4 tarama ≤ 0.85 ms/100 KB (redact, soğuk vault), neg200k, opt$L" "$(res scan-$L data/neg200k.txt redact_cold_vault ms100KB_med) ms/100KB; $(res scan-$L data/neg200k.txt redact_cold_vault MBps_med) MB/s" "$(le "$(res scan-$L data/neg200k.txt redact_cold_vault ms100KB_med)" 0.85)" "walker yok; SPEC kapsamı geniş"
    row "M4 boş vault ≥ 150 MB/s (neg2m redact), opt$L" "$(res scan-$L data/neg2m.txt redact_cold_vault MBps_med) MB/s" "$(ge "$(res scan-$L data/neg2m.txt redact_cold_vault MBps_med)" 150)" ""
    row "M5 dolu vault (1024 değer, AC hazır) ≥ 110 MB/s, opt$L" "$(res vault-$L data/neg200k.txt redact_full_vault_prebuilt_ac MBps_med) MB/s = $(res vault-$L data/neg200k.txt redact_full_vault_prebuilt_ac ms100KB_med) ms/100KB" "$(ge "$(res vault-$L data/neg200k.txt redact_full_vault_prebuilt_ac MBps_med)" 110)" "spec'in 256+512×8 yerine 1024 değer (spec: cap 1024); AC yeniden kurulumu dahil: $(res vault-$L data/neg200k.txt redact_full_vault_rebuild_ac ms100KB_med) ms/100KB; yalnız kurulum $(grep -h ac_rebuild_only out/vault-$L.txt | sed -E 's/.*ms_per_rebuild=//') ms"
  done
  local dt dl; dt=$(grep -h '^direkt (tls)' out/deps.txt | sed 's/.*: //'); dl=$(grep -h 'Cargo.lock \[\[package' out/deps.txt | sed -E 's/.*: ([0-9]+) .*/\1/')
  for s in 204800 2097152; do
    row "M6 ayrıştırma ($s B, opt3, bilgi): mimari yükü = passthrough − doğrudan" "Δp50 $(FROM=direct TO=pass dlat 3 $s p50_total_ms | mmm) ms; Δp99 $(FROM=direct TO=pass dlat 3 $s p99_total_ms | mmm) ms" "(bilgi)" "maskesiz/restore'suz vekil: tamponlama + ekstra hop + hyper"
    row "M6 ayrıştırma ($s B, opt3, bilgi): maske+restore yükü = vekil − passthrough" "Δp50 $(FROM=pass TO=proxy dlat 3 $s p50_total_ms | mmm) ms; Δp99 $(FROM=pass TO=proxy dlat 3 $s p99_total_ms | mmm) ms" "(bilgi)" "redact + vault AC + restore"
  done
  row "M4 tanı: neg2m redact, glibc malloc eşikleri yükseltilmiş (opt3, bilgi)" "$(res scan-malloc-3 data/neg2m.txt redact_cold_vault MBps_med) MB/s (varsayılan malloc: $(res scan-3 data/neg2m.txt redact_cold_vault MBps_med) MB/s)" "(bilgi)" "MALLOC_TRIM_THRESHOLD_/MALLOC_MMAP_THRESHOLD_ = 1 GiB; fark = tahsis/sayfa-hatası payı"
  row "Doğrudan crate (≤ 14)" "$dt" "$(le $dt 14)" "çekirdek kilit listesinin ruzstd/flate2/zeroize/libc'si YOK (spike'ta kullanılmadı)"
  row "Toplam crate, Cargo.lock (≤ 70)" "$dl" "$(le $dl 70)" "ruzstd/flate2/zeroize/libc eklenince artar; lock tüm platformları sayar"
  row "Base64 atlama ≥ 1 GB/s; lineerlik; başlangıç; Detection verisi ≤ 40 KB" "ÖLÇÜLMEDİ" "—" "görev kapsamı dışı (walker yok)"

  for L in 3 z; do rb=$(grep -h ac_rebuild_only out/vault-$L.txt | sed -E 's/.*ms_per_rebuild=//')
    row "M5 vault/terms AC kurulumu (1024 değer) ≤ 5 ms (SPEC §7 'ilk request'te automaton'), opt$L" "$rb ms" "$(le $rb 5)" "spec'in 5 ms'i kendi vault boyutu için; burada cap'teki 1024 değer (aşağı sınır değil, üst sınır senaryosu)"
  done
  { echo "| opt | girdi | işlem | MB/s (medyan) | ms/100 KB (medyan) |"; echo "|---|---|---|---|---|"
    for L in 3 z; do for f in data/neg200k.txt data/corpus2000.bin data/neg2m.txt; do for op in scan_only redact_cold_vault; do
      echo "| $L | $f | $op | $(res scan-$L $f $op MBps_med) | $(res scan-$L $f $op ms100KB_med) |"; done; done
      for op in redact_empty_vault redact_full_vault_prebuilt_ac redact_full_vault_rebuild_ac; do echo "| $L | data/neg200k.txt (M5) | $op | $(res vault-$L data/neg200k.txt $op MBps_med) | $(res vault-$L data/neg200k.txt $op ms100KB_med) |"; done
    done; } > out/m4.md
  {
    echo "# SONUC — donanım bütçesi spike'ı (ürün değil)"
    echo
    echo "Bu dosya \`spike/olc.sh\` tarafından üretilir (ölçüm: \`./olc.sh measure\`, bu rapor: \`./olc.sh report\`). Sayıların hepsi \`spike/out/*.txt\` ham çıktısındandır. Tablo hücreleri: medyan [min, max], 5 tekrar. MB = 10^6 bayt, MiB = 2^20 bayt (RSS karşılaştırmaları MiB). Binary bütçesi 5.0 MB = 5 000 000 B alındı (muhafazakâr)."
    echo; echo "## Makine / araç"; echo '```'; cat out/env.txt; echo '```'
    echo; echo "## Bütçe tablosu (SPEC §7)"; echo
    echo "| Bütçe (SPEC §7) | Ölçülen | Karar | Not |"; echo "|---|---|---|---|"; cat $R
    echo; echo "## M4 / M5 özet"; echo; cat out/m4.md
    echo; echo "## Bağımlılıklar (\`cargo tree\`)"; echo '```'; cat out/deps.txt; echo '```'
    echo; echo "## Test (\`cargo test --release\`)"; echo '```'; cat out/test.txt; echo '```'
    echo; echo "## M1 binary boyutları"; echo '```'; cat out/sizes.txt; echo '```'
    echo; echo "## M2 / M7 RSS ham (kB)"; echo '```'; cat out/m2-3.txt out/m7-3.txt out/m2-z.txt out/m7-z.txt; echo '```'
    echo; echo "## M3 idle ham"; echo '```'; cat out/m3-3.txt out/m3-z.txt; echo '```'
    echo; echo "## M4 / M5 tarama ham (komut: \`spike --bench-scan|--bench-vault <girdi> 200\`; opt3 sonra optz)"; echo '```'; echo "# opt-level 3"; cat out/scan-3.txt out/vault-3.txt out/scan-malloc-3.txt; echo "# opt-level z"; cat out/scan-z.txt out/vault-z.txt out/scan-malloc-z.txt; echo '```'
    echo; echo "## M6 gecikme ham (komut: \`spike --bench-client <port> <boyut> 200 20 <dosya>\`; direct=sahte upstream, proxy=vekil)"; echo '```'; cat out/lat-3.txt out/lat-z.txt; echo '```'
    [ -f sonuc_elle.md ] && { echo; cat sonuc_elle.md; }
  } > SONUC.md
  echo "SONUC.md yazıldı ($(wc -l < SONUC.md) satır)"
}

case $PHASE in
  measure) measure ;;
  report) report ;;
  all) measure; report ;;
esac
echo "OLC: BİTTİ"
