#!/usr/bin/env python3
"""Diferansiyel test yardimcisi (experiments/ref.py ile Rust `detect` karsilastirmasi). Yalniz stdlib.
  diff_ref.py ref <corpus.jsonl>                      -> stdout: "<i>\\t<bas>-<bit>-<TUR>;..." (karakter ofseti; yalniz SECRET_PREFIXED ve EMAIL)
  diff_ref.py cmp <ref.txt> <rust.txt> <corpus.jsonl> <known_diffs.txt>
ref tarafi: ref._cands(text) adaylarindan yalniz bu iki tur secilip ref.resolve ile cozulur (Rust M1 yalniz bunlari uretir; baska
turlerin oncelik etkilesimi karsilastirmayi bulandirmasin)."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "experiments"))
KEEP = ("SECRET_PREFIXED", "EMAIL")

def ref_mode(path):
    import ref
    for i, line in enumerate(open(path, encoding="utf-8")):
        t = json.loads(line)["text"]
        sp = ref.resolve([c for c in ref._cands(t) if c[2] in KEEP])
        print("%d\t%s" % (i, ";".join("%d-%d-%s" % s for s in sp)))

def load(p):
    d = {}
    for l in open(p, encoding="utf-8"):
        i, _, v = l.rstrip("\n").partition("\t")
        d[int(i)] = v
    return d

def cmp_mode(refp, rsp, corp, kp):
    R, S = load(refp), load(rsp)
    docs = [json.loads(l) for l in open(corp, encoding="utf-8")]
    known = {}
    for l in open(kp, encoding="utf-8"):
        l = l.rstrip("\n")
        if l and not l.startswith("#"):
            i, _, why = l.partition("\t")
            if not why.strip(): sys.exit("known_diffs: gerekcesiz satir: %r" % l)
            known[int(i)] = why
    n_span = {"SECRET_PREFIXED": 0, "EMAIL": 0}; bad = []; kn = 0
    for i in range(len(docs)):
        for s in (R[i].split(";") if R[i] else []): n_span[s.rsplit("-", 1)[1]] += 1
        if R[i] != S.get(i):
            if i in known: kn += 1
            else: bad.append(i)
    print("belge: %d; ref span: SECRET_PREFIXED %d, EMAIL %d; fark: %d (bilinen %d)" % (len(docs), n_span["SECRET_PREFIXED"], n_span["EMAIL"], len(bad), kn))
    for i in bad[:10]:
        t = docs[i]["text"]
        print("FARK #%d\n  ref : %s\n  rust: %s\n  metin: %r" % (i, R[i], S.get(i), t[:300]))
    print("DIFF: %s" % ("FARK %d" % len(bad) if bad else "GEÇTİ (0 fark)"))
    sys.exit(1 if bad or len(docs) < 5000 else 0)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["ref"] and len(a) == 2: ref_mode(a[1])
    elif a[:1] == ["cmp"] and len(a) == 5: cmp_mode(*a[1:])
    else: sys.exit(__doc__)
