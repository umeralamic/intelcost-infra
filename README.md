# The bench

A Docker Compose clone of the whole IntelCost system, with ephemeral data and fakes
for every external service. This is where testing is **conducted**, not written.

A system you cannot stand up is a system you cannot test, and bugs live in the seams
between parts, not in the lines. Reading the code misses them; running it confesses
them.

Two files. `docker-compose.yml` is the whole system. `docker-compose.dev.yml` is the
same thing without the api, for when you run the api from your IDE.

`drives/` holds what runs inside the api container rather than a browser:
`quantity-table.py` (the api's half of the shared quantity table) and
`bench-workspaces.py` (the seeded account's workspaces, and the clean-up of throwaway
accounts'). The fixture suite and its drives were archived by D-68; see
[The fixture suite, archived](#the-fixture-suite-archived).

**Every drive imports `drives/guard.py` first (D-667).** It refuses the protected projects as the browser's guard
(`browser/lib/protected.mjs`) does, before any read or write: on the command line before the database is loaded, on
every SQL statement before it is sent, and on every project row loaded. A new drive starts with
`import guard  # noqa: F401`; a script fed on stdin puts `/srv/drives` on its path and imports it first. Never run
an api-process script that does not.

`workspace/` is not part of the bench. It is the **versioned mirror** of the four
workspace files, `docs/` and `.claude/` (the rule 7 hook), which sit at the workspace root outside every repo and so
have no git history of their own. The root copies are the ones anybody edits; this is
the copy that survives a lost laptop. CLAUDE.md carries the rule that keeps the two
equal: a session that changes a workspace file refreshes this mirror and commits it
before it ends.

`./workspace-mirror.sh --check` compares the mirror with the root; `--apply` copies every new or changed root file
into it (it never deletes; stage and commit by name afterwards). It skips every root file whose mirror path
`.gitignore` ignores: the bid tabs and client inputs (D-1372) and, since D-1387, every spreadsheet and office file
under `docs/reference/` (xlsx, xls, xlsm, xlsb, ods, docx, doc, pptx, ppt, odt, odp) and, since D-1400, every CSV
there. The skips print as expected "Only in the root" counts per `.gitignore` line, never by file
name. Anything else it prints is a real difference.

## Boot

```bash
docker compose up -d --build
docker compose ps                 # everything healthy?
curl localhost:8000/health        # checks Postgres, Redis and S3, not just itself
```

Migrations run automatically when the api container starts, so a fresh bench is a
working bench.

## Boot without the api

`docker-compose.dev.yml` is the same stack with the api left out, for when you run
uvicorn from PyCharm with a debugger attached.

```bash
docker compose -f docker-compose.dev.yml up -d --build
```

That gives you Postgres, Redis, MinIO, MailHog, the Celery worker and the frontend.
Nothing answers on 8000 until you start the api yourself.

Both files bind the same host ports, so only one can run at a time. Stop the other
first: `docker compose down` before `-f docker-compose.dev.yml up`, and the reverse.

### The PyCharm run configuration

Module `uvicorn`, parameters `main:app --reload --port 8000`, working directory
`intelcost-api`. Everything below goes in the run configuration's environment, or in
`intelcost-api/.env`. These are host addresses, not the container names the compose
file uses, and the ports are the published ones: 5433 and 6380, not 5432 and 6379.

```
ENVIRONMENT=local
DEBUG=true
DATABASE_URL=postgresql+asyncpg://intelcost:intelcost@localhost:5433/intelcost
REDIS_URL=redis://localhost:6380/0
JWT_SECRET=bench-only-secret-not-for-anything-real
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
APP_URL=http://localhost:5173
```

Storage and mail are not on that list; both live in `intelcost-app-fastapi/.env` and nowhere
else. Storage: the api no longer takes an S3 endpoint, so MinIO cannot stand in for S3, and
`S3_REGION`, `S3_BUCKET` and the AWS key pair are the real bucket's. Mail: the `SMTP_*` and
`MAIL_FROM*` values are the SES relay's, so bench mail reaches real inboxes and MailHog
receives nothing. The api, the worker and beat on both compose files read the same file, so
every process shares one bucket and one relay.

`JWT_SECRET` has to match the worker's, or a token the api signs is one the worker
cannot read.

**Run the migrations yourself.** On the full bench the api container runs `alembic
upgrade head` on start. Here nothing does, so a fresh stack has an empty database
until you run it:

```bash
cd ../intelcost-api && alembic upgrade head
```

The worker still runs as a container, bind-mounting `intelcost-api/app`, so your code
changes reach it. A breakpoint inside a task will not hit, and a change to
`pyproject.toml` needs `docker compose -f docker-compose.dev.yml up -d --build worker`.
To debug a task, stop that container and run Celery from PyCharm too:

```bash
docker compose -f docker-compose.dev.yml stop worker
celery -A app.worker.celery_app.celery_app worker --loglevel=info
```

## Seed it

A bench with no data in it is ten minutes of clicking before you reach the thing you
came to test. One command instead:

```bash
docker compose exec -T api sh -lc "cd /srv && python scripts/seed.py"
```

Since F5-S9 the seed goes the way a person does: the PDF is uploaded into the project's
Plans folder through the multipart path, loaded into takeoff through `/drawing/load`, and
prepared by the worker. `--storage-host` dates from MinIO: since D-259 the presigned links are the real
bucket's and reachable from the container, so do not pass it (it would send the parts to that
host instead). `--reset` seeds a fresh timestamped account instead of the seeded one.

Then sign in at http://localhost:5173 with:

| | |
|---|---|
| email | `estimator@bench.intelcost.io` |
| password | `bench-password-1` |
| workspace | Bench Construction |
| project | Riverside Medical Center |
| sheets | 2, page 1 calibrated at 100 ft, page 2 **left unscaled on purpose** |

The seed drives the **real HTTP api**, exactly as the browser does, rather than writing
rows into Postgres. A script that inserts rows can seed a state the api would never
produce, and then the bench lies. Driving the real path also makes the seed its own
smoke test: if signup, upload or render is broken, this fails loudly.

Page 1's scale bar is drawn at a known span and calibrated from it, so `feet_per_norm`
is exactly **200.0000**. A 0.2 x 0.2 normalised square then reads 1,600.00 SF exactly,
which makes a wrong quantity obvious instead of arguable.

Re-running is safe: it signs in rather than failing on the duplicate user, and skips
the upload rather than piling up sheets. `--reset` seeds a fresh timestamped user.

**Keep the seeded account and Bench Construction clean** (the founder, 2026-09-26; the
seeded account's switcher once held 860 fixture workspaces).

- **A smoke check never makes a workspace as estimator@bench.intelcost.io.** It makes
  them as its own throwaway account, `fixtureOwner()` in `browser/lib/bench.mjs`
  (`fx.<script>.<stamp>@bench.intelcost.io`, one per run), through `ownWorkspace` or
  `freshWorkspace` (`lib/f4.mjs`).
- **A smoke check on the canvas measures on a Riverside of its own**
  (`browser/lib/world.mjs`): `riversideWorld()` makes a workspace of the run's own account
  with "Riverside Medical Center", a two-page PDF uploaded into Plans and loaded, both
  pages prepared, page 1 calibrated as the seed does, and the run's own Sara W.
  (`fx.<script>-b.<stamp>@`) seated as an Estimator. It takes about 25 s.
  `lib/drawings.mjs` makes PDFs on the spot; `lib/takeoff.mjs` finds sheet points.
- **Clean up after a session of smoke checks:**
  ```bash
  docker compose exec -T api sh -lc "cd /srv && python drives/bench-workspaces.py purge-fx"
  docker compose exec -T api sh -lc "cd /srv && PYTHONPATH=/srv python drives/bench-tidy.py --tidy"
  ```
  The first deletes every workspace a throwaway account or its seat owns (rows by cascade,
  storage by prefix). The second purges stamped projects and removes stamped seats left in Bench
  Construction **by name only**, never the owner, Riverside, or anything made by hand, in the
  api's process, signed in as no one (D-662; without `--tidy` it lists). It replaced
  `browser/bench-tidy.mjs`, which signed in as the owner.
- **`worker-previews`** (D-43) serves only the `previews` queue: Choose pages'
  thumbnails, one set at a time, `nice -n 19`. The `worker` serves everything else, so a
  Load never waits behind thumbnails. `docker compose up -d worker-previews` starts it.
- `walkthrough-setup.mjs` makes things for the founder's click checks on purpose.
- `docker compose exec -T api sh -lc "cd /srv && python drives/bench-workspaces.py report"`
  lists the seeded account's workspaces by kind.

## The frontend

It comes up with everything else. `docker compose up -d` includes it, and
http://localhost:5173 is the app.

Source is bind-mounted, so an edit under `intelcost-app/src` reaches the container and
Vite reloads. `node_modules` is **not** mounted: it lives in the image, so a host
install built for another platform cannot leak in. Changing `package.json` therefore
needs a rebuild:

```bash
docker compose up -d --build app
```

**So does changing any config file outside `src/`**: `tailwind.config.ts`,
`vite.config.ts`, `eslint.config.js`, the `tsconfig*.json` files. They are copied into
the image, not mounted, so an edit to them reaches neither the dev server nor
`npm run build` in the container until the image is rebuilt. It fails silently. A new
Tailwind colour produces no CSS and the class simply does nothing, which is how F4-S3's
status colours first rendered as plain text (2026-09-25). After a config change, rebuild
before driving anything.

Renaming or deleting a file under `src/` can leave the running Vite server resolving
the old path, and the app white-screens. `docker compose restart app` clears it.

**The worker restarts itself on a code change (D-30).** Celery keeps whatever it
imported at start, so for weeks the bench worker ran pre-F3 code and every drawing render
failed quietly in its log (found 2026-09-25, F4-S13). It now runs under `watchfiles`,
which restarts it a few seconds after any `.py` change under `intelcost-app-fastapi/app`,
as `--reload` does for the api. `docker compose logs worker` shows `1 change detected`
and then `ready`. A stack started before this needs one `docker compose up -d worker` to
pick up the new command.

**It is checked automatically.** `GET /health/code` (served only when `ENVIRONMENT` is
`local`) compares the fingerprint of the code on disk with what the api and the worker
started with. `run` in `browser/lib/bench.mjs` asks it before a script's first step and
runs nothing if either is behind, waiting up to 45 s for a restart already under way.
`browser/bench-code.mjs` asks the same question on its own.

## The marketing site

It comes up with everything else too: http://localhost:3000 is `intelcost-market-next`
under `next dev`, the address the app's `VITE_MARKETING_URL` already links to. Its
CTAs point at the bench app on :5173, and it is `noindex` because its site URL is not
intelcost.io. It restarts on its own if it falls over.

The whole repo is mounted, so an edit or a `git pull` there shows on the next browser
refresh. The dev server polls for changes (`DEV_WATCH_POLL`, as the app's does), because
the bind mount delivers no filesystem events. `node_modules` and `.next` live in
container volumes, not the Windows folder, so a host install or a host `npm run build`
never touches the running site.

**After a package change** (a pull or an edit that changes `package-lock.json`), restart
it. On start it compares the lockfile with what it last installed and runs `npm ci` only
when they differ, which takes about a minute (`docker compose logs -f marketing` shows
`installing` and then `Ready`):

```bash
docker compose restart marketing
```

There is no image to rebuild. If the install itself goes bad, drop its volumes and start
fresh:

```bash
docker compose rm -sf marketing
docker volume rm intelcost-bench_marketing-node-modules intelcost-bench_marketing-next
docker compose up -d marketing
```

Only one dev server can own port 3000. Stop a host `npm run dev` in
`intelcost-market-next` before `docker compose up`, or the container cannot bind it.

## After each block (D-68)

1. **The gates.** Through `./gate-commit.sh app|api` (below, D-1367): the app's lint, typecheck and build; the
   api's ruff check, ruff format --check, mypy and one alembic head.
2. **The shared quantity table**, `QT_OWNER=D-NNNN ./quantity-table.sh`: hard rule 2's purity check on
   `lib/takeoff`, then every row of `browser/lib/quantity-cases.mjs` through the api's engine
   and the browser's, equal to 1e-9 and to the answers worked by hand. About 30 s.
3. **One throwaway smoke check.** A Playwright script written for the block in `browser/`
   (so the `browser` service can see it), built on `browser/lib/`: sign in, open the
   changed screen, drive the new behaviour, confirm it works. Run it with
   `docker compose --profile browser run --rm browser node scripts/<name>.mjs`, then delete
   it and its screenshots. It is never committed. If it fails, fix the cause first.

Waits are on page state, never a clock: `enterWorkspace`, `shellSettled`, `pageSettled`
and `sheetPoint` (a point on the sheet checked to be in the window). `quietFor` only to
prove something does not happen.

## Locks, the quantity table, gate-commit and gate-push (D-1367, D-1373, D-1381)

The tools refuse what the rules used to only state (the founder's D-1365).

**Locks.** `./lock.sh acquire|release <lock> <owner> [wait-s]`, `./lock.sh status`, `./lock.sh clear-stale [<lock>]`.
Locks heavy, app, api, mcp (taken in that order); owner a D-number. They live in `E:\Intelcost\.locks\` (outside every
repo and the mirror; `INTELCOST_LOCKS` overrides it) with their log, `locks.log`.

**The quantity table holds heavy and app itself** for its whole run, and drops them on exit (an EXIT trap; an
interrupt or a failure exits through it). `QT_OWNER=D-NNNN` names the owner (default `qt-<pid>`); a lock that owner
already holds is adopted and left held. A lock someone else holds is waited on (`QT_LOCK_WAIT`, default 3600 s). While
it runs, each lock folder carries its process marks (`qt.pid`, `qt.winpid`, `qt.since`), and the founder gate hook
(`.claude/hooks/founder-gate.sh`) refuses every app or api save, bench migration, git checkout/pull/stash/merge in those
repos and docker exec/cp/run into or of an app or api container, whatever the quiet stamp says. A QT killed outright
(no trap) leaves marks whose process is gone: `status` shows them STALE, and `clear-stale` or the next `acquire`
removes them. Nothing kills a process. The QT also reads its own output: a FAIL line turns exit 0 into exit 1. A run
that exits 0 writes a pass stamp `E:\Intelcost\.private\gate-pass\qt-<key>`, the key being `./qt-key.sh --worktree`
(the QT's inputs: `quantity-table.sh`, `browser/quantity-table.mjs`, `browser/lib/`, `drives/`).

**Commits in the app and api go through `./gate-commit.sh`:**

```bash
./gate-commit.sh app --owner D-NNNN -m "D-NNNN (app): ..." -m "Co-Authored-By: ..."
./gate-commit.sh api --owner D-NNNN -F message.txt
./gate-commit.sh app --owner D-NNNN --dry-run      # the gates and the stamp, no commit
```

Stage by name first. It refuses a branch other than `umer-dev`, unstaged changes to tracked files, untracked files
that are not ignored, an empty index (but for `--dry-run`) and a running QT; holds heavy; runs the app's
`npm run lint`, `npm run typecheck`, `npm run build` on the host, or the api's `ruff check .`, `ruff format --check .`,
`mypy app`, `alembic heads` (exactly one) in the api container after its own `founder-active.sh` quiet (poetry on the
host when present), each exit code read; the first non-zero stops it. All 0: the pass stamp
`.private\gate-pass\<app|api>-<git write-tree>`, then the commit.

**Stamps carry the gates hash (D-1400).** Every app, api, infra and market stamp has a second line
`gates <hash>`, the hash of `gate-commit.sh`, `gate-push.sh` and `qt-key.sh` on disk (`./qt-key.sh --gates`). The hook
and `gate-push.sh` count a stamp only when that line equals the current hash: a change to any of the three voids the
older stamps, and the next commit or push runs the gates again. A QT stamp is keyed by name to the QT inputs, which
hold the three scripts already.

The hook refuses a plain `git commit` in the app or api repo unless such a stamp (at most 24 h old) exists for exactly
the staged tree, and refuses `-a`, `-i`, `-o` and a pathspec there. An infra commit that stages a QT input needs the QT
pass stamp for exactly the staged files (`./qt-key.sh --index`); other infra commits are not gated.

**App source goes in only through `./app-apply.sh` (D-1507).** One file or many, every change to the app's source
(`src/`, `public/`, `index.html`, `package.json`, the vite, tailwind and postcss configs, `tsconfig*.json`) is prepared
in a stage folder outside the app, at app-relative paths (`<stage>/src/lib/x.ts`; a `.remove` file lists deletions),
checked in a scratch copy, then copied in one step, so the founder's dev server never serves an app that does not
compile between two saves (D-1484, broken again on 2026-12-18 05:34:53–05:35:07 UTC):

```bash
./app-apply.sh check <stage>   # the app's working tree copied to a scratch folder (node_modules linked, tsc build info
                               # kept in the copy), the stage laid over it, tsc -b --noEmit and eslint on the staged
                               # files; both 0: a pass keyed to these staged files over the app as it is. Writes nothing
                               # into the app. About 4 minutes (the whole app's typecheck).
INTELCOST_GUARD_LIST="E:/Intelcost/.private/guard-list.json" ./founder-active.sh
./app-apply.sh apply <stage>   # with a pass at most 30 min old for exactly this stage over exactly the app as it is
                               # now: every staged file copied in at once, the .remove paths deleted, the UTC time printed
```

The founder-gate hook refuses an editor save (Edit, Write, MultiEdit, NotebookEdit) of app source and a shell write
into it, whatever the quiet stamp or the founder's override grant says, and gates `app-apply.sh apply` as a save (a fresh
quiet or the grant, no QT on the app lock). An app change made since the check (a pull, another session) voids the pass:
check again.

**Api source goes in only through `./api-apply.sh` (D-1521).** The same for the api's `app/`, `main.py` and `alembic/`
(`<stage>/app/core/x.py`; a `.remove` file lists deletions), so the bench api and its workers never reload onto a
half-saved change:

```bash
./api-apply.sh check <stage>   # the api's working tree and mypy cache copied to a scratch folder, the stage laid over
                               # it, streamed into a throwaway bench api container (--rm, --network none): ruff check,
                               # ruff format --check, mypy app, alembic heads (one), and import main, the Celery app and
                               # its include list with the bench api's environment. Takes its own founder-active quiet
                               # (a run of a bench image). About 2.5 minutes. Writes nothing into the api.
INTELCOST_GUARD_LIST="E:/Intelcost/.private/guard-list.json" ./founder-active.sh
./api-apply.sh apply <stage>   # with a pass at most 30 min old for exactly this stage over exactly the api as it is
                               # now: copied in at once, then it waits for GET /docs 200 (up to 120 s) and prints when
```

The hook refuses an editor save of api source and a shell write into it, whatever the quiet stamp or the grant says,
and gates `api-apply.sh apply` as a save. Migration before code still holds: apply and run the migration file first.

**Pushes of the app and api go through `./gate-push.sh` (D-1373):**

```bash
./gate-push.sh app --owner D-NNNN [--dry-run]
./gate-push.sh api --owner D-NNNN [--dry-run]
./gate-commit.sh app|api --owner D-NNNN --verify-head   # the gates on a clean HEAD and its stamp, no commit, no push
```

A merge, cherry-pick, revert or rebase makes commits no gate read, so the push is where the gates are required. The
hook refuses any `git push` in the app or api repo except `git push [--dry-run|-n|-v|-q|--porcelain] origin umer-dev`,
and that one only when a gate pass stamp (at most 24 h old) exists for the tree of the local `umer-dev`.
`gate-push.sh` refuses a branch other than `umer-dev`, anything staged, unstaged or untracked, a merge, rebase,
cherry-pick, revert or am in progress, and a running QT; uses a fresh stamp for HEAD's tree if one exists (a
`gate-commit.sh` commit leaves one), else runs `gate-commit.sh --verify-head`; then pushes `origin umer-dev`. Never a
force; a non fast-forward is refused by git (merge, then run it again).

**Infra and the marketing site push the same way (D-1381):**

```bash
./gate-push.sh infra  --owner D-NNNN [--dry-run]   # this repo; the workspace mirror is in it
./gate-push.sh market --owner D-NNNN [--dry-run]   # intelcost-market-next
./gate-commit.sh infra|market --owner D-NNNN --verify-head   # their gates on a clean HEAD, no commit (their commits stay plain git commit)
```

The hook's push rule covers all four repos (stamps `infra-<tree>`, `market-<tree>`). The infra gate: `bash -n` of
every tracked `*.sh`; `node --check` of every tracked `*.js`, `*.mjs`, `*.cjs` (about 80 s); a Python syntax check
of every tracked `*.py` in a throwaway `python:3.14-slim` container (`--pull never`, `--network none`, read-only
mount; python is not on the host); the names scan (paths and text files, substring, any case, against
`.private/client-denylist.txt` and `.private/book-denylist.txt`; office files unpacked; counts only, the file list in
`.private/gate-scan-infra.txt`; since D-1387 every hit refuses, already-pushed ones too, and so does any office file
tracked under `workspace/docs/reference/`); no `.private/`, `.locks/`, private list, stamp or `.env` (other than
`*.example`) tracked; and, when the range `origin/umer-dev..HEAD` touches a QT input, a QT pass for HEAD's files
(`qt-<./qt-key.sh --index>`). It does not start a QT: run `QT_OWNER=D-NNNN ./quantity-table.sh` and push again. The
marketing gate (D-1388): the same names scan (list in `.private/gate-scan-market.txt`), then `npm run lint`,
`npm run build`, never prettier. The book-list scan reads a `package-lock.json` with its `"integrity"` hash values
blanked (a random base64 hash can hold any three letters); the client-list scan reads it raw. The bench's
`marketing` service runs `next dev` with `.next` and `node_modules` in container volumes, so a host build reloads
nothing it serves.

**The legacy repo is never pushed (D-1388).** The hook refuses every `git push` in `intelcost/` (any form,
`--dry-run` included); legacy is fetch and pull only.

**Enforcement files count as QT inputs (D-1373).** `lock.sh`, `gate-commit.sh`, `gate-push.sh`, `qt-key.sh` and the
hook mirror `workspace/.claude/hooks/` are in the QT key. `./qt-key.sh --worktree` reads the LIVE hooks in
`E:\Intelcost\.claude\hooks\` under their mirror paths, so an infra commit staging any of these needs a QT that passed
with exactly these files, the live hooks equal to the staged mirror. A hook change is copied to the mirror and staged
with the QT pass, and its report records a deliberate attempt the change refuses.

## The fixture suite, archived

The fixture suite (81 standing fixtures, `regress.sh` with its quick and full tiers, and
their drives) was archived by D-68 at tag `fixtures-archive-2026-09-28`, in this repo and
in `intelcost-app-fastapi` and `intelcost-app-react`. **A full run restored from the tag is
required before any deploy to testers or promotion to `main`.**

**Run it with `./fx-suite.sh`, never by checking the tag out here (D-611).** A checkout over
`browser/` would replace today's guarded helpers with the tag's unguarded ones. And the suite
loads drawings while the bench's storage is the real bucket (D-259), and its serial group stops
and restarts the bench's own services. `fx-suite.sh` runs it on the **fx stack** (the `fx`
profile):
- **Its own services:** `api-fx` on 8020, `api-fx-b` on 8030, `worker-fx`, `app-fx` on 5176,
  `app-fx-b` on 5177 and `browser-fx`.
- **Its own data:** the database `intelcost_fx`, Redis database 1 and MinIO's bucket
  `intelcost-fx`.
- **Its own mail:** MailHog only, and no AI keys.

```bash
./fx-suite.sh setup     # restore the tag into ./fx-suite (git-ignored), lay ./fx-suite-updates over it, retarget it, start the fx services
./fx-suite.sh release   # THE run before testers or main (D-814): every fixture in the mode it needs, failures again alone, one summary
./fx-suite.sh prod      # built apps in place of the dev servers (faster, steadier under load)
./fx-suite.sh dev       # the dev servers back (fixtures that import the app's own modules or drive /dev/ui need them)
./fx-suite.sh run full  # check the isolation (fails closed), warm both apps, run the tag's standing list in the current mode
./fx-suite.sh refresh   # after editing an updated fixture: lay today's helpers and ./fx-suite-updates again
./fx-suite.sh stop      # stop the fx services
```

**One release run (D-814).** Neither the built apps nor the dev servers run the whole list: seven fixtures (f3-s1,
f3-s13, f4-s2, f5-s3, f6-s4, f7-a, r1-raster-text) import the app's own modules, drive `/dev/ui` or its dev override, and
the timing fixtures (f5-s11) need the built apps. `./fx-suite.sh release` runs every fixture (the tag's and every one
written since, 153) on the built apps 3 at a time, then the seven on the dev servers, then each failure alone in its own
mode, and writes one summary: passed alone is timing, failed alone is looked at. A new fixture that imports from `/src`
or drives `/dev/ui` goes to the dev servers by itself.

**No file watcher in a release (Q122, Q142, D-967, D-1011).** `release` exports `FX_WATCH=0` and makes `api-fx`,
`api-fx-b` and the fx workers again with it: each `exec`s its uvicorn or celery directly, with no `watchfiles`
around it (whose own "Cannot allocate memory" killed api-fx twice on 2026-11-03). They watch again when the run is
over. **The Docker VM's inotify limits (Q144, D-1012):** `fs.inotify.max_user_watches` 1,048,576,
`max_user_instances` 8,192, `max_queued_events` 16,384 (Docker Desktop's WSL 2 VM, kernel 6.18, read 2026-11-05 from a
container's `/proc/sys/fs/inotify`). They are not what runs out: the api's watcher held no inotify descriptor at all
(it walks the bind-mounted tree), and a full limit is ENOSPC, not ENOMEM. They were left as they are; raising them is
a `.wslconfig` `kernelCommandLine` (`sysctl.fs.inotify.max_user_watches=...`) and a restart of Docker Desktop.

**The health watch (D-1320, Q19).** Every `run` and `release` starts `fx-health-watch.sh`. It first checks that the
bench's api, app, worker, worker-pages and beat are running and that api/docs gives 200; if one is down, nothing is run.
After that it checks every 12 s, for as long as the run's own pid lives:
- **A bench service that is not running** (exited, restarting, removed or recreated) stops the run at once:
  - it prints a loud `ALERT` block naming the service, its exit code, its exit time and the error from its log;
  - it writes `fx-suite/.regress/ALERT-<UTC>.txt` (its state and its last 40 log lines), for a caller to watch for;
  - it sends TERM to the run, its fixture driver and the fixtures, and stops each running `browser-fx` container;
  - `fx-suite.sh` then exits 3.
- **api/docs not giving 200** counts the same, but only after 120 s (`FX_WATCH_API_GRACE`): a source save reloads the
  api for 40–50 s.
- **It never restarts anything.** Restarting a bench service is the main session's call, after founder-active.
- **It ends with the run.** Its pid is in `fx-suite/.regress/.health-watch.pid`; the exit trap kills it, and it also
  stops itself once the run's pid is gone.
- **Test only:** `FX_WATCH_CONTAINERS="<name>"` watches a throwaway container in place of the bench services.

**Long fixtures run with fx-b stopped (D-1320).** In a named `run` (a release's runs included), the fixtures in
`LONG_FIXTURES` that don't use window B run last, after the others:
- the list: **m6-position** (1,338–1,606 s) and **f5-big** (501 s, a 520 MB PDF in the api);
- fx-b stopped for them: `api-fx-b`, `app-fx-b` and `app-fx-b-prod`, whichever runs (`stop`, then `start` of the same
  containers after);
- regress.sh is run with `FX_B_OFF=1`, so it neither starts the fx-b pair nor waits for 8030;
- a fixture that uses window B keeps fx-b up (any f8-*, or a fixture naming 5177, 8030 or `APP_B`).

`run full` and `run quick` are regress.sh's own lists and run as before.

**No file watcher on the fx stack (D-1320).** The watcher (watchfiles) is what ran out of memory, so the fx apis and
workers run without it: `FX_WATCH=0` is the compose default for every fx service, and a release no longer turns it back
on at the end. An api save therefore leaves them on older code. Each `run` asks api-fx's `/health/code` first. If the
code on disk is newer, it restarts api-fx, api-fx-b, the fx workers and beat-fx (the same containers, fx only, under the
heavy lock the run holds) and waits until the code is current; then bench-code passes. `FX_WATCH=1` brings the watcher
back by hand. **Not yet proved on a stale case:** the founder accepted it without one (2026-11-18). The first run after
a real api save proves it: look for "fx code: … restarting" and then "fx code: current again" in the run's output.

**The throwaway purges delete files first (D-1320, option B).** `drives/purge-bench-accounts.py` and
`bench-workspaces.py` (`purge-fx`, `purge-owner`, `purge-fixture-made`) delete a workspace's bucket files before its
rows. If any prefix fails (the bucket's name not resolving, say), that account's or workspace's rows are KEPT. The
result line says which prefix failed and why, and the next run retries it. Before, the rows went first, and a failed
file delete left objects that nothing named (D-1308's throwaway: 129 objects). `PURGE_FAIL_STORAGE=<workspace uuid>`
(test only) makes that workspace's first prefix fail.

**The runnable suite is tracked too (D-1057):** `fx-suite/` as the 2026-11-07 release ran it (the tag, the updates
and the retargeting laid over it), without its run output (`.regress/`), screenshots, `node_modules/`, the sheet key
(real drawings) or any PDF. A fixture edited there is copied into `fx-suite-updates/` as well, or `setup`/`refresh`
lays the older copy back over it. **Paused (D-1057):** no `fx-suite.sh` run on this laptop until the founder says so;
the suite moves to the test laptop.

**Fixtures updated since the tag** live in `fx-suite-updates/` (tracked), as whole files over the
tag's own, retargeted with it. They are the ones covering what F29 touched, updated to today's
screens on the founder's word (D-614): f6-a to f6-e. Every other fixture is still the tag's.
Retargeting also swaps ports written as numbers (D-614); before that, a few helpers' requests went
to the bench's own api, which refused every one.

**Canvas or zoom changed? Run `m6-position`** (D-689): `./fx-suite.sh run named m6-position`, about
15 minutes. It generates four test sheets (landscape, portrait, landscape turned by /Rotate 90, landscape
through an offset CropBox; `lib/position-sheets.mjs`), measures every reference cross from the screen's
pixels at every zoom step from Fit to 30× with markup past the page's edge, and draws the same line and
count at Fit and at the deepest zoom. Run it after any change to `SheetCanvas.tsx`, `lib/takeoff/pdf/`,
`lib/takeoff/rotation.ts`, `useViewport.ts` or the page worker's sizes.

**Skipped and named on every run** (`fx-suite-patch.mjs`, `SKIPPED`): the fixtures that stop,
restart or recreate a shared service (f8-s2, f8-s3, f8-s5, f8-s8, f8-s12, f5-s2, f4-s27), f5-s9
(today's `seed.py --reset` with a flag it no longer takes), and d27-uploads (it needs beat).
`bench-tidy` and the seeded-account snapshot are left out: they sign in as the founder's account.

The features changed since the tag, which that run must cover and whose fixtures may need
updating first, are listed in the workspace's `docs/tasks/SINCE_ARCHIVE.md`.

`browser/load-probe.mjs` measures the api as a tab meets it (a request, a socket's ready,
an event's delivery), 30 samples. Idle: 19, 35 and 45 ms at the 90th percentile.

Running it on the host instead still works and is faster to iterate on:

```bash
cd ../intelcost-app && npm run dev     # also http://localhost:5173
```

Only one of the two can hold the port, and the dev server is `strictPort`, so stop the
container first: `docker compose stop app`.

## What runs

| Service | Port | Stands in for | Console |
|---|---|---|---|
| `postgres` | 5433 | The managed database | `psql -h localhost -p 5433 -U intelcost` |
| `redis` | 6380 | The managed broker | `redis-cli -p 6380` |
| `minio` | 9000, 9001 | Nothing since D-259: storage is the real bench bucket (`umer-local-intelcost1`); MinIO still starts | http://localhost:9001 (minioadmin / minioadmin) |
| `mailhog` | 1025, 8025 | The mail provider | http://localhost:8025 |
| `api` | 8000 | Itself | http://localhost:8000/docs |
| `worker` | | Itself | `docker compose logs -f worker` |
| `beat` | | The production scheduler | `docker compose logs -f beat` |
| `app` | 5173 | Itself | http://localhost:5173 |
| `marketing` | 3000 | The marketing site, `next dev` | http://localhost:3000 |
| `api-b` | 8010 | A second api process (F8, `realtime` profile) | http://localhost:8010/docs |
| `app-b` | 5174 | A second window, talking to `api-b` (`realtime` profile) | http://localhost:5174 |
| `app-prod` | 5175 | The built app behind nginx, as production serves it (`prod` profile, D-49) | http://localhost:5175 |

**The production build.** `app` is Vite's dev server, which serves every module on
demand. No customer ever gets that, and it made a cold sheet open about four times slower
than it is. The `prod` profile serves `npm run build` behind nginx. Hashed assets are
cached for good and `index.html` never; gzip is on; pdf.js's `.mjs` worker is served as
JavaScript. Timings are reported there:

```bash
docker compose --profile prod build app-prod
docker compose --profile prod up -d --no-deps app-prod    # --no-deps: leave the api be
FX_APP=http://localhost:5175 docker compose --profile browser run --rm browser node scripts/<smoke>.mjs
```

It is a snapshot of the source at build time, so rebuild it after an app change.
`up --build` without `--no-deps` also rebuilds and recreates the api, dropping every
socket an open tab holds. Stopped since D-68; start it when a timing is wanted.

**Two windows, two api processes.** `docker compose --profile realtime up -d` adds
`api-b` and `app-b`. Open http://localhost:5173 in one browser window and
http://localhost:5174 in another: different origins, so each keeps its own sign-in, and
every live update between them has crossed Redis from one api process to the other. The
second estimator for this, by hand, is `window-b@bench.intelcost.io` ("Sara Williams",
password `bench-password-1`), an estimator in Bench Construction. It is not in the seed.
On a fresh bench, invite it from Bench Construction's Settings > Members before signing in
as it. The profile is stopped since D-68; start it for a two-window check.

`beat` only enqueues. At 03:00 UTC it queues `purge_trashed_projects` (F4-S27) and the
worker runs it. To run the purge now, without waiting for the night:

```bash
docker compose exec worker celery -A app.worker.celery_app.celery_app call \
  app.worker.tasks.maintenance.purge_trashed_projects                       # for real
docker compose exec worker celery -A app.worker.celery_app.celery_app call \
  app.worker.tasks.maintenance.purge_trashed_projects --kwargs '{"dry_run": true}'
```

Every project it deletes, or would delete, gets a row in `trash_purge_log`.

Postgres is on 5433 and Redis on 6380 so the bench never fights a local install.

## Reset

```bash
docker compose down -v
```

Data is deliberately **not** persisted. A named volume would hide the migration bugs
a customer meets on a fresh install, so getting back to clean is the normal move
rather than a last resort.

## Watching it work

```bash
docker compose logs -f api
docker compose logs -f worker      # rendering, tiling, purge
```

Uploads land in the real bench bucket (D-259), keyed `<area>/{workspace}/{project}/…`
(`project-file/…` for uploads, `takeoff/{workspace}/{project}/{sheet}/v{n}/` for the worker's
output). `python drives/bench-workspaces.py list-storage <uuids>` counts what is left under a
workspace's prefixes, read only; `purge-fx` prints the uuids it purged for it.

## The acceptance rule

No row on the board is done because a build went green. It is done when the path runs
here: sign up, create a workspace, upload a drawing set, calibrate a sheet, draw a
measurement, reload, and see the quantity survive.

A stub that returns success is a bug, not proof.

## The Stripe fake (F16, D-278)

`stripe-fake` (`fakes/stripe/server.py`, port 12111) stands in for Stripe and is on by
default; the api reaches it through `STRIPE_API_BASE`. It answers the three calls the api makes
(customer, Checkout session, subscription) and sends signed events to `/api/stripe/webhook`.
A person pays on its hosted page (Checkout's URL, then Pay). A script drives it:

    curl -s localhost:12111/_fake/sessions/<cs_id>                       # the session as created
    curl -s -X POST localhost:12111/_fake/sessions/<cs_id>/complete      # pay it
    curl -s -X POST localhost:12111/_fake/subscriptions/<sub_id>/renew     # next period, invoice.paid
    curl -s -X POST localhost:12111/_fake/subscriptions/<sub_id>/payment_failed
    curl -s -X POST localhost:12111/_fake/subscriptions/<sub_id>/cancel  # at period end
    curl -s -X POST localhost:12111/_fake/subscriptions/<sub_id>/delete  # Stripe ends it
    curl -s -X POST "localhost:12111/_fake/events/<evt_id>/resend?signature=bad"

Manage billing opens its portal page (`/portal/<bps_id>`): seats, cancel at period end and plan
switch, each sent to the api as `customer.subscription.updated` (F16 Block C).

State is in memory; a restart forgets it. For real Stripe, unset `STRIPE_API_BASE` and set the
key, the webhook secret and the eight price ids in the api's environment (D-278 2).

## Commits without the disk flush, bench only (D-699)

The bench's two databases, `intelcost` and `intelcost_fx`, run with `synchronous_commit = off`: a commit returns
without waiting for the write-ahead log to reach the disk. Docker Desktop's virtual disk takes about 0.54 s per 8 kB
flush, so every save waited 0.4–1.9 s on it (f6-a step 8, D-687). With it off, a crash of the bench's Postgres can
lose the last fraction of a second of commits; the database itself stays consistent. Bench data is throwaway.

It is a setting on each database, not in any config file, so nothing a staging or production stack reads carries
it. **Never set it on staging or production** (Q3, D-696); the same path is measured there with it on
(`docs/tasks/staging_commit_PLAN.md` in the workspace).

A bench rebuilt from scratch needs it again (`fx-suite.sh setup` sets it on `intelcost_fx` when it makes it):

```bash
docker compose exec -T postgres psql -U intelcost -d postgres -c "ALTER DATABASE intelcost SET synchronous_commit = off"
docker compose restart api worker worker-pages worker-previews   # pooled connections read it on connect
```

Check: `docker compose exec -T postgres psql -U intelcost -d intelcost -Atc "show synchronous_commit"` reads `off`.

## The mail guard (D-279)

Smoke checks never send real email. The api, worker and beat run with `MAIL_GUARD=true`: mail
goes through the SES relay only to `MAIL_ALLOWLIST` (the founder's address by default) and is
captured in MailHog otherwise, links intact. Read captured mail at http://localhost:8025, or
`GET localhost:8025/api/v2/search?kind=to&query=<address>` (what `browser/lib/bench.mjs` reads
invitation and confirmation links from). The worker logs each one as
`mail captured (guard): <subject> [<template>] to <address>`; a real send logs `mail sent`.

## Deploying the api without downtime (D-842)

`deploy/` is what a deploy runs, and the only thing it runs: `compose.yml` (two api colours, blue and green, the
workers split as the bench's, and Caddy), `Caddyfile`, `rollout.sh`, and `.env.example` for the box's own `deploy/.env` (git-ignored). A
deploy is a `git pull` of this repo and the api's, then:

```bash
./deploy/rollout.sh                 # build the api image from ../intelcost-app-fastapi and roll it out
API_IMAGE=<registry>/intelcost-api:<tag> ./deploy/rollout.sh --pull     # or a built image
./deploy/rollout.sh --status        # the live colour, and each colour's health
```

**What rollout.sh does, each step waiting on the one before:**

1. Builds (or pulls) the api image.
2. Runs `alembic upgrade head` once, in a one-off container of the new image, while the old colour still serves.
   **A migration must therefore suit the old code too:** add a column first and use it; remove the old one in a
   later deploy.
3. Starts the idle colour on the new image and waits until Docker reports it healthy: its own `/health` answers
   `"status": "ok"`, which needs the database, Redis and the bucket. Not healthy within 180 s: it is stopped, the live
   colour was never touched, and the deploy fails with the new colour's last log lines.
4. Points Caddy at the new colour (`upstream.caddy`, one line, git-ignored) and runs `caddy reload`, which is
   graceful: a request in flight finishes where it started, new ones go to the new colour.
5. Leaves the old colour 15 s to finish what it had (`DRAIN_SECONDS`), then stops it. uvicorn stops on SIGTERM
   gracefully and closes WebSockets with 1012; the app reconnects at once, to the new colour.
6. Restarts the workers on the new image (general, pages, and Choose pages' thumbnails on their own, niced, D-849). Celery's warm shutdown finishes a task in hand; queued tasks wait in Redis.

A first deploy on an empty box starts blue and Caddy. Postgres and Redis are never restarted by a deploy.

**The bench's check:** `./deploy/bench-check.sh` runs the same stack as its own compose project
(`intelcost-deploytest`, plain HTTP on localhost:8091, the bench's Postgres and Redis database 3), sends a request
through Caddy every 50 ms to `/health` (the database, Redis and the bucket; a public route meets its own rate
limit), rolls the api out twice under that
load and counts every answer that is not a 200. Then it takes the project down.

## Commits need the client-name block list (D-1279 Q25)

`.githooks/client-names.sh` (pre-commit and commit-msg, as in the app and api repos; `git config core.hooksPath
.githooks`) refuses every commit unless the user environment variable `INTELCOST_DENYLIST` names the block list, one
name a line, kept outside git at the workspace's `.private/client-denylist.txt` (here
`E:\Intelcost\.private\client-denylist.txt`). **Abdullah needs that file sent separately, like the keys,** and the
variable set, or his commits here will be refused.

## Known gaps

- **The marketing site runs in dev mode only.** The `marketing` service is `next dev`.
  Its production image (`intelcost-market-next/Dockerfile`, `next build` behind the
  standalone server) is not on the bench.
- **The app image is dev only.** Its Dockerfile builds one stage, `dev`, running the
  Vite dev server. Production packaging is F11's work and is deliberately not
  pretended at here.
- **The api container runs on 8000**, while the notes in `../intelcost-api/STATUS.md`
  describe a run on 8001 (uvicorn straight from the venv, against these same backing
  services). Both are valid; the frontend's `VITE_API_URL` decides which one it talks to.
