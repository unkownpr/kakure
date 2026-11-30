"""R4: fine-tune crp4222/privaite-pii-minilm (BSD-3) for PERSON / ADDRESS on CPU, export int8 ONNX, optional vocabulary pruning.
  train4.py data                 -> $DATA/train/train.jsonl  (WikiANN train subsample + synthetic 'train' split + hard negatives)
  train4.py train <out_key>      -> $DATA/models/<out_key>/pt   (collapsed-group loss, embeddings frozen, time-capped)
  train4.py export <key> [prune] -> $DATA/models/<key>[-pruned]/{model.onnx, model_int8.onnx, tokenizer.json, config.json}
Nothing here reads dev/test/test2 except to EXCLUDE their names and tech terms from the training generator.
"""
import json, os, random, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gen_eval2 as G
DATA = os.environ.get("DATA", "/root/.cache/kakure-v2"); BASE = "crp4222/privaite-pii-minilm"; BASE_REV = "e5f6a01d465c9a2489a74a95ff1151359b759213"
MAXLEN = 96

def make_data():
    R = random.Random("kakure-v2-traindata"); real = [json.loads(l) for l in open(f"{DATA}/real/train.jsonl", encoding="utf-8")]
    eval_names = {n for s in ("dev", "test", "test2") for loc in G.LOCS + ["HI_LAT"] for pool in G.names(loc, s) for n in pool}
    eval_tech = {t.lower() for s in ("dev", "test", "test2") for t in G.TECH[s]}
    # names harvested from WikiANN-train PER spans (public), minus every dev/test/test2 pool name
    harv = {loc: (set(), set()) for loc in G.LOCS}
    for r in real:
        for s, e, t in r["spans"]:
            if t != "PERSON": continue
            n = r["text"][s:e]; loc = r["loc"]
            if loc == "JA" and re.fullmatch(r"[一-龯々ぁ-んァ-ヶ]{3,5}", n): g, f = n[2:], n[:2]
            elif loc == "KO" and re.fullmatch(r"[가-힣]{3}", n): g, f = n[1:], n[:1]
            elif loc not in ("JA", "KO") and len(n.split()) == 2 and all(re.fullmatch(r"[ऀ-ॣ]{2,14}" if loc == "HI" else r"[^\W\d_]{2,14}", w) and (loc != "TR" or any(c in "aıoueiöü" for c in w.lower()[-3:])) for w in n.split()): g, f = n.split()
            else: continue
            if g not in eval_names and f not in eval_names: harv[loc][0].add(g); harv[loc][1].add(f)
    pools = {}
    for loc in G.LOCS:
        g0, f0 = G.names(loc, "train"); pools[loc] = (sorted(set(g0) | harv[loc][0]), sorted(set(f0) | harv[loc][1]))
        print("train name pool", loc, len(pools[loc][0]), len(pools[loc][1]))
    pools["HI_LAT"] = G.names("HI_LAT", "train")
    name_pool = lambda loc, lat: pools["HI_LAT" if lat else loc]
    stop = [t for t in open(f"{HERE}/stoplist.txt", encoding="utf-8").read().split() if t not in eval_tech]
    tech = [t for t in G.TECH["train"] if t.lower() not in eval_tech] * 20 + [t.capitalize() for t in R.sample(stop, 3000)] + R.sample(stop, 600)
    n = [int(x) for x in os.environ.get("N_SYNTH", "2600 1600 700 2500").split()]
    synth = G.build("train", *n, name_pool=name_pool, tech=tech)
    per_lang = int(os.environ.get("N_WIKI", 6500)); wiki = []
    for loc in G.LOCS:
        xs = [r for r in real if r["loc"] == loc]; R.shuffle(xs); wiki += xs[:per_lang]
    recs = synth + wiki; R.shuffle(recs); os.makedirs(f"{DATA}/train", exist_ok=True)
    with open(f"{DATA}/train/train.jsonl", "w", encoding="utf-8") as fh:
        for r in recs: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("train records:", len(recs), "synthetic", len(synth), "wikiann", len(wiki), "| train tech terms", len(set(tech)), "| eval tech terms excluded", len(eval_tech), "| eval names excluded", len(eval_names))

