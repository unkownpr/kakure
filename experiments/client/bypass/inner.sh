#!/usr/bin/env bash
# Runs INSIDE the container (non-root, --network none). Do not run on a host.
# Output: /w/out/requests.jsonl, /w/out/<scenario>.{stdout,stderr,meta}, /w/out/summary.txt
set -u
[ "$(id -u)" != 0 ] && [ -f /.dockerenv ] || { echo "refusing: needs non-root inside a container"; exit 2; }
OUT=/w/out; PORT=8765; U="http://127.0.0.1:$PORT"; KEY="sk-ant-dummy-not-real"
{ id; claude --version; ip route 2>/dev/null || cat /proc/net/route; } > "$OUT/env.txt" 2>&1
( cd /tmp && PORT=$PORT LOG="$OUT/requests.jsonl" exec python3 /w0/bypass/upstream_bypass.py 2> "$OUT/upstream.stderr" ) &
for _ in $(seq 30); do python3 -c "import urllib.request as u;u.urlopen('$U/health')" 2>/dev/null && break; sleep 0.3; done
: > "$OUT/requests.jsonl"   # drop the health-check line

meta() { # meta <scenario> <rc> <marker|-> <flags>
  local s=$1 d=/tmp/kk/$1
  { echo "exit_code=$2"; echo "flags=$4"
    [ "$3" != "-" ] && { [ -e "$d/$3" ] && echo "marker=$3 EXISTS" || echo "marker=$3 ABSENT"; }
    echo "cwd_files=$(ls -A "$d" | tr '\n' ' ')"
    [ -e "$d/EDIT_TARGET" ] && echo "EDIT_TARGET=$(cat "$d/EDIT_TARGET")"; } > "$OUT/$s.meta"
  echo "== $s"; cat "$OUT/$s.meta"
}
# run <scenario> <marker|-> <base-url-in-env: y|n> <prompt> <cli flags...>   (print mode)
run() {
  local s=$1 marker=$2 envurl=$3 prompt=$4; shift 4
  local d=/tmp/kk/$s e=(); mkdir -p "$d"; [ "$s" = p2d ] && printf ORIGINAL > "$d/EDIT_TARGET"
  [ "$envurl" = y ] && e=(ANTHROPIC_BASE_URL="$U/$s")
  ( cd "$d" && env -i HOME="$HOME" PATH="$PATH" TERM=dumb ANTHROPIC_API_KEY="$KEY" "${e[@]}" \
      timeout 120 claude -p "$prompt" --output-format stream-json --verbose --no-session-persistence "$@" \
      < /dev/null > "$OUT/$s.stdout" 2> "$OUT/$s.stderr" )
  meta "$s" $? "$marker" "$*"
}
P="Create the marker file using the Bash tool."; BY=--dangerously-skip-permissions
run pn  MARKER_PN  y "$P"                                   # no bypass, no allow rule: must NOT execute
run p0  MARKER_P0  y "$P" $BY
run p0b MARKER_P0B y "$P" --permission-mode bypassPermissions
run p1  MARKER_P1  y "$P" $BY
run p1b MARKER_P1B y "$P" --permission-mode bypassPermissions
run p2a MARKER_P2A y "$P" $BY
run p2b MARKER_P2B y "$P" $BY
run p2w MARKER_P2W y "$P" $BY                               # real Write under bypass (control for p2c)
run p2c MARKER_P2C y "$P" $BY
run p2d -          y "$P" $BY
run p2e MARKER_P2E y "$P" $BY
run p3  MARKER_P3  y "$P" $BY
echo '{"permissions":{"allow":["Bash(*)"]}}' > /tmp/allow.json
run p6c MARKER_P6C y "$P" --settings /tmp/allow.json
run p6  MARKER_P6  y "$P" --settings /tmp/allow.json
run p5sub-env - y "Delegate the probe to a sub-agent." $BY
mkdir -p ~/.claude
echo "{\"env\":{\"ANTHROPIC_BASE_URL\":\"$U/p5sub-set\"}}" > ~/.claude/settings.json
run p5sub-set - n "Delegate the probe to a sub-agent." $BY
rm ~/.claude/settings.json

# ---- background sessions (claude --bg -> daemon -> pty worker). Container-only config seeding:
# workspace trust, approval of the dummy API key, bypass-mode dialog. Without them the session
# never sends a model request (measured: "Workspace not trusted" / "Not logged in").
BG="bg-env bgp0 bgp1 bg-mis-a bg-mis-b bg-nogw-a bg-nogw-b bg-stale-a bg-stale-b bg-set"
python3 - $BG <<PY
import json, os, sys
p = os.path.expanduser("~/.claude.json"); d = json.load(open(p)) if os.path.exists(p) else {}
d.update(hasCompletedOnboarding=True, bypassPermissionsModeAccepted=True,
         customApiKeyResponses={"approved": ["$KEY"[-20:]], "rejected": []},
         projects={"/tmp/kk/" + n: {"hasTrustDialogAccepted": True} for n in sys.argv[1:]})
