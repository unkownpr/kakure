#!/usr/bin/env bash
# Bypass-mode / background-session experiment, fully inside Docker as a non-root user.
# Usage: bash experiments/client/bypass/run.sh   -> bypass/out/ (logs), bypass/build.log
# Network is used only by `docker build` (apt + npm). The experiment container runs with
# --network none: the CLI can reach nothing but the fake upstream on the container's loopback.
# No host credentials or home directories are mounted; the API key is a dummy.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; IMG=kakure-client-bypass-img; C=kakure-client-bypass-run
rm -rf "$HERE/out"; mkdir -p "$HERE/out"; chown 1000:1000 "$HERE/out"
docker build -t "$IMG" "$HERE" > "$HERE/build.log" 2>&1 || { tail -5 "$HERE/build.log"; exit 2; }
docker image inspect "$IMG" --format 'image={{.Id}} size_bytes={{.Size}}' | tee "$HERE/out/image.txt"
docker run --name "$C" --network none --cap-drop ALL --security-opt no-new-privileges \
  --pids-limit 512 --memory 4g \
  -v "$HERE/..":/w0:ro -v "$HERE/out":/w/out "$IMG" bash /w0/bypass/inner.sh > "$HERE/out/run.log" 2>&1
echo "container_exit=$?" | tee -a "$HERE/out/run.log"
docker rm -f "$C" >/dev/null; chown -R 0:0 "$HERE/out"
[ "${KEEP_IMAGE:-0}" = 1 ] || docker rmi "$IMG" >/dev/null
