# R02 — perf — DETECTION ENGINE algoritması

Tüm throughput rakamları [U] (05/02: hiçbir şey ölçülmedi); aşağıdakiler bütçedir, M0 benchmark'ı ile doğrulanır.

## Pipeline (span başına; span = dialect adapter'ın verdiği redactable JSON string value)
**S0 — decode+fold, tek kopya.** Span'i reusable scratch buffer'a kopyala (retained cap 1 MB): `\n \" \\ \/ \uXXXX` (surrogate pair dahil) çözülür; AYNI geçişte full-width/Devanagari digit -> ASCII digit, `－ ー ‐` -> `-` katlanır. Sparse offset map: yalnız uzunluk değiştiren noktalarda `(decoded_off, raw_off)`, sorted Vec, hit'te binary search. Raw'a dönüşte range escape/UTF-8 sınırına dışa doğru snap edilir.
**S1 — candidate finder, 3 lineer geçiş (decoded üzerinde):**
 (a) AC-A case-sensitive, ~45 secret prefix (`sk-ant-`, `ghp_`, `AKIA`, `eyJ`, `-----BEGIN`, `://` ...) — Teddy için <= 100 literal (02 §5);
 (b) AC-B ASCII case-insensitive, ~12 assignment keyword (`password`, `secret`, `token`, `api_key` ...);
 (c) `memchr('@')` (email) + elle yazılmış digit-run tarayıcı (>= 8 digit, ayraçlı; iki yanı alnum ise atla — 03 §A.9 kural 1).
**S2 — anchored validator.** Statik tablo `{id, literal, class[256], min_len, max_len, check_fn, ctx_triggers, priority}`; ileri/geri yürüyüş, lookahead cap 16 KB (PEM). Checksum'lar: Luhn, mod-97, TCKN, ISO 7064, mod-23, GSTIN, Verhoeff, CRC32.
**S3 — gate.** Weak/none-checksum aday validator'ı geçtikten SONRA +-40 byte pencerede `ctx_triggers` aranır (<= 10 kelime, naive memmem, ~100 ns). Generic assignment kuralı: Shannon (256-bucket histogram) + digit şartı, action = warn/sayaç (02 §4, 01 §5).
**S4 — overlap + emit.** Span'ler SmallVec; sort `(start, -priority, -len)`. Priority: PEM > DB-URL password > prefix secret > JWT > checksum ID > email > generic. Tam kapsanan düşük öncelikli span atılır; kısmi kesişimde union alınır, tip = yüksek öncelikli. O(k log k). Placeholder `[[TYPE_xxxxxxxx]]`, HMAC = `ring::hmac` (zaten link'li, yeni crate yok).

## Kararlar
- **`regex` crate core'da YOK, `regex-automata` da yok.** 05 §1 tablosundaki "anchored regex-automata verification" önerisini reddediyorum: ~40 format + ~15 ID için class-table validator yeter; regex +1-2 MB (02 §5/§7) ve lazy-DFA cache +2 MiB RSS (05 §3). advocate "config dosyası yok" dediğine göre user pattern yok, runtime compiler'a gerek de yok. İhtiyaç doğarsa cargo feature.
- **detect'e concede (R1'deki kendi pozisyonumu değiştiriyorum):** "NFKC = body kopyası, kaçın" demiştim. Yanlış gerekçe: tool_result'ların neredeyse hepsi `\n` içerir, yani 05 §4'ün "backslash'siz fast path"i büyük span'lerde nadirdir; sec'in madde 7'si (decode edilmeden tarama yok) zaten bir kopya zorunlu kılıyor. Kopya memcpy hızında (~40 us/200 KB). Ama detect'in "kopyasız sınıf tablosu" önerisi (r01 madde 3) de tutmaz: full-width digit UTF-8'de 3 byte (`EF BC 9x`), 256'lık byte-class tablosuna sığmaz. Çözüm: fold'u S0 kopyasının içine göm.
- **02 §7 Stage 0'ı reddediyorum** ("raw escaped byte'ları tara, unescape kopyası yok"): `AKIAI...` bypass'ı (05 §4). sec haklı.
- **İsim çatışması — R1 itirazımı daraltıyorum.** Context trigger'ları full-pass automaton'dan çıkarıp S3'e (aday-sonrası, lazy) taşıyınca "7 dil literal sayısını 100'ün üstüne iter, Teddy kapanır" riskim ID'ler için kalkıyor. İsim trigger'ları ise çapa olduğundan full pass ister; fakat detect bunu `user` rolündeki düz metinle sınırladı (r01 madde 4) ve o metin turn başına tipik < 2 KB. Ayrı AC-C, yalnız user-text span'lerinde: maliyet ~0, veri < 50 KB. **Perf gerekçesiyle veto'm yok.** Şartlarım: (1) AC-C asla tool_result/system üzerinde koşmaz; (2) `I am`, `this is`, `ben`, `soy`, `ich bin` gibi çıplak kopula trigger'ları girmez (hit fırtınası + FP); (3) gazetteer/FST hâlâ OUT. Default açık/kapalı kararı perf değil FP verisidir: advocate'in lockfile gate'i + detect'in 100 prompt'luk seti sonuçlanana dek default kapalı.
- **advocate'e itiraz:** "per-block frozen cache var olma şartı" (r01 madde 5) değil. Engine `(key, ruleset, span bytes)` üzerinde pure function ve trigger penceresi span sınırını aşmıyorsa, proto'nun invariant'ı cache'siz sağlanır. Koşul: ruleset process ömrünce immutable (SIGHUP/mtime reload MVP'de yok) — proto'nun "config oturum ortasında değişirse cache'ten replay" senaryosu böylece hiç oluşmaz. detect'in "blok sınırını aşan trigger çalışmaz" kaygısı bu saflığın bilinçli bedeli.
- **sec'e katılıyorum:** `tools[].description` + `system` dahil her string leaf taranır; sabit ~20-50 KB, bütçeye girer. Detector timeout timer'ı ise gereksiz: tüm aşamalar O(n + hit x sabit), backtracking yok; lookahead cap yeter, timer = idle wakeup.

## Maliyet bütçesi (100 KB, tek core, uncached; CI'da ölçülür)
S0 <= 50 us | AC-A <= 200 us | AC-B <= 100 us | `@`+digit-run <= 120 us | S2-S4 <= 130 us (hit başına median <= 200 ns, worst <= 2 us; HMAC ~1 us yalnız kabul edilen hit'te). **Toplam <= 0.6 ms/100 KB**, hot path'te allocation yok. Yeni kural/pack: temiz korpusta toplam scan süresini > %5 artırırsa merge edilmez; her pack ayrı benchmark satırı.

KARAR ÖNERİSİ:
1. Engine = S0 decode+fold (tek kopya, sparse offset map) -> 3 lineer candidate geçişi -> class-table validator -> lazy context gate -> priority overlap; `regex`/`regex-automata` core dışı.
2. İsim trigger kuralları binary'de olabilir, yalnız user-role span'lerinde ayrı AC-C ile; default kapalı, FP gate geçince açılır; gazetteer OUT.
3. Ruleset process ömrünce immutable + span-local pure detection; per-block cache yok, bütçe 0.6 ms/100 KB aşılırsa yeniden açılır.