def make_data2():
    """Second pass (decided on DEV results only: real-text JA/KO were weakest): unseen synthetic records + more WikiANN-train JA/KO."""
    R = random.Random("kakure-v2-traindata2"); first = [json.loads(l) for l in open(f"{DATA}/train/train.jsonl", encoding="utf-8")]
    seen = {r["text"] for r in first[:32000]}; rest = first[32000:]
    synth = [r for r in rest if r["kind"] != "real"][:9000]
    real = [json.loads(l) for l in open(f"{DATA}/real/train.jsonl", encoding="utf-8")]; R.shuffle(real); wiki = []
    for loc, n in (("JA", 6000), ("KO", 6000), ("TR", 1000), ("EN", 1000), ("DE", 1000), ("ES", 1000), ("HI", 1000)):
        wiki += [r for r in real if r["loc"] == loc and r["text"] not in seen][:n]
    recs = synth + wiki; R.shuffle(recs)
    with open(f"{DATA}/train/train2.jsonl", "w", encoding="utf-8") as fh:
        for r in recs: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("train2 records:", len(recs), "synthetic", len(synth), "wikiann", len(wiki))

def groups_of(id2label):  # collapsed groups: 0 = everything else, 1 = PERSON (B+I), 2 = ADDRESS (B+I)
    return [1 if l.endswith("-PERSON") else 2 if l.endswith("-ADDRESS") else 0 for l in (id2label[i] for i in range(len(id2label)))]

def train(key):
    import numpy as np, torch
    from tokenizers import Tokenizer
    from huggingface_hub import hf_hub_download
    from transformers import AutoModelForTokenClassification
    torch.set_num_threads(int(os.environ.get("THREADS", 4))); torch.manual_seed(0)
    tok = Tokenizer.from_file(hf_hub_download(BASE, "tokenizer.json", revision=BASE_REV)); tok.no_padding(); tok.enable_truncation(MAXLEN)
    init = os.environ.get("INIT")  # continue from an earlier R4 checkpoint ($DATA/models/<INIT>/pt) instead of the hub base
    model = AutoModelForTokenClassification.from_pretrained(f"{DATA}/models/{init}/pt") if init else AutoModelForTokenClassification.from_pretrained(BASE, revision=BASE_REV)
    for p in model.base_model.embeddings.parameters(): p.requires_grad = False  # frozen: faster on CPU, and vocabulary pruning stays lossless for kept pieces
    fb = int(os.environ.get("FREEZE_BELOW", 0))  # encoder layers < fb stay frozen: no backward pass through them (CPU time budget)
    for layer in model.base_model.encoder.layer[:fb]:
        for p in layer.parameters(): p.requires_grad = False
    drop = [int(x) for x in os.environ.get("KEEP_LAYERS", "").split()]
    if drop: model.base_model.encoder.layer = torch.nn.ModuleList([model.base_model.encoder.layer[i] for i in drop]); model.config.num_hidden_layers = len(drop)
    grp = torch.tensor(groups_of(model.config.id2label)); G3 = torch.nn.functional.one_hot(grp, 3).float()  # [labels, 3]
    recs = [json.loads(l) for l in open(f"{DATA}/train/" + os.environ.get("TRAIN_FILE", "train.jsonl"), encoding="utf-8")]
    skip = int(os.environ.get("N_SKIP", 0)); recs = recs[skip:skip + int(os.environ.get("N_TRAIN", len(recs)))]
    feats = []
    for r, enc in zip(recs, tok.encode_batch([r["text"] for r in recs])):
        lab = []
        for (s, e), sp in zip(enc.offsets, enc.special_tokens_mask):
            if sp or s == e: lab.append(-100); continue
            t = next((x[2] for x in r["spans"] if x[0] < e and s < x[1]), None)
            lab.append(1 if t == "PERSON" else 2 if t == "ADDRESS" else 0)
        feats.append((enc.ids, lab))
    for r, (ids_, lab_) in list(zip(recs, feats))[:40]:
        if r["spans"]: print("ALIGN", r["loc"], [(tok.id_to_token(i), l) for i, l in zip(ids_, lab_) if l > 0], "| gold:", [(r["text"][x[0]:x[1]], x[2]) for x in r["spans"]])
    pad = tok.token_to_id("<pad>"); bs = int(os.environ.get("BATCH", 32)); epochs = float(os.environ.get("EPOCHS", 1)); cap = float(os.environ.get("TIME_CAP_S", 5400))
    R = random.Random(0); order = list(range(len(feats))); batches = []
    for _ in range(int(epochs + 0.999)):
        R.shuffle(order)
        for c in range(0, len(order), bs * 50):  # length-bucketed batches inside shuffled chunks
            chunk = sorted(order[c:c + bs * 50], key=lambda i: len(feats[i][0])); bb = [chunk[i:i + bs] for i in range(0, len(chunk), bs)]; R.shuffle(bb); batches += bb
    batches = batches[:int(len(batches) * epochs / int(epochs + 0.999))]
    params = [p for p in model.parameters() if p.requires_grad]; opt = torch.optim.AdamW(params, lr=float(os.environ.get("LR", 3e-5)), weight_decay=0.01)
    total = len(batches); sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min((s + 1) / (0.06 * total), max(0.0, (total - s) / (0.94 * total))))
    print(f"train: {len(feats)} sequences, {total} steps, batch {bs}, max_len {MAXLEN}, lr {opt.param_groups[0]['lr']}, trainable params {sum(p.numel() for p in params)/1e6:.1f}M, layers {model.config.num_hidden_layers}, loadavg {open('/proc/loadavg').read().split()[0]}", flush=True)
    model.train(); t0 = time.time(); run = 0.0; step = 0; ntok = 0
    for step, b in enumerate(batches, 1):
        L = max(len(feats[i][0]) for i in b); ids = torch.full((len(b), L), pad); lab = torch.full((len(b), L), -100)
        for r, i in enumerate(b): x, y = feats[i]; ids[r, :len(x)] = torch.tensor(x); lab[r, :len(y)] = torch.tensor(y)
        ntok += int((ids != pad).sum())
        logp = torch.log_softmax(model(input_ids=ids, attention_mask=(ids != pad).long()).logits, -1)
        glog = torch.logsumexp(logp.unsqueeze(-1) + torch.log(G3 + 1e-30), dim=-2)  # log P(group): labels outside PERSON/ADDRESS stay free inside 'other'
        loss = torch.nn.functional.nll_loss(glog.view(-1, 3), lab.view(-1), ignore_index=-100)
        loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step(); opt.zero_grad(); run += loss.item()
        if step % 50 == 0 or step in (5, 10, 20): print(f"step {step}/{total} loss {run/50:.4f} tokens {ntok} elapsed {time.time()-t0:.0f}s loadavg {open('/proc/loadavg').read().split()[0]}", flush=True); run = 0.0
        if time.time() - t0 > cap: print(f"TIME CAP reached at step {step}/{total}"); break
    out = f"{DATA}/models/{key}/pt"; os.makedirs(out, exist_ok=True); model.eval(); model.save_pretrained(out)
    json.dump(dict(steps=step, total_steps=total, sequences_seen=step * bs, train_seconds=time.time() - t0, n_train=len(feats), batch=bs, lr=float(os.environ.get("LR", 3e-5)), max_len=MAXLEN, keep_layers=drop or "all", freeze_below=fb, tokens_seen=ntok, base=BASE, base_rev=BASE_REV, init=init, n_skip=skip), open(f"{DATA}/models/{key}/train_meta.json", "w"), indent=1)
    print("saved", out, f"train time {time.time()-t0:.0f}s")

