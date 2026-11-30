# R10 — perf — OY

## OY: ŞARTLI KABUL
Mimari, stack kilidi ve §7 gate yapısı koltuğumun 9 turda savunduğu şeydir; kabul. Şart: aşağıdaki üç değişiklik. Kayda geçsin: `experiments/SONUC.md` ilk satırında "Hız/bellek ÖLÇÜLMEDİ" diyor; yani §7'deki her performans rakamı (5 MB, 10 MB RSS, 0.85 ms/100 KB, 110 MB/s) hâlâ hedeftir. Deney koltuğumun hiçbir iddiasını doğrulamadı ya da yanlışlamadı; bunu M1 ölçüm tablosu yapacak.

## Bloklayan değişiklikler (en çok 3)
**D1 — §3.10 "Yayılım şartı" son cümlesi ve §7 "Tarama" satırı (benchmark, izin verilen tavanda koşmuyor).**
SPEC yayılımı 4096 değere kadar serbest bırakıyor, `SECRET`'ta değer başına türev formlar ekleniyor (A9-iv: ~5 literal), ama "dolu vault" benchmark'ı 256 değer + 512 terim x 8 = 4352 literal. Tavandaki automaton ~20 000+ literal olur; `aho-corasick` belleği literal sayısıyla büyür (research/05 §3: 100k literalde contiguous NFA 21 MB) — bu, ≤ 10/14 MB idle RSS gate'ini tek başına aşabilir ve hiçbir test görmez. Ölçülmüş rakam yok; itirazım tam da bu.
Yerine geçecek cümle (§3.10): *"Yayılan değer cap'i 1024'tür (konuma göre ilk 1024; aşan yerinde maskelenir, yayılmaz, sayılır); cap, türev formlar dahil dolu automaton ile §7 tarama ve RSS gate'leri ölçülüp tuttuğu gösterilmeden yükseltilmez."*
Yerine geçecek ifade (§7 Tarama satırı): *"dolu vault (cap'teki değer sayısı + türev formları + 512 terim x 8) ≥ 110 MB/s ve bu automaton yüklüyken idle RSS gate'i geçerli"*.

**D2 — §3.7 "*Neden %30 / 8:*" cümlesi (gerekçesi ölçümle yanlışlandı).**
Ölçülen: kart rastgele geçişi %2.90 (SPEC "≈ %10" diyor), en yükseği ES_NIE %3.89; TCKN %0.91, Steuer-ID %0.30. %30 eşiği 1:2 karışık sütunu yakalıyor (FN %0), %50 kaçırıyor (FN %100) — **R9'daki %50 önerim yanlıştı, geri alıyorum.** Ama gerçek oranı ≤ %10 olan sütunu her eşik %100 kaçırıyor; SPEC'in "bilinçli kaçak: tek gerçek kimlik" cümlesi kaçağı olduğundan dar gösteriyor.
Yerine geçecek cümle: *"Ölçüm (experiments/SONUC.md D1, D3): rastgele geçiş TCKN %0.91, Steuer-ID %0.30, kart %2.90, NIE %3.89; %30 eşiği 1:2 karışık sütunu yakalar, %50 kaçırır; gerçek oranı ≤ %10 olan sütunu hiçbir oran eşiği yakalamaz. Bu yüzden ikinci koşul: geçen aday sayısı ≥ max(4, 3·n·p_tip) ise (p_tip = D1'de ölçülen oran) geçenler context'siz maskelenir. Bu koşul D3'e eklenip n ≥ 30 ve gerçek oranı ≤ %10 hücrelerinde FN ≤ %10, saf rastgele leaf'te FP ≤ 0.5 / 100 KB ölçülmeden merge edilmez; tutmazsa yalnız %30 kalır ve bilinçli kaçak 'gerçek oranı ≤ %10 olan her sütun' diye yazılır."*
Dürüstlük: max(4, 3·n·p) benim türetmem, ölçülmedi (TCKN, n=100, saf rastgele: beklenen 0.9 geçiş, eşik 4). Maliyeti aynı iki sayaç + tip başına bir sabit.

**D3 — §7 "H1" maddesi (gate'in sonucu leaf tanımına göre 0'dan 15.6'ya değişiyor).**
Ölçülen: aynı negatif korpus, 50 KB dosya tek leaf iken 0.000 FP/100 KB; her satır ayrı leaf iken 15.576 (VKN hariç 2.703; VKN payı referans dedektörün SPEC'e aykırı context'siz maskelemesinden — BULGU 2). Yani ≤ 0.5 gate'i bugünkü yazımıyla hangi bölünmeyi seçersek onu söylüyor.
Yerine geçecek cümle: *"H1 iki leaf bölünmesinde ölçülür — dosya = tek leaf ve satır = leaf — ve ≤ 0.5 FP / 100 KB gate'i ikisinin kötüsüne uygulanır; lockfile / minified / UUID / hash katmanında iki bölünmede de tam 0."*
Sonucu: satır = leaf'te §3.7 devreye girmiyor (leaf başına < 8 aday). Düzeltme adayı sayaçları leaf yerine §3.10 biriminde tutmak (prefix'in pure function'ı kalır); ölçülmeden önermiyorum, M2 gate'i karar versin.

## Ölçümlerin koltuğumdan değiştirdikleri (bloklamayan)
- **Hold-back:** ölçülen 29 byte, referansın SPEC dışı tam tip adlarından (`[[CREDIT_CARD_…]]`, 30 byte; BULGU 5-6). SPEC gramerinde tavan 2+10+1+10+2 = **25**, carry ≤ 24 (A9-ii haklı; "26" yanlış). Öneri: L_max TYPE tablosundan türeyen derleme sabiti + `max(len) == L_MAX` testi. Hold-back byte'tır, süre değil: TTFT bütçesine etkisi yok.
- **Decode zorunlu, kanıtlandı:** unescape'siz My Number recall %56 → %0, atanmış secret %63 → %8. R2'de savunduğum "tek decode+fold kopyası" artık tercih değil şart; "ham byte fast path" yalnız `\` ve ≥ 0x80 içermeyen leaf'te kalmalı (§3.3 zaten böyle).
- **Keyword-assignment:** tetikleyicili recall %99.6, tüm etiketlilerde %63.6. Kaçakların bir kısmı tasarım gereği (anahtar adı yok = bağlamsız entropy, kapalı). `SMTP_PASS` için AC-B'ye `_pass` ve `passphrase` eklenebilir; çıplak `pass` eklenemez (Python `pass`, `bypass`, `passed` = hit fırtınası). Her ekleme §7'nin "kural başına ≤ %5 tarama artışı" ve H1 ≤ 1.0 / 100 KB gate'inden geçer. README %63.6'yı yazmalı, %99.6'yı değil.
- **Round-trip / determinism / stream:** 381k bölmede 0 ihlal — invariant'lar referans implementasyonda tutuyor; Rust tarafında aynı property testleri `olc`'de.
- **Zayıf ID'ler context'siz sızar** (JP 1260, KR 497, Aadhaar 348 / 20k belge): tasarım gereği; README'de sayıyla durmalı.

## README'de istediğim cümle
*"Bu sayfadaki her hız ve bellek rakamı son release'in CI koşusundan üretilmiştir, runner tipi yanında yazar; ölçmediğimiz hiçbir sayıyı yazmıyoruz — `<tool> scan --bench` ile kendi makinende tekrarla."*
