# Hızlı kapı (olc, <30 sn) ve tam kapı (qa). Tüm komutlar Docker içinde; host'ta python koşmaz.
# Kapı betikleri set -eo pipefail ile başlar; karar çıkış kodundan türer (AGENTS.md). Başarısızlık = çıkış 2.
IMG      ?= python:3.12-slim
SHELL     = /bin/bash
PY_FILES ?= experiments/gen.py experiments/ref.py experiments/verify.py
DOCKER    = docker run --rm -e PYTHONDONTWRITEBYTECODE=1 -w /w

# Konteyner içi: her başarısızlık "SEBEP: ..." basıp çıkar. py_compile çıktısı /tmp'ye (__pycache__ yok).
define OLC_IN
fail() { echo "SEBEP: $$1"; exit 1; }
for f in $(PY_FILES); do
  python -c "import py_compile,sys,os; py_compile.compile(sys.argv[1], cfile='/tmp/'+os.path.basename(sys.argv[1])+'c', doraise=True)" $$f || fail "py_compile $$f"
done
for t in gen ref; do
  o=$$(python experiments/$$t.py selftest 2>&1) || fail "$$t selftest çıkış kodu"
  [ "$$(printf '%s\n' "$$o" | tail -n 1)" = "SELFTEST OK" ] || fail "$$t selftest son satır SELFTEST OK değil"
done
n=$$(wc -l < AGENTS.md); [ "$$n" -le 200 ] || fail "AGENTS.md $$n satır (>200)"
m=$$(awk '/^## Tekrar eden hatalar/{f=1;next} /^## /{f=0} f && /^- /{c++} END{print c+0}' AGENTS.md)
[ "$$m" -le 15 ] || fail "Tekrar eden hatalar $$m madde (>15)"
echo "olc: py_compile + 2 selftest + AGENTS.md $$n satır, $$m hata maddesi"
endef
export OLC_IN

# --- Rust (M1a): Docker icinde; olc = hizli (KAKURE_QUICK, debug), qa = tam (release testleri, clippy, deps.allow, diferansiyel test).
RUST_IMG ?= rust:1-slim-bookworm
RUST      = docker run --rm -w /w -v "$$PWD":/w -v spike-cargo-cache:/usr/local/cargo/registry -e CARGO_TARGET_DIR=/w/target $(RUST_IMG)

define RUST_OLC_IN
set -eo pipefail
KAKURE_QUICK=1 cargo test --quiet 2>&1 | grep -E '^test result|FAILED|panicked|^error'
endef
export RUST_OLC_IN

define RUST_QA_IN
set -eo pipefail
fail() { echo "SEBEP: $$1"; exit 1; }
rustup component add clippy >/dev/null 2>&1 || fail "clippy kurulamadi"
cargo clippy --release --all-targets -- -D warnings 2>&1 | tail -n 20 || fail "clippy"
u=$$(grep -rnE 'unsafe[ {]' src | grep -v '^src/sys.rs' | grep -vE ':[0-9]+:\s*//' || true); [ -z "$$u" ] || fail "unsafe src/sys.rs disinda: $$u"
d=$$(cargo tree -e normal --depth 1 --prefix none | tail -n +2 | awk '{print $$1}' | sort -u)
for c in $$d; do grep -v '^#' deps.allow | grep -qxF "$$c" || fail "deps.allow'da yok: $$c"; done
[ "$$(echo "$$d" | wc -l)" -le 15 ] || fail "dogrudan crate > 15 (SPEC §6)"
if cargo tree -e normal --prefix none | awk '{print $$1}' | sort -u | grep -E '^(regex|regex-[a-z-]+|serde|serde_json|toml|clap|h2|openssl|native-tls|tracing|log|reqwest|axum|tower|chrono|anyhow|phf)$$'; then fail "yasakli crate (SPEC §6)"; fi
[ "$$(grep -c '^name = ' Cargo.lock)" -le 70 ] || fail "Cargo.lock > 70 paket (SPEC §6)"
o=$$(cargo test --release --no-fail-fast 2>&1) || { printf '%s\n' "$$o" | grep -E 'FAILED|panicked|error' | tail -n 20; fail "cargo test --release"; }
printf '%s\n' "$$o" | grep -E '^test result'
echo "rust: clippy 0 uyari, deps.allow + yasak liste + lock <= 70, cargo test --release tamam"
endef
export RUST_QA_IN

