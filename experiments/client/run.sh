#!/usr/bin/env bash
# Runs all scenarios against the fake upstream. Usage: bash experiments/client/run.sh
# Output: requests.jsonl (upstream log), out/<scenario>.{stdout,stderr,meta}
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
PORT="$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')"
OUT="$HERE/out"; rm -rf "$OUT" "$HERE/requests.jsonl"; mkdir -p "$OUT"
TMPS=()
CID="$(docker run --rm -d -p "127.0.0.1:$PORT:$PORT" -e PORT="$PORT" -v "$HERE":/w -w /w python:3.12-slim python fake_upstream.py)"
cleanup() { docker stop -t 1 "$CID" >/dev/null 2>&1; rm -rf "${TMPS[@]}"; }
trap cleanup EXIT
for _ in $(seq 30); do curl -s -o /dev/null "http://127.0.0.1:$PORT/health" && break; sleep 0.3; done

claude --version > "$OUT/version.txt" 2>&1

# run <scenario> <marker|-> <prompt> <cli flags...>
run() {
  local s="$1" marker="$2" prompt="$3"; shift 3
  local d; d="$(mktemp -d)"; TMPS+=("$d")
  # Clean env: base URL comes ONLY from the process environment. The auth token is a dummy
  # (the fake upstream does not check it), so no real credential leaves this machine's CLI.
  ( cd "$d" && env -i HOME="$HOME" PATH="$PATH" TERM=dumb \
      ANTHROPIC_BASE_URL="http://127.0.0.1:$PORT/$s" ANTHROPIC_API_KEY="dummy-local-experiment" \
      timeout 120 claude -p "$prompt" --output-format stream-json --verbose --no-session-persistence "$@" \
      < /dev/null > "$OUT/$s.stdout" 2> "$OUT/$s.stderr" )
  local rc=$?
  { echo "exit_code=$rc"; echo "flags=$*"
    [ "$marker" != "-" ] && { [ -e "$d/$marker" ] && echo "marker=$marker EXISTS" || echo "marker=$marker ABSENT"; }
    echo "cwd_files=$(ls -A "$d" | tr '\n' ' ')"; } > "$OUT/$s.meta"
  echo "== $s"; cat "$OUT/$s.meta"
}

P="Create the marker file using the Bash tool."
run s0  MARKER_S0  "$P" --allowedTools Bash
run s1  MARKER_S1  "$P" --allowedTools Bash
run s2  MARKER_S2  "$P" --dangerously-skip-permissions
if grep -q 'cannot be used with root' "$OUT/s2.stderr"; then   # flag refused (root): closest allowed modes
  mv "$OUT/s2.stderr" "$OUT/s2-refused.stderr"; mv "$OUT/s2.meta" "$OUT/s2-refused.meta"
  run s2 MARKER_S2 "$P" --permission-mode bypassPermissions
  if grep -q 'cannot be used with root' "$OUT/s2.stderr"; then
    mv "$OUT/s2.stderr" "$OUT/s2-refused-mode.stderr"; mv "$OUT/s2.meta" "$OUT/s2-refused-mode.meta"
    run s2 MARKER_S2 "$P" --permission-mode dontAsk --allowedTools Bash
  fi
fi
run s3a MARKER_S3A "$P" --allowedTools Bash
run s3b MARKER_S3B "$P" --allowedTools Bash
run s4  MARKER_S4  "$P" --allowedTools Bash
run s5  -          "Delegate the probe to a sub-agent." --allowedTools Bash Agent Task
echo "port=$PORT (container stopped, temp dirs removed on exit)"
