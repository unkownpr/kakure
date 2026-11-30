# R10 — proto — OY: **ŞARTLI KABUL**
SPEC protokol omurgasını (byte-splice, reasoning zero-touch, event-bekletmeli restore, isim zehirleme, C1–C12) konseyin kararlaştırdığı gibi yazmış; ölçüm de bu omurgayı doğruladı: round-trip, determinism ve stream restore'da **381k bölmede 0 ihlal**, bozulmuş placeholder'da 0/1000 yanlış restore. Şartlarım ölçümün SPEC'te açtığı üç somut deliğe ait.

## Bloklayıcı değişiklikler (tam ikame cümleleri)
**D1 — §3.7 ilk cümle + §7 H1 satırı ("leaf" tanımı).** Ölçüm: aynı kod, dosya tek leaf iken **0.000 FP/100 KB**, her satır ayrı leaf iken **15.6** (VKN hariç **2.7**) — çünkü kural < 8 adayda hiç devreye girmiyor. SPEC'in ≤ 0.5 kapısı leaf'in nasıl bölündüğüne göre geçiyor ya da kalıyor; bölünmeyi ise biz değil client belirliyor (Responses `function_call_output` satır dizisi, yapılandırılmış MCP çıktısı).
- §3.7 yerine: *"Sayaçlar JSON leaf'i başına değil **tarama birimi** başına tutulur: tarama birimi, walker'ın `TEXT` sınıfına koyduğu en dıştaki leaf'tir; aynı mesaj öğesinin (Anthropic `tool_result`, Responses `function_call_output`) birden çok `text` parçası ve §3.2'nin re-entrant taramasıyla açılan iç leaf'ler adaylarını bu dış birimin sayaçlarına ekler; context penceresi (§3.6) iç leaf'te kalır."*
- §7 H1 yerine: *"H1 iki bölünmeyle ölçülür ve ikisi de yayınlanır: (a) dosya = tek tarama birimi → kapı ≤ 0.5 FP/100 KB; (b) her satır ayrı mesaj öğesi → kapı yok, ölçülen değer README tablosuna 'küçük parçalı çıktı' satırı olarak girer."*

