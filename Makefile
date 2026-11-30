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

.PHONY: olc qa

olc:
	@set -eo pipefail; \
	out=$$($(DOCKER) -v "$$PWD":/w:ro $(IMG) sh -c "$$OLC_IN" 2>&1) && rc=0 || rc=$$?; \
	printf '%s\n' "$$out"; \
	if [ $$rc -ne 0 ]; then \
	  why=$$(printf '%s\n' "$$out" | grep '^SEBEP:' | tail -n 1 | sed 's/^SEBEP: //'); \
	  echo "OLC: KALDI ($${why:-docker çıkış $$rc})"; exit 2; \
	fi; \
	echo "OLC: GEÇTİ"

qa:
	@set -eo pipefail; \
	out=$$($(DOCKER) -v "$$PWD":/w:ro $(IMG) sh -c "$$OLC_IN" 2>&1) && rc=0 || rc=$$?; \
	printf '%s\n' "$$out"; \
	if [ $$rc -ne 0 ]; then \
	  why=$$(printf '%s\n' "$$out" | grep '^SEBEP:' | tail -n 1 | sed 's/^SEBEP: //'); \
	  echo "QA: KALDI (olc: $${why:-docker çıkış $$rc})"; exit 2; \
	fi; \
	tmp=$$(mktemp); trap 'rm -f "$$tmp"' EXIT; cp experiments/SONUC.md "$$tmp"; \
	vout=$$($(DOCKER) -v "$$PWD":/w $(IMG) python experiments/verify.py 2>&1) && rc=0 || rc=$$?; \
	printf '%s\n' "$$vout" | tail -n 5; \
	[ $$rc -eq 0 ] || { echo "QA: KALDI (verify.py çıkış $$rc)"; exit 2; }; \
	[ "$$(printf '%s\n' "$$vout" | tail -n 1)" = "VERIFY DONE" ] || { echo "QA: KALDI (verify.py son satır VERIFY DONE değil)"; exit 2; }; \
	cmp -s "$$tmp" experiments/SONUC.md || { echo "QA: KALDI (SONUC.md koşu öncesi/sonrası bayt-özdeş değil)"; exit 2; }; \
	echo "QA: GEÇTİ"
