"""Tech-term stoplist from PUBLIC lists only (no dev/test term is consulted). -> stoplist.txt (one lowercase term per line) + stoplist.meta.json
Sources: top PyPI packages (hugovk/top-pypi-packages), GitHub linguist languages.yml, Stack Overflow top tags (API, CC BY-SA),
Homebrew install analytics (365d), crates.io most-downloaded, npm high-impact list (wooorm/npm-high-impact), Debian popcon by_inst.
Terms = whole names and their alphabetic parts (split on - _ . / @ space), length >= 3, lowercased.
"""
import gzip, json, re, sys, time, urllib.request
UA = {"User-Agent": "stoplist-builder/1.0"}
def get(url):
    raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
    return (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8", "replace")
def pypi(): return [r["project"] for r in json.loads(get("https://hugovk.github.io/top-pypi-packages/top-pypi-packages.min.json"))["rows"][:5000]]
def linguist(): return re.findall(r"^([^\s#][^:\n]*):\s*$", get("https://raw.githubusercontent.com/github-linguist/linguist/main/lib/linguist/languages.yml"), re.M)
def so():
    out = []
    for page in range(1, 21):
        d = json.loads(get(f"https://api.stackexchange.com/2.3/tags?order=desc&sort=popular&site=stackoverflow&pagesize=100&page={page}")); out += [t["name"] for t in d["items"]]
        if not d.get("has_more"): break
        time.sleep(0.3)
    return out
def brew(): return [i["formula"] for i in json.loads(get("https://formulae.brew.sh/api/analytics/install/365d.json"))["items"][:3000]]
def crates():
    out = []
    for page in range(1, 11): out += [c["id"] for c in json.loads(get(f"https://crates.io/api/v1/crates?sort=downloads&per_page=100&page={page}"))["crates"]]; time.sleep(1)
    return out
def npm(): return re.findall(r"'([^']+)'", get("https://raw.githubusercontent.com/wooorm/npm-high-impact/main/lib/top.js"))[:5000]
def popcon(): return [l.split()[1] for l in get("https://popcon.debian.org/by_inst").splitlines() if l[:1].isdigit()][:3000]

terms, meta = set(), {}
for name, fn in [("pypi_top5000", pypi), ("github_linguist_languages", linguist), ("stackoverflow_top2000_tags", so), ("homebrew_top3000", brew), ("crates_top1000", crates), ("npm_high_impact_top5000", npm), ("debian_popcon_top3000", popcon)]:
    try: items = fn()
    except Exception as e: meta[name] = f"FAILED: {e}"; print(name, "FAILED", e); continue
    t = set()
    for it in items:
        low = it.lower().strip()
        for part in [low] + re.split(r"[-_./@\s+#]+", low):
            part = part.strip()
            if len(part) >= 3 and re.fullmatch(r"[^\W\d_]+", part): t.add(part)
    meta[name] = dict(items=len(items), terms=len(t)); terms |= t; print(name, meta[name])
open("stoplist.txt", "w", encoding="utf-8").write("\n".join(sorted(terms)) + "\n")
meta["total_terms"] = len(terms); meta["bytes"] = sum(len(t.encode()) + 1 for t in terms)
json.dump(meta, open("stoplist.meta.json", "w"), indent=1); print("total", len(terms), "terms,", meta["bytes"] / 1024, "KB")
