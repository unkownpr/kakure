# R07 — perf — STACK LOCK & DONANIM BÜTÇESİ

**Dürüstlük notu:** bu makinede `cargo` yok (05 satır 8); aşağıdaki HER sayı ölçülmemiş bütçedir [U]. Gate eşikleri M0 skeleton ölçümünden sonra bir kez yeniden kalibre edilir (yalnız sıkılaştırma yönünde serbest; gevşetme council kararı ister).

## 1. Core crate listesi (kilit)
| Crate | Feature'lar | Not |
|---|---|---|
| `tokio` | `rt`, `net`, `io-util`, `process`, `time` | **current-thread**; periyodik interval YASAK, timer yalnız uçuşta request varken |
| `hyper` 1.x + `hyper-util` + `http-body-util` | `http1`, `server`, `client`; `client-legacy` pool | `http2` kapalı (+0.62 MB, 05 §5); upstream keep-alive pool |
| `rustls` + `tokio-rustls` | `ring`, `std`, `tls12`; default-features off | aws-lc-rs yasak (+1.3-1.4 MB, 05 §5) |
| `rustls-platform-verifier` | - | OS store (kurumsal TLS-inspection CA'sı); `webpki-roots` değil. Linux'ta `SSL_CERT_FILE` ek |
| `aho-corasick`, `memchr` | `std`, `perf-literal` | AC-A (<= 64 prefix, Teddy) + vault/terms AC (ayrı automaton) |
| `ruzstd` (decode), `flate2` (`rust_backend`) | - | Codex zstd, gzip in/out; C `zstd` ve brotli yasak |
| `ring` (rustls ile zaten link'li) | - | `hmac`, `digest`, `rand`: HMAC-SHA256 placeholder id + keyed cache hash + path token. `sha2`/`hmac`/`blake3`/`rand` crate'leri EKLENMEZ |
**Yasak (cargo-deny `bans` ile CI'da):** `regex*`, `serde`, `serde_json` (yalnız dev-dep: fuzz oracle), `toml`, `clap`, `reqwest`, `axum`/`tower`, `h2`, `openssl`/`native-tls`, `tracing`/`log`, `chrono`, `anyhow`, `phf` (sorted slice + binary search), tokio `rt-multi-thread`/`full`, UPX. CLI: `std::env::args` elle (3 komut, 3 flag). JSON ve SSE: elle yazılmış span scanner; tool-arg tam yürüyüşü de aynı scanner. Allocator: sistem; hot path allocation'sız (yeniden kullanılan buffer, retained cap 1 MB).
- **proto r06 §2'ye itiraz (`config.toml`, 4 anahtar):** chair (d) zaten kapattı; teknik gerekçe de kayda geçsin: `toml`+`serde` ~300-400 KB ve ikinci bir parser yüzeyi. `terms.txt` = `lines()`.
- **detect r06 §5'e TESLİM (ulusal mobil):** "hit fırtınası" iddiam çıplak digit-run + DOB içindi; desen-önce/context-sonra tasarımda maliyet VKN sınıfı. Hakem ölçüm: <= %5 scan artışı ve 0 hard-negative FP ise açık.
- **detect r06 §3'e not:** literal başına 8 varyant => 100 satır = 800 literal; bu AC Teddy değil DFA olur (0.5-2 GB/s, 02 §5). AC-A'dan AYRI kalmalı; `terms.txt` cap 512 satır, aşım başlangıçta hata.

## 2. CI gate'leri (aşım = exit 2). PR'da deterministik olanlar + passthrough'a göre ORAN; mutlak süreler pinli referans makinede gecelik
| Metrik | Gate |
|---|---|
| Binary, stripped | linux-musl x64/arm64 <= 5.0 MB; macOS <= 5.0 MB; Windows <= 6.0 MB; npm platform paketi <= 2.5 MB sıkıştırılmış |
| RSS | açılışta <= 6 MB; ilk request sonrası idle <= 10 MB; 2 MB gövde sırasında tepe <= 20 MB; 100 x 2 MB sonrası idle <= 14 MB |
| Idle | 60 s'de 0 wakeup, 0 ms CPU, 0 syscall (tek `epoll_wait`/`kevent` bloğu); `/proc/<pid>/status` ctx-switch farkı 0 |
| Added latency p50 / p99 (son request byte'ı -> upstream'e ilk byte, loopback mock) | 10 KB: 0.2 / 1 ms; 200 KB: 2 / 5 ms; 2 MB: 20 / 35 ms |
| TTFT added (response) | p50 <= 0.1 ms, p99 <= 1 ms; `[` içermeyen event <= 2 us CPU |
| Scan throughput (Tier 0 tam pipeline + vault-pass, tek core, temiz korpus) | >= 150 MB/s; opak base64 atlama >= 1 GB/s |
| Başlangıç | `run` -> child exec <= 10 ms; ilk request'te automaton derleme <= 5 ms |
| Bağlantı | ardışık request'lerde yeni TLS handshake = 0 (pool idle 60 s) |
| Regresyon | herhangi bir satırda > %10 kötüleşme PR'ı düşürür; pack/kural başına <= %5 |
**Incremental scanning — soruya cevap: tur N asla O(yeni byte) olamaz.** Gövde her turda baştan alınır, decode edilir ve yeniden yazılır; taban O(toplam byte), memcpy hızında. Cache'in kazandırabileceği tek şey tarama: 150 MB/s yerine hash hızı (SHA-256 ~1.5 GB/s SHA-NI ile, onsuz ~0.4 GB/s) => 2 MB'ta ~13 ms -> ~2-5 ms. Karar: **v0.1'de Tier 0 cache'siz** (2 MB p99 35 ms, saniyeler süren bir LLM çağrısında gürültü); `keyed_hash -> span list` cache yalnız NER window'ları ve assistant-origin leaf'ler için, **cap 8 MB**, <= 48 B/entry, eviction'da uyarı. Tier 0 cache'i ancak 2 MB gate'i tutmazsa ve prefix-zincirli anahtarla (`h_i = H(h_{i-1} || leaf_i)`; vault-pass sonucu konuma bağlı olduğu için düz leaf-hash YANLIŞ olur) eklenir.
Bilinen tavan: gövde tamamen buffer'lanır, tepe RSS ~3x gövde (sec cap 64 MB => ~200 MB geçici). Streaming splice v0.2 adayı.

## 3. NLP sidecar bütçesi ve spike go/no-go
| Kalem | Hedef | No-go |
|---|---|---|
| Model (int8 ONNX, tek dosya) | <= 60 MB (detect r03 vocab-pruned) | > 120 MB |
| Sidecar binary + runtime | <= 25 MB | > 40 MB |
| RSS yüklüyken / boşta | <= 250 MB / 0 (process yok) | > 300 MB |
| Thread | <= 2, `allow_spinning=0`, `nice +5`; GPU/NPU yok | - |
| Hız (2 thread, referans laptop) | <= 40 ms / 1K char; soğuk yükleme <= 800 ms | > 80 ms / 1K |
| Tipik tur (<= 2 KB yeni uygun metin) | p50 <= 150 ms; tool turunda +0 ms (cache hit) | p50 > 300 ms |
| Prefilter | tool_result byte'larının <= %10'u modele gider, etiketli span'lerin >= %95'i korunur | - |
| Enerji | arka plan işi sıfır; 1 saatlik tipik oturumda <= 30 CPU-saniye; 120 s işsizlikte exit | - |
| Kalite (detect/advocate şartı) | script başına PERSON precision >= 0.90, TR recall >= 0.70 | tutmayan script'te kapalı |
Herhangi bir no-go => `names` komutu shipping'e girmez; isim koruması `terms.txt` ile kalır. Core gate'leri model kurulu/kurulu değil aynı sonucu vermelidir.

## 4. Build / release
- **Target'lar:** `x86_64`/`aarch64-unknown-linux-musl` (statik), `aarch64`/`x86_64-apple-darwin`, `x86_64-pc-windows-msvc`. **advocate r06'ya kısmi itiraz ("Windows v0.2"):** destek etiketi v0.2 olabilir ama Windows build + size gate'i ilk günden CI'da koşmalı; sonradan eklenen target `ring`/process koduyla çürümüş gelir.
- **Profil:** `lto="fat"`, `codegen-units=1`, `panic="abort"` (panic = process ölür = fail-closed), `strip="symbols"`; `opt-level` "s" mi 3 mü M0 ölçümü seçer, `memchr`/`aho-corasick`/scanner için per-crate `opt-level=3`. x86-64 baseline + runtime SIMD tespiti (AVX2 şart değil).
- **Reproducible:** `rust-toolchain.toml` pinli, `--locked`, `--remap-path-prefix`, `SOURCE_DATE_EPOCH`; CI aynı commit'i iki kez derleyip sha256 karşılaştırır (imzalama öncesi). Action'lar SHA ile pinli, OIDC trusted publishing, `cargo-deny` (bans + license) + `cargo-audit` (06 §5). `cargo-dist` yok: düz build matrisi + npm optionalDependencies yeter.
- **advocate r06 "tek kanal npm":** kabul, bir kayıtla: JS bin shim her `run`'a Node açılışı ekler [U]; <= 10 ms başlangıç gate'i binary içindir, README bunu ayrı yazar. Release tarball'ı zaten üretildiği için ikinci kanal bedava.

KARAR ÖNERİSİ:
1. Stack: tokio current-thread + hyper h1 + rustls/ring + platform-verifier + aho-corasick/memchr + ruzstd/flate2; kripto yalnız `ring`; `regex`, `serde*`, `toml`, `clap`, `reqwest`, `h2` cargo-deny ile yasak.
2. Gate'ler §2 tablosu (<= 5 MB, <= 10 MB idle RSS, 0 wakeup, 200 KB p99 <= 5 ms, >= 150 MB/s); Tier 0 cache'siz, span cache 8 MB yalnız NER + assistant leaf.
3. Sidecar §3 no-go tablosuna bağlı; 5 target ilk günden CI'da, reproducible build çift-derleme kontrolüyle.
