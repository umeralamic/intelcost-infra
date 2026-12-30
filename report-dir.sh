#!/usr/bin/env bash
# The morning report's folder for a run, named from the host's clock (D-1033): never from a queue's
# label or a plan's date, which ran ahead of the calendar (morning-report-2026-11-09 held a run of 6 Nov).
# A run that starts in the evening keeps the date it started on.
#
#   dir=$(./report-dir.sh)        # morning-report-2026-11-06, created if missing
#   ./report-dir.sh 2026-11-06T22:10   # the folder for a run that started then (a resumed run)
set -eu
cd "$(dirname "$0")"
# Retention first (D-1059): run output older than 7 days to E:\Intelcost\archive\; a failure never stops the run.
./archive-old.sh >&2 || echo "archive-old failed: nothing was archived this time" >&2
if [ $# -gt 0 ]; then day=$(date -d "$1" +%F); else day=$(date +%F); fi
mkdir -p "morning-report-$day"
# F58 (the plan 12.2): a public tunnel to the bench's MCP address still running, or left behind (stopped, with the api
# still on the tunnel's address), is named in the report's folder and on stderr; the run goes on.
if [ -f ./mcp-tunnel.sh ]; then
  tunnel=$(bash ./mcp-tunnel.sh status 2>&1) && code=0 || code=$?
  if [ "$code" -ne 1 ]; then
    printf '%s\nmcp-tunnel.sh status exit %s at %s UTC\n' "$tunnel" "$code" "$(date -u +%Y-%m-%dT%H:%M:%S)" >"morning-report-$day/MCP-TUNNEL.txt"
    echo "warning: the MCP tunnel is $([ "$code" -eq 0 ] && echo running || echo 'left behind'): morning-report-$day/MCP-TUNNEL.txt" >&2
  fi
fi
echo "morning-report-$day"