.PHONY: olc qa data

# Izlenmeyen korpuslari uretir (tests/data/bench_corpus_200k.txt, spike/data/corpus2000.bin). olc/qa bunlari gerektirmez
# (tek tuketici #[ignore] bench ve spike); tools/olc_m1.sh ve spike/olc.sh betigi kendisi cagirir.
data:
	@tools/gen_data.sh

olc:
	@set -eo pipefail; \
	out=$$($(DOCKER) -v "$$PWD":/w:ro $(IMG) sh -c "$$OLC_IN" 2>&1) && rc=0 || rc=$$?; \
	printf '%s\n' "$$out"; \
	if [ $$rc -ne 0 ]; then \
	  why=$$(printf '%s\n' "$$out" | grep '^SEBEP:' | tail -n 1 | sed 's/^SEBEP: //'); \
	  echo "OLC: KALDI ($${why:-docker çıkış $$rc})"; exit 2; \
	fi; \
	rs=$$($(RUST) bash -c "$$RUST_OLC_IN" 2>&1) && rc=0 || rc=$$?; \
	printf '%s\n' "$$rs" | tail -n 12; \
	if [ $$rc -ne 0 ]; then echo "OLC: KALDI (rust: cargo test çıkış $$rc)"; exit 2; fi; \
	echo "OLC: GEÇTİ"

qa:
	@set -eo pipefail; \
	out=$$($(DOCKER) -v "$$PWD":/w:ro $(IMG) sh -c "$$OLC_IN" 2>&1) && rc=0 || rc=$$?; \
	printf '%s\n' "$$out"; \
	if [ $$rc -ne 0 ]; then \
	  why=$$(printf '%s\n' "$$out" | grep '^SEBEP:' | tail -n 1 | sed 's/^SEBEP: //'); \
	  echo "QA: KALDI (olc: $${why:-docker çıkış $$rc})"; exit 2; \
	fi; \
	rs=$$($(RUST) bash -c "$$RUST_QA_IN" 2>&1) && rc=0 || rc=$$?; \
	printf '%s\n' "$$rs"; \
	if [ $$rc -ne 0 ]; then \
	  why=$$(printf '%s\n' "$$rs" | grep '^SEBEP:' | tail -n 1 | sed 's/^SEBEP: //'); \
	  echo "QA: KALDI (rust: $${why:-docker çıkış $$rc})"; exit 2; \
	fi; \
	df=$$(tools/diff_ref.sh 2>&1) && rc=0 || rc=$$?; \
	printf '%s\n' "$$df" | tail -n 3; \
	[ $$rc -eq 0 ] || { echo "QA: KALDI (diferansiyel test çıkış $$rc)"; exit 2; }; \
	tmp=$$(mktemp); trap 'rm -f "$$tmp"' EXIT; cp experiments/SONUC.md "$$tmp"; \
	vout=$$($(DOCKER) -v "$$PWD":/w $(IMG) python experiments/verify.py 2>&1) && rc=0 || rc=$$?; \
	printf '%s\n' "$$vout" | tail -n 5; \
	[ $$rc -eq 0 ] || { echo "QA: KALDI (verify.py çıkış $$rc)"; exit 2; }; \
	[ "$$(printf '%s\n' "$$vout" | tail -n 1)" = "VERIFY DONE" ] || { echo "QA: KALDI (verify.py son satır VERIFY DONE değil)"; exit 2; }; \
	cmp -s "$$tmp" experiments/SONUC.md || { echo "QA: KALDI (SONUC.md koşu öncesi/sonrası bayt-özdeş değil)"; exit 2; }; \
	echo "QA: GEÇTİ"
