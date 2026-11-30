# R06 — detect: kapsama + kullanıcı yüzeyi (locale seçimi, literal liste, FP/FN bildirimi) — [E] = kendi tahminim
## 0. Chair kararına tepki: KABUL, tek mekanizma = proto'nun isim zehirlemesi
- **R5'teki "güvenli-hata no-op rewrite" önerimi geri çekiyorum (r05-proto §1'e teslim).** `<ad>__REDACTION_BLOCKED` stateless: journal istemez, argüman şemasından bağımsızdır (Codex argv dizisi, PowerShell, MCP — r05-advocate'in rewrite'a itirazı), upstream byte'ları aynen kalır. Rewrite ise ajan başına `command` şeması + RAM'de orijinal byte ister. Şart proto'nun kendi gate'i: her client'ta "bilinmeyen tool → çalıştırmadan hata döner" fixture'ı; geçmeyende keep + not.
- **R5'teki "TOOL_READ secret shell'de her zaman block" hücremi de bırakıyorum:** r05-advocate'in `psql "postgres://u:[[SECRET_x]]@h/db"` senaryosu da benim `$VAR` varsayımım da ölçülmedi; izin istemi açıkken inert restore makul orta yol, 5 `.env` görevi karar versin.
- **Tek kayıt düşüyorum (itiraz değil, ölçüm isteği):** "inert olmayan değer → block" PII'de dile göre çarpık vurur: `O'Brien`, `D'Angelo`, `Müller & Söhne`, `Apt #4`. TR'de sorun yok (apostrof eki span dışında, gövde inert). Çıkış özetinde `block: non-inert` sayacı **tip bazında** tutulsun; ADDRESS'te sıklaşırsa kural yeniden açılır.
## 1. Kapsama (koltuğumun oyu; ayrıntı proto'da)
- **Sıra:** Anthropic Messages → Responses SSE → Chat → Gemini (fixture şartlı). Detection dialect'ten bağımsız; bağımlı olduğu tek şey **leaf haritası** (r02-proto §2).
- **Codex:** zstd decode v0.1'de zorunlu (yoksa fail-closed = Codex hiç çalışmaz); WebSocket temiz ret + `doctor` `supports_websockets=false` yazar.
- **MITM: v0.1'de yok, sonrası için de detection gerekçesiyle karşıyım.** Cursor/Windsurf/Amp zarfı belgesiz: leaf haritası yoksa context-gated sınıf çalışamaz (hangi byte metin?), restore hiç yapılamaz; elde kalan "ham byte'ta prefix secret ara, bulursan kes" olur. Bu ürünün vaadi değil.
- **README dürüstlüğü iki tablo:** (a) client × {korunuyor / korunmuyor}; (b) entity × locale × {ölçülen recall, precision}. "7 dil" ifadesi yalnız (b) tablosuyla birlikte kullanılır; isim/adres satırı `names on` yoksa "maskelenmez".
## 2. Locale seçimi: 7 pack HER ZAMAN açık — flag yok, auto-detect yok
- **µs maliyeti ≈ 0:** pack'ler AC'ye literal eklemez (R2); digit-run pass ortak. Fark yalnız aday başına ek validator: 11 hane → TCKN + Steuer-ID, 12 hane → My Number + Aadhaar (~20 ns'lik checksum'lar); context araması yalnız checksum geçerse. Tek pack'e göre toplam ek < %5 [E; pack gate'i zaten bunu ölçüyor].
- **FP maliyeti, context'siz sınıf için hesap:** rastgele 11 haneli sayıda TCKN ≈ %1.0; Steuer-ID ≈ %0.4 (tekrar kuralını sağlayan dizilim ≈ %3.8 × checksum 1/10) [E]. Yani tüm pack'ler açıkken ≈ %1.4, yalnız TR ile %1.0: **+0.4 puan**. Context'li sınıflar tetikleyici ister, locale'ler arası FP eklemez.
- **Auto-detect reddi:** `$LANG` geliştirici makinesinde çoğunlukla `en_US`; Türk geliştirici Alman müşteri verisiyle çalışır. Metinden dil tahmini ise redaction'ı tahmine bağlar. r01-advocate ("locale seçtirmek config'dir") haklıydı.
- **Kullanıcının kaçış yolu kural kapatmak değil, değer muafiyeti:** `allow` satırı (aşağıda). Tip/locale kapatma anahtarı v0.1'de yok.
## 3. Kendi isim/terimleri: tek opsiyonel dosya, user-level
`~/.config/<tool>/terms.txt` (0600; repo içinden okunmaz — r05-sec md.3). Satır biçimi: `mask Ayşe Yılmaz` / `allow 12345678901`. CLI eşdeğeri `--mask "…"`. Dosya yoksa davranış değişmez. Yüklemede, literal başına **deterministik varyant üretimi** (case-insensitive automaton yok; en çok 8 varyant):
1. Yazıldığı gibi; BÜYÜK ve küçük harf **hem TR hem genel kuralla** (`Deniz` → `DENİZ` + `DENIZ`, `deniz`; `Işık` → `IŞIK`, `ışık`, `isik`). Dilin Türkçe olup olmadığı tahmin edilmez, ikisi de üretilir.
2. ASCII katlama: `ş ğ ı ö ü ç ñ ß ä` → `Ayse Yilmaz`; DE için ikinci biçim `Mueller`. E-posta local-part'ı, git author ve kullanıcı adlarındaki yazımı yakalar (~40 girişli tablo).
3. Sınır: Latin literal iki yanda alnum olmayan sınır ister; apostrof sınırdır (`Ayşe'nin` eşleşir, ek dışarıda). Han/Kana/Hangul/Devanagari literal sınır istemez (`田中さん`, `김민수는`), en az 2 karakter.
4. Bölme yok: `Ayşe Yılmaz` yalnız tam hâliyle eşleşir; tek başına `Ayşe` istenirse ayrı satır. Latin < 3 harf reddedilir (child başlamadan önce hata; o an tty serbest).
5. Bilinçli miss, README'de: apostrofsuz çekim (`ayşenin`), NFD yazım, translitere Hintçe/Japonca adlar (kullanıcı iki yazımı da ekler).
Tip `[[TERM_id]]` (kişi mi şirket mi bilinmez). Literal'ler vault-pass AC'sine girer (r03-perf), her rolde aranır.
## 4. FP/FN bildirimi: değer göndermeden korpus büyütme
- **`<tool> scan <dosya|->`** — aynı engine, kullanıcı elle çağırır, hiçbir yere bağlanmaz. Her hit için: `rule_id`, tip, geçen checksum, eşleşen tetikleyici kelime ve **şekil imzası**: rakam → `9`, büyük → `A`, küçük → `a`, diğer harf → `x`, noktalama aynen; ±20 karakter bağlam da aynı şekilde katlanmış. Örn. `tr.tckn | 99999999999 | ctx: "aaaa_aa: " | checksum ok`.
- **FP:** kullanıcı bu satırı issue şablonuna yapıştırır. **FN:** `scan --expect NATID` → "en yakın kural `kr.rrn`, şurada düştü: context yok / checksum / sınır". İmza değersizdir; korpus generator'ı ondan aynı şekilde checksum-geçerli sentetik fixture üretir. Her rapor = hard-negative veya recall korpusuna bir satır.
- **Sessiz sinyal:** çıkış özeti ve `--log` sayıları `rule_id` bazında verir (`NATID ×41 (tr.tckn)`); TCKN'siz bir repoda 41 = kullanıcının kendi görebileceği FP alarmı. Telemetry yok.
- `scan` ayrıca eval harness'in CLI'sidir (R1'deki release gate'i aynı komutla koşar); ek kod değil.
## 5. R5'ten kapanışlar
- **r05-advocate'e teslim:** `count` sınıfı yok, home-path kullanıcı adı OFF (tur başına yüzlerce placeholder; r05-proto da survival riskini söyledi). Context'siz adaylar yalnız `--log`'da.
- **r05-sec md.2'ye teslim:** `sk_test_`/`rk_test_` maskelenir (R5 allowlist'imden çıkar; maskelemenin bedeli 0). md.5 (hex muafiyeti yalnız hash bağlamında) ve md.7 (vault zehirlemeye karşı yayılım koşulu) kabul.
- **r05-perf'e itiraz ("ulusal telefon OFF: her adayda context araması = hit fırtınası"):** tasarımımda arama her digit-run'da değil, ulusal mobil deseni geçtikten sonra yapılır (`05` + 11 hane, `01x-…`, `0[789]0-…`); maliyet VKN ile aynı sınıf. TR/JA/KO/IN metninde telefon ezici çoğunlukla `+CC`'siz yazılır [E], yani OFF = bu locale'lerde PHONE recall'u düşük. Çoğunluk karşı; hakemi ölçüm olsun: hard-negative'de 0 FP ve ≤ %5 maliyet tutarsa açık, tutmazsa OFF.
KARAR ÖNERİSİ:
1. Chair tablosu + isim zehirleme kabul; `block: non-inert` tip bazında sayılır. MITM yok; README iki tabloyla (client kapsaması, entity × locale ölçümü).
2. 7 pack hep açık, locale flag'i yok; kullanıcı yüzeyi tek opsiyonel `terms.txt` (`mask` / `allow`, TR-duyarlı varyant üretimi).
3. `<tool> scan` şekil imzasıyla değersiz FP/FN raporu üretir ve eval harness'in kendisidir; ulusal mobil kuralı ölçüm gate'ine bağlanır.
