# SONUC — gerçek `claude` ↔ `kakure run` uçtan uca duman testi

**Karar: SMOKE: GEÇTİ.** K0–K5'in hepsi GEÇTİ (`out/verdict.txt`, üçüncü koşu, 2026-12-01). Sahte upstream'e karşı, tek claude sürümüyle, tek yeşil koşu; gerçek upstream/TLS ve aşağıdaki "ÖLÇÜLMEDİ" kalemleri açık.

**Tarihçe** (üç koşu; ilk ikisini ana oturum ölçtü, `out/` yalnız üçüncüyü tutuyor):
1. 2026-11-30, claude 2.1.332: KALDI. Her istek 400 `kakure: unknown message role` (bkz. Bulgu 1). Ürün hatası, düzeltildi.
2. 2026-12-01, claude 2.1.333: K0, K1, K3, K4, K5 GEÇTİ; K2 yalnız `tool_result_turu ok` denetiminden KALDI (bkz. Bulgu 2). Ürün hatası değil, `check.py` beklentisi düzeltildi.
3. 2026-12-01, aynı ikili, düzeltilmiş `check.py`: `SMOKE: GEÇTİ`.

**Ortam** (`out/version.txt`, üçüncü koşu): `claude 2.1.333 (Claude Code)` (CLI koşular arasında kendini güncelledi; ilk koşudaki 2.1.332 değil), `kakure 0.0.0` (`target/olc-3/release/kakure`, branch `m1`), `Docker 28.4.0`, 2026-12-01T02:26:43Z, Linux, uid 0. Upstream sahte (`upstream.py`, `python:3.12-slim`, `127.0.0.1:<OS'tan alınan port>`); gerçek API'ye istek gitmedi, kimlik bilgisi yok (`env -i … ANTHROPIC_API_KEY=dummy-local-experiment`). Sentetik değerler her koşuda yeniden üretilir (`ghp_`+36 karışık alnum; `smoke.<8>@corp-internal.io`).
Tekrar: `bash experiments/client/kakure/run.sh` (çıkış 2 = KALDI). Kapı kırmızı-testi: `SMOKE_BREAK=1` (K1'i kakure'siz koşar).

