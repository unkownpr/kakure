#!/bin/bash
# M1 olcum betigi (SPEC §7/§9). Host'ta: tools/olc_m1.sh  (kendini Docker icinde yeniden baslatir; konteyner adi kakure-m1b-olc).
# Cikti: docs/OLCUM-M1.md (bu betik uretir). Gercek urun ikilisi (spike degil): olc-3 (opt 3), olc-z (opt z), olc-3-pass (maskesiz vekil, --features bench-passthrough).
# Makine paylasimli ve yuklu: gecikmeler UST SINIRDIR; her satirin yaninda /proc/loadavg.
set -eo pipefail
if [ "$1" != --inner ]; then
  R="$(cd "$(dirname "$0")/.." && pwd)"
  "$R/tools/gen_data.sh"   # tests/data/bench_corpus_200k.txt izlenmez; yoksa uretir
  exec docker run --rm --name kakure-m1b-olc -v "$R":/w -w /w -v spike-cargo-cache:/usr/local/cargo/registry rust:1-slim-bookworm bash tools/olc_m1.sh --inner
fi
cd /w
OUT=docs/OLCUM-M1.md; RAW=/w/target/olc_m1_raw; rm -rf $RAW; mkdir -p $RAW; : > $RAW/all.txt
export CARGO_TERM_COLOR=never
T=/w/target
bld() { # dir opt extra...
  local d=$1 o=$2; shift 2
  CARGO_TARGET_DIR=$T/$d CARGO_PROFILE_RELEASE_OPT_LEVEL=$o cargo build --release "$@" 2>&1 | tail -n 1
}
echo "== derleme"
bld olc-3 3
bld olc-z z
bld olc-3-pass 3 --features bench-passthrough
B3=$T/olc-3/release/kakure; BZ=$T/olc-z/release/kakure; BP=$T/olc-3-pass/release/kakure
MUSL=ok
{ rustup target add x86_64-unknown-linux-musl && apt-get update -qq && apt-get install -y -qq musl-tools; } > $RAW/musl-setup.txt 2>&1 || MUSL="kurulum hatasi: $(tail -n 1 $RAW/musl-setup.txt)"
if [ "$MUSL" = ok ]; then
  for o in 3 z; do
    CC_x86_64_unknown_linux_musl=musl-gcc CARGO_TARGET_DIR=$T/olc-$o-musl CARGO_PROFILE_RELEASE_OPT_LEVEL=$o cargo build --release --target x86_64-unknown-linux-musl > $RAW/musl-$o.txt 2>&1 || MUSL="derleme hatasi (opt $o): $(grep -m1 -E '^error' $RAW/musl-$o.txt)"
  done
fi
echo "== test ikilileri"
cargo test --release --test e2e --test bench --no-run 2>&1 | tail -n 2

echo "== olcumler"
export KAKURE_BIN=$B3 KAKURE_BIN_PASS=$BP
for t in m1_rss m1_idle m1_latency; do
  echo "-- $t ($(cat /proc/loadavg))"
  timeout 3000 cargo test --release --test e2e -- --ignored --nocapture --test-threads=1 $t > $RAW/$t.out 2>&1 || echo "UYARI: $t cikis kodu $?"
  grep -E '(^|\.\.\. )(\||RAW)' $RAW/$t.out | sed 's/^test m1_[a-z]* \.\.\. //' >> $RAW/all.txt || true; grep -E 'panicked|test result' $RAW/$t.out || true
done
echo "-- opt-z gecikme (200 KB)"
KAKURE_BIN=$BZ M1_SIZES=204800 KAKURE_BIN_PASS= timeout 3000 cargo test --release --test e2e -- --ignored --nocapture --test-threads=1 m1_latency > $RAW/z.out 2>&1 || true
grep -E '(^|\.\.\. )(\||RAW)' $RAW/z.out | sed 's/^test m1_[a-z]* \.\.\. //' | sed 's/^| /| [opt-z] /; s/^RAW lat/RAW latZ/' > $RAW/z.txt || true
echo "-- tarama (5 tekrar)"
for i in 1 2 3 4 5; do cargo test --release --test bench -- --ignored --nocapture > $RAW/bench$i.out 2>&1 || true; grep -E '^\| (kod|isabet|corpus)' $RAW/bench$i.out >> $RAW/scan.txt || true; done
LOAD_END=$(cat /proc/loadavg)

