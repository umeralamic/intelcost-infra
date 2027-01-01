# CLAUDE.md — IntelCost workspace

Browser-native construction takeoff and estimating for general contractors and
specialty subs: the desktop takeoff and plan-markup tool estimators already know,
rebuilt for the web.

Upload a drawing set, calibrate each sheet's scale, measure linear (LF), area (SF)
and count (EA) quantities on the sheets, roll them up by sheet and classification,
and compute earthwork cut and fill from a surface TIN.

---

## Repos

| Repo | What it is | Stack | State |
|---|---|---|---|
| `intelcost/` | The legacy all-in-one Vite SPA plus its Supabase migrations and edge functions. **Source of truth for behaviour** until each surface is ported. **Live legacy is the `UmeralamDEV` branch** (`origin/UmeralamDEV`), not `main` or `umer-dev`: the local checkout tracks it and is read-only (fetch and `git pull` only, never push). | React 18, Vite 5, Supabase | Live, being retired surface by surface |
| `intelcost-market-next/` | The marketing site. `intelcost.io`. No session, no database, no money. | Next 16, React 19, Tailwind 4 | Built, never deployed |
| `intelcost-app-react/` | The application frontend. `app.intelcost.io`. Everything behind a session. | React 18, Vite 8, Tailwind 3 | Being built |
| `intelcost-app-fastapi/` | The backend. `api.intelcost.io`. Owns the database, the files, the money, the jobs. | FastAPI, Python 3.14, Postgres 18, Celery, S3 | Being built |
| `intelcost-infra/` | The live bench. A Docker Compose clone of the whole system with ephemeral data and fakes for every external service except storage, which is the real bench bucket (D-259). | Docker Compose | In use |

Testing is **conducted** on the bench in `intelcost-infra/`, **not written**.

## The three workspace files

| File | Role | Use it for |
|---|---|---|
| [DECISIONS.md](DECISIONS.md) | **Rules of engagement** | Calls already made. Binding until a later `D-NN` supersedes it. Log a decision here **before** implementing it |
| [FEATURES.md](FEATURES.md) | **Backlog** | Every feature: ✅ Live, 🔨 Working, 🗓 Planned. Live rows say where a behaviour lives |
| [MANAGER.md](MANAGER.md) | **Project board** | In Progress, Blocked, Planned. This is what says which feature is under development right now |

Task descriptions live in [docs/tasks/](docs/tasks/), one `<name>_tasks.md` per feature
in flight, and move to [docs/archive/](docs/archive/) when it ships.

## Session start

1. Read `MANAGER.md`. The In Progress table is what is being built right now.
2. Read `FEATURES.md` to place the work in the backlog and find where a behaviour lives.
3. Read `DECISIONS.md` before proposing an architecture change. D-03 and D-05 are
   the two that most often get re-argued by accident.
4. Read the linked `docs/tasks/<name>_tasks.md` spec for the task you are on.
5. Read the repo's own `STATUS.md` before touching it.

No comparison against the legacy app before building a screen (D-1307): legacy is far behind.
`docs/legacy_comparison.md` stays as history only.

## Code style

| Stack | Guide |
|---|---|
| Cross-cutting, every language | [docs/code_style/house_style.md](docs/code_style/house_style.md) |
| Python / FastAPI (`intelcost-app-fastapi`) | [docs/code_style/python_fastapi.md](docs/code_style/python_fastapi.md) |
| TypeScript / React (`intelcost-app-react`) | [docs/code_style/typescript_react.md](docs/code_style/typescript_react.md) |
| TypeScript / Next (`intelcost-market-next`) | [docs/code_style/typescript_nextjs.md](docs/code_style/typescript_nextjs.md) |
| Visual system, shared by both frontends | [docs/code_style/design.md](docs/code_style/design.md) |

## Hard rules

1. **The dependency rule is one direction.** Marketing never imports from the app.
   The app never imports from marketing. Neither imports from `intelcost/`.
2. **`takeoff-core` takes data in and returns data out.** The modules under
   `src/lib/takeoff/{engine,earthwork,autoCount,subItems,units}` carry zero React
   imports and zero network calls. That is what lets the same math run in the canvas
   and in a Celery worker. Breaking it is not a refactor, it is a regression.
