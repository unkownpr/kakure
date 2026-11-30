# SONUC — gerçek `claude` ↔ `kakure run` uçtan uca duman testi

**Karar: SMOKE: KALDI.** Ürün hatası bulundu: gerçek Claude Code'un her isteği kakure'de 400 alıyor; hiçbir istek upstream'e ulaşmıyor (K1–K5 ölçülemedi, bkz. "ÖLÇÜLMEDİ").

**Ortam** (`out/version.txt`, son koşu): `claude 2.1.332 (Claude Code)`, `kakure 0.0.0` (`target/olc-3/release/kakure`, branch `m1`), `Docker 28.4.0`, 2026-11-30 (UTC), Linux, uid 0. Upstream sahte (`upstream.py`, `python:3.12-slim`, `127.0.0.1:<OS'tan alınan port>`); gerçek API'ye istek gitmedi, kimlik bilgisi yok (`env -i … ANTHROPIC_API_KEY=dummy-local-experiment`). Sentetik değerler her koşuda yeniden üretilir (`ghp_`+36 karışık alnum; `smoke.<8>@corp-internal.io`).
Tekrar: `bash experiments/client/kakure/run.sh` (≈35 sn; çıkış 2 = KALDI). Kapı kırmızı-testi: `SMOKE_BREAK=1` (K1'i kakure'siz koşar).

