#!/usr/bin/env bash
# PreToolUse gate (D-1467 part 4): no Playwright MCP browser call unless the founder-project guard is active in that
# browser. The decision is mcp-guard-gate.mjs's (beside this file): it reads the call on stdin, lets mcp-guard.js and
# browser_close through, and otherwise needs the guard's live check recorded for the running browser process
# (E:\Intelcost\.private\mcp-guard.stamp, written by intelcost-infra/browser/bench-session-serve.mjs). Exit 2 blocks,
# with the reason on stderr; every decision is logged in E:\Intelcost\.private\mcp-guard-gate.log.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
node "$here/mcp-guard-gate.mjs"