**D2 — §3.11 "L_max = 26 byte (konsey sabiti)" ve §3.12 "`carry` (≤ 25 byte)".** Ölçüm: hold-back **29 byte**, placeholder **30 byte** — referans dedektör `[[CREDIT_CARD_<hex>]]` üretiyor, yani SPEC'in sabiti koddan türemiyor ve tek bir uzun TYPE adı invariant 2'yi sessizce kırar (advisor A9-ii de 26'nın yanlış olduğunu söylüyor).
- §3.11 yerine: *"`L_max = 2 + TYPE_MAX(10) + 1 + ID_LEN(10) + 2 = 25 byte`; bu değer kodda tek sabitten türetilir, her TYPE adının ≤ 10 karakter olduğu derleme zamanında assert edilir."* §3.12 yerine: *"`carry` ≤ `L_max − 1` = 24 byte"*. Ek kapı (C5'e): *"gözlenen en büyük carry = `L_max − 1`; `experiments/ref.py` SPEC'in TYPE kümesi ve `[a-z2-7]` id alfabesine çekilmeden hold-back ölçümü geçmiş sayılmaz."*

**D3 — §3.2 "JSON-in-string" maddesi.** Ölçüm: bir kat escape çözülmeden recall çöküyor — **JP My Number %56 → %0**, keyword-assignment **%63 → %8**. SPEC ikinci kat çözmeyi yalnız üç OpenAI alanına tanıyor; oysa Anthropic `tool_result`'ı ve MCP çıktıları çok sık *stringleştirilmiş JSON*'dur (Python sunucular `ensure_ascii` ile → JA/KO/HI tetikleyicileri `\\uXXXX` olarak gelir). O alanlarda ölçülen çöküşün aynısı yaşanır.
- §3.2 yerine: *"Re-entrant tarama, decoded değeri `{` veya `[` ile başlayan **her `TEXT` leaf'ine** uygulanır (derinlik cap 2, offset map bileşimi); iç metin walker'dan geçerli JSON olarak çıkmazsa leaf düz metin olarak taranır, 400 üretilmez."* (D1 sayesinde iç leaf'lere bölünme yoğunluk kuralını bozmaz.)

## Ölçümün koltuğumda değiştirdikleri (bloklayıcı değil)
- **Kendi R9 oyumu geri alıyorum (≥ 20 aday, %50):** %50 eşiği, 1 gerçek + 2 rastgele sütunu **%100 kaçırıyor**; %30 yakalıyor. SPEC'in 8 / %30'u doğru. Ama gerekçe cümlesi yanlış: kart rastgele geçişi ≈ %10 değil **%2.90**, en yüksek **ES_NIE %3.89** — §3.7 "neden" paragrafı bu sayılarla yeniden yazılmalı; "bilinçli kaçak: tek gerçek kimlik" de eksik: gerçek oranı ≤ %10 olan **her** sütun hiçbir eşikte yakalanmıyor.
- **Decode adımı (§3.3) pazarlık dışı** ve conformance'ta her fixture'ın `ensure_ascii` varyantı zorunlu (SPEC §7 "escape eşitliği" doğru; ölçüm onsuz 1271 belgede span kümesinin değiştiğini gösterdi).
- **A2 (vault-pass birimi = ardışık assistant-dışı koşu): onaylıyorum, bir kayıtla.** Koşu istekler arasında büyüyebilir (kullanıcı tool sonucundan hemen sonra araya girerse) → önceki öğenin redacted byte'ı değişir = ikinci bir bilinen prefix kırılması. "Gizlilik > cache" gereği kabul; suite'e xfail olarak yazılsın.
- **A3 (bilinmeyen-tool fixture'ı M1'e): katılıyorum** — tüm block tablosu ona dayanıyor. **A5 (Aider "Tested (wire)"): katılıyorum.** **A12 (`ChatGPT-Account-ID` ile upstream seçimi):** iki hedef de derli tabloda; fixture'a kadar [C] etiketi yeterli.
- **Keyword-assignment %63.6** (tetikleyicisiz 2226 span'in 0'ı; `SMTP_PASS` listede yok): kural değişikliğini detect/sec'e bırakıyorum, ama **§7'nin "≥ %95" kapısı bugünkü etiket tanımıyla ölçülemez** — kapı "tetikleyicili alt küme ≥ %95" diye yazılmalı ve tüm-etiket oranı README'de ayrı satır olmalı.
- Zayıf kimliklerin context'siz kaçması (JP 1260, KR 497, Aadhaar 348 / 20k) tasarım gereği; koltuğumdan itiraz yok, README tablosunda sayıyla dursun.

## README'de olmasını istediğim cümle
> "Maskelediği her değeri byte'ı byte'ına geri koyar — 381 bin rastgele akış bölmesinde sıfır hata — ama tanımadığını maskeleyemez: ölçümümüzde, yanında tanıdık bir anahtar adı olmayan parolaların yaklaşık üçte biri maskelenmeden geçti."

KARAR ÖNERİSİ:
1. ŞARTLI KABUL; şartlar D1 (tarama birimi + H1'in iki bölünmeyle ölçülmesi), D2 (`L_max = 25`, carry ≤ 24, koddan türetilmiş), D3 (re-entrant decode her `TEXT` leaf'inde).
2. §3.7 gerekçesi ölçülen oranlarla (kart %2.90, NIE %3.89) düzeltilsin; keyword-assignment kapısı tetikleyicili alt kümeye bağlansın.
3. A2 ve A3 onaylı; A2'nin koşu-büyümesi vakası xfail olarak suite'e girsin.
