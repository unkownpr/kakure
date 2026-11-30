# R06 — advocate: INTEGRATION COVERAGE & USER SURFACE

## 0. Chair kararına tepki: kabul, iki düzeltmeyle
Tabloyu kabul ediyorum (tool-read secret, izin istemi açıkken shell'e inert ise restore: R5 pozisyonum).
- **Block mekanizması: proto'nun isim zehirlemesi (R5 §1). sec'in no-op rewrite'ını reddediyorum**, dört somut nedenle: (1) `printf ... >&2; exit 97` POSIX'tir, PowerShell/cmd'de çalışmaz; (2) izin istemi açıkken kullanıcıya "şu printf'i onayla" sorulur, reddederse model mesajı hiç görmez; (3) tool başına `command` şeması gerekir (Codex argv dizisi), MCP/bilinmeyende uygulanamaz; (4) `hash -> orijinal byte` journal'ı ister. İsim zehirleme: şema yok, journal yok, izin istemi yok, argüman = upstream byte'ı.
- **Düzeltme 1 — "keep + not" hücrelerini de BLOCK yap.** Mekanizma tool'dan bağımsız olduğuna göre iki ayrı ret yolu (keep+not, block) tutmanın gerekçesi kalmadı. Keep, MCP `write_file`'a placeholder yazdırır (sec R5 bunu "bilinen bedel" diye sayıyor); block yazdırmaz. Tek ret yolu = daha az kod, daha az test.
- **Düzeltme 2 — fallback açıkça yazılsın:** "bilinmeyen tool -> çalıştırmadan hata, döngü sürer" fixture'ı (proto R5 gate, hâlâ [U]) bir client'ta geçmezse o client'ta ret = keep + not. Fixture M0'da koşar; geçmeden bu karar kilitlenmez.
- Yan fayda: kullanıcı ajan ekranında `Bash__REDACTION_BLOCKED` görür. tty'ye yazmadan canlı görünürlük (R4 §2 sorunum) böylece çözülüyor.

## 1. Kapsam: "tüm ajanlar" için dürüst cevap
**Cursor'suz çıkmak ihanet değil, tek dürüst seçenek.** Cursor/Windsurf/Amp/Copilot-hosted prompt'u vendor backend'inde, belgelenmemiş zarfla kurar (04 §1). MITM şifreyi açar ama biçim bilinmez ve değişkendir; yani root CA kurdurup yine koruyamayız. Bu "sonra yaparız" değil: **MITM modu = asla** (v0.1 değil, roadmap'te de değil). Vendor biçimi belgelerse yeniden açılır.
README'de üç etiket, tek blended "destekler" listesi yok:
| Etiket | Ajanlar | Anlamı |
|---|---|---|
| **Test edildi** (CI fixture'ı var) | Claude Code, Codex, Aider; fixture yeşilse Gemini CLI | `run -- <ajan>` |
| **Beklenir** (aynı dialect, fixture yok) | Cline, Continue, OpenCode, Zed, Goose, SDK'lar | `serve` + base URL'i elle gir |
| **Korunamaz** | Cursor, Windsurf, Amp, Copilot-hosted modeller | hiçbir yerel proxy koruyamaz |
README cümlesi: *"API base URL'i ayarlanabilen her ajanla çalışır. Cursor, Windsurf, Amp ve Copilot'un kendi modelleri korunmaz: bunlar context'i yerel araçların göremeyeceği şekilde vendor sunucusuna yollar. Aksini vaat eden araç makinene root CA kuruyordur."*
- **Dialect sırası:** Anthropic Messages -> OpenAI Responses (SSE) -> Chat Completions -> Gemini. v0.1.0 ilk üçü yeşilken çıkar. Gemini yeşil değilse `run -- gemini` **çalışmayı reddeder** ("henüz korunmuyor"); sessizce korumasız çalıştırmaz.
- **Codex zstd: v0.1'de şart** (ChatGPT login'de default, 04 §5.3); decode-only `ruzstd`. Upstream'e identity. proto R1'in "upstream'e yeniden gzip'le" önerisi ölçülene dek yok.
- **WebSocket: v0.1'de yok.** `run -- codex` komut satırı override'ı ile (`-c ...supports_websockets=false`, [U]: doğrulanmalı) WS'i kapatır; kullanıcının config dosyasına **yazmaz**. Upgrade isteği gelirse anında temiz ret.
- **Açık delik (proto doğrulasın):** Claude Code background agent'ları yalnız settings dosyasındaki env'i görür (04 §1). Wrapper'ın child env'i onlara ulaşmıyorsa doğrudan upstream'e gider, korumasız. Doğrulanana dek README'de yazılır.

