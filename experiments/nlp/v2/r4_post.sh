#!/usr/bin/env bash
# After R4 training: export (full + pruned vocab), infer dev sets first, then tune (dev only), then infer test sets.
cd "$(dirname "$0")"; PY=/root/.cache/venv2/bin/python; K=${1:-ft}
./d.sh export-$K 3 sh -c "$PY train4.py export $K && $PY train4.py export $K prune" > logs/export-$K.log 2>&1
./d.sh infer-$K-pruned 4 $PY k2.py infer $K-pruned dev rdev > logs/infer-$K-pruned.log 2>&1
for r in R1 R2m; do (DENV="${TUNE_ENV:-}" ./d.sh tune-$K-pruned-$r 1 $PY k2.py tune $K-pruned $r > logs/tune-$K-pruned-$r.log 2>&1 &); done
./d.sh infer-$K-pruned 4 $PY k2.py infer $K-pruned test test2 rtest >> logs/infer-$K-pruned.log 2>&1
./d.sh infer-$K 4 $PY k2.py infer $K dev rdev > logs/infer-$K.log 2>&1
echo R4_POST_DONE >> logs/infer-$K.log
