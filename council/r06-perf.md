# R06 — perf — entegrasyon kapsamı ve kullanıcı yüzeyi

Boyut/süre rakamları [U] bütçedir; M0 skeleton ölçümüne kadar hiçbiri README'ye girmez.

## 0. Chair kararına tepki: KABUL, mekanizma = proto'nun isim zehirlemesi
- **R5'teki "block hücresi yok" itirazımı geri alıyorum.** Kanıtım "start event'i çoktan gitti => stream hatası => retry döngüsü" idi; proto r05 §1 tool block'unu (start dahil) stop'a kadar tutarak bunu çürüttü. Tutma maliyeti: shell/net argümanı tipik < 2 KB, cap 256 KB; kullanıcıya gecikme 0 (client stop'tan önce çalıştırmaz).
- **Tek mekanizma: `<ad>__REDACTION_BLOCKED` (proto r05 §1), sec/detect'in başarısız no-op rewrite'ı değil.** Gerekçe: (i) stateless — upstream byte'ları değişmez, sonraki request'te son ek sökülür; rewrite ise model çıktısını değiştirir ve `hash -> orijinal byte` RAM journal'ı ister (detect r05 bunu kendisi yazıyor); (ii) şemadan bağımsız — her dialect'te tool adı var, `command` alanı her ajanda yok (rewrite MCP/bilinmeyende "üretilemez"); (iii) tek kod yolu, exit kodu/quoting tartışması yok.
- **Şartım (ölçülmemiş varsayım):** "client bilinmeyen tool'u çalıştırmaz, hata `tool_result`'ı döner" iddiası ajan başına fixture ile doğrulanmalı (Claude Code, Codex, Gemini CLI). Doğrulanmayan ajanda o hücre `keep`'e düşer; rewrite'a değil.

## 1. Kapsam
- **Dialect sırası (sıralı, paralel değil):** Anthropic Messages (+`count_tokens`) -> OpenAI Responses SSE -> Chat Completions -> Gemini. İlk üçü v0.1; Gemini v0.2 (alan adları ve `thoughtSignature` hâlâ [U], 04 §2.4). Her adapter conformance suite yeşil olmadan sıradakine geçilmez (advocate r01). Adapter başına kod maliyeti onlarca KB; boyut bütçesini (<= 5 MB) tehdit etmez.
- **Codex zstd:** ingress decode-only, pure-Rust `ruzstd` (C `zstd` crate'i değil: cross-compile + boyut) + gzip için `miniz_oxide`. Magic-byte sniff (headerless zstd, 04 §5.3). Decompressed cap 64 MB, aşım = native 400. Brotli/bilinmeyen = 415. **Upstream'e yeniden sıkıştırma:** yalnız client gzip gönderdiyse ve gövde > 64 KB ise gzip level 1 (2 MB'ta ~20-40 ms CPU [U]; proto r01 §7'nin yavaş uplink argümanı geçerli). zstd re-encode yok: Codex gövdesi identity gider.
- **WebSocket: v0.1'de frame proxy yok.** Bedeli perf sorunudur: Codex 5-75 s reconnect dener (04 §2.3). Bu yüzden `run -- codex` WS'i launcher'da kapatır (`supports_websockets=false` override; CLI'dan geçirilebildiği [U] => fixture); Upgrade isteğine anında 426. WS frame proxy v0.2, yalnız ölçülen başlangıç cezası > 1 s kalırsa (tungstenite-sınıfı bağımlılık + ikinci restorer yolu).
- **HTTPS MITM / local CA: core'da ASLA.** Maliyet: rustls server yarısı + sertifika üretimi (~0.5-1 MB) + istemci tarafı h2 (+0.62 MB, 05 §5) + CONNECT. Fayda ~0: Cursor/Amp prompt'u vendor backend'inde derler, payload proprietary (04 §1); şifreyi çözsek bile tarayacak bilinen alan yok. Yani bu "sonra" değil, yanlış araç.
- **README (dürüst tablo, ilk ekranda):** Korunan (base-URL): Claude Code, Codex, Aider, SDK'lar; `serve` ile Cline, Continue, OpenCode, Zed, Goose; Gemini CLI v0.2. **Korunmayan:** Cursor, Windsurf, Amp, Copilot-hosted modeller, Claude Code telemetry'si (04 §5.8), image/PDF içeriği. "All agents" = "base URL kabul eden tüm ajanlar"; gerisi için tek cümle: "bu ajanlar veriyi vendor sunucusuna yollar, yerel proxy göremez."

