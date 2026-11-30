#!/usr/bin/env bash
# Reproduce from the workspace root (host stays clean; models live only in the named volume nlp-hf-cache):
#   D='docker run --rm -v "$PWD/experiments/nlp":/w -w /w -v nlp-hf-cache:/root/.cache --cpus 2 --memory 2g'
#   1) latency/RSS, strictly sequential:   eval $D -e PHASE=lat python:3.12-slim bash run.sh
#   2) accuracy, one container per model:  for m in rules privaite scnsoft tamarillo kiji; do eval $D -d -e PHASE=acc -e MODELS=$m python:3.12-slim bash run.sh; done
#   3) tables:                             eval $D -e PHASE=report python:3.12-slim bash run.sh
# Remove the cache afterwards: docker volume rm nlp-hf-cache
set -uo pipefail
export HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_DISABLE_PROGRESS_BARS=1 PIP_ROOT_USER_ACTION=ignore PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONUNBUFFERED=1
export PHASE=${PHASE:-all} N_LONG=${N_LONG:-12} N_MSG=${N_MSG:-50}   # 12 long / 50 medium texts (not 200): wall-clock cap, model is ~10x slower than budget
pip install -q onnxruntime tokenizers numpy huggingface_hub || exit 2
if [ "$PHASE" = report ]; then python eval.py report | tee results/report.md; du -sm /root/.cache | awk '{print "cache volume MB:", $1}'; exit; fi
pip list 2>/dev/null | grep -Ei "^(onnxruntime|tokenizers|numpy|huggingface)"
grep -m1 "model name" /proc/cpuinfo; grep -o -m1 -E "avx512f|avx2" /proc/cpuinfo | sort -u | tr '\n' ' '; echo "loadavg: $(cat /proc/loadavg)"
[ -f eval.jsonl ] || python gen_eval.py eval.jsonl || exit 2
for m in ${MODELS:-rules privaite scnsoft tamarillo kiji}; do
  echo "=== $m phase=$PHASE $(date +%T)"
  timeout ${TIMEOUT_S:-1500} python eval.py "$m" || echo "FAILED/TIMEOUT: $m (exit $?)"   # one process per candidate -> clean cold load / RSS
done