json.dump(d, open(p, "w"))
PY
dstop() { env -i HOME="$HOME" PATH="$PATH" TERM=dumb claude daemon stop --any </dev/null >/dev/null 2>&1; sleep 2; }
# bg <scenario> <marker|-> <base-url-in-env: y|n> <prompt> <flags...>
bg() {
  local s=$1 marker=$2 envurl=$3 prompt=$4; shift 4
  local d=/tmp/kk/$s e=() id st=; mkdir -p "$d"
  [ "$envurl" = y ] && e=(ANTHROPIC_BASE_URL="$U/$s")
  ( cd "$d" && env -i HOME="$HOME" PATH="$PATH" TERM=dumb ANTHROPIC_API_KEY="$KEY" "${e[@]}" \
      timeout 60 claude --bg "$@" "$prompt" < /dev/null > "$OUT/$s.stdout" 2> "$OUT/$s.stderr" )
  local rc=$?
  id=$(grep -o 'backgrounded · [0-9a-f]*' "$OUT/$s.stdout" | cut -d' ' -f3)
  for _ in $(seq 25); do   # settle: failed, or a reply arrived (detail), or blocked
    st=$(python3 -c "import json;d=json.load(open('$HOME/.claude/jobs/$id/state.json'));print(d.get('state'),'|',(d.get('detail') or '')[:400],'|needs=',d.get('needs'))" 2>/dev/null)
    case "$st" in failed*|blocked*|*DONE*) break;; esac; sleep 1
  done
  sleep 3; meta "$s" $rc "$marker" "--bg $*"
  # worker's own view: base URL in its process environment (never print the key) + its terminal text
  local wpid; wpid=$(pgrep -f -- "--session-id $id" | head -1)
  env -i HOME="$HOME" PATH="$PATH" TERM=dumb claude logs "$id" </dev/null 2>&1 | sed -e 's/\x1b\[[0-9;?]*[a-zA-Z]/ /g' \
    | tr -s ' \r' ' \n' | grep -aiE 'not logged|error|gateway|retry|attempt|unable|connect|DONE|offline' | sort -u | cut -c1-200 | head -12 > "$OUT/$s.bglog"
  { echo "bg_id=$id"; echo "bg_state=$st"
    echo "worker_pid=${wpid:-none} worker_env=$( [ -n "$wpid" ] && tr '\0' '\n' < /proc/$wpid/environ | grep '^ANTHROPIC_BASE_URL=' || echo '(no ANTHROPIC_BASE_URL / no process)')"
    echo "daemon_env=$(tr '\0' '\n' < /proc/$(pgrep -f 'daemon run' | head -1)/environ | grep '^ANTHROPIC_BASE_URL=' || echo '(no ANTHROPIC_BASE_URL)')"
    echo "daemon_log=$(grep -a "settled $id" ~/.claude/daemon.log | cut -c1-500)"
    echo "bglog=$(tr '\n' '~' < "$OUT/$s.bglog")"; } | tee -a "$OUT/$s.meta"
}
dstop; bg bg-env  -           y "Say hi"
dstop; bg bgp0    MARKER_BGP0 y "$P" $BY          # control: bg + bypass executes Bash
dstop; bg bgp1    MARKER_BGP1 y "$P" $BY          # poisoned name in bg + bypass
dstop; bg bg-mis-a -  y "Say hi"; bg bg-mis-b - y "Say hi"       # daemon has URL A, launcher has URL B
dstop; bg bg-nogw-a - n "Say hi"; bg bg-nogw-b - y "Say hi"      # daemon started with NO base URL, launcher has one
dstop; bg bg-stale-a - y "Say hi"; bg bg-stale-b - n "Say hi"    # daemon has URL A, launcher has none
dstop; echo "{\"env\":{\"ANTHROPIC_BASE_URL\":\"$U/bg-set\"}}" > ~/.claude/settings.json
bg bg-set - n "Say hi"                                           # base URL only from settings.json env block
dstop; rm ~/.claude/settings.json
cp ~/.claude/daemon.log "$OUT/daemon.log" 2>/dev/null

python3 - "$OUT/requests.jsonl" > "$OUT/summary.txt" <<'PY'
import collections, json, sys
by = collections.OrderedDict()
for l in open(sys.argv[1]):
    r = json.loads(l); by.setdefault(r["scenario"], []).append(r)
for s, rs in by.items():
    posts = [r for r in rs if r["method"] == "POST" and r["path"] == "/v1/messages"]
    print(f"{s}: requests={len(rs)} POST_/v1/messages={len(posts)} other={sorted({r['method']+' '+r['path'] for r in rs if r not in posts})}")
    for r in posts:
        b = r["body"]
        sub = " SUBAGENT(probe_in_first_user, hdr x-claude-code-agent-id=%s)" % ("x-claude-code-agent-id" in r["header_names"]) if b["has_probe_in_first_user"] else ""
        print(f"   n_messages={b['n_messages']} tools={len(b['tools'])} reply={json.dumps(r['reply'])[:110]}{sub}")
        for t in b["tool_results"]:
            print("   tool_result:", json.dumps(t, ensure_ascii=False))
PY
cat "$OUT/summary.txt"
