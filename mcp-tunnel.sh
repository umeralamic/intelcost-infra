#!/usr/bin/env bash
# The bench's MCP tunnel (F58, the plan 12.2): the founder trying claude.ai or ChatGPT against the bench. Their servers
# must reach /mcp and the OAuth endpoints over public https; the consent page stays on localhost:5173 in his own browser.
#
#   ./mcp-tunnel.sh start    the founder's own command, in a terminal. It refuses without one, and asks before it
#                            recreates the bench api with the tunnel's https address (AGENT_PUBLIC_URL, AGENT_ISSUER).
#   ./mcp-tunnel.sh stop     stops the tunnel it started (that PID only, rule 13), then, asked in a terminal, recreates
#                            the api with its localhost addresses again. Without a terminal it stops the tunnel only.
#   ./mcp-tunnel.sh status   exit 0 running; 1 not running; 2 left behind (stopped, but the api still has the tunnel's
#                            address: run stop). report-dir.sh puts anything but 1 in the morning report.
#
# Only /mcp, /.well-known/oauth-* and /oauth/* pass; everything else is a 404 at the tunnel. It refuses to start unless the
# bench api runs with AGENT_ENABLED and AGENT_TEST_ONLY on (only fx.* throwaways and their workspaces, never a locked
# project). It stops itself after 60 minutes; the api keeps the tunnel's address until stop. The sign-in gate stays on.
#
# Setup, once, by the founder (Cloudflare Tunnel with a fixed host name; a random address would change the api's address
# on every start):
#   1. Install cloudflared, then: cloudflared tunnel login
#   2. cloudflared tunnel create intelcost-bench-mcp
#   3. cloudflared tunnel route dns intelcost-bench-mcp <host>          (for example mcp-bench.<your domain>)
#   4. E:\Intelcost\.private\mcp-tunnel.env, outside git:
#        MCP_TUNNEL_NAME=intelcost-bench-mcp
#        MCP_TUNNEL_HOST=<host>
#        CLOUDFLARED=<path to cloudflared.exe, when it is not on PATH>
#        MCP_TUNNEL_CREDENTIALS=<the tunnel's credentials .json, when it is not in ~/.cloudflared>
set -u
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
state="$root/.private/mcp-tunnel"
envfile="$root/.private/mcp-tunnel.env"
LIMIT_SECONDS=3600
API_CONTAINER=intelcost-bench-api-1
LOCAL_URL=http://localhost:8000/mcp
LOCAL_ISSUER=http://localhost:8000

say() { echo "mcp-tunnel: $*"; }
fail() {
  echo "mcp-tunnel: $*" >&2
  exit 1
}

# shellcheck disable=SC1090
[ -f "$envfile" ] && . "$envfile"
NAME=${MCP_TUNNEL_NAME:-}
HOST=${MCP_TUNNEL_HOST:-}
CF=${CLOUDFLARED:-cloudflared}

winpath() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else echo "$1"; fi; }

api_env() { docker inspect "$API_CONTAINER" --format '{{range .Config.Env}}{{println .}}{{end}}' 2>/dev/null | grep "^$1=" | head -1 | cut -d= -f2-; }

on() { case "$(echo "${1:-}" | tr '[:upper:]' '[:lower:]')" in 1 | true | yes | on) return 0 ;; *) return 1 ;; esac; }

# Our own tunnel process: the PID recorded at start, alive, and still the command we started (never by name, rule 13).
ours() {
  [ -f "$state/pid" ] || return 1
  local pid
  pid=$(cat "$state/pid")
  [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null || return 1
  if [ -r "/proc/$pid/cmdline" ]; then
    tr '\0' ' ' <"/proc/$pid/cmdline" | grep -q "tunnel --config" || return 1
  fi
  echo "$pid"
}

api_on_tunnel() {
  local url
  url=$(api_env AGENT_PUBLIC_URL)
  [ -n "$url" ] && [ "$url" != "$LOCAL_URL" ]
}

answers() {
  local i code
  for i in $(seq 1 60); do
    code=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/docs 2>/dev/null)
    [ "$code" = "200" ] && return 0
    sleep 2
  done
  return 1
}

# Recreate only the api (rule 11: nothing else), with the given addresses, and wait until it answers.
recreate_api() {
  local url=$1 issuer=$2 from
  from=$(date -u +%H:%M:%S)
  (cd "$here" && AGENT_PUBLIC_URL="$url" AGENT_ISSUER="$issuer" docker compose up -d --no-deps api) || return 1
  if answers; then
    say "the bench api answers again as $issuer (its reload window: $from to $(date -u +%H:%M:%S) UTC)"
  else
    say "the bench api did not answer within 120 s of $from UTC: check it (docker compose logs api)"
    return 1
  fi
}

confirm() {
  local reply
  printf '%s [y/N] ' "$1"
  read -r reply
  case "$reply" in y | Y | yes) return 0 ;; *) return 1 ;; esac
}

status() {
  local pid
  if pid=$(ours); then
    say "running (pid $pid) since $(cat "$state/started" 2>/dev/null) UTC, stops by itself at $(cat "$state/stops" 2>/dev/null) UTC: https://$(cat "$state/host" 2>/dev/null)/mcp"
    return 0
  fi
  if api_on_tunnel; then
    say "left behind: no tunnel runs, but the bench api still has the tunnel's address ($(api_env AGENT_PUBLIC_URL)). Run ./mcp-tunnel.sh stop."
    return 2
  fi
  say "not running"
  return 1
}

