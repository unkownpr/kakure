# R09 — advocate: açık çatışmaların kapanışı + yapım sırası

## Kapanışlar (her biri tek cevap)
- **C1 env'den upstream: EVET.** Yalnız process env (`ANTHROPIC_BASE_URL` vb.), yalnız `https` veya loopback, child başlamadan tek satır basılır; project dosyasından asla. proto R8 §1'de teslim etti; `--upstream` bayrağı yok.
- **C2 "model gerçek değeri kendisi yazdı": belgelenmiş bilinen hata, cache YOK.** Sızıntı değil, bir kerelik prefix kırılması. proto R8 karar 2 aynen: vaka xfail testi olarak görünür kalır; gece cache-read sapması > %1 olursa minimal cache eklenir.
- **C3 sayı-yoğun leaf'te strong ID: context kelimesi değil, geçme oranı.** Kural (leaf'in saf fonksiyonu): bir leaf'te aynı uzunlukta >= 8 aday varsa, checksum'ı geçenlerin oranı >= %50 ise **hepsi** maskelenir (gerçek kimlik sütunu ~%100 geçer), < %50 ise **hiçbiri** (rastgele sipariş no ~%1.4 geçer; detect R6 §2), meğer ki ±pencerede context kelimesi olsun. < 8 adayda bugünkü davranış. Başlıksız DB dump'ını da yakalar, 7 dilde kelime listesi istemez. perf R8'in "H2'de <= %2" gate'i bu kuralla "0"a iner.
- **C4 korpus: detect'in seed'li generator + %30 hold-out'u KABUL; v0.1.0 için elle etiket = 0 belge.** İtirazım yalnız 1050 belgeydi. Şartlar: generator validator kodunu paylaşmaz (detect R8 §1-i), `olc` 1/20 örneklemle koşar, tam korpus `qa`'da. v0.1.0'ın tek el emeği: dil başına context kelime listesinin ana dil konuşurunca gözden geçirilmesi (~1 saat/dil), durumu repo'da işaretli.
- **C5 origin tagging: KES.** Tablo = tip x sink x inert + tek bayrak: izin atlanmışsa hiçbir secret shell'e girmez. sec R8 karar 3 aynı sonuca vardı.
- **C6 hedefler: linux x64/arm64 (musl) + macOS arm64/x64.** Windows sonra; README yazar.
- **C7 ulusal mobil: KABUL, gate karar verir** (H1+H2'de <= 0.1 FP/100 KB ve <= %5 scan artışı; detect/perf). Geçse de "deneysel" etiketli.
- **C8 "kararlı / deneysel": KABUL.** Kararlı = prefix ya da güçlü checksum ile kanıtlı + hold-out gate'i yeşil. Deneysel = context'e bağlı ya da kelime listesi gözden geçirilmemiş. Etiket yalnız README tablosunda; çıkış raporunda yok (gürültü).
- **MRZ / Personalausweis (R5'te "YAGNI" dedim): teslim, C7 ile aynı kural.** Gate'i geçerse deneysel olarak kalır; kavga etmeye değmez.

## Chair'in kaçırdığı üç şey
- **C9 `serve` token'ı (sec R8 grup B: "token'sız -> 404").** `run`'da görünmez, sorun yok. `serve`'de token her açılışta değişirse IDE kullanıcısı ayarı her gün yeniden yapıştırır ve aracı bırakır. Karar: varsayılan rastgele; `<TOOL>_TOKEN` env'i verilmişse o kullanılır. Diskte yine 0 byte.
- **C10 Claude Code background agent'ları** yalnız settings dosyasındaki env'i görür (04 §1, R6'da sordum, cevapsız). Doğruysa bir kısım trafik proxy'yi atlar ve `0 istek = KORUNMADIN` satırı bunu **yakalamaz** (istek sayısı > 0). M1'de fixture ile doğrulanır; doğruysa README + rapor satırı.
- **C11 `olc` süresi:** detect ~60 MB korpus, proto 30 turluk replay x L1 x L2, sec A-E suite öneriyor. Hepsi `qa`. `olc` 30 sn'yi aşarsa kimse koşmaz; `olc`'ye eklenen her test süresiyle birlikte gelir.

## Milestone'lar
| | Kapsam | Modüller | Kanıtlayan gate |
|---|---|---|---|
| **M1 (1 hafta, alfa)** | `run -- claude`; Anthropic Messages; ~45 prefix secret + email; text + tool-arg restore (yalnız inert; değilse placeholder kalır, alfa notu); çıkış özeti | `main` (args, launcher, özet), `proxy` (hyper, upstream, gzip), `walk` (span walker + Anthropic leaf tablosu), `detect` (AC + secret/email validator), `vault` (HMAC id, vault-pass), `restore` (SSE framer + hold-back + tool-arg buffer) | `olc` 5 gate (R8); ölçüm tablosu kaydedilir: boyut, RSS, idle wakeup, gecikme oranı. Bütçeler bu ölçümle kilitlenir. C10 doğrulaması. |
| **M2** | 7 pack + keyword-assignment + C3 kuralı + `terms.txt` + `scan`; isim zehirleme + izin-atlama kuralı (Claude Code fixture'ı) | `detect/ids`, `detect/assign`, `block`, test crate'inde generator | hold-out'ta detect R8 §2 tablosu; lockfile'da 0 mask; proto C1-C6 (Anthropic); 3 turluk thinking canary |
| **M3 = v0.1.0** | Responses SSE + zstd + Codex launcher; Chat Completions + Aider; `serve`; GitHub Release + `install.sh` | `dialect/responses`, `dialect/chat`, release CI | dialect başına conformance; fuzz; boyut/RSS/gecikme gate'leri; netns'te upstream dışı bağlantı 0; bağımlılık bütçesi; 3 gece üst üste canlı smoke yeşil |
| **NLP spike** | M2'den sonra, paralel, kritik yol dışı. Ürün kodu YOK; çıktı bir tablo: aday x dil x {precision, recall, ms/1k char, MB}. Dil başına >= 50 elle etiketli belge yalnız burada. | `scan` + korpus harness'i yeniden kullanılır | PERSON precision >= 0.90 ve TR recall >= 0.70 ise sidecar v0.2'ye girer; değilse README "isim modeli yok, neden: tablo" yazar |
| Sonra | Gemini, Windows, npm, span cache (gece ölçümü isterse) | | |

KARAR ÖNERİSİ:
1. C1-C8 yukarıdaki tek satırlık cevaplarla kapansın; C3 için geçme-oranı kuralı (>= 8 aday, eşik %50).
2. M1 bir haftada `run -- claude` + secret/email + 5 gate; v0.1.0 = M3; NLP spike kritik yolun dışında, çıktısı tablo.
3. C9 (`serve` token'ı env'den sabitlenebilir) ve C10 (background agent deliği M1'de doğrulanır) spec'e girsin.