## Yapı
- `upstream.py`: sahte Messages upstream'i (SSE). Log'a değer yazmaz: `raw_*_seen` TÜM ham gövdede (düz, JSON-escape, %-kodlu, hex, base64 3 hizalama + urlsafe), placeholder'lar, mesaj sayısı, son mesajdaki `tool_result` özeti. K1: `ECHO <p1> <p2>` metnini her iki token'ın ortasından keserek 4 `text_delta`'ya böler; K2: `Write` argümanı 7 baytlık `input_json_delta`'larla; `cwd` istekteki `Primary working directory:` satırından.
- `check.py`: karar (beklentiler senaryo adına bağlı, mod'a değil). `run.sh`: koşu + temizlik.
- claude, kakure'nin çocuğu olan küçük bir `bash -c` sarmalayıcısı altında koşar: claude'un çıkış kodu ve stderr'i kakure'ninkinden bağımsız yakalanır (özetin etiketi bu yüzden `bash`).

## Sonuç tablosu (üçüncü koşu, `out/verdict.txt` ve `out/requests.jsonl`; tek yeşil koşu)

| Senaryo | Beklenen | Gözlenen | Karar |
|---|---|---|---|
| K0 kontrol (kakure yok) | `raw_secret_seen=true`, `raw_email_seen=true` | istek=1, 87 349 bayt; raw_secret=1/1, raw_email=1/1; placeholder yok | GEÇTİ (harness sızıntıyı görüyor) |
| K1 metin (`kakure run`) | tüm isteklerde raw=false, SECRET+EMAIL placeholder, sonuç metninde orijinaller | istek=1; raw_secret=0/1, raw_email=0/1; placeholder=EMAIL,SECRET; reddedilen=0; sonuç metni orijinal (yanıt 4 `text_delta`) | GEÇTİ |
| K2 LOCAL (`Write`) | `k2.txt` orijinal secret+email; tool_result turunda raw=false | istek=2; raw 0/2, 0/2; reddedilen=0; `k2.txt`=orijinal (`Write` argümanı 16 delta) | GEÇTİ |
| K3 SHELL (`Bash`+secret) | `k3.txt` placeholder, orijinal secret değil | istek=2; raw 0/2, 0/2; reddedilen=0; `k3.txt`=placeholder | GEÇTİ |
| K4 SHELL (`Bash`+email) | `k4.txt` orijinal email | istek=2; raw 0/2, 0/2; reddedilen=0; `k4.txt`=orijinal | GEÇTİ |
| K5 `--strict` | K1 ile aynı | istek=1; raw 0/1, 0/1; placeholder=EMAIL,SECRET; reddedilen=0; sonuç metni orijinal | GEÇTİ |

Her senaryoda kakure çıkış kodu = claude çıkış kodu (0 = 0; `kakure_rc` ve `claude_rc`, `out/<s>.meta`). Çıkış özetinde sentetik değer olmaması `check.py` denetimlerinden biridir; karar GEÇTİ.

## Bulgu 1: `role:"system"` mesajı → 400 (ürün hatası; bulundu → düzeltildi)
İlk koşuda (claude 2.1.332) Claude Code `messages` dizisine ikinci eleman olarak `{"role":"system","content":[{"type":"text",…,"cache_control":…}],"output_config":{…}}` koyuyordu (en küçük istek, `claude -p hello`: roller `['user','system']`; `--bare`, `--safe-mode`, `--disable-slash-commands` ile de aynı; tek seferlik bir yakalama sunucusunun ölçümü). `src/dialect/anthropic.rs` `user`/`assistant` dışını `Error::UnknownRole` yapıyordu → 6 istek görüldü, 0 tarandı, 6 reddedildi; upstream'e hiçbir şey gitmedi (fail-closed, sızıntı yok; ama `run -- claude` hiç çalışmıyordu).
Düzeltme: `src/dialect/anthropic.rs` — `messages` içi `role:"system"` assistant-dışı mesaj olarak tanınır (user ile aynı birim kuralı, içerik Text olarak taranır); diğer roller hâlâ 400. Testler: `tests/block_types.rs` `system_role_*` (3 test; bu belge yazılırken koşulmadı).
Yeniden üretim (düzeltmeden önce 400 veriyordu; ana oturum ölçtü: artık bu 400'ü vermiyor — bu belgeyi yazan koşmadı):
```
kakure run -- sh -c 'curl -s -w "\nHTTP %{http_code}\n" -X POST "$ANTHROPIC_BASE_URL/v1/messages" -H "content-type: application/json" -d "{\"model\":\"m\",\"max_tokens\":1,\"messages\":[{\"role\":\"user\",\"content\":\"hi\"},{\"role\":\"system\",\"content\":[{\"type\":\"text\",\"text\":\"x\"}]}]}"'
düzeltmeden önce → {"type":"error","error":{"type":"invalid_request_error","message":"kakure: unknown message role"}}  HTTP 400
```
Üçüncü koşudaki kanıt (`out/`): kakure altındaki 8 `/v1/messages` isteğinin hepsi upstream'e ulaştı, her senaryoda `reddedilen=0`.

## Bulgu 2: `Write` tool_result'ında `is_error` alanı yok (harness beklentisi; ürün hatası değil)
İkinci koşuda K2 yalnız `tool_result_turu ok` denetiminden kaldı: `k2.txt` orijinal secret+email'i içeriyordu (ürün doğru), ama `Write`'ın `tool_result`'ında `is_error` alanı yok (`out/requests.jsonl`: `"is_error": null`), `Bash`'inkinde `false` (K3, K4). `check.py` `is_error is False` bekliyordu.
Düzeltme: `check.py` `tool_turn_ok` artık yalnız `is_error is True`yi hata sayıyor. Üçüncü koşuda K2 GEÇTİ.

## Diğer ölçümler (üçüncü koşu)
- Upstream'e ulaşan `/v1/messages` dışı istekler: `GET /health` ×2 (senaryo dışı), K0'da (kakure'siz) `HEAD /api/hello` ×1. Kakure altında `/v1/messages` dışı istek upstream'e gelmedi (kakure `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` enjekte ediyor); kakure'nin bu yolları geçirmesi bu yüzden ölçülmedi.
- İstek gövdeleri (`requests.jsonl`): K0 87 349 bayt; kakure altında 87 307–87 745 bayt; hepsinde 12 tool; ilk tur `n_messages: 2`, tool_result turu `n_messages: 4`.
- Kakure oturum özetleri (`out/k*.kakure.txt`; tek koşu, senaryo başına 1–2 istek, yani p99 bir-iki örneğin en büyüğüdür):

| Senaryo | İstek (görüldü · tarandı · reddedildi) | Maskelenen | Geri konan | Tool argümanında tutulan | Tarama p99 (ms/100 KB) | Eklenen gecikme p99 (ms) | Tepe RSS (MB) |
|---|---|---|---|---|---|---|---|
| K1 | 1 · 1 · 0 | 1 secret · 1 email | 2 | 0 | 0.97 | 1.60 | 4.7 |
| K2 | 2 · 2 · 0 | 3 secret · 3 email | 2 | 0 | 1.45 | 1.32 | 4.8 |
| K3 | 2 · 2 · 0 | 2 secret · 2 email | 0 | 1 | 0.90 | 1.13 | 4.7 |
| K4 | 2 · 2 · 0 | 2 secret · 3 email | 1 | 0 | 0.87 | 1.21 | 4.6 |
| K5 | 1 · 1 · 0 | 1 secret · 1 email | 2 | 0 | 2.13 | 2.20 | 4.7 |

Her özette `bilinmeyen etiket: 0`.

## ÖLÇÜLMEDİ
- Gerçek upstream ve TLS: upstream sahte, düz HTTP, loopback.
- Kapı kırmızı-testi (`SMOKE_BREAK=1`) yeşil ürünle yeniden koşulmadı. Tek ölçüm ürün kırmızıyken yapıldı (ilk koşu: k1 `raw_secret=1/1`, `raw_email=1/1` → KALDI, çıkış 2; diğer senaryolar da 400 yüzünden KALDI), yani "yalnız k1 kırmızı" izole gösterimi hâlâ yok.
- Tekrarlanabilirlik: yeşil koşu tek kez; ardışık iki yeşil koşu yok. Tek claude sürümü (2.1.333); 2.1.332 düzeltilmiş ikiliyle koşmadı.
- JSON `\uXXXX` kaçışlı ya da başka kodlamalı sızıntı biçimleri aranmadı. `br`/`zstd` gövde çözülmez (görülürse `undecodable` → KALDI).
- `claude --bg`, interaktif mod, çok-tool'lu mesaj, sub-agent bu testte yok. Codex, Aider, OAuth login'li oturum yok.
