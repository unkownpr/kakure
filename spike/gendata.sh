#!/bin/bash
# Girdileri bir kez üretir (workspace kökü ro). Çalışma dizini: spike/
set -eo pipefail
S="$(cd "$(dirname "$0")" && pwd)"; R="$(dirname "$S")"
docker run --rm -i -e PYTHONDONTWRITEBYTECODE=1 -v "$R":/ws:ro -v "$S/data":/out -w /ws python:3.12-slim python - <<'PY'
import sys, json, subprocess
def run(*a): return subprocess.run(["python","experiments/gen.py",*a],check=True,capture_output=True).stdout.decode()
neg = run("negatives","--seed","1","--kb","200")
open("/out/neg200k.txt","w").write(neg)
open("/out/neg2m.txt","w").write(run("negatives","--seed","1","--kb","2048"))
docs=[json.loads(l)["text"] for l in run("corpus","--seed","1","--n","2000").splitlines()]
assert not any("\0" in d for d in docs)
open("/out/corpus2000.bin","w").write("\0".join(docs))
print(len(neg), len(docs), sum(map(len,docs)))
PY
