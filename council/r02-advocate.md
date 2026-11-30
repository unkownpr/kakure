# R02 — advocate: DETECTION ENGINE

## 1. Fikir değiştirdim: isimler MVP'de (detect'e kısmi teslim)
R1'de "isim tamamen OUT" dedim; geri alıyorum. Gerekçe: kullanıcı açıkça 7 dilde kişisel veri istedi; "isim yok" bu isteğe dürüst değil. Ayrıca R1'de FP zararını abarttım: reversible mask'te model placeholder'ı aynen yazarsa restore byte-exact (06 §2.1); zarar yalnız modelin değer üzerinde *hesap* yapması gerektiğinde çıkar, isimde bu yok.
Ama **detect'in R1 madde 4'ü eksik**, çünkü trigger kuralı yalnız kendini tanıtan ismi yakalar (03 C.4). En çok sızan isim kullanıcının *kendi* adı, müşterisi, şirketi; bunlar `git log`, home path, DB dump içinde, yani detect'in kapalı tuttuğu `tool_result`'ta (06 §1.2). Önerim iki parça:
- **(a) Kullanıcı literal listesi:** `--mask "Ayşe Yılmaz" --mask "Acme A.Ş."` veya `~/.config/<tool>/mask.txt`. Literal'ler automaton'a girer, tüm role'lerde aranır. Dil bağımsız, 7 dilde aynı kod, model yok, recall bu liste için ~%100. Opsiyonel; yoksa sıfır config bozulmaz.
- **(b) Trigger/honorific kuralları, detect'in önerdiği gibi yalnız `user` düz metninde**, ama daraltılmış: `I am / I'm / this is / ich bin / soy / ben + Capitalised` **çıkarılır** ("I am Running", "soy nuevo"). Kalan: `my name is`, `adım/ismim`, `ich heiße`, `me llamo`, `と申します`, `제 이름은`, `मेरा नाम` + `さん/様/님/씨/Bey/Hanım/Herr/Frau`. Gazetteer hâlâ OUT.
README cümlesi: "İsimler: listeye yazdıkların her yerde; yazmadıkların yalnız tanıtıldıklarında. Serbest metindeki isimler maskelenmez."

## 2. İsimlerin gizli maliyeti — proto'nun R1 kuralı burada kırılıyor
proto: "assistant block'ta taze detection yok, yalnız vault-only substitution". Uzun rastgele secret için doğru. Kısa/sözlük değerlerde **yanlış**: vault'ta `Will` veya `Can` varsa, modelin kendi yazdığı "Will this work?" sonraki turda placeholder'a çevrilir; upstream'in ürettiği byte'lar değişir, tam da proto'nun kaçındığı prefix mismatch (04 §4.3) oluşur. Öneri: assistant text block'ları için değer taraması **hiç yok**; restore yapılan block'lar `hash(restored block) -> upstream bytes` ile saklanır ve replay edilir (04 §4.3 kural 3), restore olmamış block'a dokunulmaz. Kesin, belirsizlik yok. Ek kural: tek token'lı isim < 5 karakter ise maskelenmez.

## 3. Pipeline (perf'in R1 madde 3'ünü kabul ediyorum; `regex` crate core'da YOK)
- **S0 span:** `memchr2('"','\\')` ile string value'ları; opak liste atlanır.
- **S1 tek normalize mekanizması:** span'de `\` veya high-bit byte yoksa ham byte taranır. Varsa scratch buffer'a decode (`\n \" \\ \/ \uXXXX` + surrogate) **ve aynı adımda** full-width/Devanagari rakam ile `－ ー ‐` ASCII'ye katlanır; decoded->raw offset map tutulur. detect'in "scanner'da sınıf tablosu" önerisi yerine bunu savunuyorum: escape ve full-width için tek kod yolu, validator'lar yalnız ASCII görür. NFKC yok. Uyarı: kod içeren `tool_result`'ta neredeyse her string `\n` içerir, yani "slow path" asıl yoldur; perf bunu M0'da ölçmeli, hedef >= 500 MB/s decode.
- **S2 iki aday üretici, keyword taraması yok:** (i) tek `aho-corasick`, <= 64 secret literal + kullanıcı literal'leri (Teddy sınırı ~100, 02 §5); (ii) byte-class taraması: rakam run'ı (>= 8) ve `@`. 
- **S3 hand validator:** uzunluk, 256'lık class tablosu, sınır kontrolü, checksum. Lookahead <= 512 byte (PEM <= 8 KB).
- **S4 context aday-güdümlü:** zayıf checksum'lı ID geçince ±40 byte geriye bakıp o kuralın 3-6 context kelimesi karşılaştırılır. Böylece 7 dilin context kelimeleri automaton'a **girmez**; perf'in "literal > 100, Teddy kapanır" riski (R1) kökten kalkar. Trigger kuralları ayrı küçük automaton, yalnız `user` text'inde.
- **Assignment kuralı (maskeler):** key adı `passw|secret|api_?key|private_?key|access_?token|auth_?token` + operatör + 8-150 char value, 02 §4 red listesiyle. Çıplak `token`, `key`, `auth` **yok** (100 KB'de yüzlerce hit, 02 §7). sec'in "generic = warn-only" kuralına istisna: `.env`'deki `DB_PASSWORD=` geçerse kullanıcı aracı güvenilmez bulur. Bağlamsız entropy hâlâ yok.
- **S5 overlap:** start'a göre sırala; çakışmada sınıf önceliği secret > ID > email > isim, eşitse uzun olan; kaybeden **atılır**, kırpılmaz. Confidence skoru yok.

## 4. Bütçe (kural başına kabul testi)
Hard-negative corpus'ta (lockfile, minified JS, git log, UUID dump): literal başına <= 200 aday / 100 KB, validator <= 1 µs, mask sınıfında 0 redaction. Aşan kural merge edilmez. Toplam: perf'in <= 1 ms / 100 KB hedefi.

## 5. Sorgu: bu var olmalı mı?
- Kullanıcı tanımlı **regex**: hayır. Literal liste yeter; regex = `regex-automata` +1-2 MB (02 §7) + ReDoS/size_limit yüzeyi (06 §5).
- Locale pack'in runtime data dosyası olması: hayır, tablo binary'de derli. 7 locale için loader yazmak YAGNI.

KARAR ÖNERİSİ:
1. Engine = span -> tek decode+fold scratch -> (AC <= 64 literal + digit-run/`@` adayları) -> hand validator -> aday-güdümlü context -> sınıf öncelikli overlap. `regex` crate ve kullanıcı regex'i core'da yok.
2. İsim = kullanıcı literal listesi (her yerde) + daraltılmış trigger/honorific (yalnız user text); gazetteer/NER yok; README sınırı açıkça yazar.
3. Assistant text'inde değer taraması yok; restore edilmiş block'lar hash ile replay edilir.
