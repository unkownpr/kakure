# R10 — advocate: OY

## OY: ŞARTLI KABUL
SPEC'i kabul ediyorum; aşağıdaki 3 değişiklik girerse. Üçü de ölçülmüş sayıya dayanıyor ve üçü de README'nin doğru söylemesiyle ilgili.

## Bloklayan 3 değişiklik (tam ikame cümleleri)
**D1 — §3.4 (AC-B anahtar listesi) ve §7 (keyword-assignment gate'i).** Ölçüm: anahtar adı olan span'lerde recall %99.6 (n=1246), tüm etiketli secret'larda %63.6 (n=6172); tetikleyicisiz 2226 span'in 0'ı maskelendi; kaçanlar arasında `SMTP_PASS` var (SONUC özet, bulgu 4). `*_PASS` `.env`'de en sık görülen adlardan; listede yok.
- §3.4'e ek cümle: *"AC-B anahtarlarına `pass` eklenir; yalnız anahtar adının `_`, `-` veya `.` ile ayrılmış tam bir parçası olduğunda eşleşir (`SMTP_PASS`, `db.pass` evet; `bypass`, `compass` hayır)."*
- §7'de gate satırı şu cümleyle değişir: *"Keyword-assignment iki satır yayınlar: anahtar adı değerden önce gelen span'lerde recall >= %95 (gate); tüm etiketli secret'larda ölçülen oran (gate değil, README'de aynen yazılır; ilk ölçüm %63.6)."*

**D2 — §3.7 "Neden %30 / 8" paragrafı ve "Bilinçli kaçak" cümlesi.** İkisi de ölçümle yanlışlandı: kart rastgele geçişi %10 değil %2.90, kuralın tiplerinde en yükseği ES_NIE %3.89; ve kaçak "tek gerçek kimlik" değil, çok daha geniş.
- İkame: *"Neden %30 / 8 (ölçüm: experiments/SONUC.md D1, D3): bu kuralın tiplerinde en yüksek rastgele geçiş ES_NIE %3.89 (kart %2.90, TCKN %0.91); %30 eşik bir gerçek kimlik sütununu iki rastgele sütunla aynı leaf'te yakalar (FN %0), %50 aynı durumu tümüyle kaçırır (FN %100). Bilinçli kaçak: gerçek kimliklerin oranı %10 veya altında olan her sayı-yoğun leaf'te, tetikleyicisi olmayan kimliklerin tamamı kaçar (FN %100, denenen her eşikte)."*
- **R9'daki %50 karşı oyumu geri alıyorum.** Ölçüm net: benim eşiğim SPEC'in kendi senaryosunu %100 kaçırıyordu. %30 doğru.

**D3 — §7 H1 kapısı: "leaf" tanımı.** Ölçüm: aynı 4.88 MB kod korpusunda FP dosya = tek leaf iken 0.000/100 KB, satır = leaf iken 15.6/100 KB (VKN context'liyken 2.70) (SONUC D4, bulgu 9). Tanımsız bırakılırsa gate hangi sayıyı isterse onu geçer.
- İkame: *"H1 kapısı (<= 0.5 FP / 100 KB) her dosyanın tek leaf olduğu biçimde ölçülür; aynı korpus satır = leaf biçiminde de koşar ve o sayı README'de kapı sayısının yanında yayınlanır (gate değildir)."*

## Ölçümler benim koltuğumdan neyi değiştiriyor
- **Decode zorunlu, tartışma bitti:** unescape olmadan My Number %56 -> %0, atanmış secret %63 -> %8. R2'deki "tek decode yolu" kararı sayıyla doğrulandı; "fast path" önerileri kapanır.
- **Round-trip, determinism, stream restore: 381k bölmede 0 ihlal.** "%100" kelimesini bu üç şey için kullanmak artık ölçüme dayanıyor.
- **Güçlü ve context'li sınıflarda hold-out recall %100:** generator ile dedektör aynı spesifikasyondan yazıldı; bu regresyon kanıtıdır, gerçek dünyadaki kalite iddiası değildir (§10-A14 ile aynı).
- **§10-A7'ye katılıyorum ve ölçüm bunu ağırlaştırıyor:** context'siz zayıf kimlikler tasarım gereği kaçıyor (20k belgede JP 1260, KR 497, Aadhaar 348). JA/KO için v0.1.0'ın locale'e özgü koruması "yanında tanıtıcı kelime varsa"dır. Sahibi bunu görüp onaylamalı.

## Ölçümlerin İNŞA ETMEYİ haklı çıkarmadığı şeyler
- **Anahtarsız secret için entropy dedektörü.** %63.6 kötü görünüyor, ama çözümü bağlamsız entropy değil (01 §5: function calling'i bozdu). `pass` eklenir, gerisi README'de dürüstçe yazılır.
- **Zayıf kimlikleri context'siz açmak.** Rastgele geçiş: My Number %9.9, Aadhaar %8.1, PAN %38.5. Açılırsa sayısal her log maskelenir.
- **Eşiği %10'a indirmek ya da leaf'ler arası yoğunluk durumu tutmak.** %10 eşik FP'yi %2.18'e çıkarır ve <= %5 oranlı sütunları yine %70-85 kaçırır.
- **Hold-back'i büyütmek.** 29 byte, referans dedektörün SPEC dışı uzun tip adlarından geliyor (bulgu 5-6). Düzeltilecek olan referans; `L_max` tip tablosundan derleme zamanında türetilir.
- **README'ye hız/bellek rakamı.** Bu deneyde hız ve bellek ölçülmedi; §7 bütçeleri hâlâ hedef.

## Bloklamayan muhalefetim (kayda geçsin)
`serve` token'ı env ile sabitlenebilmeli (§10-A11); isim zehirleme fixture'ının M1'e çekilmesini (§10-A3) destekliyorum, dört milestone'u kabul ediyorum.

## README'de olmasını istediğim tek cümle
> *"Adı belli olmayan parolaları ve yanında tanıtıcı kelime bulunmayan Japon, Kore ve Hint kimlik numaralarını maskelemez: kendi ölçümümüzde anahtar adı olan parolaların %99.6'sını, tüm parolaların %63.6'sını yakaladı."*
