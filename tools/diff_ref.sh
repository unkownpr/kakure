#!/bin/bash
# Diferansiyel test: experiments/gen.py corpus -> ref.py (Python) vs Rust `detect` (yalniz SECRET_PREFIXED + EMAIL span'leri).
# Cikis kodu 0 = fark yok; 2 = fark var / hata. Son satir `DIFF: ...`.
set -eo pipefail
cd "$(dirname "$0")/.."
SEED=${SEED:-20261201}; N=${N:-6000}
T=$(mktemp -d "${TMPDIR:-/tmp}/kakure-diff.XXXXXX")
trap 'D="$T"; [ -n "$D" ] && cd / && rm -rf "$D"' EXIT
W="$PWD"
py() { local n=$1; shift; docker run --rm --name "kakure-m1a-py-$$-$n" -v "$W":/w:ro -v "$T":/t -w /w python:3.12-slim "$@"; }
fail() { echo "DIFF: KALDI ($1)"; exit 2; }
py gen sh -c "python -B -I experiments/gen.py corpus --seed $SEED --n $N > /t/corpus.jsonl" || fail "gen.py"
py ref sh -c "python -B -I tools/diff_ref.py ref /t/corpus.jsonl > /t/ref.txt" || fail "ref"
docker run --rm --name "kakure-m1a-diff-$$" -v "$W":/w -v "$T":/t -w /w -v spike-cargo-cache:/usr/local/cargo/registry \
  -e CARGO_TARGET_DIR=/w/target -e KAKURE_DIFF_IN=/t/corpus.jsonl -e KAKURE_DIFF_OUT=/t/rust.txt \
  rust:1-slim-bookworm cargo test --release --test diff_ref -- --ignored --nocapture 2>&1 | tail -n 3 || fail "rust"
py cmp python -B -I tools/diff_ref.py cmp /t/ref.txt /t/rust.txt /t/corpus.jsonl tools/known_diffs.txt || exit 2
