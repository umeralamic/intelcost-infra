// The browser gate (D-1467 part 4). Reads the PreToolUse call (JSON) on stdin. For a Playwright MCP tool it lets the
// call through only when the founder-project guard is active in the browser that will run it: mcp-guard.js's live
// check (the guard's route present in every context, and a request naming a founder workspace refused) recorded by
// intelcost-infra/browser/bench-session-serve.mjs in E:\Intelcost\.private\mcp-guard.stamp, for a browser process
// that is still running, with the guard list as it is now. Otherwise exit 2 with the reason on stderr.
//
// Always let through: running mcp-guard.js itself (`browser_run_code_unsafe` with `filename` .../mcp-guard.js), which
// is how a session starts, and `browser_close`. A browser that restarted (a new process) needs the guard run again.
// Every decision is a line in E:\Intelcost\.private\mcp-guard-gate.log. Other tools pass untouched.
// Since D-1473 any call that would sign the browser in as anything but an fx.* throwaway is refused first (see below).

import { execFileSync } from "node:child_process";
import { appendFileSync, readFileSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const root = process.env.INTELCOST_ROOT ?? "E:/Intelcost";
const stampFile = process.env.INTELCOST_MCP_GUARD_STAMP ?? path.join(root, ".private", "mcp-guard.stamp");
const logFile = process.env.INTELCOST_MCP_GUARD_GATE_LOG ?? path.join(root, ".private", "mcp-guard-gate.log");
process.env.INTELCOST_GUARD_LIST ??= path.join(root, ".private", "guard-list.json");

let input = "";
for await (const chunk of process.stdin) input += chunk;
let call;
try {
  call = JSON.parse(input);
} catch {
  process.exit(0);
}
const tool = String(call.tool_name ?? "");
if (!tool.startsWith("mcp__playwright__")) process.exit(0);

const log = (decision, why) => {
  try {
    appendFileSync(logFile, `${new Date().toISOString()} ${decision} ${tool.replace("mcp__playwright__", "")}${why ? ` (${why})` : ""}\n`);
  } catch {
    // A log that cannot be written does not decide the call.
  }
};
const refuse = (why) => {
  log("REFUSED", why);
  process.stderr.write(`Blocked by D-1467 (the browser gate): ${why}.
No browser tool runs until the founder-project guard is active in this browser. From intelcost-infra/:
  INTELCOST_GUARD_LIST="E:/Intelcost/.private/guard-list.json" node browser/bench-session-serve.mjs   (in the background)
then run browser/mcp-guard.js with browser_run_code_unsafe's \`filename\`; it checks itself and records the pass.
`);
  process.exit(2);
};

const input_ = call.tool_input ?? {};
if (tool === "mcp__playwright__browser_close") {
  log("ALLOWED", "close");
  process.exit(0);
}
if (tool === "mcp__playwright__browser_run_code_unsafe" && /(^|[\\/])mcp-guard\.js$/.test(String(input_.filename ?? ""))) {
  log("ALLOWED", "the guard itself");
  process.exit(0);
}

// Throwaway sign-in only (D-1473): the test browser signs in as an fx.* throwaway and nothing else. Checked before the
// guard stamp, so a guarded browser does not let one through. Every string of the call is read (code, function, text,
// form values, URL) and, for a `filename`, the file itself; a `${...}` in a script counts as a placeholder.
const THROWAWAY = /^fx\.[a-z0-9._-]+@bench\.intelcost\.io$/i;
const strings = [];
const collect = (value) => {
  if (typeof value === "string") strings.push(value);
  else if (Array.isArray(value)) value.forEach(collect);
  else if (value && typeof value === "object") Object.values(value).forEach(collect);
};
collect(input_);
const filename = String(input_.filename ?? "");
if (filename) {
  try {
    strings.push(readFileSync(filename, "utf8"));
  } catch {
    // A file the hook cannot read is checked by its name alone; the MCP reads it, not the hook.
  }
}
const mask = (email) => `${email.slice(0, 3)}…${email.slice(email.indexOf("@"))}`;
const refuseSignin = (why) => {
  log("REFUSED-SIGNIN", why);
  process.stderr.write(`Blocked by D-1473 (throwaway sign-in only): ${why}.
The test browser signs in only as an fx.* throwaway: intelcost-infra/browser/mcp-throwaway-signin.js with
browser_run_code_unsafe's \`filename\`. Never mcp-signin.js, window-b, or a founder account.
`);
  process.exit(2);
};
const base = path.basename(filename.replace(/\\/g, "/"));
if (/sign-?in|log-?in/i.test(base) && base !== "mcp-throwaway-signin.js") refuseSignin(`${base} is a sign-in script for an account that is not a throwaway`);
const all = strings.join("\n");
if (/5199\/session\b/.test(all)) refuseSignin("it asks the session server for a session (window-b's, D-651)");
for (const email of all.replace(/\$\{[^}]*\}/g, "x").match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+/g) ?? []) {
  if (!THROWAWAY.test(email)) refuseSignin(`it names ${mask(email)}, which is not an fx.* throwaway`);
}

let stamp;
try {
  stamp = JSON.parse(readFileSync(stampFile, "utf8"));
} catch {
  refuse("no guard check recorded (mcp-guard.js has not passed its live check)");
}
const pid = Number(stamp.browserPid);
if (!Number.isInteger(pid) || pid <= 0) refuse("the recorded guard check names no browser process");
let alive = false;
try {
  process.kill(pid, 0);
  alive = true;
} catch (error) {
  alive = error.code === "EPERM";
}
if (!alive) refuse(`the browser the guard was checked in (process ${pid}) is gone: a new browser has no guard yet`);
if (process.platform === "win32") {
  try {
    const row = execFileSync("tasklist", ["/FI", `PID eq ${pid}`, "/FO", "CSV", "/NH"], { encoding: "utf8", timeout: 5000 });
    if (!/chrome/i.test(row)) refuse(`process ${pid} is no longer the browser the guard was checked in`);
  } catch {
    // tasklist unavailable: the process check above stands.
  }
}
try {
  const { guardListDigest, loadGuardList } = await import(pathToFileURL(path.join(root, "intelcost-infra", "browser", "lib", "protected.mjs")).href);
  const digest = guardListDigest(loadGuardList());
  if (digest !== stamp.digest) refuse("the guard list changed since the guard was checked");
} catch (error) {
  refuse(`the guard list cannot be read (${String(error.message).slice(0, 120)}): no list, no guard`);
}
log("ALLOWED", `guard checked ${stamp.at} in browser ${pid}`);
process.exit(0);