def export(key, prune=None):
    import numpy as np, torch
    from tokenizers import Tokenizer
    from huggingface_hub import hf_hub_download
    from transformers import AutoModelForTokenClassification
    from onnxruntime.quantization import quantize_dynamic, QuantType
    src = f"{DATA}/models/{key}/pt" if key != "base" else None
    model = AutoModelForTokenClassification.from_pretrained(src or BASE, revision=None if src else BASE_REV).eval()
    tj = json.load(open(hf_hub_download(BASE, "tokenizer.json", revision=BASE_REV), encoding="utf-8")); out = f"{DATA}/models/{key}" + ("-pruned" if prune else ""); os.makedirs(out, exist_ok=True)
    if prune:
        tok = Tokenizer.from_str(json.dumps(tj)); used = set()
        corpus = [json.loads(l)["text"] for f in (f"{DATA}/real/train.jsonl", f"{DATA}/train/train.jsonl", f"{HERE}/data/dev.jsonl") for l in open(f, encoding="utf-8")] + open(f"{HERE}/stoplist.txt", encoding="utf-8").read().split()
        for enc in tok.encode_batch(corpus): used.update(enc.ids)
        vocab = tj["model"]["vocab"]; n_old = len(vocab)
        keep = [i for i, (piece, _) in enumerate(vocab) if i < 4 or i in used or len(piece.replace("▁", "")) <= 1]  # specials, pieces seen in the 7-language corpus, every single character
        remap = {old: new for new, old in enumerate(keep)}
        tj["model"]["vocab"] = [vocab[i] for i in keep]; mask_new = len(keep)
        for at in tj["added_tokens"]: at["id"] = remap.get(at["id"], mask_new)  # <mask> sits after the unigram vocab
        emb = model.base_model.embeddings.word_embeddings; old_w = emb.weight.data
        new = torch.nn.Embedding(len(keep) + 1, old_w.shape[1], padding_idx=emb.padding_idx); new.weight.data[:len(keep)] = old_w[keep]; new.weight.data[len(keep)] = old_w[-1]
        model.base_model.embeddings.word_embeddings = new; model.config.vocab_size = len(keep) + 1
        tok2 = Tokenizer.from_str(json.dumps(tj)); bad = 0
        for t in corpus[::37]:
            if [remap.get(i) for i in tok.encode(t).ids] != tok2.encode(t).ids: bad += 1
        assert bad == 0, f"pruned tokenizer differs on {bad} corpus texts"
        unk = lambda name: (lambda encs: sum(e.ids.count(3) for e in encs) / max(1, sum(len(e.ids) for e in encs)))(tok2.encode_batch([json.loads(l)["text"] for l in open(name, encoding="utf-8")]))
        meta = dict(vocab_before=n_old, vocab_after=len(keep), corpus_texts=len(corpus), unk_rate_dev=unk(f"{HERE}/data/dev.jsonl"), unk_rate_real_dev=unk(f"{DATA}/real/dev.jsonl"))
        json.dump(meta, open(f"{out}/prune_meta.json", "w"), indent=1); print("prune:", meta)
    json.dump(tj, open(f"{out}/tokenizer.json", "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(dict(id2label={str(k): v for k, v in model.config.id2label.items()}), open(f"{out}/config.json", "w"))
    ids = torch.tensor([[0, 10, 11, 12, 2]]); model.config.return_dict = False
    torch.onnx.export(model, (ids, torch.ones_like(ids)), f"{out}/model.onnx", input_names=["input_ids", "attention_mask"], output_names=["logits"],
                      dynamic_axes={"input_ids": {0: "b", 1: "s"}, "attention_mask": {0: "b", 1: "s"}, "logits": {0: "b", 1: "s"}}, opset_version=17, dynamo=False)
    quantize_dynamic(f"{out}/model.onnx", f"{out}/model_int8.onnx", weight_type=QuantType.QInt8 if os.environ.get("QTYPE") == "s8" else QuantType.QUInt8)
    print("exported", out, {f: round(os.path.getsize(f"{out}/{f}") / 1e6, 1) for f in sorted(os.listdir(out)) if os.path.isfile(f"{out}/{f}")})

def export_hub(repo, key, rev=None):
    """R3: any public token-classification checkpoint -> int8 ONNX in $DATA/models/<key> (same layout as export)."""
    import torch
    from transformers import AutoModelForTokenClassification, AutoTokenizer
    from onnxruntime.quantization import quantize_dynamic, QuantType
    out = f"{DATA}/models/{key}"; os.makedirs(out, exist_ok=True)
    model = AutoModelForTokenClassification.from_pretrained(repo, revision=rev).eval(); model.config.return_dict = False
    AutoTokenizer.from_pretrained(repo, revision=rev).backend_tokenizer.save(f"{out}/tokenizer.json")
    json.dump(dict(id2label={str(k): v for k, v in model.config.id2label.items()}, repo=repo, rev=rev), open(f"{out}/config.json", "w"))
    ids = torch.tensor([[101, 1000, 1001, 1002, 102]])
    torch.onnx.export(model, (ids, torch.ones_like(ids)), f"{out}/model.onnx", input_names=["input_ids", "attention_mask"], output_names=["logits"],
                      dynamic_axes={"input_ids": {0: "b", 1: "s"}, "attention_mask": {0: "b", 1: "s"}, "logits": {0: "b", 1: "s"}}, opset_version=17, dynamo=False)
    quantize_dynamic(f"{out}/model.onnx", f"{out}/model_int8.onnx", weight_type=QuantType.QUInt8); os.remove(f"{out}/model.onnx")
    print("exported", repo, {f: round(os.path.getsize(f"{out}/{f}") / 1e6, 1) for f in sorted(os.listdir(out))})

if __name__ == "__main__":
    {"data": make_data, "data2": make_data2, "train": train, "export": export, "export_hub": export_hub}[sys.argv[1]](*sys.argv[2:])
