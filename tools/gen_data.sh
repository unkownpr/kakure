#!/bin/bash
# Uretilmis korpuslari (git'te izlenmez: gen.py uretimi secret bicimli sentetik dizgiler icerir) deterministik yeniden uretir.
# Host'ta: tools/gen_data.sh [--force]   (make data). Python, python:3.12-slim Docker'inda kosar.
# Dosya varsa atlar; --force yeniden uretir. Cikti sha256'si asagidaki sabitle ayni degilse (gen.py degismis) cikis 2, dosya yazilmaz.
set -eo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"
[ "$1" = --force ] && FORCE=1 || FORCE=
[ -z "$FORCE" ] && [ -f "$R/tests/data/bench_corpus_200k.txt" ] && [ -f "$R/spike/data/corpus2000.bin" ] && { echo "gen_data: iki dosya da var (yeniden uretmek icin --force)"; exit 0; }
mkdir -p "$R/tests/data" "$R/spike/data"
docker run --rm -i -e PYTHONDONTWRITEBYTECODE=1 -e FORCE="$FORCE" -v "$R":/ws:ro -v "$R/tests/data":/ws/tests/data -v "$R/spike/data":/ws/spike/data \
  -w /ws/experiments python:3.12-slim python - <<'PY' || { echo "gen_data: KALDI"; exit 2; }
import gen, hashlib, os, sys

def bench_corpus():  # gen.corpus(5, 4000) metinleri, metin baytlari toplami >= 200 KiB olana dek; "\n\n" ile birlesir
    out, n = [], 0
    for d in gen.corpus(5, 4000):
        out.append(d["text"]); n += len(d["text"].encode())
        if n >= 200 * 1024: break
    return "\n\n".join(out)

def corpus2000():  # gen.py corpus --seed 1 --n 2000 metinleri, "\0" ile birlesir
    docs = [d["text"] for d in gen.corpus(1, 2000)]
    assert not any("\0" in d for d in docs)
    return "\0".join(docs)

for path, make, want in (
    ("/ws/tests/data/bench_corpus_200k.txt", bench_corpus, "f3cac49d885ba84aeeb9965f7047090116d33205b0111d39ab997b58c876bc45"),
    ("/ws/spike/data/corpus2000.bin", corpus2000, "49b95136ea9663b4dfe5eae0ec1320b97a3e68716c1cb93e4b2e5402b9897224"),
):
    if os.path.exists(path) and not os.environ.get("FORCE"):
        print("gen_data: var, atlandi:", path[4:]); continue
    b = make().encode()
    got = hashlib.sha256(b).hexdigest()
    if got != want: sys.exit(f"gen_data: {path[4:]} sha256 {got} != beklenen {want} (gen.py degismis?)")
    with open(path + ".korpus-tmp", "wb") as f: f.write(b)
    os.replace(path + ".korpus-tmp", path)  # yarim dosya kalmasin
    print("gen_data: uretildi:", path[4:], len(b), "B sha256", got)
PY
