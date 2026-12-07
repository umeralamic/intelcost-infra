// The Playwright MCP session's local helper server (D-651, D-1467, D-1473).
//
//   node browser/bench-session-serve.mjs [minutes]      (run in the background)
//
// Listens on 127.0.0.1:5199, only to 127.0.0.1, and stops after 15 minutes, or after the minutes given (at most 600).
//
// GET /session no longer hands out a session (D-1473): it minted window-b's, and the test browser signs in only as an
// fx.* throwaway (browser/mcp-throwaway-signin.js). A request for one is refused (403) and logged as a REFUSED-SIGNIN
// line in E:\Intelcost\.private\mcp-guard-gate.log. POST /signin-refused writes the same line for a sign-in the guard
// (mcp-guard.js) refused in the browser.
//
// GET /guard-list answers the guard's protected list (the one file INTELCOST_GUARD_LIST names, read and
// checked on every request by lib/protected.mjs's loader), for browser/mcp-guard.js: the MCP's sandbox
// cannot read a file. The server will not start without the list.
//
// POST /guard-ok records mcp-guard.js's live check (D-1467 part 4: the guard's route present in every context and a
// probe naming a founder workspace refused) for the browser process it ran in: E:\Intelcost\.private\mcp-guard.stamp,
// read by the browser hook (.claude/hooks/mcp-guard-gate.mjs), and a line in .private\mcp-guard.log, pass or fail.

import { appendFileSync, mkdirSync, writeFileSync } from "node:fs";

import { guardListDigest, loadGuardList } from "./lib/protected.mjs";
import { createServer } from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

const infra = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
// The guard check's stamp and log (D-1467 part 4), outside git beside the other private files.
const privateDir = path.resolve(infra, "..", ".private");
mkdirSync(privateDir, { recursive: true });
const guardStamp = process.env.INTELCOST_MCP_GUARD_STAMP ?? path.join(privateDir, "mcp-guard.stamp");
const guardLog = process.env.INTELCOST_MCP_GUARD_LOG ?? path.join(privateDir, "mcp-guard.log");
// The browser hook's log (.claude/hooks/mcp-guard-gate.mjs), where every sign-in refusal is a line (D-1473).
const gateLog = process.env.INTELCOST_MCP_GUARD_GATE_LOG ?? path.join(privateDir, "mcp-guard-gate.log");
const minutes = Math.min(600, Number(process.argv[2] ?? 15) || 15);
const signinRefused = (cause) => {
  try {
    appendFileSync(gateLog, `${new Date().toISOString()} REFUSED-SIGNIN browser (${String(cause).replace(/\s+/g, " ").slice(0, 300)})\n`);
  } catch {
    // A log that cannot be written does not decide the refusal.
  }
};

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
  if (local && req.method === "POST" && req.url === "/signin-refused") {
    let body = "";
    for await (const chunk of req) body += chunk;
    let line = "";
    try {
      line = String(JSON.parse(body).line ?? "");
    } catch {
      line = "unreadable";
    }
    signinRefused(`guard: ${line}`);
    res.writeHead(204).end();
    return;
  }
  if (local && req.url?.split("?")[0] === "/session") signinRefused("GET 127.0.0.1:5199/session: the session server hands out no session (window-b's, D-651)");
  res.writeHead(403, { "content-type": "text/plain" }).end(req.url?.split("?")[0] === "/session" ? "Refused by D-1473: the test browser signs in only as an fx.* throwaway (browser/mcp-throwaway-signin.js)." : "");
});
server.listen(5199, "127.0.0.1", () => console.log(`bench-session-serve: 127.0.0.1:5199, ${minutes} minutes`));
setTimeout(() => process.exit(0), minutes * 60 * 1000);