3. **Takeoff invariants, carried over from the legacy README.** One sentinel species
   per count item. `vertices_json` and `shape_meta` stay parallel. Quantities are
   analytic, never sampled. Pairing is not quantity. Any change touching these needs
   a spec, not a patch.
4. **No hard-coded colour or spacing in either frontend.** Tokens are the single
   source. A hex in a component is a bug.
5. **Secrets never reach the browser.** `VITE_*` and `NEXT_PUBLIC_*` ship to the
   client. The service key, the S3 credentials and the Stripe secret live in
   `intelcost-app-fastapi` and nowhere else.
6. **The api owns writes.** After D-03 there is no direct database access from a
   browser. A frontend that needs data calls the api.
7. **No in-place `perl -i` or `sed -i` on a source file.** Edit source with the editor
   tool. In-place rewriting works by writing a temp file and renaming it over the
   original; on Windows that rename can fail while the file is held open, and it has
   already destroyed one file here — both the original and the temp copy were lost, and
   the file had to be rebuilt from the last commit by hand. A whole-file rewrite through
   a heredoc is acceptable. A batch edit across many files is worth the extra calls.
   **Enforced:** a PreToolUse hook (`.claude/settings.json`,
   `.claude/hooks/no-inplace-edit.sh`) blocks any Bash or PowerShell command with an
   in-place `sed` or `perl` flag, and says why.
