# R10 — SEC / RED TEAM: OY

**OY: ŞARTLI KABUL.** SPEC beş invariant'ı, fail-closed'ı, listener sertleştirmesini, zero-touch reasoning'i ve block mekanizmasını savunduğum biçimde içeriyor; ölçüm round-trip / determinism / stream restore için 381k bölmede 0 ihlal veriyor. Üç yerde ise ölçüm SPEC'in cümlesini yanlışlıyor veya güvenlik deliği bırakıyor. Aşağıdaki üç değişiklik girmeden oyum RET'tir.

## Bloklayan değişiklikler (tam yerine-konacak cümleler)
**D1 — §3.7, ilk paragraf ve "Bilinçli kaçak" cümlesi.** Ölçüm (SONUC D3): %30 eşikte gerçek kimlikler sütunun ≤ %10'u olduğunda FN **%100**; SPEC'in "kaçak yalnız onlarca rastgele arasındaki tek gerçek kimlik" cümlesi "YANLIŞLANDI (kaçak iddiadan geniş)". Eşiğin dayanağı da yanlış: kart rastgele geçişi %10 değil **%2.90**, en yükseği ES_NIE **%3.89**. Yani dört 11 haneli sütundan biri gerçek TCKN olan bir müşteri dökümü (oran %25) bugünkü kuralla **toplu ve geri alınamaz** biçimde sızar. Yeni metin:
> "TCKN, Steuer-ID, DNI/NIE ve kart için, leaf'in saf fonksiyonu: bir leaf'te aynı uzunlukta `n ≥ 8` bağımsız aday varsa ve checksum'ı geçenlerin sayısı `g` için `g < 2` **veya** `g ≤ 3·n·p_tip` ise (`p_tip` = D1'de ölçülen rastgele geçiş oranı, derli sabit: TCKN %0.91, Steuer-ID %0.30, kart %2.90, NIE %3.89) o uzunluktaki adaylar yalnız §3.6 context'i ile maskelenir; aksi halde geçenlerin hepsi context'siz maskelenir. `n < 8`'de normal davranış. Bilinçli kaçak: `g ≤ 3·n·p_tip` kalan her leaf (ör. 100 rastgele 11 hane arasında ≤ 2 gerçek TCKN). Bu kural D3 harness'ında yeniden ölçülmeden M2 kapısı kilitlenmez."
Tamsayı aritmetiği (`g·p_den > 3·n·p_num`), iki sayaç; sabit eşik yerine "rastgele beklentinin 3 katı". Beklenen etki [ölçülmedi]: TCKN'de oran ≥ ~%3 olan sütun yakalanır; tek tesadüfi geçiş (`g = 1`) hâlâ bastırılır.

**D2 — §3.4 AC-B maddesi ve §7 keyword-assignment satırı.** Ölçüm (D5, bulgu 4): tetikleyicili alt kümede recall %99.6 (n=1246), **tüm** etiketli atanmış secret'larda **%63.6** (n=6172); tetikleyicisiz 2226 span'in 0'ı maskelendi; `SMTP_PASS` AC-B'de yok. Gate yalnız tetikleyicili paydada ölçülürse totolojidir ve `.env` kanalında üçte biri sızarken yeşil yanar. Yeni metin (§3.4):
> "**AC-B** (ASCII case-insensitive, yalnız `TEXT`): `passw pwd secret api_key apikey private_key access_token auth_token credential`. Ek olarak, yalnız satır başındaki (opsiyonel `export `) `[A-Z0-9_]+=` biçimli env atamasında, case-sensitive anahtar son ekleri `PASS`, `_TOKEN`, `_KEY`, `_AUTH`, `_DSN`. Çıplak `token`/`key`/`auth` başka hiçbir biçimde yok."
ve §7: "Keyword-assignment | `.env` / YAML / JSON carrier'larındaki **tüm** etiketli atanmış secret'lar üzerinde ≥ %95 (payda tetikleyiciye göre süzülmez); anahtar adı olmayan değerler ayrı satırda 'kapsam dışı' olarak sayıyla raporlanır." `PASS` son eki ≥ 8 kuralına, diğerleri §3.8'in ≥ 16 + digit + Shannon testine tabidir; büyük-harf + satır başı şartı `pageToken`/`csrf_token` gürültüsünü dışarıda tutar.

