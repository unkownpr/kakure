# R07 — SEC / RED TEAM: stack kilidi — bağımlılık yüzeyi, TLS güveni, sertleştirme, release dürüstlüğü
Sayıların hepsi [U] bütçedir (05: hiçbir şey ölçülmedi); M0 skeleton'ında `cargo metadata` ve ölçümle sabitlenir.

## 1. Core crate listesi (kilit) ve yasaklar
| İş | Crate (feature) | Not |
|---|---|---|
| Runtime / HTTP | `tokio` (rt, net, time, io-util; `macros` yok), `hyper` 1.x (http1, client, server), `hyper-util`, `http-body-util`, `bytes` | current-thread (05 §1) |
| TLS (yalnız client yarısı) | `rustls` (ring provider, tls12+tls13), `tokio-rustls`, `webpki-roots` | aşağıda §2 |
| Kripto | `ring` (hmac, rand, constant_time) — rustls ile zaten link'li; ayrı `rand`/`sha2`/`hmac` crate'i yok | perf r02 ile aynı |
| Tarama | `aho-corasick`, `memchr` | regex yok (R2 kararı) |
| Sıkıştırma | `miniz_oxide` (gzip decode + level-1 encode), `ruzstd` (decode-only) | ikisi de pure Rust |
| Hijyen | `zeroize`, `libc` (yalnız `sys` modülü) | |
- **Bütçe (CI gate, exit 2):** direct ≤ 14, `Cargo.lock` toplamı ≤ 70 crate; yeni crate içeren PR, repo'daki `deps.allow` dosyası aynı PR'da güncellenmemişse kırılır (lockfile diff'i görünür review konusu olur). `cargo deny`: yalnız crates.io kaynağı, git dependency yok, advisory = fail, lisans allowlist'i.
- **Yasak (core):** `regex`/`regex-automata`, `serde`/`serde_json`/`toml` (chair: tek dosya `terms.txt`, parser = `lines()`; tool-arg "tam parse" mevcut span scanner'ı kullanır), `reqwest`, `axum`, `clap`, `openssl`/`native-tls` ve `ring` dışındaki her `*-sys`, `tracing`/`log` (body'nin kazara loglanacağı altyapıyı hiç kurma), ağa çıkan `build.rs`, h2, WS, ONNX.
- **Kod kuralları (bedeli ~0):** kendi crate'lerimizde `#![forbid(unsafe_code)]`, tek istisna ≤ 30 satırlık `sys` modülü (rlimit/prctl). Vault ve key tiplerinde `Debug`/`Display` **yok** (`{:?}` ile sızıntı derlenmez). `overflow-checks = true` release'te de: offset-map aritmetiğinde taşma = yanlış splice = sızıntı; `panic = "abort"` ile fail-closed olur (~%1-2 CPU [U], ölçülsün). Panic hook yalnız dosya:satır basar, mesaj formatlamaz.
- `regex` ve `serde_json` **dev-dependency** olarak kalır (differential fuzz oracle'ı, R2); fuzz hedefleri: span scanner, SSE framer, restorer DFA, gzip/zstd sınırları, her validator. PR başına hedef başına 60 s.

## 2. TLS güven kökü: `webpki-roots` + ek CA dosyası — 05 §1'in `rustls-platform-verifier` önerisine itiraz
- **Parite ilkesi:** proxy, sardığı ajanın güvenmediği hiçbir şeye güvenmemeli. Node tabanlı ajanlar OS trust store'u değil gömülü Mozilla köklerini + `NODE_EXTRA_CA_CERTS`'i kullanır [M]; OS store'a geçersek kullanıcı hesabına kurulmuş herhangi bir CA (kurumsal inceleme, adware) API trafiğini — placeholder'lar + `Authorization` — açabilir hale gelir; ajan tek başınayken açamıyordu. Ayrıca platform-verifier macOS/Windows/Linux için üç ayrı bağımlılık ağacı getirir (≈ +8-10 crate [U]) ve davranış OS'a göre değişir (05 §5).
- **Karar:** gömülü kökler; process env'inde `NODE_EXTRA_CA_CERTS` veya `SSL_CERT_FILE` varsa **eklenir** (replace değil). Kurumsal TLS-inspection kullanıcısı bu değişkeni ajan için zaten koymuştur. Başlamadan önce (tty henüz bizim) tek satır: `ek CA: <yol>`. Bedeli: kökler binary ile yaşlanır → release notunda kök listesi tarihi. `HTTPS_PROXY`/CONNECT v0.1'de yok (proto r06); görülürse başlangıçta uyarı.
- **advocate r06 §2'ye teslim, R6 "upstream sabit tablo" pozisyonumu yumuşatıyorum:** process env'indeki `ANTHROPIC_BASE_URL`/`OPENAI_BASE_URL` upstream olarak kabul; aynı parite: ajan bizsiz de oraya gidecekti. Şartlar: yalnız `https` (veya loopback), project dosyası okunmaz, başlangıçta `upstream: <host> (env)` satırı. R6'daki "env korumayı zayıflatamaz" kuralı şöyle daralır: *ajanın kendisinin de uyacağı* env'e uyulur; başka env yok.
- **ring:** boyut için kabul (perf). Dürüst not: post-quantum key exchange yok (05 §5); client doğrudan bağlansaydı PQ kullanıyor idiyse bu bir gerileme olabilir [U] → README "bilinen sınırlar".

## 3. Bellek, dump, DoS — her biri sabit maliyetli
- **Startup'ta 3 syscall (≤ 100 µs):** `RLIMIT_CORE=0`; Linux `prctl(PR_SET_DUMPABLE,0)`; macOS `PT_DENY_ATTACH`. İkinci etkisi daha önemli: aynı kullanıcıdaki process — yani **ajanın kendi Bash tool'u** — `/proc/<pid>/mem` veya `gdb -p` ile vault'u okuyamaz. `reveal` komutunu yasaklayıp (R3) bunu açık bırakmak tutarsız olurdu.
- **Zeroize:** vault değerleri ve session key `Zeroizing`; drop'ta sıfırlanır (çıkışta µs). **`mlock` yok** ve iddiası da yok: gövdeler hyper/rustls/allocator buffer'larından geçer, yalnız vault'u kilitlemek tiyatro olur. README: "swap/hibernation ajanın kendi belleğiyle aynı riski taşır." (06 §5'in mlock önerisini geri çeviriyorum.)
- **DoS sınırları = sayaç karşılaştırması, timer değil:** gövde ≤ 64 MB (`Content-Length` büyükse okumadan 413; chunked'da koşan sayaç). Decompress: streaming, çıktı sayacı ≤ 64 MB **ve** ilk 1 MB'tan sonra oran > 100× ise kes. JSON derinliği ≤ 128, header ≤ 64 KB, SSE event ≤ 16 MB, tool-arg buffer ≤ 256 KB (proto r05), bağlantı ≤ 64 (dolunca en eski idle kapanır — idle timer gerekmez).
- **Slowloris:** yalnız *istek ortasındaki* bağlantıda timer: header okuma 10 s, body okuma boşluğu 60 s. Boşta bekleyen bağlantıda timer yok → perf'in "idle wakeup = 0" gate'i bozulmaz. Saldırgan zaten loopback + token'sız olmak zorunda; token header parse edilince kontrol edilir.
- **Gate'ler:** 64 MB+1 gövde → 413, RSS artışı ≤ 1 MB; 1 MB→10 GB zstd bombası → ret, tepe RSS ≤ cap + 16 MB, ≤ 200 ms; fuzz çökmesi 0; R1 canary/netns/log-grep gate'leri; R6 listener gate'leri.

## 4. NLP sidecar (core bütçesine dokunmaz; core'un ona güveni sıfır)
- **Sandbox:** Linux'ta spawn sonrası `PR_SET_NO_NEW_PRIVS` + seccomp (socket/connect/execve/ptrace ret) + mümkünse Landlock ile model dizini read-only; `RLIMIT_AS` 1 GB, `RLIMIT_NOFILE` 16, `RLIMIT_CORE` 0. **macOS'ta syscall sandbox'ı v0.1'de yok** — README böyle yazar; orada güvence yalnız hash pinning'dir.
- **Pinning:** core release'i sidecar binary + ORT lib + model + tokenizer SHA-256'larını gömülü taşır; hepsi **bizim release'imizden** indirilir (üçüncü taraf URL = ikinci güven kökü). Tam hash `run` başına bir kez; 90 s idle-exit sonrası respawn'da (boyut, mtime, inode) hızlı yolu. Uyuşmazlık = fail-closed (R3).
- **Çıktı doğrulama (core'da, µs):** span'ler pencere sınırı içinde, sıralı, örtüşmesiz, etiket ∈ {PERSON, ADDRESS}; aksi protokol ihlali = sidecar öldürülür = fail-closed. Ele geçirilmiş model en fazla (a) fazladan maske (yayılım kuralı r05-sec md.7 sınırlar), (b) eksik maske (= model yok) üretebilir; değer çıkaramaz.
- Açıkken bütçe perf'in; benim şartım: core RSS/latency gate'leri sidecar yüklüyken de **aynı** kalır (ayrı satır olarak raporlanır, core satırına eklenmez).

## 5. Build / release: v0.1 için dürüst minimum
1. `--locked`, `rust-toolchain.toml` ile sabit toolchain, CI action'ları commit SHA ile pinli (litellm vakası: pinsiz Trivy → çalınan publish token'ı, 06 §5).
2. Uzun ömürlü publish token'ı yok: npm **trusted publishing (OIDC) + provenance**; her artefakt için GitHub build attestation + `SHA256SUMS`.
3. **Reproducibility iddiası yalnız Linux musl için ve yalnız gate'i varsa:** iki ayrı runner'da build, byte diff = 0. macOS (codesign) için iddia yok; yalnız provenance.
4. SBOM: release asset olarak CycloneDX (binary'ye 0 byte). Telemetry/auto-update yok.
5. **advocate r06'ya itiraz ("tek kanal npm, `npx <tool> run`"):** sürümsüz `npx` her cache-miss'te en yeniyi çeker = fiilî auto-update kanalı; ele geçirilmiş tek yayın anında herkese iner. README'deki her komut **sürüm pinli** (`npx <tool>@0.1.0 …` veya `npm i -g <tool>@0.1.0`); postinstall script yok (advocate ile aynı).

KARAR ÖNERİSİ:
1. Core = 14 direct / ≤ 70 toplam crate, `deps.allow` gate'i; regex/serde/toml/tracing/h2/openssl yasak; `forbid(unsafe_code)` + `overflow-checks` + Debug'sız vault tipleri.
2. TLS = rustls+ring + `webpki-roots` + env'den ek CA (parite ilkesi); upstream env'den kabul (https, başlangıçta görünür). Sertleştirme = 3 startup syscall + zeroize, mlock yok; DoS sınırları sayaç, timer yalnız istek ortasında.
3. Sidecar: Linux seccomp, hash-pinned kendi release'imizden, çıktısı core'da doğrulanır. Release: pinli toolchain/actions, OIDC provenance, SBOM asset, sürüm pinli kurulum komutları; reproducibility yalnız kanıtlandığı hedefte iddia edilir.
