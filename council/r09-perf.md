# R09 — perf — AÇIK ÇATIŞMALARIN KAPANIŞI + YAPIM SIRASI

Sayılar ölçülmemiş bütçedir [U]; M1 sonunda ilk kez gerçek rakama dönüşür.

## Kapanışlar (her biri tek cevap)
- **C1 env'den upstream: KABUL (sec).** Parite geçerli, maliyet 0; proto da r08'de teslim etti. Şart: yalnız `https` veya loopback, başlangıçta tek görünür satır, project dosyası okunmaz.
- **C2 "model değeri kendisi yazar": belgelenmiş bilinen hata, cache YOK.** xfail testi + README satırı (proto r08). Geri dönüş tetiği ölçüm: gece cache-read oranı proxy'siz koşudan > %1 saparsa eklenir; o gün hash değil proto r07 §3'ün sıra-numaralı `memcmp`'i (>= 10 GB/s, çakışma riski yok), cap 8 MB.
- **C3 sayı-yoğun leaf'te TCKN/Steuer-ID: leaf-içi geçiş-oranı kuralı.** detect r08 "context'e düşürmeyelim, 100 KB CSV'de ~116 maske kabul" diyor; itiraz ediyorum, gerekçem perf: her FP değer vault'a literal girer, vault AC'si büyür ve yeniden kurulur — dump'larda vault-pass bütçesi (200 us/100 KB) çöker. Kural: bir leaf'te >= 8 adet 11 haneli aday varsa ve checksum geçenlerin oranı < %50 ise o leaf'te context şart; >= %50 ise (gerçek kimlik sütunu ~%100 geçer, rastgele sayı ~%1.4) hepsi context'siz maskelenir. Leaf'in pure function'ı, maliyet iki sayaç. Bilinçli miss: 100 sipariş no arasında tek başlıksız TCKN; README'ye yazılır.
- **C4 korpus: seed'den üretilen + %30 hold-out = v0.1.0 release gate'i** (regresyon gate'i, kalite iddiası değil — advocate r08). 1050 elle etiketli belge v0.1.0 şartı DEĞİL; yalnız `names` go/no-go'su için. Boyut: `olc`'de ~5 MB alt küme (debug profilde 30 s sınırı), tam ~60 MB + H2 ~20 MB yalnız `qa`'da (release build, < 2 s tarama).
- **C5 origin tagging: KES.** Tablo = tip x sink x inert + "izin atlanmış mı" biti. sec, proto, advocate aynı yerde; R5'te eklediğim `origin` byte'ını geri alıyorum.
- **C6 target'lar: v0.1.0 = linux + macOS, x86_64 + arm64. advocate r08'e TESLİM:** var olmayan hedefin gate'i olmaz; R7'deki "Windows <= 6.0 MB" ve "npm <= 2.5 MB" satırlarını siliyorum. Tek kalan: bloklamayan `cargo check --target x86_64-pc-windows-msvc` (çürümeyi görmek için, kırmızı olması PR'ı düşürmez).
- **C7 ulusal mobil: KABUL.** H1'de <= 0.1 FP/100 KB VE scan maliyeti <= %5 ise açık (deneysel etiketli), değilse OFF.
- **C8 etiketler: KABUL.** Kararlı = prefix secret, email, kart, IBAN, TCKN, Steuer-ID, DNI/NIE, GSTIN. Deneysel = context'e bağlı her şey + keyword-assignment + `terms.txt` varyantları. Ek: README'deki perf rakamları da yalnız CI'da ölçülenler; ölçülmemiş satır "hedef" diye değil hiç yazılmaz.

## Chair'in atladığı çatışmalar
- **X1 scan gate sayısı:** detect r08 korpus süresini 150 MB/s'den hesaplıyor; R8'de düzelttiğim gate **>= 110 MB/s (dolu vault)**, boş vault >= 150. Spec tek sayı taşımalı: 0.85 ms/100 KB.
- **X2 vault büyüme tavanı (yeni):** vault sınırsız büyürse AC yeniden kurulumu dump'larda karesel olur. Kural: AC request başına en çok bir kez (toplu) kurulur; yayılan değer sayısı cap 4096, aşan değerler yerinde maskelenir ama yayılmaz + sayaç. "Konuma göre ilk 4096" prefix'in pure function'ı, determinism bozulmaz.
- **X3 upstream'e gzip yeniden sıkıştırma:** advocate r07 kesti; ölçülmemişti, TESLİM. Upstream'e identity.
- **X4 2 MB tepe RSS gate'i:** proto r07'nin kopyasız parça listesiyle tepe = B + scratch; 20 MB eşiği M1 ölçümünden sonra aşağı çekilir.
- **X5 TLS kökü:** `webpki-roots` + env CA (sec r07); R8'de teslim ettim, spec'e böyle girsin.

## Milestone'lar (tek binary crate; her biri çalıştırılabilir)
| | Kapsam | Modüller | Kanıtlayan gate |
|---|---|---|---|
| **M1 (1 hafta)** | `run -- claude`, yalnız Anthropic Messages; byte-identical passthrough; ~45 prefix secret + email; text restore | `main.rs` (args, child spawn), `proxy.rs` (hyper h1 + pool + path token), `walk.rs` (leaf tablosu), `scan.rs` (decode+fold, AC-A, validator), `vault.rs` (HMAC id), `restore.rs` (SSE framer + gramer DFA), `anthropic.rs`, `tests/`, `bench/` | passthrough sha eşit; her offset'te split round-trip %100; canary upstream'de 0; reasoning hash eşit. **İlk ölçüm tablosu:** boyut, RSS, 60 s idle wakeup, latency oranı; bütçeler bir kez kalibre edilir |
| **M2** | 7 pack, keyword-assignment, digit-run + C3 kuralı, `terms.txt`, vault-pass, `scan` komutu, çıkış özeti | `packs.rs` (const tablolar), `assign.rs`, `terms.rs`, `gen/` (test generator'ı, validator'dan bağımsız) | hold-out'ta entity x locale tablosu; lockfile'da 0 mask; >= 110 MB/s; hot path allocation = 0; pack başına <= %5; walker fuzz (oracle `serde_json`); `cargo deny` |
| **M3 = v0.1.0** | tool block tutma + isim zehirleme + inert biti + izin-atlama; Responses SSE, Chat; zstd/gzip decode; Codex launcher; `serve`; `install.sh` | `tools.rs`, `responses.rs`, `chat.rs`, `decode.rs`, release workflow | dialect başına C1-C12 (proto r08); 3 client'ta bilinmeyen-tool fixture'ı; 4 target'ta tüm perf gate'leri; çift-derleme sha eşit (linux musl) |
| **NLP spike** | M2 ile paralel, release yolunun DIŞINDA; `spike/ner/`, core'a 0 satır | - | Sıra ucuzdan pahalıya: (1) 1 gün: C1 modelini olduğu gibi 1-2 thread'de iki laptopta ölç — > 80 ms/1K char veya RSS > 300 MB ise etiketleme/eğitim başlamadan DUR; (2) prefilter eleme oranı M2 korpusunda; (3) kalite tablosu. Karar M3'ten sonra; go ise v0.2 sidecar |

KARAR ÖNERİSİ:
1. C1 kabul, C2 xfail + ölçüm tetiği, C4 üretilmiş korpus gate / el etiketi yalnız `names` için, C5 kes, C6 Windows'suz, C7-C8 kabul.
2. C3 için leaf-içi geçiş-oranı kuralı (>= 8 aday ve < %50 geçiş => context şart) + vault yayılım cap'i 4096; scan gate'i tek sayı: 0.85 ms/100 KB.
3. M1 bir haftada ölçüm tablosuyla biter; NLP spike'ı en ucuz öldürme ölçütüyle (ham hız/RSS) başlar ve v0.1.0'ı bekletmez.