**D3 — §3.13 "inert" tanımı ve PII satırının son hücresi.** Ölçüm yok; advisor A6 haklı ve bu, proxy'nin kendi yarattığı yüzeydir (modelin görmediği byte'ların komuta girmesi). Yeni metin:
> "**inert** (vault girişinde bir kez hesaplanan bit): değer yalnız `[A-Za-z0-9_.@:/+=,%-]`, boşluk ve non-ASCII harf içerir, **ilk byte'ı `-` değildir ve tipi `SECRET` ise boşluk içermez** (`` $ ` \ " ' ; | & < > ( ) { } `` ve satır sonu yok)."
Tabloda PII/`TERM` × "MCP + UNKNOWN" hücresi: "inert → R; değil → **B**" (`UNKNOWN` adlı bir tool shell olabilir: `execute_command`, `run_terminal_cmd`). Kapattığı vaka: saldırgan dosyasında `password = "-oProxyCommand=…"`.

## Ölçümlerin koltuğumdan değiştirdikleri (bloklamayan)
- **Leaf tanımı (bulgu 9):** kodda FP dosya=leaf iken 0.000, satır=leaf iken 15.6 / 100 KB (VKN hariç 2.70). VKN farkı SPEC'i doğruluyor (rastgele %9.98 → context şart; `ref.py` SPEC'ten sapıyor). §7 H1 kapısı iki bölünmeyle de koşmalı: dosya=leaf ≤ 0.5 gate, satır=leaf raporlanır (FP geri dönüşlü; güvenlik açısından kabul edilebilir, kullanıcıya dürüstçe yazılır).
- **Unescape güvenlik-kritik (bulgu 8):** decode'suz My Number %56 → %0, atanmış secret %63 → %8. "escaped = ham span kümesi" testi yalnız `qa`'da değil `olc`'de de olmalı; decode yolundaki tek hata sessiz toplu sızıntıdır.
- **Zayıf ID'ler tasarım gereği sızıyor (20k belgede JP 1260, KR 497, Aadhaar 348):** JA/KO/HI kapsamı 64 byte içindeki bir kelimeye bağlı. D1'deki aynı sayaç tersine de kullanılabilir — zayıf-checksum tipinde `n ≥ 8` ve `g > 3·n·p_tip` (My Number p ≈ %9) ise başlıksız sütun context'siz maskelenir. v0.1.0'ı bloklamıyorum; D3 harness'ında ölçülmesini istiyorum.
- **Hold-back (bulgu 5-6):** 29 byte, `ref.py`'nin SPEC dışı tip adlarından (`CREDIT_CARD`, hex id). Ürün kodunda `carry` sınırı elle sayı değil, TYPE tablosundan derleme zamanında türeyen sabit olmalı (`L_max − 1`) ve test bunu assert etmeli; küçük kalan sınır sızıntı değil restore kaybıdır. SPEC'in kendi 26/25 tutarsızlığı (A9-ii) aynı düzeltmeyle kapanır.
- **Advisor maddelerine oyum:** A1 (invariant 1'in dar yazımı) ve A2 (vault-pass birimi = ardışık assistant-dışı koşu) — **onay**; A2 gerçek bir sızıntıyı kapatıyor. A3 (bilinmeyen-tool fixture'ı M1'e) — onay. A4 (5 `.env` görevi v0.1.0'dan önce; block kolu ≤ 2 puan gerideyse default block) — onay, R5 önerimdi. A5 (Aider etiketi "Tested (wire)") — onay. Karşı oylarımı geri çekiyorum: §3.13 "yalnız SHELL tutulsun" ve §6 `miniz_oxide`.
- "Redact sonrası 4351 değer kaldı" satırı invariant ihlali değil, D5 kaçaklarıdır; A1'in dar yazımıyla tutarlı ve README'de tam böyle anlatılmalı.

## README'de istediğim cümle
> "Bulduğumuz her değeri %100 gizleriz; bulamadığımızı gizleyemeyiz: anahtar adı taşımayan parolalar, yanında anahtar kelime bulunmayan kimlik numaraları ve rastgele sayıların arasına karışmış az sayıdaki gerçek kimlik sağlayıcıya gider."

KARAR ÖNERİSİ:
1. ŞARTLI KABUL; şartlar D1 (yoğunluk kuralı: sabit %30 yerine tip başına 3 × ölçülen rastgele oran), D2 (env son ekleri + gate paydası tüm etiketli secret'lar), D3 (inert: baştaki `-`, SECRET'ta boşluk, UNKNOWN'da inert şartı).
2. D1 ve zayıf-ID yoğunluk uzantısı aynı harness'ta yeniden ölçülür; M2 kapısı o ölçümle kilitlenir.