## 2. Kullanıcı yüzeyi (3 komut, 0 config dosyası)
| Komut | Davranış |
|---|---|
| `<tool> run -- <ajan> [args]` | ephemeral 127.0.0.1 port, env yalnız child'a, child ile çıkar. Başlangıç yükü <= 10 ms (automaton ilk request'te lazy derlenir), ağ erişimi yok. |
| `<tool> serve [--port N]` | IDE eklentileri (Tier B) için foreground process; base-URL satırlarını stdout'a basar (tty kendisinin). Service installer yok. Idle: 0 wakeup, <= 10 MB RSS. |
| `<tool> names on\|off` | sidecar + model kurulumu (advocate r03); ancak bir aday TR/JA/KO/HI ölçümünü geçince shipping. |
Flag'ler: `--mask <literal>` (tekrarlanır) / `~/.config/<tool>/mask.txt` (satır başına literal), `--strict`, `--dry-run`, `--log <dosya>`, `--sink <ad>=local|shell|net`.
- **Config dosyası YOK — proto r05 §3 (`sink.<ad>` user config) ve 05 §1 (TOML) önerilerine itiraz.** `toml` + `serde` ~300-400 KB [U] ve bir parse hata yüzeyi; v0.1'de ayarlanacak şey 5 flag. `mask.txt` parser'ı `lines()`. Kalıcı ayar isteyen shell alias yazar. Ayrı `env` ve `doctor` komutları da yok: `serve` çıktısı + README snippet'i aynı işi görür.
- **Disk: v0.1'de 0 byte — sec/advocate/detect çoğunluğuna TESLİM** (R4'teki "32 byte key her zaman" önerimi geri alıyorum). Resume = bir kerelik prefix kırılması; maliyeti gece koşusunda ölçülür, sonra yeniden açılır.
- **Kullanıcı neyi nerede görür** (advocate r04 §2: child çalışırken tty'ye 0 byte — katılıyorum):
  - Çıkış özeti, child kapandıktan sonra stderr'e 2 satır: `masked: 3 secret, 1 email, 2 natid | blocked: 1 | unrestored: 0` ve `scan p99 0.4 ms/100 KB, added latency p99 2.1 ms, peak RSS 9 MB`. İkinci satır şart: kategorideki hiçbir proje tekrarlanabilir rakam yayınlamıyor (01 §6.6); ölçüm kullanıcının kendi makinesinden gelsin.
  - `--log`: değersiz JSONL (tip, kural id, rol, aksiyon, süre). Request başına tek buffered `write`, fsync yok. `serve` modunda özet yalnız çıkışta; control/status endpoint'i yok (sec r01 §8).
- Dağıtım: tek statik binary; `npx` sarmalayıcı opsiyonel (Node açılışı her `run`'a ~100+ ms ekler [U], default yol olmamalı).

KARAR ÖNERİSİ:
1. Chair tablosu kabul; block = proto'nun isim zehirlemesi (stateless), ajan başına fixture ile doğrulanmak şartıyla; doğrulanmayan ajanda `keep`.
2. v0.1 = Anthropic -> Responses SSE -> Chat; zstd/gzip decode pure-Rust, WS launcher'da kapatılır, MITM asla; README'de "korunmayan ajanlar" tablosu ilk ekranda.
3. Yüzey = `run`, `serve`, (sonra) `names`; config dosyası yok, 5 flag + `mask.txt`; görünürlük = çıkış özeti (ölçülen latency/RSS satırıyla) + `--log`.