echo "== rapor"
mmm() { sort -g | awk '{a[NR]=$1}END{m=(NR%2)?a[(NR+1)/2]:(a[NR/2]+a[NR/2+1])/2; printf "%.3f [min %.3f, max %.3f] (n=%d)", m, a[1], a[NR], NR}'; }
sz() { stat -c %s "$1"; }
mb() { awk -v b="$1" 'BEGIN{printf "%.2f MB (%.2f MiB)", b/1e6, b/1048576}'; }
verdict() { awk -v b="$1" 'BEGIN{print (b<=5000000)?"GEÇTİ":"KALDI"}'; }
L=$(cat /proc/loadavg)
{
echo "# OLCUM-M1 — kakure M1 ilk gerçek ölçüm tablosu"
echo
echo "Üretici: \`tools/olc_m1.sh\` (bu dosyayı betik yazar; elle düzenleme). Ürün ikilisi ölçüldü (\`spike/\` değil)."
echo "Makine: nproc=$(nproc), $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | sed 's/^ //'), çekirdek $(uname -r), $(grep MemTotal /proc/meminfo | tr -s ' '), $(rustc -V), CLK_TCK=$(getconf CLK_TCK)."
echo "**Makine paylaşımlı ve yüklü** (başlangıç yükü ve satır başına \`/proc/loadavg\` aşağıda): **gecikmeler ÜST SINIRDIR**, boyutlar ve sayaçlar kesindir. Sayılar yuvarlanmadı/gizlenmedi; satırlar medyan [min, max] (n tekrar)."
echo "Gövde: \`tests/data/bench_negatives_200k.txt\` (kod-benzeri) metni, ~10 KB'lık user mesajları; sahte upstream gövdeyi 4096 B'lık \`text_delta\` event'lerine bölüp geri yollar (echo SSE; spike ile aynı yük şekli). Sıcak bağlantı, istek başına 200 ölçüm (+20 ısınma), 5 tekrar; doğrudan/maskesiz vekil/vekil istekleri sırası döndürülerek aynı döngüde (yük kayması tek moda yazılmasın)."
echo "Yük (betik sonu): $LOAD_END"
echo
echo "## Bütçe tablosu (SPEC §7)"
echo
echo "| Bütçe | Gate | Ölçülen | Karar | loadavg |"
echo "|---|---|---|---|---|"
for v in "olc-3|glibc, opt-level 3 (ürün varsayılanı)|$B3" "olc-z|glibc, opt-level z|$BZ"; do
  IFS='|' read -r d n p <<<"$v"; s=$(sz $p)
  echo "| Binary, stripped, $n | ≤ 5.0 MB | $s B = $(mb $s) | $(verdict $s) | $L |"
done
if [ "$MUSL" = ok ]; then
  for o in 3 z; do p=$T/olc-$o-musl/x86_64-unknown-linux-musl/release/kakure; s=$(sz $p)
    echo "| Binary, stripped, musl statik, opt-level $o | ≤ 5.0 MB | $s B = $(mb $s) | $(verdict $s) | $L |"
  done
else echo "| Binary musl | ≤ 5.0 MB | ÖLÇÜLEMEDİ: $MUSL | — | $L |"; fi
s=$(sz $BP); echo "| (bilgi) Binary, maskesiz vekil ölçüm ikilisi (opt 3, özellik \`bench-passthrough\`) | — | $s B = $(mb $s) | — | $L |"
grep '^| ' $RAW/all.txt
echo
echo "### Tarama hızı (süreç-içi, \`cargo test --release --test bench -- --ignored\`, 5 çalıştırma; her çalıştırma 300 örnek medyanı)"
echo
echo "| Girdi | Gate | Ölçülen: soğuk vault ms/100 KB medyan-of-5 [min, max] / sıcak vault medyan-of-5 | Karar (soğuk vault, tutucu) | loadavg |"
echo "|---|---|---|---|---|"
for k in "kod-benzeri" "isabet-yogun" "corpus"; do
  grep "^| $k" $RAW/scan.txt | awk -F'|' -v k="$k" -v L="$L" '
    function num(s){ sub(/^ +/,"",s); split(s,a," "); return a[1]+0 }
    { w[NR]=num($5); c[NR]=num($6); g=$9; dense=(g ~ /us\/isabet/); gsub(/[^0-9.]/,"",g); name=$2; size=$3; h[NR]=num($10) }
    function med(arr,n,  i,j,t,b){ for(i=1;i<=n;i++)b[i]=arr[i]; for(i=1;i<=n;i++)for(j=i+1;j<=n;j++)if(b[j]<b[i]){t=b[i];b[i]=b[j];b[j]=t}; return (n%2)?b[(n+1)/2]:(b[n/2]+b[n/2+1])/2 }
    END{ n=NR; if(!n){print "| " k " | — | ÖLÇÜLEMEDİ | — | " L " |"; exit}
      mc=med(c,n); mw=med(w,n); mn=c[1]; mx=c[1]; for(i=1;i<=n;i++){ if(c[i]<mn)mn=c[i]; if(c[i]>mx)mx=c[i] }
      if(dense){ mh=med(h,n); uh=(mh>0)?(mc-0.85)*1000/mh:1e9
        printf "| %s,%s | ≤ 2 µs/isabet (taban 0.85 ms/100 KB üstüne) | soğuk %.3f [%.3f, %.3f] ms/100 KB / sıcak %.3f (n=%d); %.1f isabet/100 KB → %.3f µs/isabet | %s | %s |\n", name, size, mc, mn, mx, mw, n, mh, uh, (uh<=2)?"GEÇTİ":"KALDI", L; exit }
      printf "| %s,%s | ≤ %s ms/100 KB | soğuk %.3f [%.3f, %.3f] / sıcak %.3f (n=%d) | %s | %s |\n", name, size, g, mc, mn, mx, mw, n, (mc<=g)?"GEÇTİ":"KALDI", L }'
done
echo
echo "### opt-level z ile gecikme (200 KB; maskesiz vekil ikilisi yok → oran satırı yok)"
echo
echo "| Metrik | Gate | Ölçülen | Karar | loadavg |"
echo "|---|---|---|---|---|"
grep '^| ' $RAW/z.txt || echo "| opt-z gecikme | — | ÖLÇÜLEMEDİ | — | $L |"
echo
echo "## Bağımlılık kapısı (SPEC §6)"
echo
echo '```'
d=$(cargo tree -e normal --depth 1 --prefix none | tail -n +2 | awk '{print $1}' | sort -u)
echo "doğrudan bağımlılık: $(echo "$d" | wc -l) (kapı ≤ 15): $(echo $d | tr '\n' ' ')"
echo "Cargo.lock [[package]]: $(grep -c '^name = ' Cargo.lock) (kapı ≤ 70; kök, dev-dep ve tüm platformlar dahil)"
echo "cargo tree -e normal benzersiz crate: $(cargo tree -e normal --prefix none | awk '{print $1}' | sort -u | wc -l)"
for c in $d; do grep -v '^#' deps.allow | grep -qxF "$c" || echo "deps.allow'da YOK: $c"; done
cargo tree -e normal --prefix none | awk '{print $1}' | sort -u | grep -E '^(regex|regex-[a-z-]+|serde|serde_json|toml|clap|h2|openssl|native-tls|tracing|log|reqwest|axum|tower|chrono|anyhow|phf)$' || echo "yasaklı crate: yok"
echo "unsafe: $(grep -rn 'unsafe' src | grep -v '^src/sys.rs' | grep -vE '//|forbid|deny|allow' | wc -l) satır src/sys.rs dışında; src/sys.rs unsafe bloğu satırları: $(awk '/unsafe \{/{f=1} f{n++} f&&/\}/{ if ($0 ~ /unsafe \{.*\}/ || $0 ~ /^ *\}/) f=0 } END{print n}' src/sys.rs)"
echo '```'
echo
echo "## Ham satırlar"
echo '```'
grep '^RAW' $RAW/all.txt; grep '^RAW' $RAW/z.txt || true
echo '```'
} > $OUT
echo "yazildi: $OUT"
