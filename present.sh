#!/usr/bin/env bash
# Build, start a public tunnel and the game server, then open the slides.
# The deck opens on localhost (always reachable from this machine); the join
# QR code inside the live game points phones to the public tunnel address.
#
# Usage: ./present.sh            (host PIN 6969)
#        HOST_PIN=1234 ./present.sh
#        ./present.sh --local   (no tunnel; phones cannot join)
set -euo pipefail
cd "$(dirname "$0")"

PORT=3000
LOCAL=0
[[ "${1:-}" == "--local" ]] && LOCAL=1
export HOST_PIN="${HOST_PIN:-6969}"
LOG_DIR="$(mktemp -d)"
PIDS=()

cleanup() {
  trap - EXIT INT TERM
  echo
  echo "Stopping server and tunnel..."
  for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null || true; done
  rm -rf "$LOG_DIR"
  exit 0
}
trap cleanup EXIT INT TERM

open_url() {
  if command -v xdg-open >/dev/null; then xdg-open "$1" >/dev/null 2>&1 &
  elif command -v open >/dev/null; then open "$1"
  else echo "Open this in your browser: $1"; fi
}

# Wait until a URL answers 200. Extra curl args (e.g. a DNS override) go after.
wait_for() { # url seconds [curl args...]
  local url=$1 secs=$2; shift 2
  for _ in $(seq 1 "$secs"); do
    [[ "$(curl -s -m 5 "$@" -o /dev/null -w '%{http_code}' "$url")" == 200 ]] && return 0
    sleep 1
  done
  return 1
}

if curl -s -m 2 -o /dev/null "http://localhost:$PORT/"; then
  echo "Something is already running on port $PORT. Stop it first."
  exit 1
fi

# 1. Build (fast; makes sure the latest slides and game are served)
echo "Building..."
pnpm build >"$LOG_DIR/build.log" 2>&1 || { cat "$LOG_DIR/build.log"; exit 1; }

# 2. Tunnel, so phones can join by scanning the QR code
PUBLIC=""
if [[ $LOCAL == 0 ]]; then
  CF="$(command -v cloudflared || echo "$HOME/.local/bin/cloudflared")"
  if [[ ! -x "$CF" ]]; then
    echo "cloudflared not found: phones will not be able to join."
  else
    echo "Starting tunnel..."
    "$CF" tunnel --no-autoupdate --url "http://localhost:$PORT" >"$LOG_DIR/tunnel.log" 2>&1 &
    PIDS+=($!)
    for _ in $(seq 1 30); do
      PUBLIC="$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$LOG_DIR/tunnel.log" | head -1 || true)"
      [[ -n "$PUBLIC" ]] && break
      sleep 1
    done
    [[ -z "$PUBLIC" ]] && echo "Tunnel failed to start: phones will not be able to join."
  fi
fi

# 3. Server
PUBLIC_URL="$PUBLIC" node dist/server/server/index.js >"$LOG_DIR/server.log" 2>&1 &
PIDS+=($!)
wait_for "http://localhost:$PORT/slides/" 20 || { echo "Server did not start:"; cat "$LOG_DIR/server.log"; exit 1; }

# 4. Check the public address works (via Cloudflare DNS, since local DNS can lag)
if [[ -n "$PUBLIC" ]]; then
  echo "Waiting for $PUBLIC ..."
  if wait_for "$PUBLIC/api/config" 60 --doh-url https://1.1.1.1/dns-query; then
    STATUS="online"
  else
    STATUS="NOT reachable yet (check your network)"
  fi
fi

# 5. Open the deck (the live game is on the "Your turn" slide)
open_url "http://localhost:$PORT/slides/"

echo
echo "  Slides:      http://localhost:$PORT/slides/   (opened in your browser)"
if [[ -n "$PUBLIC" ]]; then
  echo "  Join link:   $PUBLIC   ($STATUS; shown as the QR code)"
else
  echo "  Join link:   none (local only)"
fi
cat <<EOF
  Host PIN:    $HOST_PIN
  Live game:   go to the "Your turn" slide, unlock the host controls with the
               PIN, add bots if needed, then press Start Tournament.
  Keys:        arrows to move, F fullscreen, P presenter window with notes

  Press Ctrl+C to stop everything.
EOF

wait
