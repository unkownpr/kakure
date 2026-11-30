# R01 — perf (Performance & Systems) — açılış pozisyonu

**Ön not:** 05 ve 02'deki bizim binary'ye ait TÜM rakamlar [U] (05 satır 8, 02 §8: toolchain yok, hiçbir şey ölçülmedi). Ölçülmemiş rakamla tasarım kilitlemem.

## MVP scope (benim koltuğumdan)
1. **Milestone 0 = detector'sız skeleton.** hyper h1 server -> rustls(ring) h1 client pass-through, tokio current-thread (05 §1). Ölç: stripped size, idle RSS (0 ve 100x2 MB request sonrası), idle wakeups/s, 200 KB'de p99 added latency. Bu tablo repo'ya girmeden detector kodu yazılmaz.
2. **Bütçeler (CI gate, aşılırsa exit 2):** binary <= 5 MB stripped (musl x64); idle RSS <= 10 MB; 100x2 MB sonrası RSS <= 25 MB; idle wakeup = 0/s (timer yok, file-watcher yok, mtime check per-request); scan <= 1 ms/100 KB uncached; p99 added <= 5 ms @200 KB; TTFT delta <= 1 ms. 06 §4.3'teki "<= 50 MB RSS / <= 20 MB binary / p99 <= 20 ms" hedefleri fazla gevşek: llm-proxy-pii-rust structured-only modda zaten ~10 MB RAM bildiriyor (01 §3).
3. **Tek full pass:** JSON string-span scanner (`memchr2`) + tek `aho-corasick` automaton + hit başına hand-written validator (02 §7). Literal sayısı <= ~100 tutulur ki Teddy SIMD aktif kalsın (02 §5). Core'da `regex` crate YOK: +1.7 MB (02 §5) ve multi-pattern lazy DFA 103.6 MB/s'ye düşüyor (05 §3). gitleaks long-tail = cargo feature, default kapalı.
4. **Detection = sadece Tier 0:** prefix'li secret'lar (~40 format), PEM, JWT, DB URL password, email, Luhn+BIN kart, IBAN mod-97, checksum'ı güçlü ID'ler (TCKN, Steuer-ID, DNI/NIE, GSTIN). Zayıf checksum'lılar (VKN, My Number, Aadhaar) yalnız context-gated (03 §C.3).
5. **Dialect:** Anthropic Messages + OpenAI Responses (SSE) + Chat Completions. Restorer: fixed sigil `[[`, max 24 byte hold-back, O(1) (04 §3).
6. **Launch:** `tool run -- claude` wrapper; ajan kapalıyken footprint sıfır (05 §7). Daemon/service installer yok.
7. **Compression:** ingress gzip (miniz_oxide) + zstd decode-only (`ruzstd`, pure Rust; Codex default zstd — 04 §5.3). Upstream'e identity gönder. Brotli yok.

## Açıkça OUT of scope
- **In-core ML/NER, ONNX, gazetteer FST.** Aynı Rust proxy: ~10 MB/~20 ms -> ~563 MB/~4.7 s (01 §5). En küçük runtime bile +3.8 MB kod + 8 MB model (05 §8); en küçük güvenilir multilingual model 107-113 MB (03 §B.4). İstenirse ayrı sidecar, core'a asla link edilmez.
- **Per-block redaction cache (şimdilik).** Tier 0 detection block içeriğinin pure function'ı ise aynı byte -> aynı çıktı; 04 §4.3 kural 2 ("frozen decisions") bedavaya sağlanır. Cache yalnız optimizasyon olur ve RSS'i session boyutuyla büyütür. 1 GB/s AC ile 5 MB body ~5 ms [U]: ölçüm bütçeyi aşarsa `hash -> span list` (byte değil) LRU, 4 MB cap ile eklenir.
- HTTP/2 (+0.62 MB, 05 §5), WebSocket frame proxy, MITM/local CA, Bedrock SigV4 + eventstream, Gemini dialect (v1.1), Hyperscan/Vectorscan (133 ms compile + C++), persisted/encrypted vault (06 §2.8: gerek yok, HMAC'ten türet), entropy-only detection, live secret verification, OCR, UPX, clap/axum/reqwest/serde_json hot path'te.

## En büyük tek risk
**Multilingual detection'ın hot path'i fast path'ten düşürmesi — ve bunu kimsenin ölçmemesi.** Somut mekanizmalar:
- 7 dilde trigger/honorific/context kelimeleri + country pack'ler literal sayısını ~100'ün üstüne çıkarır -> Teddy kapanır, AC DFA'ya düşer (0.5-2 GB/s tahmini [U], 02 §5).
- NFKC normalization (03 §A.4) tüm body'nin kopyası demek: allocation + RSS. Önerim: önce high-bit scan; saf ASCII span'ler normalize edilmez, yalnız non-ASCII span'ler scratch buffer'a.
- Unicode `\w`/`\b` DFA'yı fallback'e iter (05 §3 madde 4); prefix'siz kullanıcı pattern'leri aynı uçurum.
- JA/KO için backward walk + Türkçe case folding per-hit maliyetli; `token`/`key`/`auth` gibi gürültülü keyword'ler 100 KB'de yüzlerce hit üretir (02 §7).
Azaltma: her pack ayrı benchmark satırı; pack eklemek p99'u >%20 bozarsa merge edilmez (06 §4.4 gate). Per-request scan-time metric'i (05 §9.3) MVP'de zorunlu.

İkinci risk (not): büyük body'lerde allocator'ın RSS'i geri vermemesi (05 §9.4) — connection başına tek buffer, retained capacity cap 1 MB.

KARAR ÖNERİSİ:
1. İlk teslimat detector değil, ölçülmüş skeleton + CI perf gate'tir; bütçeler: <= 5 MB binary, <= 10 MB idle RSS, 0 idle wakeup, p99 <= 5 ms @200 KB.
2. MVP core = Rust, tek AC pass + hand validator, Tier 0 only, regex crate ve ML core dışında; her dil pack'i benchmark satırıyla gelir.
3. Per-block cache ve h2 "ölçüm isterse" listesine; varsayılan olarak YOK.
