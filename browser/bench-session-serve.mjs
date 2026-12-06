// Hands a Playwright MCP session a signed-in bench session without a password (D-651).
//
//   node browser/bench-session-serve.mjs [window-b@bench.intelcost.io] [minutes]      (run in the background)
//
// Listens on 127.0.0.1:5199. Each GET /session mints a fresh session for the account in the api's
// process (`drives/bench-session.py`, which refuses anything but the bench's test members) and answers
// it as JSON. `browser/mcp-signin.js` and `browser/mcp-perf-rows.js` fetch it from the MCP's own process
// and put it in the page's storage, so no token or password passes through a command line, a file or
// a session's transcript. Serves at most 40 sessions, only to 127.0.0.1, and stops after 15 minutes, or after
// the minutes given (at most 600).
//
// GET /guard-list answers the guard's protected list (the one file INTELCOST_GUARD_LIST names, read and
// checked on every request by lib/protected.mjs's loader), for browser/mcp-guard.js: the MCP's sandbox
// cannot read a file. Not counted against the 40 sessions. The server will not start without the list.
//
// POST /guard-ok records mcp-guard.js's live check (D-1467 part 4: the guard's route present in every context and a
// probe naming a founder workspace refused) for the browser process it ran in: E:\Intelcost\.private\mcp-guard.stamp,
// read by the browser hook (.claude/hooks/mcp-guard-gate.mjs), and a line in .private\mcp-guard.log, pass or fail.

import { execFile } from "node:child_process";
import { appendFileSync, mkdirSync, writeFileSync } from "node:fs";

import { guardListDigest, loadGuardList } from "./lib/protected.mjs";
import { createServer } from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

const email = process.argv[2] ?? "window-b@bench.intelcost.io";
const infra = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
// The guard check's stamp and log (D-1467 part 4), outside git beside the other private files.
const privateDir = path.resolve(infra, "..", ".private");
mkdirSync(privateDir, { recursive: true });
const guardStamp = process.env.INTELCOST_MCP_GUARD_STAMP ?? path.join(privateDir, "mcp-guard.stamp");
const guardLog = process.env.INTELCOST_MCP_GUARD_LOG ?? path.join(privateDir, "mcp-guard.log");
let served = 0;
const minutes = Math.min(600, Number(process.argv[3] ?? 15) || 15);

const mint = () =>
  new Promise((resolve, reject) => {
    execFile(
      "docker",
      ["compose", "exec", "-T", "api", "sh", "-lc", `cd /srv && PYTHONPATH=/srv python drives/bench-session.py ${email}`],
      { cwd: infra, env: { ...process.env, MSYS_NO_PATHCONV: "1" } },
      (error, stdout, stderr) => {
        if (error) return reject(new Error(String(stderr || error.message).slice(0, 300)));
        const line = String(stdout).trim().split("\n").pop();
        try {
          const parsed = JSON.parse(line);
          if (!parsed.accessToken || !parsed.refreshToken) throw new Error("no tokens");
          resolve(line);
        } catch {
          reject(new Error("bench-session answered no session"));
        }
      },
    );
  });

const server = createServer(async (req, res) => {
  const local = ["127.0.0.1", "::1", "::ffff:127.0.0.1"].includes(req.socket.remoteAddress ?? "");
  if (local && req.method === "GET" && req.url === "/guard-list") {
    try {
      const list = loadGuardList();
      res.writeHead(200, { "content-type": "application/json", "cache-control": "no-store" }).end(JSON.stringify({ ...list, digest: guardListDigest(list) }));
    } catch (error) {
      res.writeHead(500).end(String(error.message));
    }
    return;
  }
  if (local && req.method === "POST" && req.url === "/guard-ok") {
    // The guard's live check passed in the MCP browser (D-1467 part 4): recorded for that browser process, so the
    // browser hook (.claude/hooks/mcp-guard-gate.mjs) lets its tool calls through; logged either way.
    let body = "";
    for await (const chunk of req) body += chunk;
    let ok = false;
    let why = "";
    let entry = {};
    try {
      entry = JSON.parse(body);
      const digest = guardListDigest(loadGuardList());
      const probes = Array.isArray(entry.probes) ? entry.probes : [];
      if (entry.digest !== digest) why = "the guard ran with another list";
      else if (!Number.isInteger(entry.browserPid)) why = "no browser process";
      else if (!probes.length || !probes.every((p) => p.refusedProbe && p.routed)) why = "a context's probe was not refused";
      else ok = true;
    } catch (error) {
      why = `unreadable check: ${error.message}`;
    }
    const at = new Date().toISOString();
    appendFileSync(guardLog, `${at} guard-check ${ok ? "PASS" : "FAIL"} pid=${entry.browserPid ?? "-"} contexts=${entry.contexts ?? "-"} list=${entry.digest ?? "-"}${ok ? "" : ` (${why})`}\n`);
    if (ok) writeFileSync(guardStamp, JSON.stringify({ at, browserPid: entry.browserPid, digest: entry.digest, contexts: entry.contexts }));
    res.writeHead(ok ? 200 : 409, { "content-type": "text/plain" }).end(ok ? "recorded" : why);
    return;
  }
  if (!local || req.method !== "GET" || req.url !== "/session" || served >= 40) {
    res.writeHead(403).end();
    return;
  }
  served += 1;
  try {
    const session = await mint();
    res.writeHead(200, { "content-type": "application/json", "cache-control": "no-store" }).end(session);
    console.log(`served session ${served} for ${email}`);
  } catch (error) {
    res.writeHead(500).end(String(error.message));
  }
});
server.listen(5199, "127.0.0.1", () => console.log(`bench-session-serve: ${email} on 127.0.0.1:5199, ${minutes} minutes`));
setTimeout(() => process.exit(0), minutes * 60 * 1000);