8. **No test suites, no scripted tests (D-70, D-78).** Do not run `pytest`, a Playwright
   script, the archived fixture suite or any other test runner, and do not write new
   ones. The one check of the feature is a **smoke test through the Playwright MCP**: drive
   it in a real browser by hand, report in one line what was driven and whether it
   passed, and fix a failure before moving on. **Not covered by this rule:** the gates
   (lint, typecheck, build; ruff, mypy) and the **shared quantity table**
   (`intelcost-infra/quantity-table.sh`), which both run after every group or block.
   **The MCP surface (F58, D-1550):** where the api has the AI apps feature (on `f58-mcp` until it is merged), its gates
   include the **contract gate** (`python -m app.features.agent.contract --check`, run by `gate-commit.sh api`, so by
   `gate-push.sh api`, and by `api-apply.sh check`): it compares the tool registry with `app/features/agent/contract.json`
   and refuses a removed or renamed tool, a newly required input, a narrowed type, a removed enum value, a missing
   title, annotation or description, and any change without a version bump (a breaking one needs a major). The quantity
   table's **MCP rows** store the hand-worked shapes on a throwaway and read them back through the MCP endpoint after the
   real sign-in. A change to an MCP tool is smoke-tested **by hand through Claude Code or MCP Inspector** against the
   bench, not the Playwright MCP (the app's own screens keep theirs): its setup recorded (D-1321), its sign-in in the
   guarded browser with an `fx.*` throwaway (D-1467, D-1473), and never the founder's default browser.
9. **No competitor names in the repo (D-328).** No competitor's name, screenshot, UI text or
   feature name anywhere in the repos or the workspace files: code, comments, DECISIONS,
   specs, task files, commit messages, fixtures, file names. A decision states the
   estimator's need ("an estimator needs to count a symbol across the set"), never "product X
   does this". Never reuse a competitor's wording for a label, a message or a feature. The hits
   found before this rule were reworded on 2026-10-11 (D-342); only git history still names one.
10. **Never run prettier in the app or marketing repos.** Neither uses it: `npx prettier` installs
   one and rewrites whole files (on 2026-10-11 it turned nine edited files into 14,000 changed lines).
   App formatting is eslint only: `npm run lint` (and `npx eslint --fix <files>` for its fixable
   rules). The api formats with `ruff format`.
11. **A run never restarts or recreates services outside its task (D-1051).** Bring the fx stack up with
   `./fx-suite.sh up` (fx services only, `--no-deps`), never a bare `docker compose --profile fx up -d`,
   which recreates the bench's own services too. `fx-suite.sh` records the bench's containers when it
   starts and fails on exit if any was restarted or recreated. Restarting the bench api because it is
   stuck is the exception: say so in the report.
12. **The founder's bench is never broken under them (D-1252, D-1254).** Work stays on the bench (no separate
   instance), with these habits:
   - **Migration before code:** write the migration, run it on the bench (fingerprint and before/after compare),
     and only then save the code that needs it. The bench api runs `alembic upgrade head` when it starts, so code
     carrying an unrun migration must not reach it first.
   - **Look before saving:** before saving api or app source (a save reloads what the founder's browser uses), or
     restarting a service, run `./founder-active.sh` from `intelcost-infra/` (founder activity in the api log's
     last 10 minutes). Active or unknown: tell the founder and wait instead of saving. **The founder's override
     (D-1492):** when the founder's own message says `override gate`, do the change without waiting for quiet. A
     UserPromptSubmit hook reads his message (pasted blocks do not count) and grants the gate for 30 minutes (saying it
     again restarts them; `override gate off` ends it). The QT lock, the worker import check and the commit and push
     gates still apply, and the report still names each save's reload window. The session never makes, edits or removes
     a grant: the gate refuses any call that names it. **The same before an
     `npm install` in the app and a `docker exec` or `docker cp` into a bench app or api container** (D-1276,
     D-1272 7, D-1279): an install reloads the app's dev server (a new dependency may need its image rebuilt), and a
     copy or command inside a running container can reach what it serves. The rule, not the hook, covers `npm install`.
     **Enforced (D-1266, D-1279):** a quiet answer writes `.private/founder-quiet.stamp`; a PreToolUse hook
     (`.claude/hooks/founder-gate.sh`) refuses an app or api source save (the edit tools, a shell write or a git
     checkout/pull/stash in those repos), a bench `alembic upgrade`/`downgrade`/`stamp`, a `docker [compose]
     exec` or `cp` into the compose services `api`, `app` or `worker*` (or their `intelcost-bench-*` containers;
     a copy into `/tmp` and a read-only exec such as the ruff/mypy gates included; fx services and a copy out pass),
     and a `docker compose run` of those services or a `docker run`/`create` of their `intelcost-bench-*` images
     (even `--rm ... true`; D-1279 Q27) unless that one stamp is at most 120 s old. Run `INTELCOST_GUARD_LIST="E:/Intelcost/.private/guard-list.json" ./founder-active.sh` just before.
     **Per save, after 5 minutes of quiet (D-1284):** quiet means no founder edit in the last 10 minutes *and* no
     founder request at all in the last 5 except the open tab's heartbeat. The hook spends the stamp on each gated
     call, so **every save of a batch re-runs the check**. If the founder becomes active mid-batch, stop: save
     nothing more, and wait for quiet to finish the batch (never leave it half-applied once the founder is quiet
     again). A save's own reload can make the founder's open tab send requests (a remount, a stale mark), so the
     next save in a batch can wait up to 5 minutes; plan batches as few, whole-file saves.
   - **App source only through `intelcost-infra/app-apply.sh` (D-1507):** stage the files outside the app, `check`
     (a scratch-copy typecheck and lint), then `apply` (one-step copy, gated as a save). The hook refuses every direct
     editor or shell save into app source, even under the founder's override. README, "App source goes in only through".
   - **Api source only through `intelcost-infra/api-apply.sh` (D-1521):** the same for `app/`, `main.py` and `alembic/`:
     `check` (ruff, mypy, alembic heads and the import check in a throwaway container of a scratch copy; it takes its own
     quiet), then `apply` (one-step copy, gated as a save, then it waits for the api to answer). The hook refuses every
     direct editor or shell save into api source, even under the founder's override. A migration file is applied and run
     on the bench before the code that needs it.
   - **Check it came back:** after an api source save, confirm the api answers again
     (`curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/docs` gives 200). A save that lands while the
     api is still reloading can leave it down with only `watchfiles` running (2026-11-13, 16:26 to 16:31 UTC).
     `touch` a watched file under `app/` to bring it back, and report the window.
   - **Locks, commits and pushes are enforced (D-1367, D-1373, D-1381).** The quantity table takes the heavy and app locks
     itself (`QT_OWNER=D-NNNN ./quantity-table.sh`; locks in `E:\Intelcost\.locks\`, `intelcost-infra/lock.sh status`),
     and while it runs the founder gate hook refuses every app or api save, whatever the quiet stamp says. App and api
     commits go through `intelcost-infra/gate-commit.sh app|api --owner D-NNNN -m "..."`, which runs the full gates with
     every exit code read. The hook refuses a plain `git commit` there unless those gates passed on exactly the staged
     tree. **Every push** (app, api, infra with its mirror, marketing) goes through
     `intelcost-infra/gate-push.sh app|api|infra|market --owner D-NNNN`: it runs that repo's gates on a clean HEAD
     (unless they passed on that exact tree in the last 24 h) and pushes `origin umer-dev`, never a force. **A pass stamp
     counts only under the gate scripts that made it (D-1400):** each app, api, infra and market stamp carries the hash
     of `gate-commit.sh`, `gate-push.sh`, `qt-key.sh`, `lock.sh` and every live hook in `.claude/hooks/`
     (`qt-key.sh --gates`; the hooks and `lock.sh` since D-1402), and the hook and `gate-push.sh` treat a
     stamp from before a change to any of them as void, so the gates run fresh; a QT stamp is keyed to the QT inputs,
     which hold those scripts. Infra's gate:
     shell, node and python syntax, the client and book names scan (every hit refuses, already-pushed ones too, and any
     office file or CSV tracked under `workspace/docs/reference/`; D-1387, D-1400), no private file tracked, and a QT pass when the push
     touches a QT input. Marketing's: the same names scan, `npm run lint`, `npm run build` (D-1388). The hook refuses any
     other push in the four repos, every push in legacy (`intelcost/`, D-1388), and `git push origin umer-dev` itself
     unless the gates passed on the tree being pushed, so a merge,
     cherry-pick, revert or rebase cannot be pushed ungated. An infra commit that stages a QT input,
     `lock.sh`, `gate-commit.sh`, `gate-push.sh`, `qt-key.sh` or the hook mirror (`workspace/.claude/hooks/`) is refused
     unless a QT passed on exactly those files with the live hooks equal to the mirror; a hook or lock change also
     needs a deliberate attempt in its report that shows the new refusal.
   - **A hook or gate-script edit waits for the founder's yes (D-1563):** before saving any edit under `.claude/hooks/`
     or to `gate-commit.sh`, `gate-push.sh`, `migration-proof.sh`, `quantity-table.sh`, `app-apply.sh`, `api-apply.sh`
     or `founder-gate.*`, show him the full diff and why, and wait for his explicit yes. The hook judges the command it
     is given, not what a script runs inside (D-1564), so this review is what stands between a gate script and a push.
   - **Report the windows:** every report names each window in which the founder's saves could fail (a reload, a
     code-before-migration gap, a stopped service), with its start and end times in UTC.

13. **Kill only your own PID (D-1328 addendum).** No script or command stops a process by port or by name
   (`taskkill /IM`, `pkill`, "whoever listens on port N"). A script records the PID it started and stops that PID
   only. It checks that its own server bound the port: a "port in use" means someone else is there, and it stops
   nothing. On 2026-11-23 a port-lookup kill hit Docker Desktop's backend twice and took the bench down.

14. **Bulk files, not APIs (D-1390).** For any external data source, bulk loads come from the source's published
   download files, not its API. APIs are for small lookups and top-ups only. Before any run that calls a limited API:
   state the call budget (calls needed vs the daily limit); never plan to use more than half a day's quota in one run;
   failed calls count; record each source's actual reset behaviour. Downloads blocked to scripts are fetched by the MCP
   browser or placed by me in test-data-local/.

15. **Code in the repo, data in the bucket, nothing reference in the database (D-1436, F49; was D-1433; Abdullah's
   D-892, D-895, D-896).** Every dataset (prices, rates, catalogs, tax tables, wage and BLS figures, weather normals,
   station and zip tables, classification templates, crew mappings, exports, snapshots; any format, any size) lives in
   the private bucket `intelcost-data` (us-east-2), never in a repo and never as reference rows in Postgres. Postgres
   holds customer data only (and the admin-edited configuration D-1436 b 3 keeps: AI prices, billing plans, feature
   flags). Not data: config files, docs and the small engineering constants the pure takeoff modules compute with.
   - **Chunked:** a dataset is published as small immutable gzipped CSV chunks by `app/core/publish.py`
     (`<area>/<release>/<name>.csv.gz`, a manifest, and `<area>/current.json`), chunked by year where it has years, else
     by state, ZIP prefix, map tile or category; at most 100 KB gzipped a chunk. The api and workers read them only
     through `app/core/reference.py` (`rows(area, name)`; disk and memory cache, never Postgres). Never `open()` a repo
     path for data. A publish reaches a box on its next restart.
   - **Writes:** the api's keys write the bucket, only through `app/core/storage.py` (`put_data_new`, which never
     overwrites, and `put_data_pointer`). A chunk or manifest is never overwritten or deleted; publishing an area's
     `current.json` is the founder's yes for that one overwrite (D-1436 b 2). Deleting any key needs the founder's yes for
     that key. Never create IAM users or keys.
   - **Migrations carry schema only** (or rewrite existing customer rows): no reference rows, no file reads. Until F49's
     fold (run 5), the existing seed path (`seed/reference.sql.gz`, `scripts/seed.py`) and the repo's existing data files
     stay for the areas not yet moved; nothing new is added to them. **A task that seems to need data in the repo, in a
     migration or in a table stops and asks.**

## Git

**`umer-dev` is the only branch we push or pull.** In every repo in the workspace, with one
exception: legacy (`intelcost/`) is read from `UmeralamDEV` and never pushed (the hook refuses every push there,
D-1388). `main` is not ours to move.

- **Pull:** `git pull origin umer-dev`. Never pull onto `main`, and never merge
  `origin/main` down into the working branch without asking first.
- **Push:** only `intelcost-infra/gate-push.sh app|api|infra|market --owner D-NNNN` (D-1373, D-1381), which pushes
  `origin umer-dev` after the gates. No other branch, in any repo. **Once or twice a day at most
  (D-851):** commit each block locally as it finishes, and push the day's commits together, not after
  every block.
- **Merge the alembic versions before committing (D-851).** The migrations a session adds to
  `intelcost-app-fastapi/alembic/versions/` that have not been pushed are folded into one file per
  commit (one revision, `down_revision` the last pushed head, the upgrades and downgrades in order),
  and `alembic heads` shows exactly one head. If two heads exist, fold them, or `alembic merge` when one
  side is already pushed. A pushed revision is never rewritten. The bench database has run the
  separate revisions: downgrade it to the pushed head first, then `upgrade head` on the merged file.
- **Before any commit,** confirm the checked-out branch is `umer-dev`. If it is not,
  switch before committing, not after.
- **Promoting `umer-dev` to `main` is a release.** It is a deliberate, separate act,
  never part of finishing a task.
- **No reports, exports or screenshots in git (D-1259).** infra's pre-commit refuses any .xlsx, .png, .jpg, .jpeg or
  .pdf, and anything under `morning-report-*/`, unless `.githooks/commit-allow` lists it (a reviewed exception) or
  the commit runs with `INTELCOST_ALLOW_COMMIT="<path>"` once. Morning reports stay on disk, out of git.
- **The workspace files are versioned in `intelcost-infra/workspace/`.** The four files
  at the workspace root, `docs/` and `.claude/` (the rule 7 hook) live outside every
  repo, so git protects none of them. `intelcost-infra/workspace/` is an exact mirror of all three (the four files, `docs/` and `.claude/`) and is the versioned copy; the
  root stays the working copy. **Every close-out and every commit that changes a
  workspace file also refreshes `intelcost-infra/workspace/` in the same session and
  commits it.** A mirror refreshed later is a mirror nobody can trust.
- `intelcost-market-next` has an `umer-dev` branch and it is even with `main`: both
  point at Abdullah's commit of 2026-09-07, and nothing of ours has landed there yet.
  Commit to `umer-dev` as everywhere else.

## Task workflow

- **New feature:** add it to the `FEATURES.md` 🗓 Planned table. When it is picked up,
  write `docs/tasks/<name>_tasks.md`, add the `FN` row to `MANAGER.md` under In Progress
  with a two or three line problem to solution story, and move the feature to 🔨 Working.
- **Status moves with reality.** A Planned row that gains a spec moves to In Progress.
  A row waiting on something it cannot resolve moves to Blocked, with the blocker named.
- **Done:** move the spec to `docs/archive/`, drop the `MANAGER.md` row, move the feature
  to the `FEATURES.md` ✅ Live table with its flow, files and spec link.
- **Bug:** find the flow in `FEATURES.md`, note the Repo column, trace it to the file.
- **Decision:** log it in `DECISIONS.md` as the next `D-NN` before implementing it.

## Proving work is done

A green build is not proof a screen renders. Before calling anything finished:

```bash
# api
docker compose -f intelcost-infra/docker-compose.yml up -d
cd intelcost-infra && ./gate-commit.sh api --owner D-NNNN --dry-run
# app
cd intelcost-infra && ./gate-commit.sh app --owner D-NNNN --dry-run
```

Without `--dry-run` (and with `-m "..."`), the same helper commits once every gate has exited 0.

Then bring the stack up and drive the changed screen in a real browser, exercising
its loading, empty, error and unauthorized states. Delete every screenshot and
scratch artifact afterwards. Leave nothing stray.

**Retention (D-1059).** Report folders, fixture-run output and screenshots older than 7 days move to
`E:\Intelcost\archive\<YYYY-MM>\` (one verified zip per category) at the start of each run: `report-dir.sh` runs
`archive-old.sh`. Archived, never deleted; a tracked file, test-data-local's inputs, docs/reference, a `.env` and
anything a script reads stay where they are.

**Development speed mode (D-68, D-70, hard rule 8).** The fixture suite is archived at tag
`fixtures-archive-2026-09-28` and deleted from the tree. Do not write, run or maintain
fixtures, test suites or test scripts. After each block, in this order:

1. **The gates:** lint, typecheck and build in the app; ruff and mypy in the api (above).
2. **The shared quantity table:** `./quantity-table.sh` from `intelcost-infra/` (D-78). It
   is not a test suite: it checks the two engines against each other and against the
   hand-worked answers, in seconds. Report its line; a mismatch is fixed before moving on.
3. **One smoke test through the Playwright MCP:** sign in with a throwaway account (never
   the seeded account), open a throwaway copy of each screen the change touches and drive the new
   behaviour. Report it in one line, with a screenshot or two: what it drove, and whether it passed. A failure is
   fixed before moving on. Wait on what the page shows, never on a clock. **A smoke used as proof records its
   setup** (the copy's source and id, every input and rate typed, the build) so it can be repeated (D-1321).
   A change to an MCP tool is driven through Claude Code or MCP Inspector instead (D-1550, hard rule 8).

**MCP impact (D-1550 4).** Every feature report and every ✅ row in `FEATURES.md` carries one line: `MCP impact: none`,
`new tool`, `changed tool` or `workflow update` (was `playbook update` until D-1567 renamed AI Playbooks to AI Workflows).

**The fixture suite is paused (D-1057) and parked (D-1583):** no `fx-suite.sh` run on this laptop (release or alone)
until the founder says so. A staging promotion rests on the quantity table, the staging smoke checklist and the
founder's own checks; the full suite is raised once more only when a production promotion is planned. Only the
main bench and marketing run here (D-1055); the fx stack is stopped with restart "no".

Then commit and push the block on `umer-dev`, log its decisions, and tick its PARITY lines.
Each report carries the running list of features changed since the tag
([docs/tasks/SINCE_ARCHIVE.md](docs/tasks/SINCE_ARCHIVE.md)). **A release run restored from
the tag is no longer a step before a staging promotion (D-1583, 2027-01-01):** `./fx-suite.sh release` from
`intelcost-infra/` (D-814: every fixture, each in the mode it needs, failures again alone, one summary; restore steps
in `intelcost-infra/README.md`, "The fixture suite, archived") is raised once more only when a production promotion
is planned.

`api-b`, `app-b` and `app-prod` are stopped, not deleted; start them for a check that needs
them.
