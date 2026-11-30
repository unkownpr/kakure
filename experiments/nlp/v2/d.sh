#!/usr/bin/env bash
# d.sh <name> <cpus> <cmd...>: run a v2 command in a throwaway container (venv + models live in the named volume nlp-hf-cache).
N=$1; C=$2; shift 2
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
exec docker run --rm --name "kakure-nlp-$N" --cpus "$C" --memory 6g -e HF_HUB_DISABLE_PROGRESS_BARS=1 -e HF_HUB_DISABLE_TELEMETRY=1 -e PYTHONUNBUFFERED=1 -e TOKENIZERS_PARALLELISM=false \
  ${DENV:-} -v "$ROOT":/w -w /w/v2 -v nlp-hf-cache:/root/.cache python:3.12-slim "$@"
