"""Real-text sets from WikiANN / PAN-X (HF dataset unimelb-nlp/wikiann, license field: 'unknown'; text from Wikipedia, silver labels).
-> $DATA/real/{dev,test}.jsonl  (validation / test split, seeded subsample per language, PER gold spans)
   $DATA/real/train.jsonl       (train split minus every text that also occurs in validation or test of that language)
Record = {loc, kind:"real", text, spans:[[s,e,PERSON|LOC|ORG]]}. Text = tokens joined by " " (JA: joined without spaces; tokens are characters).
"""
import json, os, random, sys
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download

DATA = os.environ.get("DATA", "/root/.cache/kakure-v2"); REV = "f0a3be6dc5564c0cc4150bb660144800a1f539d4"
LANGS = {"tr": "TR", "en": "EN", "de": "DE", "es": "ES", "ja": "JA", "ko": "KO", "hi": "HI"}
TAG = {1: "PERSON", 2: "PERSON", 3: "ORG", 4: "ORG", 5: "LOC", 6: "LOC"}
N = {"dev": int(os.environ.get("N_REAL_DEV", 1000)), "test": int(os.environ.get("N_REAL_TEST", 2000))}

def to_rec(loc, tokens, tags):
    sep = "" if loc == "JA" else " "; text, spans, cur = "", [], None
    for tok, tag in zip(tokens, tags):
        if text: text += sep
        s = len(text); text += tok
        if tag in (1, 3, 5) or (tag in TAG and (cur is None or cur[2] != TAG[tag])): cur = [s, len(text), TAG[tag]]; spans.append(cur)
        elif tag in TAG: cur[1] = len(text)
        else: cur = None
    return dict(loc=loc, kind="real", carrier="wikiann", text=text, spans=spans)

def load(lang, split):
    t = pq.read_table(hf_hub_download("unimelb-nlp/wikiann", f"{lang}/{split}-00000-of-00001.parquet", repo_type="dataset", revision=REV)).to_pydict()
    return [to_rec(LANGS[lang], a, b) for a, b in zip(t["tokens"], t["ner_tags"])]

if __name__ == "__main__":
    os.makedirs(f"{DATA}/real", exist_ok=True); out = {"dev": [], "test": [], "train": []}
    for lang in LANGS:
        ev = {"dev": load(lang, "validation"), "test": load(lang, "test")}; seen = set()
        for k in ("test", "dev"):  # unique texts only; dev must not repeat a test text
            uniq = []
            for r in ev[k]:
                if r["text"] not in seen: seen.add(r["text"]); uniq.append(r)
            random.Random("real-" + k + lang).shuffle(uniq); out[k] += uniq[:N[k]]
            print(lang, k, "raw", len(ev[k]), "unique", len(uniq), "kept", len(uniq[:N[k]]), "PER spans", sum(s[2] == "PERSON" for r in uniq[:N[k]] for s in r["spans"]))
        tr = load(lang, "train"); keep = [r for r in tr if r["text"] not in seen]
        print(lang, "train raw", len(tr), "after removing texts present in validation/test", len(keep)); out["train"] += keep
    for k, recs in out.items():
        with open(f"{DATA}/real/{k}.jsonl", "w", encoding="utf-8") as fh:
            for r in recs: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("example:", json.dumps(out["test"][0], ensure_ascii=False))
