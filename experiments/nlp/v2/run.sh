#!/usr/bin/env bash
# Reproduces the v2 tables from the named volume nlp-hf-cache (venv, datasets, token-probability caches, exported/fine-tuned models).
#   bash experiments/nlp/v2/run.sh            -> regenerate sets, re-score every route from cached probabilities, print report
#   FULL=1 bash experiments/nlp/v2/run.sh     -> also redo missing steps: venv, WikiANN, stoplist, R3 export, R4 train/export (~1.5-2.5 h CPU), inference, tuning
#   LAT=1  bash experiments/nlp/v2/run.sh     -> also re-measure disk/RSS/latency (2 threads, --cpus 2; ~30 min per model on a loaded host)
# Every container is named kakure-nlp-*; nothing is installed on the host; no model file is written to the bind mount.
set -uo pipefail
cd "$(dirname "$0")"; D=./d.sh; PY=/root/.cache/venv2/bin/python; V=/root/.cache/kakure-v2
has() { docker run --rm --name kakure-nlp-has -v nlp-hf-cache:/root/.cache python:3.12-slim test -e "$1"; }
mkdir -p logs data results configs
if [ "${FULL:-0}" = 1 ]; then
  has $PY || $D setup 4 bash setup.sh
  has $V/real/test.jsonl || $D real 2 $PY prep_real.py
  [ -f stoplist.txt ] || $D stoplist 1 $PY build_stoplist.py     # public lists drift over time; the committed stoplist.txt is the one that was measured
fi
$D gen 2 sh -c 'for s in dev test test2; do python gen_eval2.py $s data/$s.jsonl; done'
if [ "${FULL:-0}" = 1 ]; then
  has $V/models/davlan-distil/model_int8.onnx || $D export-r3 2 $PY train4.py export_hub Davlan/distilbert-base-multilingual-cased-ner-hrl davlan-distil d421f57d5b1d36b375408588669e9340f9b11a89
  has $V/models/wikineural/model_int8.onnx || $D export-r3 2 $PY train4.py export_hub Babelscape/wikineural-multilingual-ner wikineural bed6ee7a45d2827b6c90a4fd7983f0241ae0a5c1
  has $V/train/train.jsonl || $D traindata 2 $PY train4.py data
  has $V/models/ft/pt/config.json || DENV="-e N_TRAIN=32000 -e TIME_CAP_S=6600 -e FREEZE_BELOW=6 -e LR=4e-5 -e OMP_WAIT_POLICY=passive" $D train-ft 4 $PY train4.py train ft
  has $V/models/ft/model_int8.onnx || $D export-ft 2 $PY train4.py export ft
  has $V/models/ft-pruned/model_int8.onnx || $D export-ftp 2 $PY train4.py export ft prune
  for m in privaite scnsoft davlan-distil wikineural ft ft-pruned; do
    has $V/probs/$m.rtest.pkl || $D infer-$m 4 $PY k2.py infer $m dev rdev test test2 rtest
  done
fi
# route table: <model> <route> ; tuning touches dev + rdev only, and is skipped when the frozen config already exists
while read -r m r; do
  [ -f configs/$m.$r.json ] || $D tune-$m-$r 2 $PY k2.py tune $m $r > logs/tune-$m-$r.log 2>&1
done < routes.txt
$D score 2 sh -c "while read -r m r; do $PY k2.py score \$m \$r dev rdev >/dev/null; $PY k2.py score \$m \$r test rtest >/dev/null; done < routes.txt; [ -f routes_test2.txt ] && while read -r m r; do $PY k2.py score \$m \$r test2 rtest >/dev/null; done < routes_test2.txt"
if [ "${LAT:-0}" = 1 ]; then
  while read -r m r; do [ "$r" = R1 ] && [ "$m" = privaite ] && continue; $D lat-$m 2 $PY k2.py lat $m $r; done < routes.txt
fi
$D report 1 $PY k2.py report | tee results/report.md
docker run --rm --name kakure-nlp-du -v nlp-hf-cache:/c python:3.12-slim du -sm /c | awk '{print "named volume nlp-hf-cache MB:", $1}'
