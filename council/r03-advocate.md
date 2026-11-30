# R03 — advocate: chain-of-thought invariant, model tier, placeholder/vault

## A. "Chain of thought'ta bile gizli" — invariant ve test
Mekanizma zaten var: thinking upstream'de, maskelenmiş prompt'tan üretilir; model gerçek değeri hiç görmediyse thinking'e yazamaz (04 §4.3 son paragraf). Yeni kod gerekmez, iki kural gerekir:
- **I-1 (upstream):** Vault'a girmiş hiçbir değer, upstream'e giden hiçbir byte'ta bulunmaz; opak alanlar (`thinking`, `signature`, `encrypted_content`) dahil sayılır, hariç tutulmaz.
- **I-2 (zero touch):** Proxy reasoning alanlarına iki yönde de yazmaz. `thinking_delta` ve `reasoning.summary` restore **edilmez**; kullanıcı kendi ekranındaki thinking'de de `[[EMAIL_ab12cd34]]` görür. Bu hem sahibin cümlesinin literal karşılığı hem signature'ı koruyan tek yol (proto R1 md.4).
- **Dürüst sınır:** thinking düzenlenemez. İçinde gerçek değer varsa (oturum proxy'siz başlamış ya da detector ilk görüşte kaçırmış) o değer provider'a **daha önce zaten gitmiştir**; request'i 400 ile kesmek hiçbir şey korumaz, yalnız oturumu öldürür. Default: thinking salt-okunur taranır, isabet sayılır, çıkış özetinde `thinking'de 1 gerçek değer (önceden sızmış)` yazılır. Block yok.
- **Test (PR gate, exit 2):** mock upstream; 20 canary (secret, TCKN, email, isim) user + tool_result'ta; upstream thinking + text + tool_use içinde placeholder'ları geri yazar; 3 tur, thinking replay'li. Assert: (1) upstream'in aldığı tüm byte'larda canary = 0, üç kodlamada (düz, JSON-escape, `\uXXXX`); (2) client'ın aldığı thinking byte'ları = upstream'in gönderdiği (sha eşit); (3) client'a giden thinking'de canary = 0. Nightly canlı: "anahtarı reasoning'inde tekrar et" prompt'u, `prefix_mismatch_behavior:"error"`, 0 adet 400.

## B. Model tier: 110 MB ile "yer kaplamasın" aynı default'ta yaşayamaz
Sahibi iki şey söyledi; ikisini birden tutmanın tek dürüst yolu:
- **Default kurulum = yalnız core (<= 5 MB), model yok, indirme yok.** Model tek komut: `<tool> names on` (indirir, boyutu **önceden** yazar: "~113 MB model + ~20 MB runtime, `~/.cache/<tool>`"). `names off --purge` siler. Sessiz auto-download asla.
- **Kullanıcı ne görür:** model yokken çıkış özetinde tek satır: `isimler: yalnız mask listen (0 kayıt). Serbest metin için: <tool> names on (133 MB)`.
- **~4.7 s/tur bizim tasarımın rakamı değil:** o, XLM-R-base'in 22 KiB'lik turun tamamında, debug build'de koşusu (01 §3). Girdi kısıtlanırsa: privaite-minilm 22.7 ms / 1000 char (03 B.4, M1 8 thread) -> 2 KB user mesajı ~45 ms; 2 thread'e inince tahminim 100-150 ms [E, ölçülmeli].
- **En ucuz tasarım (bundan fazlasına itiraz ederim):**
  1. Ayrı sidecar binary, core'a link yok (perf R1). İlk yeni user prose'unda lazy spawn; 120 sn istek gelmezse **kendi çıkar**. Idle unload mantığı yazılmaz, process exit yeter.
  2. Model girdisi = yalnız **yeni** `user` rolü düz metni. `tool_result` modele girmez (tur başına 22 KiB x 22.7 ms = ~0.5 s, her tool turunda).
  3. Bulunan isim vault'a girer ve sec'in vault-pass'i (R2) ile sonraki tüm block'larda AC ile yakalanır. Model bir kez bulur, gerisi mikrosaniye. `tool_result`'ta ilk kez görünen isim kaçar; README yazar.
  4. `hash(block) -> span list` cache (proto R2 ile aynı yapı): eski user block'ları modele tekrar girmez. Restart'ta bir kez yeniden koşar.
  5. Wall-clock timeout yok (sec R2: determinism); girdi cap'i 8 KB/block. Sidecar ölürse dialect-native 400, sessiz degrade yok.
  6. Bütçe (CI): <= 2 thread, aktifken sidecar RSS <= 300 MB, idle'da 0, yeni user prose'lu turda p50 <= 150 ms, tool turunda +0 ms.
- **Asıl itirazım boyut değil, kanıt:** 113 MB'lık adayın TR/JA/KO/HI için **sıfır** verisi var (03 B.4); OpenAI filtresi MultiCoNER'de person F1 hi 0.27 (03 B.4). Sahibinin kendi dili TR. Türkçe isim bulamayan 133 MB indirmek, "yer kaplamasın" isteğinin en kötü ihlali. Şart: detect'in dil başına ~100 etiketli seti önce koşar; `names on` ekranı dil başına ölçülen recall'u basar; TR person recall < 0.70 ise TR için "önerilmez" yazar. Sidecar ürün kodu, aday bu ölçümü geçtikten sonra yazılır.
- R2 önerim (kullanıcı mask listesi, `--mask`) kalır: model olsun olmasın 0 MB, 7 dilde aynı, kullanıcının en çok önemsediği isimler için kesin.

## C. Placeholder / vault / determinism — proto'ya teslim
R2'de "assistant text'inde değer taraması hiç olmasın, yalnız hash ile replay" dedim. **Geri alıyorum.** Restart veya `--resume` sonrası cache boş; client restore edilmiş assistant block'larını gerçek isimle geri yollar; taranmazsa gerçek değer upstream'e gider. Sızıntı, prefix mismatch'ten kötüdür. proto'nun R2 §1 hibriti doğru: `hash(decoded restored leaf) -> span list` (4 MB LRU), miss'te vault substitution. Byte yerine span list de proto'nun lehine: daha küçük.
Tek ekim, "Will/Can" belirsizliği için: vault-pass eşiği tipe göre. Secret >= 8 byte (sec R2); isim >= 5 karakter, case-sensitive, kelime sınırlı. Daha kısa tek token'lı isim maskelenmez, sayılır.
Kabul ettiklerim: `[[TYPE_xxxxxxxx]]`, sabit genişlik, sayaç yok; HMAC girdisi normalize edilmemiş decoded değer (proto R2 §3); key process ömürlü random, vault RAM-only (sec R1). Tag'e locale eklemek (`PHONE_TR`, 06 §2.2): hayır, faydası ölçülmedi.

KARAR ÖNERİSİ:
1. CoT: I-1 + I-2 anayasa maddesi; reasoning alanları iki yönde zero touch; thinking salt-okunur taranır, isabet raporlanır, block edilmez; 20 canary'li 3 turluk gate.
2. Default = core only. Model = `names on` ile opt-in sidecar, yalnız yeni user prose + vault-pass yayılımı + span cache; 120 sn idle'da process çıkar. Sidecar kodu, bir aday TR/JA/KO/HI setinde ölçülmeden yazılmaz.
3. Assistant leaf'leri: span-list cache, miss'te vault substitution (proto); isim eşiği >= 5 karakter.
