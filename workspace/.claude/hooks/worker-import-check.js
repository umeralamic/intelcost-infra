// The worker import check (D-1415, the founder's D-1411 "Add"): called by founder-gate.sh, after a valid quiet, for
// an editor save (Write, Edit, MultiEdit) of a .py file under intelcost-app-fastapi/app/. Reads the PreToolUse call
// (JSON) on stdin, builds the file's new content, and asks the bench worker container (`docker exec -i`, the content
// on stdin, nothing written in the container or on disk) to (1) compile it, (2) resolve every app import it makes
// (the module exists and defines the name), and (3) check every other app module still finds what it imports from
// this one. Read from the source (ast), never executed: a real import of the workers' modules takes about 18 s in
// the worker, past the hook's 10 s limit (measured 2026-11-28 18:07 UTC), so the check reads what an import would
// fail on: a syntax error (as 2026-11-28 02:22 UTC), a missing module, a name removed or misspelt. Prompted by 2026-11-28 02:22:07-02:25:44 UTC, when a broken string took every
// worker and beat down.
//
// Exit 0: the workers still import (or the edit cannot apply, so the tool itself refuses it). Exit 1: refused, the
// reason on stdout (the error's last line). A check that cannot run (no Docker, no container, over the time limit)
// refuses too: the save waits until it can be checked.

const fs = require("fs");
const { spawnSync } = require("child_process");

const CONTAINER = process.env.INTELCOST_IMPORT_CHECK_CONTAINER || "intelcost-bench-worker-1";
const LIMIT_MS = Number(process.env.INTELCOST_IMPORT_CHECK_MS || 8000);

// Runs in the container: python -c CHECK, the JSON {module, path, source} on stdin.
const CHECK = String.raw`
import ast, json, os, sys
d = json.load(sys.stdin)
mod, path, src = d["module"], d["path"], d["source"]
ROOT = "/srv"
def fail(msg):
    print(msg)
    sys.exit(1)
try:
    tree = ast.parse(src, path)
    compile(tree, path, "exec")
except SyntaxError as e:
    fail(f"{type(e).__name__}: {e.msg} ({os.path.basename(path)}, line {e.lineno})")
# The host sends every module path of the app and the text of the files this check reads (reading the bind mount
# from here is slow on a Windows host): nothing below opens a file but as a fallback.
MODULES = set(d["modules"])
TEXTS = d["files"]
cache = {mod: tree}
def file_of(name):
    rel = os.path.join(*name.split("."))
    for cand in (rel + ".py", os.path.join(rel, "__init__.py")):
        if cand.replace(os.sep, "/") in MODULES:
            return os.path.join(ROOT, cand)
    return None
def text_of(full):
    rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
    if rel in TEXTS:
        return TEXTS[rel]
    with open(full, encoding="utf-8") as fh:
        return fh.read()
def tree_of(name):
    if name in cache:
        return cache[name]
    f = file_of(name)
    if f is None:
        cache[name] = None
        return None
    try:
        cache[name] = ast.parse(text_of(f), f)
    except SyntaxError:
        cache[name] = ast.parse("def __getattr__(n): pass")
    return cache[name]
def top_names(t):
    names, star = set(), False
    def walk(body):
        nonlocal star
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(n.name)
            elif isinstance(n, ast.Assign):
                for tg in n.targets:
                    for x in ast.walk(tg):
                        if isinstance(x, ast.Name):
                            names.add(x.id)
            elif isinstance(n, (ast.AnnAssign, ast.AugAssign)) and isinstance(n.target, ast.Name):
                names.add(n.target.id)
            elif isinstance(n, ast.Import):
                for a in n.names:
                    names.add(a.asname or a.name.split(".")[0])
            elif isinstance(n, ast.ImportFrom):
                for a in n.names:
                    if a.name == "*":
                        star = True
                    names.add(a.asname or a.name)
            elif isinstance(n, (ast.If, ast.Try, ast.With)):
                walk(n.body)
                walk(getattr(n, "orelse", []))
                walk(getattr(n, "finalbody", []))
                for h in getattr(n, "handlers", []):
                    walk(h.body)
            elif isinstance(n, ast.TypeAlias):
                names.add(n.name.id)
    walk(t.body)
    return names, star or "__getattr__" in names
def absolute(owner, node):
    if node.level == 0:
        return node.module or ""
    parts = owner.split(".")
    is_pkg = (file_of(owner) or "").endswith("__init__.py") if owner != mod else path.endswith("__init__.py")
    base = parts if is_pkg else parts[:-1]
    base = base[: len(base) - (node.level - 1)]
    return ".".join(base + ([node.module] if node.module else []))
def check_from(owner, node, where):
    target = absolute(owner, node)
    if not target.startswith("app"):
        return
    t = tree_of(target)
    if t is None:
        fail(f"ModuleNotFoundError: No module named '{target}' ({where}, line {node.lineno})")
    names, open_ = top_names(t)
    for a in node.names:
        if a.name == "*" or open_ or a.name in names or file_of(f"{target}.{a.name}"):
            continue
        fail(f"ImportError: cannot import name '{a.name}' from '{target}' ({where}, line {node.lineno})")
rel = os.path.relpath(path, ROOT)
# 1. What the new content imports from the app resolves.
for node in ast.walk(tree):
    if isinstance(node, ast.ImportFrom):
        check_from(mod, node, rel)
    elif isinstance(node, ast.Import):
        for a in node.names:
            if a.name.startswith("app.") and file_of(a.name) is None:
                fail(f"ModuleNotFoundError: No module named '{a.name}' ({rel}, line {node.lineno})")
# 2. Every other module of the app still finds what it imports from this one.
mine, open_ = top_names(tree)
for rel_other in d["importers"]:
        full = os.path.join(ROOT, rel_other)
        if full == path:
            continue
        text = TEXTS[rel_other]
        owner = os.path.relpath(full, ROOT)[:-3].replace(os.sep, ".").removesuffix(".__init__")
        try:
            other = ast.parse(text, full)
        except SyntaxError:
            continue
        for node in ast.walk(other):
            if isinstance(node, ast.ImportFrom) and absolute(owner, node) == mod and not open_:
                for a in node.names:
                    if a.name != "*" and a.name not in mine and not file_of(f"{mod}.{a.name}"):
                        fail(f"ImportError: cannot import name '{a.name}' from '{mod}' ({os.path.relpath(full, ROOT)}, line {node.lineno})")
print("ok")
`;

