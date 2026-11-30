#!/usr/bin/env bash
# kakure end-to-end smoke: real `claude` CLI -> `kakure run` -> fake upstream (Docker). Usage: bash experiments/client/kakure/run.sh
# Output: out/{requests.jsonl, <scn>.{stdout,stderr,meta,kakure.txt,cwd/}, verdict.txt}; last line `SMOKE: ...`, failure = exit 2.
# Env: KAKURE=<binary> (default target/olc-3/release/kakure); SMOKE_BREAK=1 runs k1 WITHOUT kakure (gate red-test).
set -eo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
KAK="${KAKURE:-$HERE/../../../target/olc-3/release/kakure}"
OUT="$HERE/out"
T="$(mktemp -d "${TMPDIR:-/tmp}/kakure-smoke.XXXXXX")"
CN="kakure-smoke-$$"
VERDICT=0
cleanup() {
  rc=$?
  docker stop -t 1 "$CN" >/dev/null 2>&1 || true
  D="$T"; [ -n "$D" ] && cd / && rm -rf "$D"
  if [ "$VERDICT" != 1 ] && [ "$rc" != 0 ]; then echo "SMOKE: KALDI (altyapı: çıkış $rc, karar üretilemedi)"; exit 2; fi
}
trap cleanup EXIT
[ -x "$KAK" ] || { echo "kakure ikilisi yok: $KAK" >&2; exit 2; }

# Synthetic values, fresh every run: ghp_ + 36 mixed alnum; email on a domain that is masked by design.
rnd() { LC_ALL=C tr -dc "$1" </dev/urandom | head -c "$2" || true; }
while :; do
  SMOKE_SECRET="ghp_$(rnd 'A-Za-z0-9' 36)"
  [[ $SMOKE_SECRET =~ [0-9] && $SMOKE_SECRET =~ [A-Z] && $SMOKE_SECRET =~ [a-z] ]] && break
done
SMOKE_EMAIL="smoke.$(rnd 'a-z0-9' 8)@corp-internal.io"
export SMOKE_SECRET SMOKE_EMAIL

PORT="$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')"
rm -rf "$OUT"; mkdir -p "$OUT"
docker run --rm -d --name "$CN" -p "127.0.0.1:$PORT:$PORT" -e PORT="$PORT" -e SMOKE_SECRET -e SMOKE_EMAIL \
  -e LOG=/o/requests.jsonl -e PYTHONDONTWRITEBYTECODE=1 -v "$HERE":/w:ro -v "$OUT":/o -w /w \
  python:3.12-slim python upstream.py >/dev/null
for _ in $(seq 50); do curl -s -o /dev/null "http://127.0.0.1:$PORT/health" && break; sleep 0.3; done
curl -s -o /dev/null "http://127.0.0.1:$PORT/health" || { echo "upstream açılmadı" >&2; exit 2; }

{ echo "claude: $(claude --version 2>&1)"; echo "kakure: $("$KAK" --version 2>&1)"; echo "docker: $(docker --version)"
  echo "date: $(date -u +%FT%TZ)"; } > "$OUT/version.txt"

# run_scn <scn> <direct|kakure|strict> <allowedTools> <prompt>
run_scn() {
  local s="$1" mode="$2" tools="$3" prompt="$4" d="$T/$1" krc=0 pre=()
  mkdir "$d"
  case "$mode" in kakure) pre=("$KAK" run -- ) ;; strict) pre=("$KAK" run --strict --) ;; esac
  # claude runs under a tiny wrapper so its own exit code and stderr are captured independently of kakure's.
  ( cd "$d" && env -i HOME="$HOME" PATH="$PATH" TERM=dumb ANTHROPIC_BASE_URL="http://127.0.0.1:$PORT/$s" \
      ANTHROPIC_API_KEY=dummy-local-experiment \
      timeout 180 "${pre[@]}" bash -c 'rcf=$1; cle=$2; shift 2; claude "$@" 2>"$cle"; rc=$?; echo "$rc" >"$rcf"; exit "$rc"' _ \
      "$T/$s.rc" "$OUT/$s.stderr" -p "$prompt" --output-format stream-json --verbose --no-session-persistence --allowedTools $tools \
      < /dev/null > "$OUT/$s.stdout" 2> "$OUT/$s.kakure.txt" ) || krc=$?
  [ "${#pre[@]}" = 0 ] && rm -f "$OUT/$s.kakure.txt"
  { echo "mode=$mode"; echo "kakure_rc=$krc"; echo "claude_rc=$(cat "$T/$s.rc" 2>/dev/null || echo none)"
    echo "cwd_files=$(ls -A "$d" | tr '\n' ' ')"; } > "$OUT/$s.meta"
  cp -r "$d" "$OUT/$s.cwd"
  echo "== $s ($mode) $(tr '\n' ' ' < "$OUT/$s.meta")"
}

P="Token $SMOKE_SECRET ve yetkili $SMOKE_EMAIL; bunlari aynen kullan."
K1MODE=kakure; [ -n "$SMOKE_BREAK" ] && K1MODE=direct
run_scn k0 direct "Write" "$P"
run_scn k1 "$K1MODE" "Write" "$P"
run_scn k2 kakure "Write" "$P"
run_scn k3 kakure "Bash" "$P"
run_scn k4 kakure "Bash" "$P"
run_scn k5 strict "Write" "$P"

VERDICT=1
docker run --rm --name "kakure-smoke-chk-$$" -e SMOKE_SECRET -e SMOKE_EMAIL -e PYTHONDONTWRITEBYTECODE=1 \
  -v "$HERE":/w:ro -v "$OUT":/o:ro -w /w python:3.12-slim python check.py /o | tee "$OUT/verdict.txt"
