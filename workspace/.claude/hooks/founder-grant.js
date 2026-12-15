// UserPromptSubmit hook (D-1492): the founder's own message grants the founder gate override.
//
// Reads the hook's JSON on stdin. If the founder's own words (pasted blocks removed) say "override gate", writes
// .private/founder-grant.stamp holding a UTC epoch 30 minutes ahead and tells the session the expiry; saying it
// again restarts the 30 minutes. "override gate off" or "end override" removes it. Every grant and withdrawal is
// appended to .private/founder-gate.log. founder-gate.sh reads the stamp; it refuses any tool call that names it,
// so only this hook, run on the founder's message, makes a grant.

const fs = require("fs");
const path = require("path");

const MINUTES = 30;

let raw = "";
process.stdin.on("data", (chunk) => (raw += chunk));
process.stdin.on("end", () => {
  let prompt = "";
  try {
    prompt = String(JSON.parse(raw).prompt || "");
  } catch {
    process.exit(0);
  }
  // Only the founder's own words count, never text pasted into the message.
  const own = prompt.replace(/<pasted_content\b[^>]*>[\s\S]*?<\/pasted_content\b[^>]*>/gi, " ");
  const off = /\bover+ide?\s+(the\s+)?(founder\s+)?gate\s+off\b|\bend\s+(the\s+)?over+ide?\b/i.test(own);
  const on = !off && /\bover+ide?\s+(the\s+)?(founder\s+)?gate\b/i.test(own);
  if (!off && !on) process.exit(0);

  const root = path.resolve(__dirname, "..", "..");
  const priv = path.join(root, ".private");
  const stamp = path.join(priv, "founder-grant.stamp");
  const log = path.join(priv, "founder-gate.log");
  const now = Math.floor(Date.now() / 1000);
  const iso = (t) => new Date(t * 1000).toISOString().slice(0, 19) + "Z";
  fs.mkdirSync(priv, { recursive: true });

  if (off) {
    fs.rmSync(stamp, { force: true });
    fs.appendFileSync(log, `${iso(now)} override withdrawn by the founder's message\n`);
    console.log("Founder gate override withdrawn by the founder's message (D-1492): app/api saves need a quiet again.");
    return;
  }
  const until = now + MINUTES * 60;
  fs.writeFileSync(stamp, `${until}\n`);
  fs.appendFileSync(log, `${iso(now)} override granted by the founder's message until ${iso(until)}\n`);
  console.log(
    `Founder gate override granted by the founder's message (D-1492): app/api saves, bench migrations and app/api ` +
      `container execs pass without a quiet until ${iso(until)} UTC. Do the change now (hard rule 12); the QT lock, ` +
      `the worker import check and the commit and push gates still apply. Report each save's reload window.`,
  );
});