function fail(why) {
  process.stdout.write(why);
  process.exit(1);
}

let input = "";
process.stdin.on("data", (c) => (input += c));
process.stdin.on("end", () => {
  let call;
  try {
    call = JSON.parse(input);
  } catch {
    fail("the call could not be read");
  }
  const tool = String(call.tool_name || "");
  const t = call.tool_input || {};
  const file = String(t.file_path || "");
  const rel = file.replace(/\\/g, "/").match(/intelcost-app-fastapi\/(app\/.+\.py)$/i);
  if (!rel) process.exit(0);
  let source;
  try {
    source = newContent(tool, t, file);
  } catch (e) {
    fail(`the new content could not be built (${e.message})`);
  }
  if (source === null) process.exit(0); // the edit does not apply: the tool refuses it by itself
  const relPath = rel[1];
  const module = relPath.replace(/\.py$/, "").replace(/\/__init__$/, "").split("/").join(".");
  const sent = gather(file, relPath, module, source);
  const r = spawnSync("docker", ["exec", "-i", CONTAINER, "python", "-c", CHECK], {
    input: JSON.stringify({ module, path: `/srv/${relPath}`, source, ...sent }),
    encoding: "utf8",
    timeout: LIMIT_MS,
    windowsHide: true,
  });
  if (r.error) fail(`the check could not run in ${CONTAINER} (${r.error.code || r.error.message})`);
  if (r.status === 0) process.exit(0);
  const out = `${r.stdout || ""}`.trim().split(/\r?\n/).pop() || "";
  if (r.status === 1 && out) fail(out);
  const err = `${r.stderr || ""}`.trim().split(/\r?\n/).pop() || `exit ${r.status}`;
  fail(`the check could not run in ${CONTAINER} (${err.slice(0, 200)})`);
});

// The file as the tool would leave it, or null when the edit would not apply.
function newContent(tool, t, file) {
  if (tool === "Write") return String(t.content ?? "");
  const current = fs.existsSync(file) ? fs.readFileSync(file, "utf8") : null;
  const edits = tool === "MultiEdit" ? t.edits || [] : tool === "Edit" ? [t] : null;
  if (edits === null) return null;
  if (current === null) return null;
  let text = current;
  for (const e of edits) {
    const from = String(e.old_string ?? "");
    const to = String(e.new_string ?? "");
    if (!from || !text.includes(from)) return null;
    text = e.replace_all ? text.split(from).join(to) : text.replace(from, () => to);
  }
  return text;
}

// From the host's own disk (fast): every module path of the app, the files that may import this module (their text
// names its last part and an import), and the files the new content imports from the app.
function gather(file, relPath, module, source) {
  const repo = file.replace(/\\/g, "/").replace(/\/app\/.+$/i, "");
  const modules = [];
  const walk = (dir, rel) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      if (e.name === "__pycache__") continue;
      if (e.isDirectory()) walk(`${dir}/${e.name}`, `${rel}/${e.name}`);
      else if (e.name.endsWith(".py")) modules.push(`${rel}/${e.name}`);
    }
  };
  walk(`${repo}/app`, "app");
  if (!modules.includes(relPath)) modules.push(relPath);
  const files = {};
  const read = (rel) => {
    if (!(rel in files)) files[rel] = fs.readFileSync(`${repo}/${rel}`, "utf8");
    return files[rel];
  };
  const last = module.split(".").pop();
  const importers = modules.filter((rel) => rel !== relPath && (read(rel).includes(module) || (read(rel).includes("from .") && read(rel).includes(last))));
  for (const rel of modules) if (!importers.includes(rel) && rel !== relPath) delete files[rel];
  // The app modules the new content names after "from" or "import": their files (and packages' __init__).
  for (const m of source.matchAll(/\b(?:from|import)\s+(app(?:\.\w+)+)/g)) {
    const parts = m[1].split(".");
    for (let k = 2; k <= parts.length; k++) {
      const base = parts.slice(0, k).join("/");
      for (const cand of [`${base}.py`, `${base}/__init__.py`]) if (modules.includes(cand) && cand !== relPath) read(cand);
    }
  }
  return { modules, importers, files };
}
