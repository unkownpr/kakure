# AGENTS.md

Tek kural kaynağı. Claude Code, Codex, OpenCode ve tüm alt ajanlar bunu okur.
Kısa tut (≤200 satır). Kod okunarak bulunabilen bilgiyi buraya yazma.
Her kural: kural + tarihli gerekçe. Gerekçesiz kural silinir.

## Proje
- Amaç: LLM API'lerine giden isteklerde PII/secret'ları placeholder'la değiştirip yanıtta geri yükleyen açık kaynak yerel proxy (`127.0.0.1`); LLM trafiğini vekiller, çalışma zamanında kendisi LLM çağırmaz. Kullanıcı: base URL'i değiştirilebilen AI ajanlarını (Claude Code, Codex) kullanan geliştirici. Kesin kapsam: `docs/SPEC.md`.
- Durum: `research/` (araştırma), `council/` (10 turluk konsey), `docs/SPEC.md` (kesin spec), `experiments/` (Python referansı + rastgele veri ölçümü, `SONUC.md`). Rust ürünü `src/` + `tests/` (M1: çekirdek + `kakure run`; doğrulayıcı düzeltme turu master'da, ölçüm `docs/OLCUM-M1.md`). Sıra SPEC §9 milestone'larıdır (M1→M4; M1'de açık kalanlar §9 (g) ve §10-10), kapı kırmızıyken sonraki milestone'un kodu merge edilmez.
- Stack: şimdi Python 3.12 referans (yalnız stdlib, `re` yok) → hedef Rust (tokio current-thread, hyper 1.x h1, rustls/ring; kilit liste SPEC §6). Docker var: TÜM komutlar Docker içinde (`python:3.12-slim`; Rust için `rust:1-slim-bookworm` + volume `spike-cargo-cache`, `CARGO_TARGET_DIR=/w/target`), host'ta python/cargo koşulmaz.
- Proje adı: `kakure` (komut adı da bu; SPEC'teki `<tool>` yer tutucusu = `kakure`).
- Canlı: domain yok (CLI aracı; sahibi "domain gerekmez" dedi) · deploy: sürümü sabit GitHub Release + `install.sh` (SPEC §6); repo: https://github.com/unkownpr/kakure (public; release henüz yok)
- Lisans: Apache-2.0.
- Bu projeye YABANCI, önerme: `regex`, `serde`/`serde_json` (yalnız dev-dep), `toml`, `clap`, `h2`, `openssl`/`native-tls`, `tracing`/`log` (SPEC §6 yasak listesi) · MITM/yerel CA · diske vault/key/değer yazma · telemetri · çocuk ajan çalışırken terminale yazma · ölçülmemiş sayıyı README'ye koymak · `gen.py` ile `ref.py` arasında kod paylaşımı (generator bağımsız kalmalı; paylaşılırsa çapraz doğrulama anlamını yitirir).

## Komutlar (hepsi Docker içinde; `python:3.12-slim`)
- Hızlı kapı (<30 sn): `make olc` → son satır `OLC: GEÇTİ`. py_compile + `gen.py`/`ref.py selftest` + AGENTS.md ≤200 satır ve ≤15 hata maddesi + `KAKURE_QUICK=1 cargo test` (debug). Hata = çıkış 2.
- Tam kapı (bitti demeden önce): `make qa` → son satır `QA: GEÇTİ` (olc + clippy `-D warnings` + `deps.allow`/yasak crate + `cargo test --release` + `tools/diff_ref.sh` fark 0 + `experiments/verify.py` ≈7 dk + `SONUC.md` koşu öncesi/sonrası bayt-özdeş; sakin makinede ≈12 dk). Hata = çıkış 2.
- Üretilmiş korpuslar git'te izlenmez (`tests/data/bench_corpus_200k.txt`, `spike/data/corpus2000.bin`; 2026-12-01: sentetik secret biçimli dizgiler push protection'a takılıyor): `make data` üretir (sha256 sabitli; `--force` yeniden).
- Tek bileşen: `docker run --rm -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD":/w:ro -w /w python:3.12-slim python experiments/ref.py selftest`
- Hızlı geliştirme ölçümü: `VERIFY_QUICK=1` örnek sayısını /100 yapar; yalnız geliştirme, sonucu `SONUC.md`'ye işlenmez (verify.py onu üzerine yazar; koştuysan dosyayı geri al).
- `__pycache__` üretme: `PYTHONDONTWRITEBYTECODE=1`. Docker'da oluşan dosyalar root sahipli kalabilir.
- Paralel thread'lerde `make qa` sıralı koşar: `until mkdir ~/.cache/kakure-qa.lock 2>/dev/null; do sleep 30; done; trap 'rmdir ~/.cache/kakure-qa.lock' EXIT INT TERM HUP; make qa` (trap'siz kilit kalır; arka plan timeout ≥30 dk).
- Rust toolchain host'ta yok, yalnız Docker'da. Ölçüm: `tools/olc_m1.sh` → `docs/OLCUM-M1.md` (betik yazar, elle düzenlenmez); makine paylaşımlı, gecikmeler üst sınırdır. Ölçülmemiş rakam "ölçülmedi" diye işaretli kalır.
- `docker run … sh -c` içinde `set -o pipefail` yazma (dash: çıkış 2, test hiç koşmaz); çıktıyı dosyaya al, `rc=$?` sakla, sonra grep'le.

## Roller
Bu oturumda alt ajan olarak bir görev metniyle çağrıldıysan "Alt ajan" bölümü bağlayıcıdır.
Kullanıcıyla konuşan ana oturumsan "Ana oturum" bölümü bağlayıcıdır.
Orkestratörün açtığı ayrı bir thread/oturumda (bb, kendi worktree + dal) tek görev yürütüyorsan "görev thread'i"sin:
kendi dalında commit, push, PR serbest ve zorunlu; merge yasak; "Alt ajan" 3–6 geçerli; görevi bütünüyle bitir.

### Alt ajan
<important>
1. Yalnız görev metninde sayılı dosyalara dokun. Dışına çıkman gerekiyorsa DUR, raporla.
2. git yazma yok: commit, checkout, switch, restore, stash, reset, clean, rebase, add -A.
   Okuma serbest: status, diff, log, show, blame. (Hook ile zorlanır.)
3. Alt ajan açma.
4. Paylaşılan kaynağa dokunma: `docker compose up/down/-p/-v`, ortak DB migration/seed,
   ortak `vendor/` veya `node_modules` yeniden kurulumu. Görev sana ayrı DB/port verdiyse onu kullan.
   `docker kill/stop/rm` yalnız kendi `--name` verdiğin konteynere; toplu `docker ps -q | xargs …` yasak.
5. Çalıştırmadığın hiçbir şey için "doğruladım/geçti" yazma. Sayıyı ölçmeden yazma.
6. Belirsizlikte makul varsayımı seç, raporda yaz. Bariz bug'ı "kullanıcı kararı" diye bırakma, düzelt.
</important>

Rapor biçimi (başka biçim yok):
```
DURUM: tamam | kısmi | bloke
DEĞİŞEN: dosya:satır — ne, neden (her dosya bir satır)
KOŞTUĞUM: <komut> → <çıktının karar satırı, ör. "Tests: 50, Failures: 0">
KOŞMADIĞIM: <neyi, neden>
VARSAYIM / RİSK: <kısa>
ANA OTURUMA İSTEK: <kapsam dışı gereken değişiklik varsa>
```

### Ana oturum (orkestratör)
- Üretim kodunu kendin yazma. İşi böl, brief yaz, alt ajana/Workflow'a ver, ölç, birleştir.
  İstisna: 1–2 satırlık mekanik düzeltme.
- Alt ajan raporu bulgu değildir. Testi, grep'i, sayıyı kendin koş.
  (Gerekçe: alt ajanlar bu projelerde ≥9 kez yanlış başarı raporladı.)
- Paralel işte dosya kümesi kesişmemesi yetmez. Docker stack, port, DB, tarayıcı oturumu, geçici dosya adı da bölünür (sandbox'sız `$TMPDIR` thread'ler arasında ortak; betik adı işe özgü olur). Paralel tam test koşuları `mkdir ~/.cache/kakure-qa.lock` kilidiyle sıralanır (eşzamanlı koşular colima VM'ini düşürdü).
- Oturumu proje kökünde başlat: başka dizinden açılınca projenin hook'ları (git kapısı) ve ajan tanımları yüklenmez.
  Paralel alt ajanlar test koşarken tam kapı koşma (VM OOM, süre eşikli testler düşer); kapı hepsi bitince, birleşik dalda bir kez.
- Silme (`rm -rf`, `find ... -exec rm`) yalnız mutlak yol değişkeniyle ve `cd "$D" || exit 1` korumasıyla; sandbox açık/kapalı kabukta `$TMPDIR` farklıdır, göreli silme proje kökünü boşaltabilir.
- Yeni klasöre yazmadan önce `git -C <hedef> log`/`status` bak; yabancı commit varsa dur (aynı prompt iki oturuma gidip aynı klasöre yazabiliyor).
- Taşıma/yeniden yazımda eski uygulamayı referans konteyner olarak kaldır; aynı tohum veriyle aynı istekleri ikisine at, durum/yönlendirme/gövde farkını ölç.
  İki ajanın da kullandığı ortak modül (sabitler/helper) önce tek commit'te yazılır; worktree'ler o commit'ten açılır.
- Her iş ayrı branch + worktree. Akış: worktree → alt ajan → ölçüm → review → commit → PR → merge main → deploy → canlı doğrulama.
- Commit, push, PR, merge, deploy, ikinci model review'ı ana oturumun işidir.
- Eski branch'e main birleştirilince yalnız çakışan dosyaları değil, tüm `git diff main` kümesini lint/test et (tam kapı); otomatik birleşen dosyada anlamsal çakışma kalır.
- Release/paket öncesi `git pull`. Deploy sonrası gerçek domain'de doğrula; `/health` 200 görmeden bitti deme.
- Bir davranış tek örnekle anlatıldıysa kuralı aynı türdeki TÜM öğelere uygula.
- Bariz mantık hatasını (ör. iptal edilmiş kayıt "yaklaşan" listesinde) karar diye sorma, düzelt.

## Doğrulama ("bitti" tanımı)
- Kapı ya da üretim betiği (`olc`/`qa`, rapor/PDF/paket/build yardımcısı) çıktıyı `| tail`/`| grep` ile kısıyorsa tarif/betik `set -eo pipefail` ile başlar (Makefile `.SHELLFLAGS` macOS make 3.81'de yok sayılır); karar satırı çıkış kodundan türer. Kapıyı bir kez bilerek kırmızıya düşürüp dene. Üretilen dosyayı teslim etmeden önce bu turda eklenen bir cümleyi çıktıda ara: betik sessizce eski çıktıyı bırakmış olabilir.
- Tam kapı 0 fail; gerçek sayıyı yaz (`212/212`).
  Testler Docker imajına kopyalanıyorsa kapı `compose run --build` kullanır; kapı sonrası test sayısı yeni testleri içermeli (eski imaj yeni testleri sessizce atlar).
- Mantık değişikliği en az bir test bırakır. Test önce kırmızı görülür.
- Testte süre sınırı yerine sorgu/adım sayısı ölçülür; paralel kapı koşuları süreyi 5–10× uzatır. Süre şartsa normalin ≥10 katı.
- İkinci model review: bağımsız Opus 5.5 alt ajanı (taze context, yalnız okur; diff + kabul ölçütü verilir). Codex CLI artık çalışmıyor (2026-10-12). Diff tabanı `git merge-base origin/main HEAD`; düz `git diff main` eski dalda başka PR'ın kodunu "silindi" gösterir.
  Review bulgusunu kodda doğrula; yanlış pozitifi düzeltme.

## Kod kuralları
- Mevcut helper/pattern/bağımlılığı kullan. Yeni bağımlılık = raporda gerekçe.
- KISS. Tek implementasyonlu interface, fabrika, "ileride lazım" kodu yok.
- Bug'da kök neden: paylaşılan fonksiyonun tüm çağıranlarını grep'le.
- Güven sınırında doğrulama, yetki, CSRF, prepared statement, XSS escape atlanmaz. OWASP Top 10.
- Dosya başlığı: `// SPDX-License-Identifier: Apache-2.0` (kaynak dosyaların ilk satırı).
- Her sayısal iddia kaynağını taşır: `(ölçüldü, Python referansı, experiments/SONUC.md Dx)` ya da `(hedef, ölçülmedi)`. SPEC §1'deki "yazılmayacak iddialar" listesi README/koda girmez.
- Test verisi sentetik üretilir (seed'li); gerçek secret/PII yok. Detection testlerinde generator validator kodunu paylaşmaz, elle etiket yok.
- Rust'ta: `forbid(unsafe_code)` (yalnız `sys`), vault/key tiplerinde `Debug`/`Display` yok, gövde hiçbir seviyede yazılmaz/loglanmaz, yeni crate = aynı PR'da `deps.allow` (SPEC §6).

## Gizli bilgi
- Bu repo'da gerçek anahtar/PII yok ve olmamalı; `.env` okuma, değeri ekrana/loga/commit'e basma. Canary'ler sentetiktir.

## Onay gereken (geri dönüşü olmayan)
Force push · veri silme · yeni canlı ortam / release yayınlama.
Bunlar dışında sorma; port doluysa boş port seç ve söyle.

## Tekrar eden hatalar
<!-- Ajan bir hatayı tekrarlayınca buraya: tarih — hata — doğrusu. En fazla 15 madde; eskiyen hook'a veya teste taşınır. -->
- 2026-11-30 — Kapı yeşil, alt ajan "tamam" dedi; non-streaming restore'da sink baypası (hedef en yakın atadan türüyordu) yalnız bağımsız review'da çıktı. Doğrusu: güvenlik kuralına dokunan her turda merge'den önce Opus review + mutasyonlu `dogrulayici`; ikiz yolların (streaming / non-streaming) ikisine aynı saldırı girdisi testi.
- 2026-11-30 — Brief'te muafiyet (maskelememe) kuralı "ref ile aynı" diye geçti; ajan ref'in sızıntısını da taşıdı (`END`'siz `BEGIN PUBLIC KEY` leaf sonuna kadar muaf, geniş userinfo `@`'i). Doğrusu: muafiyet eklerken brief dar tanımı ve "muafiyet komşu secret'ı yutamaz" testini ister; ref hakem olsa da sızıntı yönünde taklit edilmez, fark `tools/known_diffs.txt`'e yazılır.
- 2026-11-30 — Üç dal çakışmasız birleşti ama derlenmedi (iki dal aynı `use` satırını ekledi). Doğrusu: her merge'den sonra önce birleşik dalda `KAKURE_QUICK=1 cargo test`, sonra tam kapı.
