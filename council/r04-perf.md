# R04 — perf — RESPONSE-SIDE RESTORE: streaming maliyeti, tool policy, disk

Tüm süre rakamları bütçedir [U]; hiçbiri ölçülmedi, M0 benchmark'ı ile sabitlenir.

## 1. Streaming restore algoritması
Format kapanışı: `[[TYPE_id]]`, alfabe `[A-Z_]` + base32-lowercase id, **L_max = 26 byte** (proto r03 §C). Escape gerektiren karakter yok => eşleşme envelope'un ham byte'ında yapılır, decode yok.
- **Fast path (delta'ların > %99'u):** stream-key'in pending'i boş VE delta string'inde `memchr('[')` yok => SSE event'i **orijinal byte'larıyla, kopyasız** forward. Maliyet: `\n\n` framing + delta alanını bulma + bir memchr; bütçe <= 2 us/event p99.
- **Hold-back kuralı:** buffer'ın, placeholder grameri `[[` `[A-Z_]{2,13}` `_` `[a-z2-7]{10}` `]]`'nin geçerli bir ÖN EKİ olan en uzun son eki tutulur (<= L_max-1 = 25 byte); grameri bozan ilk byte'ta tamamı anında bırakılır. Trie/AC yok, O(25). Kod içindeki tek `[` (`arr[`) 1 byte'ı bir sonraki delta'ya kadar geciktirir; kabul.
- **Tam placeholder:** vault HashMap lookup. Hit => splice; miss => aynen geç + `unknown_placeholder` sayacı. Vault'a girişte üç biçim önceden hesaplanır: ham, `esc1` (text_delta: envelope string'i), `esc2 = esc(esc(v))` (`input_json_delta.partial_json`, `function.arguments`, `function_call_arguments.delta`: JSON-içinde-JSON, 04 §3). Stream sırasında escape hesabı yok.
- **Framing:** metnin tamamı tutulduysa event boş-string delta ile yollanır (data'sız frame yasak, PasteGuard #203). `content_block_stop`/`.done`/stream sonu: pending değiştirilmeden, stop'tan ÖNCE sentetik delta olarak flush. **Timer'lı flush yok** (idle wakeup = 0 kuralı); `ping` pending'den bağımsız anında relay.
- **Tam-metin tekrarları** (`.done`, `response.completed`, non-streaming): `memmem("[[")` ile aynı restorer, lineer.
- **TTFT:** eklenen gecikme = 0; yalnız `[` ile BAŞLAYAN ilk token bir delta gecikir. Reasoning kanalları restorer'a hiç girmez (R3 INV-T2) => thinking TTFT'si saf pass-through.
- **Mangled placeholder** (`[EMAIL_a1b2]`, büyük harfe çevrilmiş id, çevrilmiş TYPE): **exact match dışında restore yok.** Fuzzy eşleme forgery yüzeyi + tur başına ikinci bir AC geçişi demek. Ucuz teşhis: `[` görülmüşken tek-köşeli/yanlış-case yakın eşleşme sayılır; çıkış özetinde `restore edilemeyen: N`. Sonraki request'te bozuk token placeholder olarak geri gider: sızıntı yok, prefix sabit.

## 2. Tool call'lara restore policy — O(1) kuralı
Perf kısıtım: karar `content_block_start` / `output_item.added` anında, yalnız **(tool adı, değer tipi)** ile, statik tablodan verilmeli. Argüman içeriğini ayrıştıran her kural (06 §2.6'daki `curl`+URL heuristic'i) hem tüm argümanı buffer'lamayı gerektirir hem atlatılabilir (sec r01 §6 bunu kendisi söylüyor); "origin taint" de ayırt etmez: meşru `curl -H` ile injection'ın istediği secret aynı `.env` okumasından gelir.
| Sink (ada göre) | PII | Secret |
|---|---|---|
| assistant text | restore | restore |
| file tool'ları (kapalı liste: Edit/Write/MultiEdit/NotebookEdit/apply_patch) | restore | restore |
| shell (Bash/shell/exec) | restore | **restore** + stderr'e değersiz uyarı satırı |
| saf egress: WebFetch/WebSearch, `mcp__*`, **bilinmeyen ad** | restore | **restore YOK** |
- **sec'e kısmi itiraz (r01 §6 "Bash'e secret default restore edilmez"):** shell'de deny ajanı 401 döngüsüne sokar (token + süre yakar) ve kazancı 06 §2.6'nın kendi tespitiyle sınırlı: proxy'siz durumda model zaten gerçek secret'la `curl` yazabiliyor. Shell restore = proxy'siz pariteye eşit, daha kötü değil; kullanıcının permission prompt'u restore edilmiş komutu gösterir. Saf egress tool'larında ise meşru ihtiyaç nadir ve ad O(1) tanınır: orada sec haklı, default-deny.
- **advocate'e kısmi itiraz (r01 "her yere restore"):** WebFetch/MCP'ye secret restore'u kimsenin günlük işini kurtarmıyor; orada deny bedava.
- `--strict`: shell satırı da deny. İkisinin de "kullanılabilir/kullanılamaz" iddiası ölçülmedi: gece task setinde "exec argümanında secret placeholder'ı geçen tool call oranı" raporlanmalı; default bu veriyle yeniden oylanır.

## 3. Disk: proto'ya TESLİM (R3'teki "RAM-only LRU 8 MB"yi geri alıyorum), dar kapsamla
Gerekçe benim alanım: `--resume`'da 1 MB geçmiş, prefilter %90 elese bile ~100 KB / ~15 KB/s ~= **7 s donma** [U] ve model sürümü değiştiyse farklı span. Journal'ın maliyeti ise us: append-only, **fsync yok** (crash'te kayıp = yeniden hesap; proto r03 §B.3 miss politikası), entry <= 64 B, yazma request sonunda tek `write` (~5-20 us page cache). Timer yok: TTL süpürmesi yalnız process başlangıcında.
- **Core-only (model yok):** diske yalnız **32 byte session key** (`0600`, session-id başına; `x-claude-code-session-id` yoksa process-ömürlü, disk yok). Tier 0 pure olduğundan journal gerekmez; assistant-origin span listesi RAM'de, miss'te vault substitution (bir kerelik prefix kırılması).
- **`names on`:** + değersiz span journal (`keyed_hash[16] -> (start,len,type)`), yalnız NER window'ları ve assistant-origin leaf'ler; oturum dosyası cap 16 MB, dolunca uyarı. Eviction yok (proto r03 §B.1 haklı: prefix'i journal tanımlar).
- **sec'e itiraz (r03 §C "k diske yazılmaz"):** key tek başına hiçbir değeri açmaz (HMAC tek yönlü); değerleri bilen saldırganın zaten diskteki düz metin transcript'i var (proto r03 §B.2). Yeni risk yalnız "disk + provider logu birlikte" senaryosunda linkage. `--ephemeral` ile kapatılır.
- **Vault restart'ta nerede:** hiçbir yerde, RAM. Her vault değeri client'ın gönderdiği içerikten geldiği için resume'da client aynı gerçek değerleri yeniden yollar; aynı key => aynı placeholder => vault yeniden kurulur. Kalıcı restore edilemeyenler yalnız client'ta zaten placeholder duranlar: thinking (hiç restore edilmez) ve policy'nin reddettikleri. Key process-ömürlü olsaydı eski thinking'deki `[[X_old]]` ile yeni `[[X_new]]` aynı değeri iki adla gösterir, model eskisini yazarsa dosyaya literal placeholder girerdi: key persist'in asıl gerekçesi bu.

KARAR ÖNERİSİ:
1. Restorer: kopyasız fast path (`memchr('[')`), gramer-ön-eki hold-back <= 25 byte, önceden hesaplı esc1/esc2, timer'sız flush, exact-match-only; bütçe <= 2 us/event, TTFT +0.
2. Policy = (tool adı x tip) statik tablosu: secret shell + file tool'larına restore, saf egress/MCP/bilinmeyen tool'a değil; `--strict` shell'i de kapatır; oran gece ölçülür.
3. Disk: session-id başına 32 byte key her zaman (`--ephemeral` hariç); span journal yalnız `names on` iken, fsync'siz append-only. Vault hep RAM.
