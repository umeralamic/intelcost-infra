#!/usr/bin/env bash
# Is the founder using the bench right now (D-1252)? Run it before restarting or changing anything the
# founder's browser uses: the app dev server, the api, the workers, a migration, or an api source save that
# reloads it. Reads the api log for the last N minutes (default 10) and reports each request on a founder
# workspace or a protected project, by label only (the guard list: the private file INTELCOST_GUARD_LIST
# names). Read only.
#
#   ./founder-active.sh          (the last 10 minutes)
#   ./founder-active.sh 30       (the last 30)
#
# Quiet (D-1284) means both: no founder edit in the window, and no founder request at all in the last 5
# minutes except the open tab's own heartbeat. Run it before EACH save of a batch (the gate spends the stamp).
# D-1418: a read the app made on its own (the app marks it `ic_auto=1`: a refetch with no click, key, navigation or
# tab return in the 15 s before it, or from a hidden tab) is not the founder at work and does not count. Writes count.
# D-1565 3: any request to /mcp (the AI apps' endpoint) counts as founder activity, whoever makes it. His AI-app tests
# run on an fx.* workspace and never touch a founder workspace's routes, so the log's /mcp lines are the only sign of
# them; the bench's other MCP callers over HTTP are the session's own smokes (the quantity table's MCP rows run
# in-process and write no access line), and a smoke waiting on itself costs nothing. The OAuth routes do not count (a
# client refreshes its token on its own).
#
# Exit 0: quiet. Exit 1: the founder is active (say so, and wait or ask). Exit 2: it could not tell (no
# guard list, no api log): treat it as active.
#
# The gate's stamp (D-1266): a quiet answer over at least the default 10 minutes writes the UTC epoch to
# the stamp file (E:\Intelcost\.private\founder-quiet.stamp, outside git; INTELCOST_FOUNDER_STAMP overrides
# it); any other answer removes it. The PreToolUse hook .claude/hooks/founder-gate.sh refuses an app or api
# source save, or a bench migration, unless that stamp is at most 120 s old.

set -u
cd "$(dirname "$0")"
minutes="${1:-10}"
stamp="${INTELCOST_FOUNDER_STAMP:-$(cd .. && pwd)/.private/founder-quiet.stamp}"
finish() {
  if [ "$1" -eq 0 ] && [ "$minutes" -ge 10 ] 2>/dev/null; then
    mkdir -p "$(dirname "$stamp")" 2>/dev/null
    date -u +%s >"$stamp" 2>/dev/null
  else
    rm -f "$stamp" 2>/dev/null
  fi
  exit "$1"
}
list="${INTELCOST_GUARD_LIST:-}"
if [ -z "$list" ] || [ ! -f "$list" ]; then
  echo "founder-active: INTELCOST_GUARD_LIST is not set or not found; treat the founder as active"
  finish 2
fi
log="$(docker compose logs api --since "${minutes}m" --timestamps 2>/dev/null)" || {
  echo "founder-active: no api log; treat the founder as active"
  finish 2
}
printf '%s\n' "$log" | node -e '
const fs = require("fs");
const guard = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const minutes = process.argv[2];
const workspaces = new Set(Object.keys(guard.founder_workspaces ?? {}));
const projects = guard.protected_projects ?? {};
// An open tab writes on its own: a work session opened (POST) and its heartbeat each minute (PATCH), and a project
// visit. Those say a tab is open, not that the founder is editing; any other write is an edit.
const heartbeat = (path) => /\/work-session(\/|$)|\/visit$/.test(path);
// D-1284: 5 minutes of quiet. Any founder request in the last 5 minutes other than the open tab own
// heartbeat (PATCH work-session, once a minute) means the founder is there: reading, navigating, reloading.
// An idle open tab sends only the heartbeat (checked 2026-11-15: 17:30–17:41, no GET).
const QUIET_MIN = 5;
const quietSince = Date.now() - QUIET_MIN * 60 * 1000;
const tick = (method, path) => method === "PATCH" && /\/work-session(\/|$)/.test(path);
// D-1418: an automatic read (a refetch the app made on its own, marked ic_auto=1) is not the founder at work.
const automatic = (method, query) => method === "GET" && /[?&]ic_auto=1(&|$)/.test(query ?? "");
// D-1565 3: a request to /mcp (a JSON-RPC POST, the GET of its event stream or the DELETE that ends a session) is
// founder activity whoever makes it, and counts as an edit for the whole window: the tool it calls is in the body,
// so a read and a write look alike in the log.
const MCP_LABEL = "an AI app on /mcp";
const MCP = /(\d{4}-\d\d-\d\dT[\d:]+)\S* .*"(GET|POST|DELETE) \/mcp(?:\/[^ ?"]*)?(?:\?[^ "]*)? HTTP\//;
const seen = new Map();
for (const line of fs.readFileSync(0, "utf8").split("\n")) {
  const mcp = line.match(MCP);
  if (mcp) {
    const at = mcp[1];
    const s = seen.get(MCP_LABEL) ?? { n: 0, edits: 0, lastEdit: null, last: at, lastSeen: null };
    s.n += 1;
    s.edits += 1;
    s.lastEdit = at;
    if (Date.parse(`${at}Z`) >= quietSince) s.lastSeen = at;
    s.last = at;
    seen.set(MCP_LABEL, s);
    continue;
  }
  const m = line.match(/(\d{4}-\d\d-\d\dT[\d:]+)\S* .*"(GET|POST|PUT|PATCH|DELETE) (\/api\/workspace\/([0-9a-f-]{36})(?:\/project\/([0-9a-f-]{36}))?[^ ?]*)(\?[^ ]*)?/);
  if (!m) continue;
  const [, at, method, path, ws, pj, query] = m;
  const label = pj && projects[pj] ? projects[pj] : workspaces.has(ws) ? "a founder workspace" : null;
  if (!label) continue;
  const s = seen.get(label) ?? { n: 0, edits: 0, lastEdit: null, last: at, lastSeen: null };
  s.n += 1;
  if (method !== "GET" && !heartbeat(path)) {
    s.edits += 1;
    s.lastEdit = at;
  }
  if (!tick(method, path) && !automatic(method, query) && Date.parse(`${at}Z`) >= quietSince) s.lastSeen = at;
  s.last = at;
  seen.set(label, s);
}
const editing = [...seen].filter(([, s]) => s.edits > 0);
const present = [...seen].filter(([, s]) => s.edits === 0 && s.lastSeen);
if (editing.length === 0 && present.length === 0) {
  const open = [...seen].map(([label, s]) => `${label} (last ${s.last.slice(11, 19)} UTC)`).join(", ");
  console.log(`founder-active: quiet (no founder edit or MCP call in the last ${minutes} min, no founder request but the heartbeat in the last ${QUIET_MIN})${open ? `; a tab is open: ${open}` : ""}`);
  process.exit(0);
}
for (const [label, s] of editing) console.log(label === MCP_LABEL ? `founder-active: ACTIVE ${label}: ${s.edits} MCP calls, the last ${s.lastEdit.slice(11, 19)} UTC (D-1565)` : `founder-active: ACTIVE ${label}: ${s.edits} edits, the last ${s.lastEdit.slice(11, 19)} UTC (${s.n} requests)`);
for (const [label, s] of present) console.log(`founder-active: ACTIVE ${label}: a request at ${s.lastSeen.slice(11, 19)} UTC, under ${QUIET_MIN} min of quiet`);
console.log("Tell the founder and wait instead of saving or restarting (D-1252, D-1254).");
process.exit(1);
' "$list" "$minutes"
finish $?