## 2. User surface — tamamı bu
| Komut | Ne yapar |
|---|---|
| `<tool> run -- <ajan> [args]` | Ephemeral 127.0.0.1 port, env yalnız child'a, child ile çıkar. Ana yol. |
| `<tool> serve [--port N]` | Ön planda dinler, açılışta ajan başına yapıştırılacak base URL'leri basar. IDE eklentileri için; onsuz "Beklenir" satırı boş kalır. Daemon, service installer yok. |
| `<tool> scan <dosya\|->` | Dosyayı maskeleyip stdout'a basar, hiçbir yere göndermez. Güven kazanmanın ve `--mask` listesini denemenin tek yolu; `--dry-run` modunun yerine geçer. |
Bayraklar: `--mask "<literal>"` (tekrarlanır), `--log <dosya>` (değersiz), `--strict`. Başka yok.
**Kestiklerim:** `doctor` ve config snippet yazıcısı (proto R1 md.8; `serve` zaten basıyor), `env` komutu, `report` komutu, TOML config, proto R5 §3'ün `sink.<ad> = ...` ayarı (tablo binary'de; yanlışsa issue açılır), allowlist ayarı, daemon, auto-update, telemetry, ilk çalıştırma sihirbazı, `names on` (R3 şartı: model TR/JA/KO/HI setinde ölçülene dek komut yok).
**Tek opsiyonel dosya:** `~/.config/<tool>/mask.txt`, satır başına bir literal. Yoksa hiçbir şey değişmez.
**Sıfır config upstream:** kullanıcının shell env'inde `ANTHROPIC_BASE_URL` / `OPENAI_BASE_URL` zaten varsa upstream odur (kurumsal gateway), yoksa resmi adres. **sec R1 md.1'e itiraz** ("upstream binary'de hard-coded allowlist"): gateway arkasındaki her kullanıcıyı config yazmaya zorlar. CVE-2026-21852 sınıfı project-level ayardan gelir; yalnız process env okunur, project dosyası okunmaz.
**Maskeleneni nerede görür:** child çıkınca (tty artık bizim) 3 satır: `maskelenen: 4 secret, 2 email, 1 TCKN` / `restore: 9, bloklanan tool çağrısı: 1, restore edilemeyen: 0` / `korunmayan: 2 görsel (taranmadı)`. Canlıda yalnız zehirli tool adı. Değer asla.
**Install: tek kanal = npm** (`npx <tool> run -- claude`). Hedef kullanıcıda Node zaten var: Claude Code, Codex, Gemini CLI npm ile dağıtılıyor (05 §7). Platform başına optionalDependency, postinstall indirme yok, provenance'lı trusted publishing (06 §5). Homebrew, winget, cargo, `curl | sh`: istek gelince. **Platform:** macOS arm64/x64, Linux x64/arm64. Windows v0.2 (process/sinyal farkı + test edilmemiş ajan davranışı); README yazar.

KARAR ÖNERİSİ:
1. Block = isim zehirleme, tüm ret hücrelerinde tek yol; client fixture'ı geçemezse o client'ta keep + not. MITM asla; README üç etiketli tablo.
2. v0.1 = Anthropic -> Responses SSE (+zstd decode) -> Chat; Gemini yeşilse dahil, değilse `run` reddeder; WS yok.
3. Yüzey = `run`, `serve`, `scan` + 3 bayrak + opsiyonel `mask.txt`; tek kanal npm; Windows v0.2.
