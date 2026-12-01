#!/bin/bash
# Girdileri bir kez üretir (workspace kökü ro). Çalışma dizini: spike/
# corpus2000.bin (git'te izlenmez) tek yerde üretilir: tools/gen_data.sh.
set -eo pipefail
S="$(cd "$(dirname "$0")" && pwd)"; R="$(dirname "$S")"
docker run --rm -i -e PYTHONDONTWRITEBYTECODE=1 -v "$R":/ws:ro -v "$S/data":/out -w /ws python:3.12-slim python - <<'PY'
import sys, json, subprocess
def run(*a): return subprocess.run(["python","experiments/gen.py",*a],check=True,capture_output=True).stdout.decode()
neg = run("negatives","--seed","1","--kb","200")
open("/out/neg200k.txt","w").write(neg)
open("/out/neg2m.txt","w").write(run("negatives","--seed","1","--kb","2048"))
print(len(neg))
PY
"$R/tools/gen_data.sh"
