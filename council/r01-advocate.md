# R01 — advocate (DEVIL'S ADVOCATE + USER/DX): açılış pozisyonu

**Tez:** Bu kategoride 20+ proje var, hiçbiri kazanmadı (01 §1: en büyüğü 849 star, Docker + Python). Sebep detection eksikliği değil; kurulum ağır ve araç agent'ı bozuyor. Kullanıcı 10 dakikada siler. MVP'nin tek ölçütü: **tek komut, sıfır config, agent hiçbir şey fark etmiyor.**

## MVP scope (v0.1) — bundan fazlası YAGNI
1. **Tek komut:** `npx <tool> run -- claude`. Ephemeral 127.0.0.1 port, env sadece child'a, child ile birlikte çıkar (05 §7). Daemon, service installer, config dosyası YOK. Hedef: kurulumdan ilk korunan request'e < 60 sn.
2. **Dialect sırası, paralel değil:** önce sadece Anthropic Messages (SSE + `input_json_delta`). Conformance suite (her byte offset'te split, iki tur byte-identical prefix; 04 §3, §6.9) yeşil olmadan ikinci dialect yazılmaz. Sonra OpenAI Chat + Responses (SSE). Gemini v0.2: kanıtı [C]/[U] (04 §1, §2.4).
3. **Detection = sadece yüksek precision:**
   - Prefix'li secret: ~40 elle yazılmış validator (02 §3, §7 Stage 2). gitleaks'in 222 kuralının tamamı değil; long tail `regex-automata` ile +1-2 MB (02 §7) ve ölçülmemiş FP getirir.
   - Güçlü checksum'lı ID'ler, locale ayarı olmadan hepsi açık: TCKN, Steuer-ID, IBAN, DNI/NIE, GSTIN, kart (Luhn + prefix + test-card allowlist) (03 C.3).
   - Email (allowlist: `example.*`, `noreply@`, `git@`), DB URL password, PEM private key, JWT.
4. **Placeholder:** `[[TYPE_xxxxxxxx]]`, HMAC türevli, session-stable (04 §4.4). Forgery koruması bedavaya gelir; ayrı mekanizma istemez.
5. **Byte-splice + per-block frozen cache** (04 §4.3). Bu "feature" değil, var olma şartı.
6. **Çıkışta 1 satır özet:** `masked: 3 secret, 1 email, 0 restore hatası`. Değer görünmezse kullanıcı aracı tutmaz. Değerler asla yazılmaz.

## Açıkça OUT (README'de "korumuyoruz" başlığıyla)
- **İsim/adres tespiti — tier 1 gazetteer dahil.** `Deniz`, `Can`, `Mark`, `Will`, `Grace` kodda sürekli geçer (03 B.3); recall düşük, FP agent'ı bozar. Presidio REDACT'te 0.195 F1 (06 §2.7). "Multilingual" iddiamız v0.1'de dürüstçe "çok ülkeli ID + email" demektir, isim değil.
- **NER sidecar, ONNX, model download.** 107 MB+ ve TR/JA/KO/HI için kanıt sıfır (03 B.4).
- **Generic entropy maskeleme.** Tokenhush kapattı çünkü function calling'i bozdu (01 §5). En fazla sayaç.
- **Zayıf/checksum'sız pattern'ler default kapalı:** bare telefon, VKN, My Number, Aadhaar, RRN, plaka, posta kodu, DOB, IP, MAC (03 A.9; Presidio bunları FP yüzünden default'tan çıkardı, 2.2.359).
- **Sink-aware restore tablosu / shell heuristic'i** (06 §2.6). Shell opak; `curl` + placeholder görünce block = meşru `curl -H "Authorization: Bearer ..."` kırılır. 06'nın kendi tespiti: proxy bu saldırıyı ne yaratır ne durdurur. v0.1: her yere restore, README'de açıkça yaz.
- MITM/CA, Cursor/Windsurf/Amp, WebSocket, Bedrock SigV4, image/PDF OCR, format-preserving fake, vault persistence + keychain + mlock (06 §2.8: vault persist gerekmez), per-project config, country pack'lerin data dosyası olarak yüklenmesi, bulk-data block class, compliance iddiası.

## Karşı çıktığım iki "makul" fikir (itiraz bekliyorum)
- **Dry-run'ı first-run default yapmak (06 §3.3):** hayır. Tek komut çalıştıran kullanıcı korunduğunu sanar, korunmaz. Default = yukarıdaki dar set için mask açık. `--dry-run` flag olarak kalır.
- **Country pack = config:** locale seçtirmek config'dir. Güçlü checksum'lılar (TCKN iki kontrol ≈ 1/100, IBAN mod-97) herkese açık kalabilir; zayıflar hiç girmesin.

## En büyük risk (benim koltuğumdan)
**Sessiz bozulma.** Determinism hatası 400 vermez; Claude Code thinking block'ları atıp retry eder (04 §4.3), cache miss faturayı katlar, kullanıcı sebebini bilmeden "bu araç yavaşlattı" der ve siler. İkincisi: bir lockfile hash'i veya git SHA maskelenir, model yanlış edit üretir. Bu yüzden iki gate pazarlık dışı: (a) `package-lock.json` / `Cargo.lock` / `go.sum` / git log / UUID dump / minified JS fixture'ında **0 redaction** (02 §7); (b) proxy'li ve proxy'siz prompt-cache hit oranı eşit (06 §4.3).
Not: 05'teki 3-4.5 MB binary ve 3-8 MB RSS rakamları [U]; skeleton ölçülmeden README'ye yazılmaz.

KARAR ÖNERİSİ:
v0.1 = `run --` wrapper + önce yalnız Anthropic dialect + ~40 prefix secret + güçlü checksum ID + email; isim/NER/entropy/sink-policy/config dosyası OUT.
Release gate: lockfile fixture'ında 0 FP, round-trip %100 byte-exact, cache hit oranı değişmez. Bunlar geçmeden ikinci dialect veya yeni detector eklenmez.
