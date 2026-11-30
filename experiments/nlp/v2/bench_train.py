# micro-benchmark: forward / forward+backward seconds for one batch (32 x 40 tokens) at several thread counts
import os, sys, time, torch
from transformers import AutoModelForTokenClassification
m = AutoModelForTokenClassification.from_pretrained("crp4222/privaite-pii-minilm")
for p in m.base_model.embeddings.parameters(): p.requires_grad = False
ids = torch.randint(5, 20000, (32, 40))
for th in (1, 2, 4):
    torch.set_num_threads(th); m.eval()
    with torch.no_grad():
        t = time.time(); m(input_ids=ids); m(input_ids=ids); f = (time.time() - t) / 2
    m.train(); t = time.time()
    for _ in range(2): m(input_ids=ids).logits.sum().backward()
    print(f"threads {th}: forward {f:.2f}s, forward+backward {(time.time()-t)/2:.2f}s, loadavg {open('/proc/loadavg').read().split()[0]}", flush=True)
