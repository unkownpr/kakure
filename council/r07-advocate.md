# R07 — advocate: STACK LOCK & HARDWARE BUDGET

## 1. Kesim listesi (v0.1'in faydalı olması için gerekmeyenler)
| Öğe | Karar | Gerekçe |
|---|---|---|
| `doctor` (proto R6 hâlâ tabloda tutuyor) | KES | `serve` açılışta snippet'i basıyor; korunmayan ajan listesi README'de. İkinci bir config yazıcısı = kullanıcının dosyasına dokunan kod. |
| `names` komutu + sidecar | v0.1 binary'sinde YOK | R3 şartı: aday TR/JA/KO/HI setinde ölçülmeden kod yok. perf R6'nın komut tablosundan çıkmalı. |
| detect R3 B.1 "vocab-pruned MiniLM'i kendimiz eğitelim" | v0.1 kritik yolundan ÇIKAR | 1.5B teacher'dan silver etiket + fine-tune ayrı bir projedir. Spike olarak koşsun, release'i bekletmesin. |
| **Origin tagging** | **KES** | Chair tablosundan sonra tek bir hücreyi ayırıyor (izin atlanmışken shell). Bedeli gizli: Claude Code'un user text'e gömdüğü `<system-reminder>` / `@file` aralığını ayrıştırmak (proto R5 §2, hâlâ fixture'sız). Sade kural: **izin atlanmışsa hiçbir secret shell'e restore edilmez**, köken sorulmaz. Yolo kullanıcısı bir blok turu öder. R5'teki teslimimi geri alıyorum: 1 bit bedava değilmiş. |
| Span cache (assistant-origin leaf) | ERTELE, ölçüme bağla | Cache'siz de sızıntı yok (miss = vault substitution); risk yalnız prefix kırılması. Gece "cache-read oranı proxy'siz koşudan <= %1 sapma" testi (proto R1) kırmızı olursa eklenir. |
| Gemini dialect | v0.1.0'ı BEKLETMEZ | proto R6 "dördü de v0.1" diyor. Alan adları hâlâ [U] (04 §2.4). Üçü yeşilken çıkılır; `run -- gemini` o güne dek reddeder. |
| Upstream'e gzip yeniden sıkıştırma (perf R6), `--sink`, `--dry-run` (perf R6), `--upstream` (proto R6) | KES | Ölçülmemiş optimizasyon; `scan` dry-run'ın yerini alıyor; upstream process env'den miras (R6). |
| Crate'ler: `clap`, `toml`+`serde`, `regex` (yalnız dev-dep), `h2`, WS, brotli, `reqwest`/`axum` | core dışı | perf R1/R6 ile aynı; itirazım yok. |
| Kalanlar: `run`, `serve`, `scan`, isim zehirleme, shell-inert, 7 pack, `terms.txt` | TUT | `scan` ~20 satır ve aynı zamanda test harness'i. |

## 2. Yapım sırası (her milestone çalıştırılabilir)
- **M1 (1 hafta, alfa, "bunu bugün deneyebilirim"):** `run -- claude`, yalnız Anthropic Messages. Byte-identical pass-through + perf ölçüm tablosu (perf'in M0'ı) + ~45 prefix secret + email + text ve tool-arg restore (inert değer; inert olmayan placeholder kalır). İki gate ilk günden: her byte offset'te split round-trip %100, canary upstream'e 0.
- **M2:** 7 pack + keyword-assignment + `terms.txt` + `scan` + çıkış özeti + hard-negative gate (lockfile'da 0 mask).
- **M3:** isim zehirleme (3 client fixture'ı) + izin-atlama kuralı + Responses SSE + zstd + Codex launcher.
- **M4:** Chat Completions + Aider + `serve` + paketleme = **v0.1.0**.
- **Sonra, ölçüm isterse:** Gemini, span cache, sidecar, Windows.

## 3. README'ye giren 4 rakam ve CI kötü ölçerse ne olur
1. İndirme boyutu (tek binary, runtime bağımlılığı yok): bütçe <= 5 MB.
2. Boşta RAM ve boşta CPU: <= 10 MB, 0 wakeup/sn.
3. İstek başına eklenen gecikme: p99 <= 5 ms @200 KB; ilk token'a ek <= 1 ms.
4. Temiz kodda yanlış maske: lockfile/minified/git log korpusunda 0.
**Kural: README rakamı elle yazılmaz.** Son release'in CI benchmark çıktısından üretilir, ölçüm makinesi (runner tipi) yanında yazar. Bütçe = CI gate (aşım exit 2, PR birleşmez). Bütçenin kendisi M1'de tutmuyorsa (örn. binary 6.2 MB) iki yol var, üçüncüsü yok: kodu küçült ya da bütçeyi **gerekçeli, görünür bir commit'le** değiştir; README o an gerçek rakamı gösterir. "Hedef 5 MB" yazıp 6.2 dağıtmak yasak. 05'teki tüm rakamlar hâlâ [U]; M1 bitmeden README'de sayı yok.

## 4. Install — R6'daki "npm-only"yi GERİ ALIYORUM
Gerekçem "hedef kullanıcıda Node zaten var" idi. Zayıf: Aider Python, Goose Rust, ve ajanların kendileri native installer'a kayıyor [M, doğrulanmadı]. Daha ağır olan: npm ikinci bir yayın hesabı ve token'ı demek; bu konumdaki bir araç için tam litellm/PyPI senaryosu (06 §5). Platform başına 4 optionalDependency paketi de bakım.
**v0.1 tek kanal: GitHub Release** (imzalı binary + SHA-256) ve onu indirip hash doğrulayan `install.sh` tek satırı. Zaten her kanalın altındaki ilkel bu; `dist` shell installer'ı kendisi üretiyor (05 §7). `cargo binstall` aynı release'ten bedavaya çalışır, belgelenir ama "kanal" sayılmaz. npm/Homebrew: istek gelince. Kaybettiğim: `npx` ile kurulumsuz deneme. Kabul.

## 5. NLP modeli — README'deki dürüst cümle (rakamlar ölçülünce dolar, ölçülmeden komut çıkmaz)
> *"İsim ve adresleri serbest metinde bulmak bir dil modeli gerektirir; bu varsayılan kurulumda YOKTUR. `names on` yaklaşık **N MB** indirir (çekirdek M MB kalır). Model yalnız sen yeni bir mesaj yazdığında çalışır: mesaj başına ~T ms boyunca en fazla 2 CPU çekirdeği ve ~R MB RAM kullanır, 90 sn boşta kalınca kendini kapatır. Araç çıktılarını (dosya, log) taramaz. Dil başına bulduğu isim oranı aşağıdaki tablodadır; Türkçe/Japonca/Korece/Hintçe için rakam düşükse açıkça yazar. `names off --purge` her byte'ı siler. Modelsiz çalışırken isimler yalnız `terms.txt`'e yazdıkların kadar maskelenir."*
Pil için ölçemeyeceğimiz bir sayı vaat etmiyoruz; ölçebildiğimiz "mesaj başına CPU-saniye" yazılır.

KARAR ÖNERİSİ:
1. Kes: `doctor`, origin tagging, `--sink/--dry-run/--upstream`, gzip yeniden sıkıştırma; ertele: span cache, Gemini, sidecar, Windows. M1 = bir haftada `run -- claude` + secret/email + iki gate.
2. README'de 4 rakam, hepsi CI çıktısından üretilir; bütçe aşımı exit 2; bütçe ancak görünür commit'le değişir.
3. Tek kanal GitHub Release + `install.sh`; npm v0.1'de yok. `names on` cümlesi ölçülmüş N/T/R ile birlikte gelir.
