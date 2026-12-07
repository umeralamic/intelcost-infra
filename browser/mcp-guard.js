async (page) => {
  // Run first in every Playwright MCP session (D-542, D-601), with browser_run_code_unsafe's
  // `filename`: every context of the browser, now and later, aborts a request that would write to a
  // protected project, open one of the founder's own (reads too), touch a share link the session did
  // not make (a Save to my workspace from one too), or sign in as one of the founder's accounts.
  // Reads of the 3D test copy, and a duplicate of it, go through. A link made on a duplicate is let through with `page.context().__allowShare.add(token)`.
  // A copy a page starts (Duplicate project, Save to my workspace) is renamed the moment it is made,
  // "BENCH DUP <yyyy-mm-dd hh:mm> — delete me" in UTC (A4, D-544); `page.context().__copies` holds
  // each job's renamed copy. Returns each context's refusals so far.
  // The MCP's sandbox cannot import or read a file, so the list comes from the one file outside git
  // that INTELCOST_GUARD_LIST names, served on 127.0.0.1 by `node browser/bench-session-serve.mjs`
  // (start it first; it reads and checks the file on every request). No list, no guard: this throws,
  // and mcp-signin.js refuses to sign in without a guarded context. The rule is lib/protected.mjs's.
  // Since D-1467 part 4 the guard does not live in the session's routes alone (clearing them removed it once, 2026-12-05):
  // see the wrappers below, and the live check at the end, which the browser hook requires before any other browser call.
  const answer = await page.context().request.get("http://127.0.0.1:5199/guard-list").catch(() => null);
  if (!answer || !answer.ok()) throw new Error("No guard list: start `node browser/bench-session-serve.mjs` in intelcost-infra first, with INTELCOST_GUARD_LIST set (D-542).");
  const LIST = await answer.json();
  const lowerKeys = (o) => Object.fromEntries(Object.entries(o ?? {}).map(([k, v]) => [k.toLowerCase(), v]));
  const PROTECTED = lowerKeys(LIST.protected_projects);
  // The founder's own workspaces: never opened, reads too (D-601, D-891).
  const FOUNDER_WORKSPACES = lowerKeys(LIST.founder_workspaces);
  // The founder's accounts: never signed in as (D-542, D-601).
  const FOUNDER_EMAILS = [...new Set([LIST.seeded_email, ...(LIST.founder_emails ?? [])].map((e) => String(e).toLowerCase()))];
  const TEST_COPY = String(LIST.test_copy).toLowerCase();
  if (!Object.keys(PROTECTED).length || !Object.keys(FOUNDER_WORKSPACES).length || !FOUNDER_EMAILS.length || !PROTECTED[TEST_COPY]) {
    throw new Error("The guard list served is incomplete: no guard (D-542).");
  }
  // The mark on a refusal that is a sign-in (D-1473), cut off before it is reported.
  const SIGNIN = "SIGNIN:";
  const SHARE_COPY = /\/api\/workspace\/[^/]+\/share-copy\/?(?:[?#]|$)/;
  const COPY_START = /\/api\/workspace\/([^/]+)\/(?:project\/[^/]+\/duplicate|share-copy)\/?(?:[?#]|$)/;
  const refusal = (method, url, body, allowed) => {
    if (SHARE_COPY.test(url)) {
      let token = null;
      try {
        token = JSON.parse(String(body ?? "")).token;
      } catch {
        // No body to read: no link of the session's.
      }
      if (!allowed.has(String(token))) return "save a copy refused: a link not made by this session (D-542)";
    }
    // A guest's requests, and a member opening a link (`/api/share-link/<token>/as-member`).
    const share = url.match(/\/api\/share(?:-link)?\/([^/?#]+)\//);
    // Every guest request stamps the link, a read too: only links this session made.
    if (share && !allowed.has(decodeURIComponent(share[1]))) return "share link refused: not made by this session (D-542)";
    const verb = String(method).toUpperCase();
    // The founder's accounts are never signed in from a browser (CLAUDE.md, D-601).
    const lower = String(body ?? "").toLowerCase();
    if (verb === "POST" && /\/api\/auth\/login(?:[?#]|$)/.test(url) && FOUNDER_EMAILS.some((e) => lower.includes(e))) return "sign-in refused: a founder account (D-542, D-601)";
    // Throwaway sign-in only (D-1473): a sign-in or sign-up as anything but an fx.* throwaway, and a session from the
    // session server (window-b's, D-651), are refused. Their refusals go to `__signinRefusals` (see `check`).
    if (/127\.0\.0\.1:5199\/session(?:[?#]|$)/.test(url)) return `${SIGNIN}a session from the session server (window-b's, D-651)`;
    if (verb === "POST" && /\/api\/auth\/(?:login|register)(?:[?#]|$)/.test(url)) {
      let email = "";
      try {
        email = String(JSON.parse(String(body ?? "")).email ?? "");
      } catch {
        // No email to read: not a throwaway's.
      }
      if (!/^fx\.[a-z0-9._-]+@bench\.intelcost\.io$/i.test(email)) return `${SIGNIN}${email.includes("@") ? `${email.slice(0, 3)}…${email.slice(email.indexOf("@"))}` : "no email"} is not an fx.* throwaway`;
    }
    const text = `${url} ${body ?? ""}`;
    // The founder's own projects and workspaces are never opened, any method (D-601).
    for (const [uuid, name] of [...Object.entries(PROTECTED), ...Object.entries(FOUNDER_WORKSPACES)]) {
      if (uuid !== TEST_COPY && text.includes(uuid)) return `${verb} refused: it names "${name}", the founder's own (D-601)`;
    }
    if (verb === "GET" || verb === "HEAD" || verb === "OPTIONS") return null;
    for (const [uuid, name] of Object.entries(PROTECTED)) {
      if (!text.includes(uuid)) continue;
      if (uuid === TEST_COPY && verb === "POST" && new RegExp(`/project/${uuid}/duplicate/?(\\?|$)`).test(url)) continue;
      return `${verb} refused: it names "${name}" (D-542)`;
    }
    return null;
  };
  const dupName = () => {
    const iso = new Date().toISOString();
    return `BENCH DUP ${iso.slice(0, 10)} ${iso.slice(11, 16)} — delete me`;
  };
  // A copy's job followed to its end, then the copy renamed, signed in as the page that started it.
  const rename = async (context, url, job, authorization) => {
    const projects = `${url.slice(0, url.indexOf("/api/"))}/api/workspace/${url.match(COPY_START)[1]}/project`;
    const send = async (method, target, data) => {
      const response = await context.request.fetch(target, { method, headers: authorization ? { authorization } : {}, ...(data ? { data } : {}) });
      if (!response.ok()) throw new Error(`${method} ${target}: ${response.status()}`);
      return response.json().catch(() => null);
    };
    const deadline = Date.now() + 900000;
    for (;;) {
      const state = await send("GET", `${projects}/duplicate/${job}`);
      if (state?.state === "done" && state.project_uuid) {
        const name = dupName();
        const renamed = await send("PATCH", `${projects}/${state.project_uuid}`, { name });
        if (renamed?.name !== name) throw new Error(`copy ${state.project_uuid}: not renamed`);
        return { uuid: state.project_uuid, name };
      }
      if (!state || state.state === "failed" || Date.now() > deadline) return null;
      await new Promise((resolve) => setTimeout(resolve, 500));
    }
  };
  // The guard holds whatever routes the session adds or clears (D-1467 part 4): every handler a context or a page
  // installs later is wrapped so the guard's check runs first; `unrouteAll` and `unroute` put the guard's own route
  // back at once; and the context's request client (no route reaches it) refuses the same requests. A request to
  // `/__guard-probe/` is the live check: refused into `__guardProbes`, never into the refusals.
  const PROBE = "/__guard-probe/";
  // 3 (D-1469 part 3): a route can be removed by the handler its caller passed (each original maps to its wrapper).
  // 4 (D-1473): sign-in as a throwaway only, refused into `__signinRefusals` and the gate log. 5: the request client is
  // wrapped again by a newer guard (4 kept an older guard's wrapper there).
  const GUARD_VERSION = 5;
  const check = (context, method, url, body) => {
    const why = refusal(method, url, body, context.__allowShare);
    if (why && why.startsWith(SIGNIN)) {
      const line = `${method} ${url.split("?")[0]}: ${why.slice(SIGNIN.length)}`;
      context.__signinRefusals.push(`${new Date().toISOString()} ${line}`);
      // Logged by the session server in .private\mcp-guard-gate.log; a log that cannot be written does not decide it.
      void context.request.post("http://127.0.0.1:5199/signin-refused", { data: { line } }).catch(() => null);
    } else if (why) (url.includes(PROBE) ? context.__guardProbes : context.__protectedRefusals).push(`${method} ${url}: ${why}`);
    return why;
  };
  // Each route's handler is wrapped so the guard sees the request first. The wrapper of each original handler is kept
  // (one per handler and target), so `unroute(url, handler)` with the handler the caller passed removes the wrapper that
  // was registered (D-1469 part 3; before, it matched nothing and the route stayed).
  const wrapHandler = (context, target, handler) => {
    if (typeof handler !== "function") return handler;
    target.__guardWrappers = target.__guardWrappers ?? new WeakMap();
    const known = target.__guardWrappers.get(handler);
    if (known) return known;
    const wrapped = async (route, request) => {
      const r = route.request();
      if (check(context, r.method(), r.url(), r.postData())) return route.abort("blockedbyclient");
      return handler(route, request);
    };
    target.__guardWrappers.set(handler, wrapped);
    return wrapped;
  };
  const wrapperOf = (target, handler) => (typeof handler === "function" ? target.__guardWrappers?.get(handler) ?? handler : handler);
  // The target's own route functions, from its class (an earlier guard's wrappers are own properties): a guard run again
  // in a browser an older version guarded wraps Playwright's functions, not the old wrappers.
  const raw = (target) => {
    const own = Object.getPrototypeOf(target);
    return { route: own.route.bind(target), unroute: own.unroute.bind(target), unrouteAll: own.unrouteAll.bind(target) };
  };
  const wrapPage = (context, target) => {
    if (target.__guarded === GUARD_VERSION) return;
    target.__guarded = GUARD_VERSION;
    const { route, unroute } = raw(target);
    target.route = (url, handler, options) => route(url, wrapHandler(context, target, handler), options);
    target.unroute = (url, handler) => unroute(url, wrapperOf(target, handler));
  };
  const guard = async (context) => {
    if (context.__guardVersion === GUARD_VERSION) return;
    context.__protectedRefusals = context.__protectedRefusals ?? [];
    context.__guardProbes = context.__guardProbes ?? [];
    context.__signinRefusals = context.__signinRefusals ?? [];
    context.__allowShare = context.__allowShare ?? new Set();
    context.__copies = context.__copies ?? new Map();
    const own = async (route) => {
      const request = route.request();
      if (check(context, request.method(), request.url(), request.postData())) return route.abort("blockedbyclient");
      return route.fallback();
    };
    context.__guardHandler = own;
    const { route, unroute, unrouteAll } = raw(context);
    const present = () => !Array.isArray(context._routes) || context._routes.some((r) => r.handler === own);
    const restore = async () => {
      if (present()) return;
      await route("**/api/**", own);
      context.__guardRestored = (context.__guardRestored ?? 0) + 1;
    };
    // An older guard's route (an earlier version) gives way to this one.
    if (Array.isArray(context._routes)) for (const r of [...context._routes]) if (String(r.url) === "**/api/**" && r.handler !== own) await unroute(r.url, r.handler);
    await route("**/api/**", own);
    context.route = (url, handler, options) => route(url, wrapHandler(context, context, handler), options);
    context.unroute = async (url, handler) => {
      await unroute(url, wrapperOf(context, handler));
      await restore();
    };
    context.unrouteAll = async (options) => {
      await unrouteAll(options);
      await restore();
    };
    context.__guardPresent = present;
    for (const p of context.pages()) wrapPage(context, p);
    context.on("page", (p) => wrapPage(context, p));
    const api = context.request;
    // Wrapped again by a newer guard (D-1473): from the class's own functions, so the old wrapper's check is dropped.
    if (api && api.__guarded !== GUARD_VERSION) {
      api.__guarded = GUARD_VERSION;
      for (const verb of ["fetch", "get", "post", "put", "patch", "delete", "head"]) {
        const send = Object.getPrototypeOf(api)[verb].bind(api);
        api[verb] = (target, options = {}) => {
          const url = typeof target === "string" ? target : target.url();
          const method = verb === "fetch" ? (options.method ?? (typeof target === "string" ? "GET" : target.method())) : verb.toUpperCase();
          const body = options.data === undefined ? undefined : typeof options.data === "string" ? options.data : JSON.stringify(options.data);
          const why = check(context, method, url, body);
          if (why) return Promise.reject(new Error(`Refused by the guard: ${why}`));
          return send(target, options);
        };
      }
    }
    context.__guardVersion = GUARD_VERSION;
    if (context.__guardResponses) return;
    context.__guardResponses = true;
    context.on("response", (response) => {
      const request = response.request();
      if (request.method() !== "POST" || !response.ok() || !COPY_START.test(request.url())) return;
      void (async () => {
        const job = (await response.json().catch(() => null))?.job;
        if (!job || context.__copies.has(job)) return;
        const authorization = (await request.allHeaders()).authorization;
        context.__copies.set(job, rename(context, request.url(), job, authorization).catch((error) => ({ error: error.message })));
      })();
    });
  };
  const browser = page.context().browser();
  for (const context of browser ? browser.contexts() : [page.context()]) await guard(context);
  if (browser && !browser.__protected) {
    const make = browser.newContext.bind(browser);
    browser.newContext = async (...args) => {
      const context = await make(...args);
      await guard(context);
      return context;
    };
    browser.__protected = true;
  }
  const contexts = browser ? browser.contexts() : [page.context()];
  // The live check (D-1467 part 4): from a page of each context, a request naming one of the founder's workspaces must be
  // refused by the guard. Sent to the session server (127.0.0.1:5199), so even an unguarded probe reaches nothing of the
  // bench. Then the session server records the pass for this browser process: the browser hook
  // (.claude/hooks/mcp-guard-gate.sh) refuses every other browser tool call until it has.
  const founderWorkspace = Object.keys(FOUNDER_WORKSPACES)[0];
  const probes = [];
  for (const context of contexts) {
    const before = context.__guardProbes.length;
    const target = context.pages()[0] ?? (await context.newPage());
    await target
      .evaluate((url) => fetch(url, { mode: "no-cors" }).catch(() => null), `http://127.0.0.1:5199/api/workspace/${founderWorkspace}${PROBE}${Date.now()}`)
      .catch(() => null);
    const refusedProbe = context.__guardProbes.length > before;
    const routed = context.__guardPresent ? context.__guardPresent() : false;
    probes.push({ refusedProbe, routed });
    if (!refusedProbe || !routed) throw new Error(`The guard is not active in context ${probes.length - 1} (probe refused: ${refusedProbe}, route present: ${routed}): no browser session (D-1467).`);
  }
  let browserPid = null;
  if (browser) {
    const session = await browser.newBrowserCDPSession();
    const info = await session.send("SystemInfo.getProcessInfo");
    await session.detach();
    browserPid = info.processInfo.find((p) => p.type === "browser")?.id ?? null;
  }
  const stamp = await page.context().request.post("http://127.0.0.1:5199/guard-ok", { data: { digest: LIST.digest, browserPid, contexts: contexts.length, probes } });
  if (!stamp.ok()) throw new Error(`The session server did not record the guard check: ${stamp.status()} ${(await stamp.text()).slice(0, 200)}`);
  return {
    list: LIST.digest,
    protected: Object.keys(PROTECTED).length,
    browserPid,
    stamped: true,
    contexts: contexts.map((c, i) => ({ context: i, guarded: c.__guardVersion === GUARD_VERSION, probe: probes[i], restored: c.__guardRestored ?? 0, refused: c.__protectedRefusals, signinRefused: c.__signinRefusals })),
  };
}