## Yapı
- `upstream.py`: sahte Messages upstream'i (SSE). Log'a değer yazmaz: `raw_*_seen` TÜM ham gövdede (düz, JSON-escape, %-kodlu, hex, base64 3 hizalama + urlsafe), placeholder'lar, mesaj sayısı, son mesajdaki `tool_result` özeti. K1: `ECHO <p1> <p2>` metnini her iki token'ın ortasından keserek 4 `text_delta`'ya böler; K2: `Write` argümanı 7 baytlık `input_json_delta`'larla; `cwd` istekteki `Primary working directory:` satırından.
- `check.py`: karar (beklentiler senaryo adına bağlı, mod'a değil). `run.sh`: koşu + temizlik.
- claude, kakure'nin çocuğu olan küçük bir `bash -c` sarmalayıcısı altında koşar: claude'un çıkış kodu ve stderr'i kakure'ninkinden bağımsız yakalanır (özetin etiketi bu yüzden `bash`).

## Sonuç tablosu (iki ardışık koşu aynı sonucu verdi)

| Senaryo | Beklenen | Gözlenen | Karar |
|---|---|---|---|
| K0 kontrol (kakure yok) | `raw_secret_seen=true`, `raw_email_seen=true` | 1 istek, 87 349 bayt; ikisi de `true`; claude çıkış 0 | GEÇTİ (harness sızıntıyı görüyor) |
| K1 metin (`kakure run`) | tüm isteklerde raw=false, SECRET+EMAIL placeholder, sonuç metninde orijinaller | upstream'e 0 `/v1/messages`; claude `API Error: 400 kakure: unknown message role`; kakure ve claude çıkış 1 | KALDI |
| K2 LOCAL (`Write`) | `k2.txt` orijinal secret+email | model turu hiç gelmedi; `k2.txt` yok | KALDI |
| K3 SHELL (`Bash`+secret) | `k3.txt` placeholder | aynı 400; `k3.txt` yok | KALDI |
| K4 SHELL (`Bash`+email) | `k4.txt` orijinal email | aynı 400; `k4.txt` yok | KALDI |
| K5 `--strict` | K1 ile aynı | aynı 400 | KALDI |

Her kakure senaryosunda kakure çıkış kodu = claude çıkış kodu (1 = 1; `kakure_rc` ve `claude_rc`, `out/<s>.meta`) ve çıkış özetinde sentetik değer yok (`check.py` denetledi).

## Bulgu: `role:"system"` mesajı → 400 (ürün hatası, düzeltilmedi)
Claude Code 2.1.332 `messages` dizisine ikinci eleman olarak `{"role":"system","content":[{"type":"text",…,"cache_control":…}],"output_config":{…}}` koyuyor (en küçük istek, `claude -p hello`: roller `['user','system']`; `--bare`, `--safe-mode`, `--disable-slash-commands` ile de aynı, yani kullanıcı plugin/hook'larından değil). `src/dialect/anthropic.rs:161-167` `user`/`assistant` dışını `Error::UnknownRole` yapıyor → listener 400 dönüyor, upstream'e hiçbir şey gitmiyor (fail-closed, sızıntı yok; ama `run -- claude` hiç çalışmıyor).
En küçük yeniden üretim (ağ gerekmez; 400 forward'dan önce):
```
kakure run -- sh -c 'curl -s -w "\nHTTP %{http_code}\n" -X POST "$ANTHROPIC_BASE_URL/v1/messages" -H "content-type: application/json" -d "{\"model\":\"m\",\"max_tokens\":1,\"messages\":[{\"role\":\"user\",\"content\":\"hi\"},{\"role\":\"system\",\"content\":[{\"type\":\"text\",\"text\":\"x\"}]}]}"'
→ {"type":"error","error":{"type":"invalid_request_error","message":"kakure: unknown message role"}}  HTTP 400
```
Log'dan birebir (`out/k1.kakure.txt`, kakure özeti):
```
upstream: 127.0.0.1:47525 (env)
kakure — oturum özeti (bash, 4 sn)
İstek      : 6 görüldü · 0 tarandı · 6 reddedildi
Maskelenen : yok
Geri konan : 0 · bilinmeyen etiket: 0 · tool argümanında tutulan (secret yalnız yerel dosya tool'una geri konur): 0
Ölçüm      : tarama p99 - ms/100 KB · eklenen gecikme p99 - ms · tepe RSS 4.4 MB
```
(K3 özeti aynı sayılarla. Rol listesi run.sh'in değil, tek seferlik bir yakalama sunucusunun ölçümü; run.sh log'unda yalnız K0 kaydındaki `n_messages: 2` var.)

## Diğer ölçümler
- Upstream'e ulaşan `/v1/messages` dışı istekler (K0, kakure'siz): `HEAD /api/hello` ×1. Kakure altında hiç `HEAD /api/hello`/`count_tokens` upstream'e gelmedi (kakure `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` enjekte ediyor; ayrıca 6 istek 400'de kaldı), yani kakure'nin bu yolları geçirmesi ölçülemedi.
- K0 isteği (`requests.jsonl`): 87 349 bayt, 12 tool, `n_messages: 2`.

## ÖLÇÜLMEDİ
- K1–K5'in asıl iddiaları (upstream'e maskeli gitme, metne/`Write`'a geri koyma, `Bash`'te placeholder, inert email'in SHELL'e restore'u, `--strict` farksızlığı, parçalı delta'larda geri koyma): 400 yüzünden hiç tur oluşmadı. `check.py`'nin yeşil yolu yalnız sentetik bir `out/` ile doğrulandı (yeşil → `GEÇTİ`, k3'e ham secret koyunca → `KALDI`); gerçek ürün geçişi ile koşmadı.
- Kapı kırmızı-testi (`SMOKE_BREAK=1`): k1 `raw_secret=1/1`, `raw_email=1/1` → KALDI, çıkış 2 (ürün zaten kırmızı olduğundan diğer senaryolar da KALDI; "yalnız k1 kırmızı" izole gösterilemedi).
- JSON `\uXXXX` kaçışlı ya da başka kodlamalı sızıntı biçimleri aranmadı. `br`/`zstd` gövde çözülmez (görülürse `undecodable` → KALDI). `claude --bg`, interaktif mod, çok-tool'lu mesaj, sub-agent bu testte yok. Tek claude sürümü, senaryo başına tek koşu (ikinci koşu yalnız karar satırı için).
