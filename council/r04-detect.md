# R04 — detect: RESPONSE-SIDE RESTORE (dilbilim + tip/köken açısından) — [E] = kendi tahminim, [U] = doğrulanmadı
## 1. Streaming restore
**Hold-back kuralı = gramer otomatı, sabit pencere değil.** Placeholder grameri `\[\[[A-Z]{2,10}_[a-z2-7]{10}\]\]` (r03-proto §C, ≤ 26 byte). Stream key (content-block / tool-call index) başına durum makinesi: `[[` görülünce tutmaya başlar; grameri bozan **ilk byte'ta** tutulanı aynen bırakır. Sonuç: bash `[[ -n`, TOML `[[servers]]`, Python `[[1,2]` en fazla 2–3 byte, tek delta gecikir; 26 byte'a yalnız gerçek placeholder akarken ulaşılır. Tek başına kalan son `[` da 1 byte tutulur. Blok sonunda kalan aynen flush. **TTFT eki: 0** (metin `[` ile başlamıyorsa); süre değil byte ile sınırlı, timer yok.
**Tool-arg delta'ları:** placeholder alfabesi escape gerektirmediği için `partial_json` içinde aynen geçer; aynı otomat çalışır. Geri konan değer adapter'ın bildirdiği derinlikte JSON-escape edilir (Chat/Responses `arguments` = JSON-string içinde JSON → 2 kat). TR/JA/KO/HI değerleri ham UTF-8 yazılır, `\u`-escape edilmez; değer **tek delta'da** çıkar, UTF-8 dizisi delta sınırında bölünmez.
**Eşleşme:** yalnız birebir + bu oturumda issue edilmiş id. Fuzzy yok (06 §2.3).
### Model placeholder'ı bozarsa — dil bazında sınıflar
| Sınıf | Örnek | Karar |
|---|---|---|
| Dış ek / honorific | `[[PERSON_x]]'in`, `[[PERSON_x]]さん`, `[[PERSON_x]]님`, `[[PERSON_x]]s` | Bozulma değil: placeholder sağlam, restore `Ahmet'in`. R3 kuralım (ek span dışında) tam bunun için. |
| **TR ünlü uyumu / KO batchim** | model gövdeyi görmeden ek seçer: `Ayşe'in` (doğrusu `'nin`), `Burak'in` (`'ın`); KO `은/는`, `이/가`, `을/를` | **Düzeltilmez.** Restore'da eki uyumlamak (~40 satır tablo) model çıktısının byte'ını değiştirir; sonraki turda geri-redaction upstream'in ürettiği `'in`'i veremez → prefix kırılır (r03-proto B.1 journal'ı yalnız span tutuyor). Kozmetik hata kabul; README'ye yazılır, oranı ölçülür. JA'da sorun yok (`さん` değişmez). |
| Case | `[[person_…]]`, TR locale'de `EMAİL`/`ıban` (I'lı tipler: EMAIL, IBAN, NATID) | Restore yok. id tek başına belirleyici olsa da kanonikleştirme geri-redaction'da farklı byte üretir. |
| Köşeli kayıp / markdown escape | `[EMAIL_x]`, `\[\[EMAIL\_x\]\]` | Restore yok. |
| Çeviri / translit / kısaltma | `[[KİŞİ_x]]`, `[[人物_x]]`, baş harfler | Restore yok; yapısal olarak imkânsız. |
"Restore yok" sınıflarının hepsi için **salt-sayım yapan gevşek tanıyıcı** (id10'u arar, sınıfı etiketler): çıkış özetinde `restore edilemeyen: 2 (case 1, markdown-escape 1)`. Kanonik restore'u açıp açmamayı bu sayaç belirler; ölçmeden açmıyorum. Gece gate'i: placeholder survival ≥ %99.5 (06 §4.3), **locale × tip** kırılımıyla, TR/KO ek hatası ayrı sütun.
## 2. Tool call'lara restore: kural = TİP × KÖKEN (sink heuristiği değil)
Detector her vault kaydına ilk issue anında iki alan yazar: `type` ve `origin ∈ {USER_TYPED, TOOL_READ}` (ilk görüldüğü leaf türü: user `text` bloğu mu, `tool_result` mu). Bir değer sonradan user text'inde de görülürse USER_TYPED'a yükselir; saldırgan içerik değeri bilmediği için bu yükseltmeyi tetikleyemez.
| | Dosya tool'ları (ajan başına kapalı liste) | Diğer tüm tool arg'ları (Bash, WebFetch, MCP, bilinmeyen) |
|---|---|---|
| PII tipleri | restore | restore |
| SECRET, USER_TYPED | restore | **restore** |
| SECRET, TOOL_READ | restore | **restore yok**, placeholder kalır + stderr uyarısı |
- **r01-sec §6'ya kısmi teslim, kısmi itiraz:** rehydration oracle'ın tehlikeli hali, ajanın `.env`'den *okuduğu* secret'ın injection ile dışarı yazılmasıdır (CVE-2025-55284 kalıbı, 06 §1.3) → TOOL_READ satırı sec'in default-deny'ı. Ama kullanıcının kendi yazdığı anahtarı ("şu token'la deploy et") Bash'e koymamak korumasız kırılmadır → USER_TYPED restore edilir.
- **r01-advocate'in `curl -H "Authorization: $KEY"` örneği bu kuralla kırılmaz:** komutta placeholder yok, değişken var. Kırılan tek durum modelin okuduğu secret'ı komuta literal gömmesi; 401 alır, `$VAR`'a döner. Shell ayrıştırma, host listesi, `curl` kara listesi yok → "sinir bozucu heuristik" itirazı düşer.
- **Dürüst maliyetler:** (a) Bash heredoc/`sed -i` ile dosyaya TOOL_READ secret yazılırsa diske placeholder gider; sonraki `tool_result`'ta issue edilmiş placeholder literal'i görülünce `diske placeholder yazıldı: <tool>` uyarısı basılır. (b) `Write` + `curl -d @file` iki adımlı bypass'ı sürer (sec de kabul etti). (c) Claude Code user text bloğuna `@file` içeriği / system-reminder enjekte ediyorsa köken yanlış USER_TYPED olur [U] → proto'dan leaf-türü fixture'ı istiyorum; doğrulanana dek `<system-reminder>` içi TOOL_READ sayılır.
- v0.2 adayı, v0.1'de yok: prefix kuralı vendor'ı bildiğinden (`ghp_` → `github.com`) host-bağlı restore. Shell opak olduğu için atlatılabilir; ölçmeden önermiyorum.
## 3. Journal / vault kalıcılığı — v0.1'de diske hiçbir şey (sec'ten yana)
- **r03-proto B.2'ye itiraz:** "resume'da 1 MB geçmiş ≈ 20 s" hesabı prefilter'ı saymıyor. Prefilter kod ağırlıklı byte'ların ≥ %90'ını eler (r03-perf hedefi) → ~100 KB × 15–23 ms/1k ≈ **1.5–2.3 s, bir kerelik** [E]. İkinci gerekçe (model güncellenirse farklı span) yalnız key kalıcıysa anlamlı; key process-ömürlüyse resume'da tüm placeholder'lar zaten değişir.
- **Per-process key ile `--resume`'da ne olur:** transcript'teki gerçek değerler yeniden tespit edilir, yeni placeholder alır → sızıntı yok. Eski placeholder'lar yalnız restore edilmemiş yerlerde durur (thinking, reddedilmiş tool arg'ı, bozulmuş biçimler): upstream'in zaten gördüğü ölü metin, aynen geçer. Bedel: bir kerelik cache miss + thinking bloklarının düşmesi (Claude Code kendi toparlar, 04 §4.3) + modelin eski placeholder'ı yeniden yazması hâlinde "bilinmeyen placeholder" sayacı.
- **Kabul ettiğim artık risk:** model eşik civarında kararsızsa, önceki process'te maskelenen bir isim resume taramasında kaçabilir. Diskteki journal bunu önlerdi; maliyeti kalıcı key. v0.1'de ölçerim (aynı korpus, iki process, span kümesi farkı); fark > %1 ise proto'nun opt-in kalıcı journal'ını destekleyeceğim.
- **proto'ya teslim:** oturum içinde journal'da eviction olmamalı (RAM-only, ~250 KB/oturum).
## 4. R3'ten kapanış
- **Ülke eki (`NATID_TR`) önerimi geri çekiyorum** (r03-proto §C, r03-advocate §C): dayanağım 06 §2.2'nin ölçülmemiş [R] önerisiydi; kendi "ölçülmeyen default olmaz" ölçütümü geçmiyor. Gece utility koşusuna A/B olarak girer.
- **r03-advocate B.2 ("`tool_result` modele girmez") reddi sürüyor:** isimler `git log`/CSV'de; sec (r03 B.6a) ve perf (prefilter'lı pencere) aynı yerde.
KARAR ÖNERİSİ:
1. Restore = gramer-otomatlı hold-back (≤ 26 byte, TTFT eki 0), birebir eşleşme; bozulmuş placeholder restore edilmez, sınıf bazında sayılır; TR/KO ek uyumu düzeltilmez.
2. Tool-arg kuralı TİP × KÖKEN: PII ve USER_TYPED secret her yere; TOOL_READ secret yalnız dosya tool'larına.
3. v0.1'de key ve journal RAM-only; resume = yeni oturum (bir kerelik yeniden tarama); kalıcılık yalnız ölçülen span farkı > %1 ise opt-in.