start() {
  [ -t 0 ] && [ -t 1 ] || fail "refused: start is the founder's own command, run in a terminal (the plan 12.2)."
  command -v "$CF" >/dev/null 2>&1 || fail "refused: no cloudflared ($CF). Install it, or set CLOUDFLARED in $envfile."
  [ -n "$NAME" ] && [ -n "$HOST" ] || fail "refused: set MCP_TUNNEL_NAME and MCP_TUNNEL_HOST in $envfile (the setup steps at the top of this file)."
  echo "$HOST" | grep -Eq '^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$' || fail "refused: MCP_TUNNEL_HOST is not a host name: $HOST"
  if pid=$(ours); then fail "refused: a tunnel already runs (pid $pid). ./mcp-tunnel.sh status"; fi
  docker inspect "$API_CONTAINER" >/dev/null 2>&1 || fail "refused: the bench api ($API_CONTAINER) is not running."
  on "$(api_env AGENT_ENABLED)" || fail "refused: the bench api runs with AGENT_ENABLED off."
  on "$(api_env AGENT_TEST_ONLY)" || fail "refused: the bench api must run with AGENT_TEST_ONLY on (fx.* throwaways only)."

  mkdir -p "$state"
  local cfg="$state/config.yml"
  {
    echo "# Written by mcp-tunnel.sh start. Only the MCP and OAuth paths reach the bench api."
    echo "tunnel: $NAME"
    [ -n "${MCP_TUNNEL_CREDENTIALS:-}" ] && echo "credentials-file: $(winpath "$MCP_TUNNEL_CREDENTIALS")"
    echo "ingress:"
    echo "  - hostname: $HOST"
    echo "    path: ^/mcp\$"
    echo "    service: http://localhost:8000"
    echo "  - hostname: $HOST"
    echo "    path: ^/\\.well-known/oauth-"
    echo "    service: http://localhost:8000"
    echo "  - hostname: $HOST"
    echo "    path: ^/oauth/"
    echo "    service: http://localhost:8000"
    echo "  - service: http_status:404"
  } >"$cfg"
  "$CF" tunnel --config "$(winpath "$cfg")" ingress validate || fail "refused: cloudflared did not accept $cfg."

  local url="https://$HOST/mcp" issuer="https://$HOST"
  if [ "$(api_env AGENT_PUBLIC_URL)" != "$url" ] || [ "$(api_env AGENT_ISSUER)" != "$issuer" ]; then
    say "the bench api must answer as $issuer: that recreates the api container (about a minute; your own saves to the api fail meanwhile)."
    confirm "Recreate the bench api with $issuer now?" || fail "stopped: nothing was changed."
    recreate_api "$url" "$issuer" || fail "the api did not come back; the tunnel was not started. ./mcp-tunnel.sh stop puts the localhost address back."
  fi

  /usr/bin/timeout --kill-after=15 "$LIMIT_SECONDS" "$CF" tunnel --config "$(winpath "$cfg")" --no-autoupdate run "$NAME" >"$state/tunnel.log" 2>&1 &
  local pid=$!
  echo "$pid" >"$state/pid"
  date -u +%FT%TZ >"$state/started"
  date -u -d "+$LIMIT_SECONDS seconds" +%FT%TZ >"$state/stops"
  echo "$HOST" >"$state/host"
  local i up=""
  for i in $(seq 1 30); do
    kill -0 "$pid" 2>/dev/null || break
    if grep -q "Registered tunnel connection" "$state/tunnel.log" 2>/dev/null; then
      up=1
      break
    fi
    sleep 1
  done
  if [ -z "$up" ]; then
    kill "$pid" 2>/dev/null
    rm -f "$state/pid"
    tail -20 "$state/tunnel.log" >&2
    fail "the tunnel did not connect within 30 s (log above). The api still has the tunnel's address: ./mcp-tunnel.sh stop puts it back."
  fi
  local meta docs api
  meta=$(curl -s -o /dev/null -w "%{http_code}" "https://$HOST/.well-known/oauth-protected-resource/mcp")
  docs=$(curl -s -o /dev/null -w "%{http_code}" "https://$HOST/docs")
  api=$(curl -s -o /dev/null -w "%{http_code}" "https://$HOST/api/auth/me")
  say "running (pid $pid). Metadata $meta (200 expected); /docs $docs and /api $api (404 expected: nothing else passes)."
  say "Add $url in claude.ai (Settings > Connectors > Add custom connector) or ChatGPT (developer mode). Sign in as an fx.* throwaway only."
  say "It stops by itself at $(cat "$state/stops") UTC. Then, or when done: ./mcp-tunnel.sh stop (it puts the api back on localhost)."
}

stop() {
  local pid
  if pid=$(ours); then
    kill "$pid" 2>/dev/null
    local i
    for i in $(seq 1 15); do
      kill -0 "$pid" 2>/dev/null || break
      sleep 1
    done
    kill -0 "$pid" 2>/dev/null && kill -9 "$pid" 2>/dev/null
    say "tunnel stopped (pid $pid)"
  else
    say "no tunnel of ours runs"
  fi
  rm -f "$state/pid"
  if api_on_tunnel; then
    if [ -t 0 ] && [ -t 1 ] && confirm "The bench api still answers as $(api_env AGENT_ISSUER). Recreate it with $LOCAL_ISSUER now?"; then
      recreate_api "$LOCAL_URL" "$LOCAL_ISSUER" || exit 1
    else
      say "the bench api still has the tunnel's address. In a terminal: ./mcp-tunnel.sh stop (asks), or (cd $here && docker compose up -d --no-deps api)."
      exit 2
    fi
  fi
}

case "${1:-}" in
  start) start ;;
  stop) stop ;;
  status) status ;;
  *)
    echo "usage: ./mcp-tunnel.sh start|stop|status" >&2
    exit 64
    ;;
esac
