# F58 Phase 3: AI Workflows and Runs

**Status:** in progress since 2026-12-31, on the founder's word after the Phase 2 push ("start Phase 3 per plan §10, one
report per piece"). Built in five pieces, in the plan's order, each with its gates, the quantity table, a smoke and a
report; committed locally on `umer-dev`, pushed only on his "push". Pieces 1 to 4 pushed 2027-01-01 00:07–00:15 UTC;
piece 5 built the same night (D-1582), committed, awaiting his push. **Decision:** D-1578 (the pieces, the data model
made exact, scopes and rights, versions, defaults, the run mechanics). **Plan:**
[MCP_AI_APPS_PLAN.md](MCP_AI_APPS_PLAN.md) §10 (labels D-1547, button D-1546, files D-1548, runs D-1554), §11 safety.
**Owed from before:** the founder's hand test of api `82b6165` precedes any staging promotion that includes it.

## The pieces

| # | Side | What | Contract |
|---|---|---|---|
| 1 | api | Migration `d1578a9c4e21`: `agent_workflow_folder`, `agent_workflow`, `agent_workflow_version`, `agent_run` (schema only, new tables only). The eight IntelCost workflow files under `app/features/agent/workflows/<folder>/<slug>.md` (D-1548), read by `agent/workflows.py`; the contract gate refuses one that names a missing tool. Tools `list_workflows` and `get_workflow`; `get_guide` topic `workflows`. The panel's workflow routes: the tree, create, read, update, delete, versions, restore, duplicate, folders | 1.4.0, 30 tools |
| 2 | api | Runs: `agent/runs.py` (queue with the defaults resolved per project, claim with a 15-minute lease, update, expiry, cancel, retry, remove, list), tools `get_runs`, `claim_run`, `update_run`, a `run` input on `propose_estimate_changes` and `propose_assembly` so a run's sets carry `run_uuid`; the run routes; `agent.run.changed`; the beat task `expire_agent_runs`; a decision on a run's last pending set finishes the run | 1.5.0, 33 tools |
| 3 | app | The toolbar button "AI Workflows" (D-1546; the one exception to D-1425), the panel (`FloatingPanel`, `Tabs` with counts), the Workflows tab: the shared tree (`components/ui/tree.tsx`), the three groups, search, "+" Folder and Workflow, the row menu (Edit, Duplicate to workspace, Duplicate to mine, Move, Delete, History), the editor (Name, Instructions, Defaults, What to return), versions with Restore; Settings › AI agents' "Set up AI Workflows" | none |
| 4 | api, app | **Re-planned by the founder on 2026-12-31 (D-1579; plan §10.1, §10.3 to §10.5, §10.8).** Api: migration (`use_when` on workflows and versions, `question` and `position` on runs), `start_run` (chat-first), `update_run` with `waiting_for_you` and a `question`, `get_runs` and `claim_run` with the top-to-bottom order, `use_when` in `list_workflows` and `get_workflow`, the 50,000 limit, the guide reworded, `POST …/run/order`, `GET …/run/{run}/effect`, `run` on a change set's read; the QT drive's run rows. App: the Runs tab (the "Start in your AI app" card with Open Claude, Open ChatGPT and Copy phrase; rows with status, elapsed time, progress, the question, "N changes, +$X" and Review; Move up, Move down, Cancel, Retry, Remove; All, Waiting for you, Done; the first-use strip), "Add to AI runs" from ticked workflows with the scope dialog, "Ask AI" on right-click in Takeoff and Estimating, "Copy prompt", "Use this when" in the editor, the header's Connected state, the status line's reminder | 1.6.1 (1.6.0, then the wording patch), 34 tools |
| 5 | api, app | The MCP prompts from the workflow files (`prompts/list`, `prompts/get`), `get_guide` wording for runs, the Claude skill zip built by the api (never committed, D-1259) and "Download for Claude" in the panel. **Built 2026-12-31 (D-1582; the record below).** | 1.8.0: the prompts capability, the 9 prompts held in the contract; tools unchanged (34) |

## Records

(Each piece's record is appended here as it lands: what was built, the gates, the quantity table's line, the smoke with
its setup, the commits, the reload windows in UTC, the MCP impact line.)

**Piece 1, AI Workflows on the api (D-1578 1 to 5 and 7; plan §10.4, §10.7), built 2026-12-31.**
- **Migration `d1578a9c4e21`** (down_revision `d1573c4a9f10`; schema only, new tables only): `agent_workflow_folder` (10
  columns), `agent_workflow` (17), `agent_workflow_version` (13), `agent_run` (26), their indexes as the ORM names them
  (`ix_<table>_uuid`, `ix_<table>_workspace_id`, `ix_agent_workflow_folder_scope`, `ix_agent_workflow_scope`,
  `ix_agent_workflow_folder_id`, `uq_agent_workflow_version`, `ix_agent_run_project_status`,
  `ix_agent_run_queued_by_status`). Applied alone first: `api-apply.sh check` 12:30 UTC (ruff, format, mypy, one head
  `d1578a9c4e21`, imports, contract 28 at 1.3.0, all 0), `apply` 12:32:23 UTC (no reload: `alembic/` is not a watched
  path; the api answered 200 at 12:32:29); run on the bench 12:33:05 to 12:33:33 UTC (`d1573c4a9f10 -> d1578a9c4e21`);
  founder digest `575fb1ea471f2be8` (18 projects) before (12:32:51) and after (12:34:03), equal.
- **Code** (`api-apply.sh check` 12:40 UTC: ruff, format, mypy 369 files, one head, imports, contract 30 tools at 1.4.0,
  all 0; `apply` 12:42:06 UTC, 21 files): `features/agent/models.py` (`AgentWorkflowFolder`, `AgentWorkflow`,
  `AgentWorkflowVersion`, `AgentRun`), `models_registry.py`, `features/agent/workflows.py` (the service: the files'
  front-matter reader, cached on the files' modification times since the api's reload does not watch `.md`;
  `check_defaults`; the rights of D-1578 3; the tree; create, update with a version row per text change, soft delete,
  versions, restore, duplicate with `derived_from`; folders with the cycle and not-empty checks; `named` for the tools),
  the eight files under `features/agent/workflows/{review,estimate,setup}/<slug>.md` (front matter id, version, title,
  folder, defaults, returns, tools; the plan's §10.7 tools; our own words), `tools/workflows.py` (`list_workflows`,
  `get_workflow`: read-only, phase 3, every answer `untrusted: true`), `tools/__init__.py` (ORDER 29 and 30),
  `registry.py` 1.4.0, `guide.py` (a sentence in INSTRUCTIONS; topic `workflows`), `tools/account.py` (the topic list),
  `contract.py` (`missing_parts` adds `workflows.builtin_problems`: a file that cannot be read, a repeated id, a tool the
  server lacks), `contract.json` regenerated (30 tools at 1.4.0; `--write` in a throwaway container over the stage, as
  the check runs), `schemas.py` (`Workflow*`), `app_routes.py` (GET and POST `…/agent/workflow`, POST `…/duplicate`, GET
  `…/intelcost/{slug}`, GET, PUT and DELETE `…/{uuid}`, GET `…/{uuid}/version`, POST `…/{uuid}/restore`; POST
  `…/agent/workflow-folder`, PUT and DELETE `…/{uuid}`; every one refuses where `access.standing` refuses),
  `audit/service.py` (`agent.workflow_saved`, `agent.workflow_deleted`, workspace scope only). Realtime
  `agent.workflow.changed`: the workspace topic for workspace rows and folders, the person's own topic (`user:<uuid>`)
  for theirs. **Two readings of D-1578 to note for the founder:** item 5's check at save is of the defaults' shape (known
  keys, names as text, uuids well formed); whether a uuid still names one of the workspace's assemblies,
  classifications, price lists or crews is checked when a run is queued (piece 2), since the editor's pickers supply
  them. A move to another folder alone writes no version row (item 4 covers a save of the text).
- **Reload window:** 12:42:06 to 12:43:00 UTC (the api and every worker; each printed one transient `init_import_site`
  fatal from a process started while the 21 files landed, then came up: three api server processes, the workers'
  banners). The migration apply at 12:32:23 caused no reload.
- **Quantity table** `QT_OWNER=D-1578 ./quantity-table.sh` 12:46 to 13:10:02 UTC against the applied tree: exit 0, 0
  failure lines, "quantity table: 344 rows, both engines equal to 1e-9 on 340; 37 worked answers right; 97 cost rows
  right to the cent; …", "MCP rows (D-1550, this side): 278 checks on 143 items … 124 MCP calls, all right", "change-set
  rows (D-1572, D-1573, D-1574): 95 checks, 41 MCP calls in the api's process …, all right"; pass stamp
  `qt-3dce8f732bdd` (keyed to the QT inputs, unchanged by this piece).
- **Smoke by hand (hard rule 8, D-1550; the guarded browser, D-1467, D-1473; setup recorded per D-1321; 12:48 to 12:53
  UTC; 0 refusals):** api tree `e938dfd` plus the 21 staged files (committed as `e34d65e`), app `4d474ae`, bench
  database `d1578a9c4e21`. Throwaway `fx.equip.20261231124950@bench.intelcost.io`, workspace `fx.wf.20261231125044`
  (`fffe7e22-b75b-4b95-b4f5-8ffc5a5a54e0`, Professional on its trial), project "zz workflow smoke D-1578"
  (`679335d4-b9cb-4976-9a2e-5d41343e797e`).
  - **The routes, from the signed-in page (12:50:44 to 12:50:47):** the tree before the owner's switch → 403 `apps_off`
    naming the owner; `PUT …/agent {apps_allowed: true}`; the tree → `can_manage` true, the 8 IntelCost workflows in
    order (Review: Review Estimate, Review Takeoff; Estimate: Add sub-items and cost components, Assign crews and
    production, Build an assembly, Price with my lists; Setup: Find Legends, Verify Scale), 0 workspace, 0 mine;
    `GET …/intelcost/review-estimate` (1,172 characters, `can_edit` false); an unknown slug 404; folder "Pricing" and its
    sub folder "Concrete"; the folder moved into its own child → 409; workflow "Price concrete from Vendor A"
    (workspace, in Pricing / Concrete, defaults `bid_package` "Base Bid" and `price_lists` [], returns `changes_table`,
    116 characters) → v1 by Equip Night; defaults `{sheet}` → 422 naming the six known keys; `assembly` "not-a-uuid" →
    422; an update (instructions and returns `summary`) → v2; a move to the top → still v2, no folder; versions newest
    first (2 "Saved", 1 "Created"); restore 1 → v3 with v1's text and returns; versions 3 "Restored version 1", 2, 1;
    restore 9 → 404; duplicate `builtin:review-takeoff` into My workflows as "My takeoff review"
    (`72fca8fb-ac3d-4492-817b-6e5fcab1ae5b`, `derived_from builtin:review-takeoff@1`, 1,385 characters, `can_edit`);
    duplicate the workspace workflow by uuid into Pricing (`derived_from workflow:326b8e0e…@3`); the tree after: 2
    workspace workflows, 2 folders, 1 of mine; delete the full folder → 409 `not_empty`; delete the duplicate 204 and read
    it → 404; delete the sub folder 204, the folder 204; the tree at the end: 1 workspace workflow, 0 folders, 1 of
    mine. Passed.
  - **Claude Code 2.1.358:** `claude mcp add --transport http -s local intelcost-d1578 http://localhost:8000/mcp`
    (12:49), `claude mcp login intelcost-d1578 --no-browser` in a node-pty (12:51:08; the URL asked
    `scope=intelcost.read`); the consent page "Allow Claude Code?" with View only selected and the workspace ticked,
    Allow → the CLI's callback on port 45316 → "Authenticated" (12:51:52). One run (`claude -p … --tools ""
    --allowedTools mcp__intelcost-d1578`, 12:52:17 to 12:52:51, 10 turns): `get_account` → access `view`, plan
    `professional`, usable, server 1.4.0; `get_guide workflows` → the topic; `list_workflows` → 10 (the 8 IntelCost in
    order, each with `about`, the workspace one, the personal one), `untrusted` true; `get_workflow
    builtin:review-estimate` (tools 3, defaults {}); by exact name "Price concrete from Vendor A" → the workspace row v3
    with its defaults and `updated_by`; "My takeoff review" → the personal row with `derived_from`; `list_workflows group
    mine query takeoff` → 1; `get_workflow builtin:no-such` → `not_found` "No IntelCost workflow by that id.";
    `list_workflows group workspace` → 1. Passed.
  - Cleanup: `claude mcp remove intelcost-d1578 -s local`, the run logs deleted, the stage folders deleted, the
    throwaway purged by name after the commit.
- **Commit:** api `e34d65e` (`gate-commit.sh api --owner D-1578`, 13:10:39 to 13:11:52 UTC: ruff, format, mypy, one
  head, contract 30 tools at 1.4.0, all 0; pass stamp `api-6ea9a8a71db0`) on `umer-dev`, local, **to go with the next
  push** (`migration-proof.sh --owner D-1578` runs before it: the fold's proof stamp is for the old tree). The app is
  unchanged in this piece. MCP impact: new tool (`list_workflows`, `get_workflow`); changed tool (`get_guide`: the
  topic list); contract 1.4.0.

**Piece 2, runs on the api (D-1578 2, 3, 5 and 6 as the founder amended it on 2026-12-31; D-1554; plan §10.3 to
§10.5), built 2026-12-31.**
- **Code** (`api-apply.sh check` 14:13 UTC: ruff, format, mypy 371 files, one head `d1578a9c4e21`, imports (`main`,
  `celery_app` and 12 included modules), contract 33 tools at 1.5.0, all 0; `apply` 14:18:13 UTC, 18 files; no
  migration: `agent_run` came with piece 1): `features/agent/runs.py` (new; the service: `queue` with the workflow's
  defaults resolved for the project and kept with their names (D-1578 5: a bid package or sub-package by name in the
  project, an assembly, classification, price list or crew by uuid in the workspace; one that names nothing refuses
  with 422 `defaults`), the scope resolved and deduplicated (project, bid packages, items, sheets; 422 `scope` on a
  miss), one run per distinct workflow key, at most 20 a send and 50 waiting or working per person per project (409
  `too_many_runs`); `claim` (the run named or the person's oldest waiting one, `FOR UPDATE SKIP LOCKED`, a 15-minute
  lease, attempts + 1, the grant and app recorded, lapsed leases of the person's settled first); `report` (progress
  merged, a result at most 60,000 characters as JSON, an error at most 1,000; `done` and `failed` finish the run; a
  report on a run another connection holds → 409 `taken`, after a lapsed lease → 409 `lease_lost`, on a finished or
  cancelled run → 409 `not_working`); `expire` (a working run whose lease ran out → waiting, the third lapse →
  `expired` with "The AI app stopped responding"), applied on every read of the runs and by the worker; `cancel`
  (waiting or working, else 409 `not_active`), `retry` (failed, cancelled or expired, attempts cleared, else 409
  `not_retryable`), `remove` (never a working run: 409 `working`; its change sets stay); `label_of` (D-1578 6: Waiting,
  Working, Ready to review, Done, Failed, Cancelled, Expired; a done run reads Ready to review while any of its change
  sets awaits review); `claimed` and `sets_changed` for the change sets a run makes), `tools/runs.py` (new; `get_runs`,
  `claim_run`, `update_run`: the person's own runs only (D-1554); on the read scope, so a View only connection may run
  a read-only workflow, `claim_run` warning which write tools an IntelCost workflow names; every answer `untrusted:
  true`), `changes.py` (`propose(..., run=)`: the set carries `run_uuid`, `workflow_key` and `workflow_version`; `_via`
  and the accept, reject and undo audit rows carry `run` and `workflow`; a set proposed, decided or withdrawn publishes
  the run's label), `tools/changes.py` and `tools/assemblies.py` (the `run` input; `tools/common.py` `RUN_OF_SET`),
  `tools/__init__.py` (ORDER 31 to 33), `registry.py` 1.5.0, `guide.py` (a sentence in INSTRUCTIONS; topic `runs`),
  `tools/account.py` (the topic list), `contract.json` (33 tools at 1.5.0, regenerated in a throwaway container over
  the stage), `schemas.py` (`RunScopeWrite`, `RunQueue`, `RunRead` with `label`, `pending_sets`, `can_act`),
  `app_routes.py` (GET and POST `…/project/{p}/agent/run`, POST `…/{run}/cancel`, POST `…/{run}/retry`, DELETE
  `…/{run}`; Cancel, Retry and Remove by the person who queued the run or Manage workspace, 403 `not_allowed`
  otherwise; every route refuses where `access.standing` refuses), `reads.py` (`usable_contexts`), `workflows.py`
  (`row_of`), `models.py` (the status docstring), `worker/tasks/agent.py` (`expire_agent_runs`; `purge_agent_records`
  deletes finished runs after 90 days), `worker/celery_app.py` (beat `expire-agent-runs` every 5 minutes). Realtime
  `agent.run.changed` on the project topic: `{project_uuid, run_uuid, status, label}`, `status` `removed` for a deleted
  run. **Readings of D-1578 to note for the founder:** no new audit actions for queue, cancel, retry or remove (the run
  rows are the record; the change-set audit rows gain `run` and `workflow`); the three run tools sit on the read scope;
  the Runs tab lists everyone's runs on the project while an AI sees only its person's (D-1554); a lapsed lease keeps
  `app_name` (the app that dropped the run shows beside Waiting) and clears the grant; a cancelled or removed run keeps
  its change sets in Review AI work; the quantity table gains no run rows in this piece (a follow-up, with piece 4).
- **Reload window:** 14:18:13 to 14:19:05 UTC (the api; the workers' banners at 14:19:04 with `expire_agent_runs`
  registered; no error line in the api log after the apply).
- **Smoke by hand (hard rule 8, D-1550; the guarded browser, D-1467, D-1473; setup recorded per D-1321; 14:21 to
  14:31 UTC; 0 refusals):** api tree `e34d65e` plus the 18 staged files, app `4d474ae`, bench database `d1578a9c4e21`.
  Throwaway `fx.equip.20261231142250@bench.intelcost.io`, workspace `fx.run.20261231142328`
  (`8608ec09-3667-4b3e-8712-eaecd1a2bc89`, Professional on its trial, AI apps and suggesting allowed by its owner),
  project "zz run smoke D-1578" (`4c8aa399-8767-453b-a6c6-c5e0b833e2a9`), one blank 8.5 × 11 in page
  (`e8015e35-a71a-4290-a7d8-e29b45b679ea`, 612 × 792 pt, 0.1 ft a point), bid package "Site"
  (`7446133c-4c54-4a62-88fb-6d1bd4a27a5f`) with two SF rectangles "Slab on grade" (`a867b844…`, 290.8224 SF) and
  "Paving" (`eaa71902…`, 290.8224 SF), workspace workflow "Site review" (`d98fd504-41da-4604-a2ca-db94bd4de367` v1,
  default `bid_package` "Site", returns `changes_table`), personal workflow "Elsewhere" (default `bid_package`
  "Elsewhere").
  - **The routes, from the signed-in page (14:23:28 to 14:23:41):** the list empty; Send to AI on the project with
    `builtin:review-takeoff` and the workspace workflow by uuid → 2 runs Waiting, the workspace one's default resolved
    to `{uuid, name: Site}`; on the bid package "Site" by name → scope `{packages: [{uuid, name}]}`; on items by uuid,
    one named twice → the two items once each; on the sheet by uuid → `{sheets: [{uuid, label}]}`; `builtin:verify-scale`
    twice in one send → 1 run. Refused: a package not in the project → 422 `scope` naming the project's packages; a
    packages scope with none → 422; an item not in the project → 422; sheet "Z-999" → 422; an unknown workflow name →
    404; `builtin:nope` → 404; the personal workflow whose default names a package the project lacks → 422 `defaults`;
    no workflows → 422; a bad scope kind → 422; `?status=sleeping` → 422. Cancel the waiting verify-scale run →
    Cancelled; cancel again → 409 `not_active`; retry → Waiting, attempts 0; retry a waiting run → 409
    `not_retryable`; remove → 204; cancel the removed run → 404; `?status=waiting` 5 of 5, each `can_act` true,
    `queued_by` "Equip Night". Passed.
  - **Claude Code 2.1.358:** `claude mcp add --transport http -s local intelcost-d1578b http://localhost:8000/mcp`
    (14:24:18), `claude mcp login … --no-browser` in a node-pty (the URL asked `intelcost.read intelcost.write`), the
    consent page "Allow Claude Code?" with View and suggest changes and the workspace ticked, Allow → the CLI's callback
    on port 40789 → "Authenticated" (14:25:26). Three runs (`claude -p … --tools "" --allowedTools
    mcp__intelcost-d1578b`). **1 (14:25:47 to 14:27:22, 17 turns):** `get_account` (access `suggest`, server 1.5.0),
    `get_runs` → 5 waiting with their labels; `claim_run` with no run named → the oldest, Review Takeoff on the project,
    Working, attempt 1 of 3, lease 14:41:03, `already_held` false; `get_guide runs`; the project, `check_takeoff`, the
    sheets, items and bid packages, both items' marks, `view_sheet`, `list_estimate_lines`; `update_run` working twice
    (progress 0/5 then 3/5; the lease extended to 14:41:13, then 14:41:26); `update_run done` with an `issues` result
    (4 entries: two items with no classification, a possible double count worded as a doubt, nothing else) → Done.
    **2 (14:27:44 to 14:28:27, 7 turns):** `claim_run run=<Site review on the project>` → Working, attempt 1, lease
    14:42:55; `get_guide changes`; `update_run` working; `propose_estimate_changes` with `run=` → the set "Vapor
    barrier under slab" (`3619f363-6c8c-4708-8bda-01626b9b265d`, one `sub_items` change on Slab on grade: Vapor
    barrier = `parent * 1.1` SF, no flags); `update_run done` with a `changes_table` result (one row, `change_sets:
    [3619f363…]`) → **Ready to review**, `pending_sets` 1. From the page: the set read pending with its `current`; accept
    → `accepted`, the change done; the runs → that run reads **Done**, `pending_sets` 0; `?status=done` 2, each with its
    result and progress. **3 (14:30:33 to 14:30:51, 3 turns):** `update_run` on the cancelled run → `not_working`
    "This run is cancelled; nothing more can be reported on it."; `claim_run run=<the run whose lease had lapsed>` →
    Working, attempt 2, lease 14:45:45. Passed.
  - **Leases (SQL on the throwaway's own rows, 14:29:37 UTC):** one run set working with its lease a minute past → the
    next read from the page showed it Waiting, attempts 1, lease null (the expiry every read applies); one set working
    with a live lease → remove → 409 `working`, retry → 409 `not_retryable`, cancel → Cancelled. Passed.
- **Quantity table (14:30:55 to 14:56:21 UTC, `QT_OWNER=D-1578`, on the applied code; exit 0, no failure lines, pass
  stamp `qt-3dce8f732bdd`):** 344 rows, both engines equal to 1e-9 on 340, 37 worked answers right; the MCP rows 278
  checks on 143 items, 124 MCP calls, all right; the change-set rows 95 checks, 41 MCP calls in the api's process, all
  right; every other section all right. No run rows yet (above).
- **The worker (no `beat` container runs on the bench, the founder's call, so the task was called once by hand at
  14:56:52 UTC, after the table released the locks):** `celery -A app.worker.celery_app call
  app.worker.tasks.agent.expire_agent_runs` on two runs set working with leases a minute past (SQL on the throwaway's
  own rows at 14:33:10: `4f399773` at attempt 2, `95c53d7c` at attempt 3) → the log line `agent: runs with lapsed
  leases {'waiting': 1, 'expired': 1}` at 14:56:58, the task done in 0.06 s; from the page, the first reads Waiting,
  attempts 2, lease null, the app kept ("Claude Code"); the second Expired, attempts 3, error "The AI app stopped
  responding", finished 14:56:58; retry on the expired run → 200, Waiting, attempts 0, app null; `?status=waiting` 2.
  Passed.
- **Commit (`gate-commit.sh api --owner D-1578`, 14:58:39 to 14:59:50 UTC; ruff, format, mypy 371 files, one head,
  contract 33 tools at 1.5.0, all 0; pass stamp `api-c0f17d533c70`, gates `b89f8218a3ca`):** api `d93b0fd` on
  `umer-dev`, 18 files (+1,705, −24), local, to go with the next push (`migration-proof.sh --owner D-1578` first, owed
  since piece 1). **MCP impact:** new tool (`get_runs`, `claim_run`, `update_run`); changed tool
  (`propose_estimate_changes`, `propose_assembly`: the `run` input; `get_guide`: the `runs` topic and the INSTRUCTIONS
  sentence; `get_account`: the topic list); contract 1.5.0, 33 tools.
- **Cleanup (15:00 to 15:05 UTC):** the throwaway `fx.equip.20261231142250@bench.intelcost.io` and its workspace
  `fx.run.20261231142328` purged by name (`drives/purge-bench-accounts.py --only … --purge`; the dry run first: 1 to
  delete, 0 refused; then 1 account and 1 workspace deleted, the founder's test account untouched); the Claude Code
  server `intelcost-d1578b` removed with its tokens; the session server stopped by its task id; the browser's
  snapshots, console logs and the route script's copy deleted, the run transcripts deleted, the stage folder deleted
  after a byte compare with the committed tree (18 files equal); the browser tab left on `about:blank`.
- **Pushed on the founder's word (2026-12-31, 15:16 to 15:22 UTC), pieces 1 and 2 together:** `migration-proof.sh
  --owner D-1578` 15:16:05 to 15:17:01 (origin/staging `17109108df7d` merged; upgrade, `alembic check` and heads 0;
  the bench at the head `d1578a9c4e21`; the scratch schema 6,389 lines, 0 differ; stamp `migproof-c0f17d533c70`);
  `gate-push.sh api` 15:19:42 to 15:20:02 (the 14:59 pass stamp reused; `e938dfd..d93b0fd`); `gate-push.sh app`
  15:20:11 (even at `4d474ae`: "Everything up-to-date"); `gate-push.sh infra` 15:20:11 to 15:22:11 (the six infra
  gates fresh, all 0, stamp `infra-da3c9bb3a671`; `e0fbec7..ed62310`: the mirror with both pieces, the founder's
  answers on D-1576 and D-1577 and his acceptance of the D-1578 readings). His hand test of `82b6165` stays owed.

**D-1576, the api's per-call log line (not a piece; the founder's item 1 of 2026-12-31, "yes, build it"), built
2026-12-31.**
- **Code** (`api-apply.sh check` 15:25:36 to 15:29:53 UTC: ruff, format, mypy 371 files, one head `d1578a9c4e21`,
  imports, contract 33 tools at 1.5.0, all 0; pass `bfabbb4bc229403993fb`; `apply` 15:30:51 UTC, one file):
  `features/agent/mcp.py` writes one INFO line per MCP call, just before the `AgentCallLog` row: `agent: mcp
  method=<method> tool=<tool or -> kind=<edit|presence|none> outcome=<ok|error code> app="<the client's label>"
  workspace=<uuid or ->`. The kind follows his answer: a `tools/call` of a read-only tool is `presence`, of a write tool
  (`propose_estimate_changes`, `propose_assembly`, `withdraw_change_set`, `run_calculate`, `claim_run`, `update_run`,
  by the registry's `read_only` flag, so a new write tool needs no change here) is `edit`, of an unknown tool `none`;
  `prompts/get` and `resources/read` are `presence`; `initialize`, `ping`, `tools/list`, `resources/list`,
  `server/discover` and everything else `none`. The app's label is the registered client's name made printable (no
  quote, at most 60 characters); the workspace is read by uuid when the call ran in one. Never an argument, a result or
  any content. No tool, contract or migration change.
- **Reload window:** 15:30:51 to 15:32:08 UTC (the api; 200 on `/docs` at 15:32:08).
- **Quantity table (`QT_OWNER=D-1576`, 15:32:38 to 16:00 UTC, on the applied code):** exit 0, no failure lines; 344
  rows, both engines equal to 1e-9 on 340, 37 worked answers right; the MCP rows 278 checks on 143 items, 124 MCP
  calls, all right; the change-set rows 95 checks, 41 MCP calls, all right; pass stamp `qt-3dce8f732bdd` (the QT
  inputs are unchanged by this change).
- **Smoke by hand (hard rule 8, D-1550; Claude Code 2.1.358 against the bench, 15:33 to 15:37 UTC):** throwaway
  `fx.equip.20261231153352@bench.intelcost.io`, workspace `fx.d1576.20261231153431`
  (`be34284e-247b-4737-83c1-e317fdcf5a5b`, AI apps allowed by its owner), project "zz D-1576 log smoke"
  (`97f37fc9…`); server `intelcost-d1576` added, signed in with `--no-browser` in a node-pty, one run (15:36:36 to
  15:36:58: `get_account`, `get_runs`, `claim_run`). The api log then held, in order: `15:36:40 … method=server/discover
  tool=- kind=none outcome=ok app="Claude Code" workspace=-`; `15:36:40 … method=tools/list … kind=none`; `15:36:47 …
  method=tools/call tool=get_account kind=presence outcome=ok app="Claude Code" workspace=-` (no workspace: the account
  read); `15:36:50 … tool=get_runs kind=presence … workspace=be34284e-…`; `15:36:52 … tool=claim_run kind=edit
  outcome=ok … workspace=be34284e-…`. Passed. The proposed `founder-active.sh` (below), run from a scratch copy against
  that log, answered "ACTIVE Claude Code on /mcp: 1 write tool calls, the last 15:36:52 UTC (3 calls, D-1576)", exit 1;
  the live script answered "ACTIVE an AI app on /mcp: 5 MCP calls, the last 15:36:52 UTC (D-1565)", exit 1, as it
  should until the change is saved.
- **Commit (`gate-commit.sh api --owner D-1576`, 16:04:53 to 16:05:47 UTC; ruff, format, mypy 371 files, one head,
  contract 33 tools at 1.5.0, all 0; pass stamp `api-fb1e1342d2e3`, gates `b89f8218a3ca`):** api `081bc9a` on
  `umer-dev`, one file (+46), local, to go with the next push. **MCP impact:** none.
- **The `founder-active.sh` half is not saved (D-1563):** the proposed script sits at
  `.private/stage/d1576-infra/founder-active.sh`; the full diff against the live script is in the report, and it is
  saved only on the founder's explicit yes. Until then the live script counts every `/mcp` request as founder activity
  (D-1565 3), the per-call lines included. It is a gate script: its save voids the pass stamps (D-1400) and its report
  must show a deliberate refusal attempt.
- **Cleanup (16:07 to 16:15 UTC):** the throwaway and its workspace purged by name (dry run 16:07:26: 1 to delete, 0
  refused; `--purge` 16:15:06: 1 account and 1 workspace deleted, the founder's test account untouched); the Claude Code
  server removed with its tokens; the stage `.private/stage/d1576` deleted after a byte compare with the committed file.

**Piece 3, the app's AI Workflows screen (D-1578 1 (3), 3, 4 and 5; D-1546, D-1547; plan §10.1 to §10.3), built
2026-12-31.**
- **Code, 16 app files** (`app-apply.sh check` 16:07:29 to 16:13:10 UTC failed `tsc=2`: the panel passed a `project`
  the tab lacked, and the two Move submenu items lacked `onSelect`; fixed, with two warnings (the tree's data moved to
  `tree-model.ts` for `react-refresh`, `useWatch` for `watch`); the second check 16:15:08 to 16:20:31 UTC `CHECK tsc=0
  eslint=0 files=16 removes=0`, pass `8e8c1f4543d10e8318f4`, the only warnings the three pre-existing `exhaustive-deps`
  in `ProjectTakeoff.tsx`; `apply` 16:20:57, applied 16:21:08 UTC): `components/ui/tree-model.ts` and `tree.tsx` (new;
  the shared tree: folders with a chevron, a count and a tri-state tick box when `ticked` is given, rows with an
  icon, a ⋮ menu and a right-click menu, the dotted guides of the Sheets panel, search that keeps matching rows with
  their folders open; `ticked` and `onTick` are built for piece 4 and not shown here), `core/realtime/topics.ts`
  (`userTopic`), `features/agent/api.ts` (the workflow types, routes and keys, `GROUP_LABEL`, `RETURNS_LABEL`,
  `defaultsSet`), `features/agent/realtime.ts` (`useWorkflowRealtime`: `agent.workflow.changed` on the workspace topic
  and the person's own), `features/agent/workflows/open.ts` (`?ai=workflows`), `WorkflowsPanel.tsx` (the floating
  panel "AI Workflows", "What a connected AI app follows on this project", tabs Workflows with its count and Runs,
  the Runs tab an empty state until piece 4), `WorkflowsTab.tsx` (the three groups IntelCost workflows (built in),
  Workspace workflows and My workflows, each with its count and empty text; the built-ins in folders by their file's
  `folder` (Estimate, Review, Setup); search, Collapse all, Expand all; "+" with Workflow and Folder per group
  (Workspace needs Manage workspace); the row menu Edit or View, Duplicate to workspace, Duplicate to mine, Move (Top of
  the group or a folder, the current one marked), History, Delete; the folder menu New workflow here, New folder here,
  Rename, Move, Delete (disabled while not empty, with the reason); the confirms), `WorkflowEditor.tsx` (New workflow,
  Edit workflow and the read-only Workflow view: Name, Instructions with "N / 20,000", Defaults (Bid package and
  Sub-package with the project's packages offered, Assembly and Classification pickers, Price lists and Crews tick
  lists from the workspace's own; a default the workspace no longer has is said so), What to return; Save disabled
  until a change; "Saved as version N"; Duplicate buttons on the view), `WorkflowHistoryDialog.tsx` (every version
  newest first with who, when and the note, Show for its name, returns, defaults count and text, Restore behind a
  confirm, the newest marked Current), `features/takeoff/components/ActionGlyphs.tsx` (`WorkflowsGlyph`),
  `Toolbar.tsx` (the View group's "AI Workflows" button, `data-ai-workflows-button`, after Legend; D-1546, the one
  exception to D-1425), `features/takeoff/settings/settings.ts` (the toolbar item `ai-workflows`),
  `pages/ProjectTakeoff.tsx` (the button shown when the plan offers AI apps, the workspace switch is on and not
  blocked and the role has Use AI apps; the panel; `?ai=workflows` opens it and is stripped), `pages/Home.tsx` (carries
  `ai=workflows` to the last project as it carries `projects=open`), `pages/SettingsAiAgents.tsx` (the `ai_playbooks`
  flag block replaced by "Set up AI Workflows · the written steps an AI app follows on a project, opened on your last
  project.", shown while apps are on). No api change: the screen sits on piece 1's routes.
- **Reload windows:** 16:21:08 to 16:21:10 UTC (the dev server's HMR; the first load of the takeoff page after it was
  slow, about 35 s to the AI queries) and, after the two fixes below, 16:48:31 to 16:48:33 UTC (HMR of two files; the
  second check about 16:42 to 16:48:01 UTC, `CHECK tsc=0 eslint=0 files=16 removes=0`, pass `c623bd0e016b0cca5210`;
  the app and the api answered 200 at 16:49:56).
- **Smoke by hand (hard rule 8; the guarded browser, D-1467, D-1473; setup recorded per D-1321; 16:22 to 16:52 UTC;
  0 refusals):** app `4d474ae` plus the 16 staged files, api `081bc9a` (local) on the bench, bench database
  `d1578a9c4e21`. Throwaway `fx.equip.20261231162254@bench.intelcost.io`, workspace `fx.wf.20261231162322`
  (`0d87486e-b800-49e8-8e52-3bf10357b58f`, Professional on its trial, AI apps and suggesting allowed by its owner),
  project "zz AI Workflows smoke D-1578" (`be3e1baa-a347-4e06-9c98-73d10712cae8`), one blank 8.5 × 11 in page
  (`97800b46-d547-4cf2-8286-7151467cddcb`, 0.1 ft a point); no price lists and no crews of the workspace's own, 1,915
  classification nodes (a WBS), no bid packages.
  - **The button and the panel:** "AI Workflows" in the View group (Fullscreen and Split fold into More at 1,036 px),
    `aria-pressed` false; a click opens the panel: the header, tabs Workflows 8 and Runs, search, Collapse all, Expand
    all, "+"; IntelCost workflows (built in) 8 in Estimate 4 (Add sub-items and cost components, Assign crews and
    production, Build an assembly, Price with my lists), Review 2 (Review Estimate, Review Takeoff), Setup 2 (Find
    Legends, Verify Scale), each v1 with an Options button; Workspace workflows 0 and My workflows 0 with their empty
    texts; the Runs tab's empty state. Passed.
  - **Create:** "+" offers Workflow and Folder under Workspace workflows and under My workflows; My workflows' Workflow
    → "New workflow", "In My workflows."; name "Smoke: footings without sub-items", three numbered lines of
    instructions ("123 / 20,000"), What to return "A list of issues"; the Defaults block with Assembly and
    Classification "Chosen at run time" and the two empty tick lists; Create → "Workflow created", the row "v1", My
    workflows 1, the tab "Workflows 9". Passed.
  - **Edit and versions:** the row opens "Edit workflow" with Save disabled until a change; a fourth line appended;
    the Classification search "03 30" finds nothing (the workspace's system is a WBS), "footing" → "03.01.01
    Continuous Footings" picked; Save → "Saved as version 2", the row "v2". History: Version 2 Current, Version 1
    "Created" with Show (name, What to return, Defaults set, the text) and Restore; Restore 1 → the confirm ("A new
    version holding that version's text is written. Nothing already saved is lost.") → "Restored version 1 as
    version 3"; the api's version 3 holds version 1's text and no classification; the row "v3"; the editor re-opened
    reads "Version 3, saved by Equip Night …" with the three lines and the classification back to "Chosen at run
    time". Passed.
  - **Found in the smoke and fixed in the piece (two):** (1) after the restore the history's Current badge stayed on
    version 2 and Restore was offered on the new version 3 (the dialog compared with the brief it opened with; now the
    newest version in the list is current; after the second apply: before the restore 2 Current and 1 restorable,
    after it 3 Current and 2 and 1 restorable); (2) the delete confirm of a personal workflow said "It leaves the
    list for everyone." (now "It leaves your list." for My workflows, "the list for everyone" kept for a workspace
    one; both read after the second apply). Not a defect: the editor shows the cached read for the moment before the
    refetch lands after a restore (the form remounts on the new version).
  - **Folders and Move:** "+" → Folder under My workflows → "New folder in My workflows" → "Smoke folder" → the
    folder row with 0; the row menu's Move lists "Top of My workflows ●" and "Smoke folder" → moved: the folder 1 with
    the row under it; the folder menu New workflow here, New folder here, Rename, Move and Delete disabled "Not empty:
    move or delete what is in it first"; Rename → "Smoke folder renamed". Passed.
  - **A built-in and Duplicate:** Verify Scale opens the read-only "Workflow" ("Built in to IntelCost and read-only.
    Duplicate it to change the text."; Name, Instructions as the file's text, What to return, Defaults, Tools it uses;
    Close, Duplicate to workspace, Duplicate to mine); Duplicate to workspace → the editor on the copy ("Version 1,
    saved by Equip Night …", the same text), Cancel → Workspace workflows 1 "Verify Scale v1"; a built-in's row menu
    is View, Duplicate to workspace, Duplicate to mine; Duplicate to mine → My workflows 2; the tab "Workflows 11".
    Passed.
  - **Search and the fold:** "scale" → the three Verify Scale rows with Setup open; "footings" → the one; "zzz
    nothing" → "Nothing matches the search." in each group; cleared → 11 rows; Collapse all → 0 rows shown; Expand
    all → 11. Passed.
  - **Delete:** the workspace copy, the personal copy and the smoke workflow each behind the confirm ("Its versions
    stay in the history, and runs that used it keep their copy of the text."); the folder then 0 and Delete enabled →
    "Delete the folder …? The folder is empty, so nothing else goes with it." → gone; both groups 0, "Workflows 8".
    Passed.
  - **Settings › AI agents:** "Set up AI Workflows · the written steps an AI app follows on a project, opened on your
    last project." (href `/?ai=workflows`) → the last project with `?ai=workflows`, the panel open and pressed, the
    parameter stripped from the address. Passed.
  - **Realtime:** a second tab on the project with the panel open; a workflow created in the first tab showed in the
    second 9 ms after the dialog closed (My workflows 1); deleted from the second, it left the first 14 ms later.
    Passed.
  - **Apps off:** the Settings switch off (its confirm) → "Set up AI Workflows" gone, the project's toolbar without
    the button and no panel; apps back on (the api, as the setup turned them on) → the button back. Passed.
  - The browser console held no error from the new code (two 404s on `/capabilities` and `/permissions` from the
    sign-in landing before the workspace existed, as before; one 405 from the session's own probe).
- **Readings of D-1578 and the plan to note for the founder:** the button shows only where the plan offers AI apps,
  the workspace switch is on and not blocked and the role has Use AI apps (the same four answers as the tools); the
  IntelCost workflows sit in folders named by their file's `folder` (Estimate, Review, Setup), which a person cannot
  move or rename; the Runs tab is an empty state until piece 4, and the panel takes no project yet (piece 4 adds it
  with Send to AI); the shared tree's tick boxes exist for piece 4 and are not shown here; "Set up AI Workflows" goes
  through Home to the last project (a person with no project lands on Home's empty state and the parameter is
  dropped); the editor offers Price lists and Crews from the workspace's own rows only (IntelCost's catalog crews have
  no uuid and cannot be a default, D-1578 5); a default the workspace no longer has is named as such in the editor
  and kept until the person changes it; a workflow deleted here keeps its versions and its runs' copies (D-1578 4).
- **Gates (`gate-commit.sh app --owner D-1578 --dry-run`, 16:50:30 to 17:02:55 UTC, on the 16 files staged by
  name):** data_files 0, round_dots 0, lint 0 (7 warnings, none from the new files: the three `exhaustive-deps` in
  `ProjectTakeoff.tsx` and four `react-refresh` ones that predate the piece), typecheck 0, build 0 (Vite 8.3.8, 28 s);
  pass stamp `app-0c838a211fec`, gates `b89f8218a3ca`.
- **Quantity table (`QT_OWNER=D-1578 ./quantity-table.sh`, 17:03:24 to 17:26:47 UTC, on the applied tree):** exit 0,
  no failure lines; "quantity table: 344 rows, both engines equal to 1e-9 on 340; 37 worked answers right; 97 cost rows
  right to the cent; …; passed"; the MCP rows 278 checks on 143 items, 124 MCP calls, all right; the change-set rows 95
  checks, 41 MCP calls in the api's process, all right; pass stamp `qt-3dce8f732bdd` (the QT inputs are unchanged by
  this piece).
- **Commit (`gate-commit.sh app --owner D-1578 -F …`, 17:27:42 to 17:39:01 UTC; data_files, round_dots, lint, typecheck
  and build all 0 again; pass stamp `app-0c838a211fec`, gates `b89f8218a3ca`):** app `7e71a15` on `umer-dev`, 16 files
  (+1,821, −11), local, to go with the next push (with api `081bc9a`, D-1576's api side; no new migration, so the
  migration proof of 15:17 UTC still stands for the api tree). **MCP impact:** none (an app screen over piece 1's
  routes; the contract stays 1.5.0, 33 tools).
- **Cleanup (16:54 to 17:45 UTC):** the throwaway `fx.equip.20261231162254@bench.intelcost.io` and its workspace
  `fx.wf.20261231162322` purged by name after the smoke (dry run 16:54:02: 1 to delete, 0 refused; `--purge` 16:54:39:
  1 account and 1 workspace deleted; the founder's test account `fx.mcptest.20261230115557` still present); the
  browser parked on `about:blank` and the session server stopped by its task id; the panel screenshot and the console
  log's scratch deleted; the stage `.private/stage/p3-app` deleted after a byte compare with the committed tree (16
  files equal); the commit message's scratch deleted.

**Piece 4, the Runs tab and the two ways to start work (D-1579, the founder's plan change of 2026-12-31; D-1578 1 (4), 5
and 6 amended; plan §10.1, §10.3 to §10.5, §10.8), built 2026-12-31.**
- **Reported to him before the build, as he asked:** what changes in piece 2's tools and the contract (1.5.0 → 1.6.0,
  additive: nothing removed, renamed or newly required) and the pre-filled links (§10.8: Open Claude and Open ChatGPT
  shown, Open Gemini hidden, with the sources).
- **Migration `d1579b7e2c44`** (down_revision `d1578a9c4e21`; schema only, additive): `agent_workflow.use_when`,
  `agent_workflow_version.use_when`, `agent_run.question` (500), `agent_run.position` with
  `ix_agent_run_project_position`. Applied alone first (`api-apply.sh apply` of the one file 18:50:28 to 18:50:37 UTC;
  `alembic/` is not a watched path, no reload), `alembic upgrade head` on the bench 18:50:52 to 18:51:20 UTC; the code
  after it (apply 18:55:27 UTC, the api answered again 18:56:17 UTC).
- **Api (23 files):** `runs.py` (`start_run`: queue and a named claim in one transaction, so the run shows as Working
  under the app's name at once; `update_run` with `waiting_for_you` and a `question`: the lease cleared and never
  expired, `claim_run` by uuid re-takes it and carries the question in its answer; the unnamed claim takes lapsed leases
  first, then the project whose waiting run is oldest, then `position`; `queue()` numbers runs on, `order()` renumbers
  the waiting ones, `retry` puts a run last, `cancel` takes waiting, working and waiting for you), `review.run_effect`
  and `preview.stage_run` (`GET …/agent/run/{run}/effect`: the run's pending sets staged together on one savepoint; 409
  `not_pending` without one), `POST …/agent/run/order`, `RunRead.question`, `.position`, `.mine`, `ChangeSetRead.run`,
  `WorkflowWrite.use_when` (required, at most 500) and `MOST_INSTRUCTIONS` 50,000, `use_when` in `list_workflows`,
  `get_workflow` and the eight files' front matter (their `version` unchanged), the tools `start_run` (new),
  `update_run` (`waiting_for_you`, `question`) and `get_runs` (`question`, `position`, the new status), the guide's
  `runs` topic and the server instructions reworded (Add to AI runs, Ask AI, `start_run` matched by `use_when`, top to
  bottom, ask through the run instead of guessing); `contract.json` 1.6.0 ("MCP contract: ok, 34 tools at 1.6.0").
- **Gates and commit (`gate-commit.sh api --owner D-1579 -m …`, 19:30:36 to 19:31:31 UTC, on the 23 files staged by
  name; every gate 0; pass stamp `api-d7340d1dcd1d`):** api `1bda459` on `umer-dev`, local, to go with the next push,
  which carries a migration again: `migration-proof.sh --owner D-1579` comes before it.
- **Quantity table (`QT_OWNER=D-1579 ./quantity-table.sh`, 19:03 to 19:29 UTC, on the applied api tree, the drive with
  its run rows and the app tree before this piece's app files):** exit 0, no failure lines; "quantity table: 344 rows
  … passed"; the change-set rows "122 checks, 57 MCP calls in the api's process, all right" (the new run rows:
  `use_when` on every workflow, queue and the positions, order, the unnamed claim taking the top, `start_run`,
  `waiting_for_you` and the re-take, the effect, retry to the end, remove, `not_pending`; the drive retries once after
  `rate_limited` and prints the seconds it waited); pass stamp `qt-1fa29ee8a2ad`. This piece's app files touch no QT
  input (screens only; `src/lib/takeoff`, `src/lib/estimate` and `src/runner` unchanged).
- **App (16 files; `app-apply.sh check` pass `3c341c7dec4998caf7e9`, tsc 0, eslint 0 with the three pre-existing
  `exhaustive-deps` warnings in `ProjectTakeoff.tsx`; applied 19:42:00 to 19:42:10 UTC, Vite reloaded the modules
  19:42:10 to 19:42:11; the fix below: check pass `bf3cc35f271e17d1bb79`, applied 20:33:33 to 20:33:44 UTC):**
  `features/agent/workflows/RunsTab.tsx` (new: the card "N runs waiting" with Open Claude, Open ChatGPT and Copy phrase,
  the first-use strip kept per person under `intelcost.ai-runs-guide.<uuid>`, the filters All / Waiting for you / Done,
  the list working and waiting-for-you first, then waiting by position, then finished newest first; each row with the
  workflow, the status label, the scope, the app, who queued it and when, a live elapsed time while Working (one
  interval shared by the rows), progress with a bar, "Asked you: …" while Waiting for you, the error, the summary, and
  for a run with pending sets "N changes, +X direct cost" from the effect route with Review; Move up and down, Cancel,
  Retry, Remove behind a confirm), `AddToRunsDialog.tsx` (new: the ticked workflows, the scope Whole project / Bid
  packages / Selected items / Sheets with the reasons when one cannot be picked, "Add N runs"), `queue.ts` (new:
  `useQueueRuns` and its toast, `scopeText`, `connectedApps` (a live grant of the person's on this workspace used in
  the last 30 days), `aiActive` (a call in the last 10 minutes, or a working run with a live lease), the limits 50
  packages, 200 items, 200 sheets), `start.ts` (new: the phrase "Start my IntelCost runs", the two links,
  `workflowPrompt`, `copyText`), `WorkflowsPanel.tsx` (the project, sheets and picked items; the header "Connected:
  <app>" with the dot from the grants read every 60 s, else "Not connected" linking to Settings › AI agents; the Runs
  count; the tab request from the page), `WorkflowsTab.tsx` (tick boxes, "N ticked", Clear, "Add to AI runs", "Copy
  prompt" in the row menu, `use_when` as the row's title), `WorkflowEditor.tsx` ("Use this when" required, at most 500;
  instructions to 50,000 with the counter) and `WorkflowHistoryDialog.tsx` (each version's use_when), `ReviewAiWork.tsx`
  (the `run` filter, " on this run"), `api.ts` and `realtime.ts` (the run types and routes; `agent.run.changed` and the
  change-set event refetch the runs), `open.ts` (`?ai=runs`), `pages/ProjectTakeoff.tsx` (the runs and grants reads,
  the status line's "N AI runs waiting. Start in your AI app" while runs wait and no AI app has called in 10 minutes,
  Ask AI on the item, bulk and folder menus and on a Bid package list row, Review AI work on one run),
  `features/estimate/EstimatingView.tsx` (Ask AI on the row menu and on a package tab),
  `features/takeoff/items/LayerControl.tsx` (`onPackageMenu`), `features/takeoff/components/QuantityPanel.tsx`
  (`onPickedChange`). Readings for his check: the price effect reads "+X direct cost" as a plain signed number, as
  Review AI work shows it (his "+/-$X"); a bid package does take a right-click (the Bid package list's rows in Takeoff,
  the package tabs in Estimating), so D-1579 1 a's reading is moot and Ask AI sits on both.
- **Found in the smoke and fixed in the piece:** the scope dialog's Cancel and "Add N runs" buttons sat inside a
  `DialogFooter` in the dialog's `footer` prop; `DialogFooter` renders only from a dialog's body (a portal into the
  footer slot), so the dialog opened with no buttons. The buttons now go straight into `footer`.
- **Smoke in the guarded browser (D-1321; `mcp-guard.js` passed 19:45 UTC, the session server by its task id):** the
  throwaway `fx.equip.20261231194802@bench.intelcost.io` registered by `mcp-throwaway-signin.js`; from its signed-in
  page through the api: workspace `fx.p4.20261231194852` (`8b22effa-6dd8-4feb-bd72-b37a26f96b5d`; AI apps and suggested
  changes allowed), project "zz AI runs smoke D-1579" (`b82d017d-e4cc-47e6-bbac-ccd697b9517e`), a blank 8.5 × 11 in page
  "fx p4 smoke page" (`f89b57a4-d121-41d4-a922-279c666a82c7`, 612 × 792 pt, sized after 5 s) at 0.1 ft a point, bid
  packages Site and Paving, SF rectangles Slab on grade (0.1,0.1 to 0.4,0.3 in: 290.82 SF) and Sidewalk (0.5,0.1 to
  0.8,0.3) in Site and Asphalt (0.1,0.5 to 0.8,0.9: 1,357.17 SF) in Paving, later the folder "Concrete" in Site with
  Sidewalk filed in it; build api `1bda459`, the app at the applied stage (committed as `a20f659`). Driven and
  passed: "Not connected" in the header with no grant; two workflows ticked ("2 ticked"), "Add to AI runs" (Whole
  project, Bid packages listing the five packages, Selected items disabled with "Tick rows in the Takeoff panel first",
  Sheets; "Add 2 runs" disabled until a sheet is ticked; two runs added on the sheet, the toast, the switch to the Runs
  tab); the Runs tab's empty state and the first-use strip (dismissed; the key kept under the person's uuid); the card
  with Open Claude (`https://claude.ai/new?q=Start%20my%20IntelCost%20runs`), Open ChatGPT
  (`https://chatgpt.com/?q=…`), both `_blank` with `noopener noreferrer`, and Copy phrase; Ask AI from a right-click on
  the Bid package list's Site row ("Ask AI about Site", the eight workflows, a run "Bid package: Site"), on an item row
  ("Item: Slab on grade"), on the folder Concrete ("Item: Sidewalk"), in Estimating on a row ("Item: Slab on grade") and
  on the Site package tab ("Bid package: Site"), each opening the panel on the Runs tab; the status line "N AI runs
  waiting. Start in your AI app"; Move down (the positions swapped; Move up and down disabled at the ends), Cancel →
  Cancelled with Retry and Remove, Retry → Waiting at the end, Remove behind its confirm; the filters All / Waiting for
  you ("Nothing waits for you") / Done; "Copy prompt" ("Prompt copied", the phrase in the toast); the editor's "Use this
  when" (required: "Say when this workflow applies."; at most 500) and the 50,000 counter, a workspace workflow created
  with one. Screenshots `p4-01` to `p4-16` in `intelcost-infra/morning-report-2026-12-31/` (out of git, D-1259).
- **Smoke through Claude Code (D-1550; the local server `p4bench` on `http://localhost:8000/mcp`, signed in through
  `claude mcp login --no-browser` in a pseudo-terminal, the consent driven in the guarded browser as the throwaway with
  "View and suggest changes" on its one workspace; five `claude -p` runs, every tool call read from the stream):**
  (A) `list_workflows` (every row with its `use_when`), the request "check the sheet scales before measuring" matched to
  Verify Scale by its `use_when`, `start_run` on the sheet → Working at once under "Claude Code", `update_run` progress
  1 of 3 → the panel read "Connected: Claude Code" with the dot, the row Working with the elapsed time running (0:29,
  0:31), the bar at 33 % and "1 of 3 · Reading the sheet", the reminder gone; (B) `update_run` `waiting_for_you` with a
  question → "Waiting for you", "Asked you: …", the filter count 1, `lease_until` null; (C) `claim_run` by uuid re-took
  it (the question cleared and carried in the answer), progress 3 of 3, done with an `issues` result → Done with its
  summary, the Done filter 1; (D) "Start my IntelCost runs": the unnamed `claim_run` took the top of the order (Review
  Takeoff, position 3), `propose_estimate_changes` with `run` (a `sub_items` change on Slab on grade), done → "Ready to
  review", "1 change, +0.00 direct cost", Review opened Review AI work on that run ("1 change set awaiting review on
  this run", the set "Smoke: sub-items for the slab"); (E) the phrase alone, no other instruction: the guide drove it
  through `get_account`, `get_guide runs`, `get_runs`, then `claim_run` five times top to bottom (Price with my lists,
  Assign crews and production, Review Estimate, Find Legends with OCR and `view_sheet`, Verify Scale), each with
  progress and a result, until `claim_run` answered `null` (40 turns, 170 s).
- **Reload windows (UTC), founder-active quiet before each:** 18:50:28–18:50:37 the migration file (no reload),
  18:50:52–18:51:20 `alembic upgrade head` (the api served through it), 18:55:27–18:56:17 the api code (reloaded,
  answering again at 18:56:17), 19:42:10–19:42:11 the app (Vite module reload), 20:33:44 the app again (the dialog fix,
  one module), 21:00:22 the app (the editor's message, one module), 21:08:37–21:09:22 and 21:21:14–21:22:06 the api
  (the wording patch, twice: the text, then its changelog line; reloaded, answering again at 21:09:22 and 21:22:06).
  The Claude Code calls on `/mcp` read as founder activity for 10 minutes each (D-1565 3), so the gated calls after
  them waited the window out.
- **The reminder after ten quiet minutes (item 5):** one run left waiting at 20:50 UTC and no AI call after it; at
  21:00 the status line read "1 AI run waiting. Start in your AI app" and the card "1 run waiting" (`p4-17`).
- **Found in the wording scan and fixed before the commits (item 10):** the editor's empty "Use this when" message, the
  api's, and the descriptions of `list_workflows` and `get_workflow` and the guide (the server instructions and the
  `workflows` topic) used a phrase from his list of words not to use. Now "Say when this workflow applies." (app), "Say
  when this workflow applies (Use this when)." (api, checked
  by hand through the throwaway's session: `PUT …/agent/workflow/{uuid}` with a blank `use_when` answered 422 with the
  old text before the apply and the new text after) and "its Use this when" (the tool text; contract 1.6.1, a patch:
  descriptions only, "MCP contract: ok, 34 tools at 1.6.1"). The api stage checked twice (`api-apply.sh check` passes
  `36d88fa2eef1a31dda98` 21:04:37–21:08:23 and `59659a70c16894e0d662` 21:10:31–21:20:58, the second for the registry's
  changelog line), applied 21:08:37 and 21:21:14 UTC; the app stage checked again (pass `386a54ba71736ce744f8`) and
  applied 21:00:22. Smoke through Claude Code after the commit (21:27:55–21:28:15 UTC; the server entry re-added and
  signed in again through the consent page as the throwaway, since `claude mcp remove` had dropped the first sign-in):
  34 tools, the two descriptions quoted back with "its Use this when", and `get_guide` `workflows` served the reworded
  sentence from the live api.
- **Commits (both on `umer-dev`, nothing pushed):** app `a20f659` through `gate-commit.sh app --owner D-1579`
  21:10:42–21:21:41 UTC (data_files, round_dots, lint, typecheck, build all 0; pass stamp `app-51cce4510e51`; 16 files,
  +1,257 −53); api `9b33287` through `gate-commit.sh api --owner D-1579` 21:22:35–21:23:24 UTC (ruff, mypy, one alembic
  head `d1579b7e2c44`, the contract gate; pass stamp `api-20cbca2e0888`; 5 files, +18 −17). The QT of 19:03–19:29 ran
  on api `1bda459`; the patch changes text only (descriptions, one message, a docstring), no figure or shape.
- **Cleanup:** the stages `p4-app` and `p4b-api` byte-compared with the committed trees and deleted (`p4-api` and
  `p4-mig` earlier); the throwaway `fx.equip.20261231194802` and its workspace `fx.p4.20261231194852` purged by name
  (`purge-bench-accounts.py --only … --purge`, 21:39:25–21:39:46 UTC: 1 account, 1 workspace, 0 refused; the founder's
  `fx.mcptest.20261230115557` untouched); the Claude Code server entry removed, its run files and the sign-in's output
  deleted; the browser parked on `about:blank`, the session server ended on its own clock; the Playwright MCP's scratch
  snapshots and console logs of the day deleted from `.playwright-mcp/`; the 17 screenshots stay in
  `intelcost-infra/morning-report-2026-12-31/` (out of git, D-1259). The fold dump of 11:04 UTC is kept.
- **MCP impact:** new tool (`start_run`); changed tool (`update_run`, `get_runs`, `claim_run`, `list_workflows`,
  `get_workflow`, `get_guide`); contract 1.6.1 (1.6.0 in `1bda459`, then the wording patch), 34 tools. **Open for the
  founder:** the eight `use_when` texts (plan §10.7) await his review; the `founder-active.sh` half of D-1576 awaits his
  yes; his hand test of api `82b6165` is still owed. Nothing pushed.

### Piece 4 follow-up: his review (D-1580) and the founder-active fallback (D-1576), 2026-12-31

- **His six items (pasted 2026-12-31 after the piece 4 report):** 1 the "Use this when" texts approved with two edits, and
  a change copied from a similar priced item marked "copied from <item>"; 2 money as currency with the project's symbol
  and thousands separators; 3 `founder-active.sh`: confirm when the api writes its agent line, add his fallback, save on
  his yes, run the QT, commit infra; 4 the migration proof, then push everything unpushed; 5 the fixture-suite question,
  plan only; 6 then piece 5, then D-1577. Logged as D-1580 (items 1 and 2) and the D-1576 amendment (item 3).
- **Api (stage `p4c-api`, 6 files):** `changes.py`: `copied_from` on `SubItemsPayload` and `ComponentsPayload` (the uuid
  of the similar priced item the rows follow), checked by `_copied_from` (the item must exist in the same project and not
  be the item itself; refused on a component `remove`), stored in the payload as `{uuid, name}` and flagged `copied`;
  `guide.py` topic `changes` documents it; `find-legends.md` and `add-sub-items-and-cost-components.md` at `version: 2`
  with the reworded `use_when` (step 3 of the latter names `copied_from`); `registry.py` 1.7.0 with the changelog line;
  `contract.json` regenerated ("MCP contract: recorded 34 tools at 1.7.0", a minor: two optional inputs, one flag value).
  `api-apply.sh check` passed (`08b2ca20a4c1d962e25b`, 22:57:42–23:00 UTC: ruff, format, mypy, one head `d1579b7e2c44`,
  the imports, the contract gate, all 0); applied 23:02:28 UTC, the api answered again 23:03:10 UTC.
- **App (stage `p4c-app`, 3 files):** `RunsTab.tsx` and `ReviewAiWork.tsx` show money through `formatMoney` under the
  project's currency (`useCurrency`), signed ("+$3,189.96"); `ReviewAiWork.tsx` marks a change whose payload carries
  `copied_from` with `copied from <item>` (`data-ai-copied-from`, amber, title "Copied from a similar priced item: check
  it closely") and drops the raw `copied` flag chip beside it; `api.ts` labels the flag "Copied from a similar item"
  elsewhere. `app-apply.sh check` passed (`d2ac27b129509387e342`, 22:52–22:55:46 UTC, tsc and eslint 0); applied
  23:02:06 UTC.
- **`founder-active.sh` (D-1576, item 3):** the api writes `agent: mcp …` once per JSON-RPC call, after `_handle`
  returns, for every signed-in request: tool errors, protocol errors and exceptions inside the dispatch included
  (`_handle` catches every exception). Three paths skip it: a forbidden Origin (403, before auth), a missing or invalid
  bearer (401; an `AgentCallLog` "(sign-in)" row only), and an exception before `_handle` runs (authenticate or the body
  read). So his fallback: a `POST /mcp` access line with no `agent: mcp` line within 5 s counts as presence for 5 minutes
  under the label "an AI app on /mcp (no agent line)"; GET and DELETE still count as nothing. Saved 22:56:55 UTC on his
  yes (item 3; the final diff is in the report). The first `api-apply.sh check` that ran it read the file while `cp` was
  still writing it and failed on a half-written node block; the next check, on the whole file, passed. Proven live at
  23:13:18 UTC: one `curl -X POST /mcp` with no bearer answered 401, the api log held its access line and no agent line,
  and founder-active answered "ACTIVE an AI app on /mcp (no agent line): a request at 23:13:18 UTC, under 5 min of
  quiet" (exit 1) beside the smoke's own "ACTIVE Claude Code on /mcp: 6 write tool calls, the last 23:12:16 UTC (8
  calls)". The smoke's 10 signed-in calls (2 `none`, 2 `presence`, 6 `edit`) each had their agent line within 15 ms of
  the access line.
- **Smoke (D-1550, by hand through Claude Code; the setup recorded, D-1321):** throwaway `fx.equip.20261231230617`
  signed in through the guarded browser (session server from 22:52 UTC; the guard had passed in this browser);
  `copy-setup.js` (scratch, run from the signed-in page) built the workspace `fx.copy.20261231230833`
  (`04944e54-8581-46b7-b608-5fe2bfd13d06`; AI apps and suggesting allowed by its owner), the project "zz copied-from
  smoke D-1580" (`edb93613-c8b9-4289-b70d-05f0842170c1`) with a blank 8.5 x 11 in page (`73f7fc26-e2d6-4ab8-abf2-
  37752a348312`, 612 x 792 pt) at 0.1 ft a point, the bid package "Site", the SF items "Slab on grade"
  (`vertices_json` `[[0.1,0.1],[0.4,0.1],[0.4,0.3],[0.1,0.3]]`, page fractions: 290.8224 SF) with the sub-item Vapor
  barrier `parent * 1.1` SF and a material component CMU block, unit pricing, `parent * 1.125` EA, picked from the
  workspace price "Smoke CMU block" (`fx-smoke-cmu-20261231230833`, $3.25 an EA), and "Paving"
  (`[[0.1,0.5],[0.7,0.5],[0.7,0.8],[0.1,0.8]]`: 872.4672 SF, nothing on it); a second project with one item ("Elsewhere
  slab") for the wrong-project refusal; one run of `builtin:add-sub-items-and-cost-components` on Paving. (The first
  pass drew the rectangles in points, 290,822,400 SF: the run removed, the items deleted and redrawn as fractions,
  `copy-fixup.js`.) Claude Code (`claude -p`, the local server entry `p4bench`, signed in through the consent page as
  the throwaway with suggest access on that one workspace, 23:09:48 UTC; `claude mcp remove` at 23:13) ran 23:11:33–
  23:12:32 UTC, 9 turns: `get_guide changes` (the copied_from paragraph served), `get_runs`, `claim_run` (Working, lease
  to 23:26:49); the three refusals verbatim: "copied_from names the item itself; name the item copied.
  (invalid_arguments)", "copied_from names no item f89acb89-… in this project. (not_found)" for the other project's
  item, and the same for `00000000-0000-0000-0000-000000000001`; then the real set `fdd91383-4ab4-48c7-a18d-c10d079b8d4e`
  "Copy the Slab on grade pattern to Paving", 2 changes, both flagged `copied` (sub_items; a cost_components add priced
  $3.25 from the workspace price); `update_run` done, label "Ready to review", 1 pending set. In the browser the Runs
  tab row read "2 changes, +$3,189.96 direct cost" (`p4r-01-runs-price-effect.png`; 872.4672 x 1.125 x $3.25), and
  Review AI work showed both changes marked "copied from Slab on grade" with "Direct cost $1,063.32 → $4,253.28
  (+$3,189.96) · Bid total $1,286.62 → $5,146.47 (+$3,859.85)" (`p4r-02-review-copied-from.png`). Nothing accepted.
- **Reload windows:** the app dev server 23:02:06 UTC (seconds); the api 23:02:28–23:03:10 UTC. founder-active quiet
  before each (23:01:51 and 23:02:13 UTC).
- **Found in the smoke and fixed before the app commit:** Review AI work's generic diff rows repeated the mark as
  "copied from: none → name Slab on grade"; `copied_from` joined the keys the diff leaves out (`HIDDEN`), the stage
  checked again (`057c68de1c21e955dc9d`, 23:24:30–23:28:50 UTC), applied 23:29:12 UTC and re-checked in the browser
  (the two marks, no "copied from:" row; `p4r-03-review-copied-from-after-hide.png`).
- **Commits (both on `umer-dev`):** api `23f9396` through `gate-commit.sh api --owner D-1580` 23:23:05–23:23:52 UTC
  (ruff, format, mypy, one head `d1579b7e2c44`, the contract gate, all 0; pass stamp `api-7463d2572c5f`; 6 files, +66
  −13); app `5a0a689` through `gate-commit.sh app --owner D-1580` 23:30:41–23:42:13 UTC (data_files, round_dots, lint,
  typecheck, build all 0; pass stamp `app-ad7f05103528`; 3 files, +42 −17). The migration proof `migration-proof.sh
  --owner D-1579` 23:29–23:31:25 UTC: staging `17109108df7d` merged; upgrade, check and heads 0; the bench at head
  `d1579b7e2c44`; the schema 6,394 lines with 0 differing; stamp `migproof-7463d2572c5f`. The quantity table
  (`QT_OWNER=D-1580`) 23:43:55–00:07:05 UTC, exit 0: 344 rows passed, the change-set rows 122 checks and 56 in-process
  MCP calls all right, stamp `qt-1fa29ee8a2ad`.
- **Pushed on his item 4 (2027-01-01):** `gate-push.sh api --owner D-1580` 00:07:39–00:07:54 UTC, `origin/umer-dev`
  `d93b0fd..23f9396` (081bc9a, 1bda459, 9b33287, 23f9396); `gate-push.sh app --owner D-1580` 00:08:03–00:08:13 UTC,
  `4d474ae..5a0a689` (7e71a15, a20f659, 5a0a689); infra (`founder-active.sh` and the mirror with these records) with the
  commit noted below.
- **Cleanup:** the throwaway `fx.equip.20261231230617` and its workspace `fx.copy.20261231230833` purged by full email
  (`purge-bench-accounts.py --only <email> --purge`, 23:43:33–23:43:52 UTC: 1 account, 1 workspace, 0 refused; the
  founder's `fx.mcptest.20261230115557` untouched; a first try with the bare stamp matched nothing); the stages
  `p4c-api`, `p4c-app` and `d1576-infra` byte-compared with the committed trees and deleted; the Claude Code server entry
  removed, its run and sign-in files deleted; the browser parked on `about:blank`, the session server ended on its own
  clock at 23:52 UTC; the Playwright MCP's scratch files of the day deleted; the three `p4r-*` screenshots stay in
  `intelcost-infra/morning-report-2026-12-31/` (out of git, D-1259).
- **MCP impact:** changed tool (`propose_estimate_changes`, `preview_estimate_changes`: `copied_from` on two payloads
  and the flag `copied`; `list_workflows`, `get_workflow`: two `use_when` texts; `get_guide`: the `changes` topic);
  contract 1.7.0, 34 tools. **Open for the founder:** his hand test of api `82b6165` is still owed (on the remote with
  everything else; it must precede any staging promotion that includes it); the other six `use_when` texts stand as
  approved; piece 5 next, then D-1577.

### Piece 5: the MCP prompts, the Claude skill zip, "Download for Claude" (D-1582), 2026-12-31 (2027-01-01 UTC)

- **Opened** on the founder's item 6 ("then piece 5 (MCP prompts, skill zip, Download for Claude), then D-1577"). Logged
  as D-1582 before building; its eight readings are his to strike.
- **Api (stage `p5-api`, 11 files).** New `agent/prompts.py`: `listing()` (`start-my-runs` first, then one prompt per
  IntelCost workflow file in the files' order: review-estimate, review-takeoff, add-sub-items-and-cost-components,
  assign-crews-and-production, build-an-assembly, price-with-my-lists, find-legends, verify-scale; each named by its
  slug, titled by its title, described by its Use this when, with the optional arguments `project` and `scope`, text of at
  most 200 characters) and `get(name, arguments)` (one user message: the row's Copy prompt phrase, the scope when given,
  then the sentence that says to `start_run` it as `builtin:<slug>`, follow the steps the run returns, report with
  `update_run` and ask with `waiting_for_you` rather than guess; with no project, to ask which project first; `start-my-
  runs` returns the card's phrase and the `get_runs`, `claim_run`, `update_run` flow); `PromptError` with the codes
  `unknown_prompt` and `invalid_arguments`. `agent/mcp.py`: the `prompts: {listChanged: false}` capability, `prompts/list`
  (the stateless shape adds `ttlMs` 300,000 and `cacheScope` public), `prompts/get` (a `PromptError` logs
  `protocol_error` with its code and answers -32602, status 400 in the stateless shape as an unknown tool does). New
  `agent/skill.py`: `GET /agent/skill.zip` (public, `TransactionalRoute`, out of the schema; the zip built in memory on
  each request, `ZIP_DEFLATED`, fixed entry dates, mode 0644; `Content-Disposition: attachment;
  filename="intelcost-workflows.zip"`, `Cache-Control: public, max-age=3600`, the ETag the body's SHA-256 prefix):
  `intelcost-workflows/SKILL.md` (front matter `name`, `description` of 480 characters, `metadata` with the server
  version; 68 lines: what IntelCost is, how to connect with this environment's MCP address, the two ways to start, the
  eight workflows with their Use this when and a link each, the rules), `reference/<slug>.md` per workflow (Use this
  when, folder, returns, tools, defaults, the steps) and `reference/guide.md` (the server instructions, every `get_guide`
  topic, the 34 tools in a table); 18,803 bytes, 10 entries. `agent/contract.py`: the snapshot gains `prompts` (name,
  title, description, arguments) and the compare refuses a prompt removed or renamed or an argument made required, the
  missing-parts check covers a prompt's title, description and argument descriptions; `contract.json` regenerated
  ("recorded 34 tools and 9 prompts at 1.8.0"). `agent/guide.py`: the `workflows` and `runs` topics name the prompts and
  the skill as one-line starts that carry no steps. `agent/registry.py`: `SERVER_VERSION` 1.8.0 with its changelog line.
  `agent/schemas.py`: `ConnectionRead.skill_url`; `agent/urls.py`: `skill_url()`; `agent/app_routes.py` fills it;
  `main.py` mounts `agent_skill_router` beside the other three under `agent_enabled`.
- **App (stage `p5-app`, 4 files).** `agent/api.ts`: `AgentConnection.skill_url`. `agent/workflows/WorkflowsPanel.tsx`:
  the connection read (`agentKeys.connection`) and, in the header before the Connected state, the link "Download for
  Claude" with the download glyph (`data-ai-skill-download`; `href` the api's `skill_url`, a plain `download` link,
  `shrink-0 whitespace-nowrap` so it never wraps beside a long connection name). `agent/HowToConnect.tsx`: the prop
  `skillUrl` and, after the Claude card's steps, the line "Optional: Download for Claude, a skill with IntelCost's
  workflows and guide. In Claude, open Plugins (Customize on an older sidebar) and upload it, with code execution on;
  Claude then knows the workflows before it calls IntelCost." (`data-ai-skill-note`; Claude's help center, read
  2027-01-01: skills on Free, Pro, Max, Ultra, Team and Enterprise, code execution required, uploaded under Plugins or
  the older Customize › the skills list; the capitalised word in D-1579 10's list stays out of the text).
  `pages/SettingsAiAgents.tsx` passes `skillUrl`.
- **Infra.** `drives/qt-changes-d1572.py`: three rows after `changes-tools-list`: `prompts-list` (the sorted names equal
  the contract's prompts), `prompts-get-find-legends` (`prompts/get` with the project "fx.qt-changes project" answers 200
  with the text naming the workflow, the project, `start_run` and `builtin:find-legends`) and `prompts-get-unknown`
  (`no-such-prompt`: status 400, -32602).
- **Checks.** The contract-write helper (a gated `docker run` of the bench api image on the stage) 01:25:08–01:30:13
  UTC: ruff format 0, mypy 0, write 0, check 0 (ruff check found five lines over 100 characters, rewrapped);
  `api-apply.sh check` 01:30:57–01:36:09 UTC passed (`bbaa7ffe7df5aa97c438`: ruff 0, format 0, mypy 0, one head
  `d1579b7e2c44`, imports 0, contract 0); `app-apply.sh check` 01:24:51–01:30:35 UTC passed (`b2308339dd40fcaf4e1a`,
  tsc 0, eslint 0), and again after the header link's `whitespace-nowrap` and the two texts' rewording 02:02:04–02:07:15
  UTC (`821d3991c27839c180d7`, tsc 0, eslint 0). Applied after founder-active answered quiet each time: api 01:37:25–
  01:37:32 UTC, the api answering again at 01:38:29 (the reload window 01:37:32–01:38:29 UTC); app 01:39:15–01:39:20 UTC
  and the reworded stage 02:12:10–02:12:18 UTC (the dev server's reload each time, after the quantity table released its
  locks).
- **Smoke by hand (D-1550 3, hard rule 8; the setup recorded, D-1321).** The throwaway `fx.equip.20270101013958` signed
  in through the guarded browser (session server from 01:34 UTC; the guard had passed in this browser; the first
  `page.goto` timed out at 30 s right after the app apply, the retry passed). `p5-setup.js` and `p5-token.js` (scratch,
  run from the signed-in page; the first failed after its writes on the sandbox's missing dynamic import, the second
  re-found them) built the workspace `fx.p5.20270101014055` (`8c2e6fea-775b-4ff8-ab72-4673cdc4d375`, AI apps allowed by
  its owner), the project "zz piece 5 smoke D-1582" (`39d79baf-8271-4349-ab4e-5e1c648c546c`, no sheets) and an AI
  app's own sign-in through the QT drive's flow (client "fx.p5 inspector 20270101014137", view access on that one
  workspace; the access token in a private file, deleted after). **MCP Inspector CLI 2.5.0** (`--cli --transport http`,
  `MCP_AUTO_OPEN_ENABLED=false`, stderr to a file), 01:42:07–01:43:06 UTC: `prompts/list` answered the nine prompts in
  the order above with `project` and `scope` optional and every title and description; `prompts/get find-legends` with
  `project=zz piece 5 smoke D-1582` and `scope=the sheets A1 to A3` answered its Use this when as the description and
  the one user message `Run my IntelCost workflow "Find Legends" on the project "zz piece 5 smoke D-1582". Stay inside
  the sheets A1 to A3. Start it with start_run (workflow builtin:find-legends) so it shows in my Runs tab, follow the
  steps the run returns with the IntelCost tools, report with update_run, and when you need my answer report status
  waiting_for_you with your question rather than guess.`; `prompts/get start-my-runs` the card's phrase and flow; an
  unknown prompt the error `Unknown prompt: no-such-prompt.` on stderr; no header echoed. **The skill zip** by `curl`:
  200, the attachment name, the hour's cache, ETag `"8de97dae2c55dc1cf3d018c8e8174266"`, 18,803 bytes, 10 entries,
  SKILL.md 68 lines, guide.md with the 34 tool rows. **The guarded browser** (`p5-smoke.js`, 01:53–01:54 UTC): the
  project page with `?ai=runs` at 1600 × 900 shows the toolbar button and the panel, its header's "Download for Claude"
  (`href` `http://localhost:8000/agent/skill.zip`) downloads `intelcost-workflows.zip`, read back as the same 10 entries
  and the same SHA-256 (`8de97dae…6d9e94a82eb426`) as the `curl` copy; Settings › AI agents' Claude card carries the
  note and the same link; `p5-01`, `p5-02` (both retaken 02:14–02:15 UTC after the reworded stage was applied, so they
  show the committed text; the first `page.goto` after that apply timed out at 30 s, the retry passed). The script's
  first two tries failed on the script itself: it
  looked for the panel one second after the toolbar, before the two reads that offer it (the capabilities, then the
  workspace's AI setting) had answered under the quantity table's load; it now waits for the panel or the button, not a
  clock (D-1321's "wait on what the page shows").
- **Quantity table** (`QT_OWNER=D-1582`, after the api and app applies) 01:39:57–02:11:47 UTC, exit 0: 344 rows, both
  engines equal on 340, the MCP rows 278 checks and 124 calls all right, the change-set rows now 125 checks and 59
  in-process MCP calls (the three prompt rows added to piece 4's 122 and 56) all right, no failure lines; stamp
  `qt-3f12622f5213`.
- **Commits (`umer-dev`, not pushed; the founder's word):** api `8c719f8` (`gate-commit.sh api --owner D-1582`
  02:12:51–02:14:03 UTC: ruff 0, format 0, mypy 0, one head, the contract ok at 1.8.0; pass stamp `api-167352898555`;
  11 files, +555 −19, `prompts.py` and `skill.py` new); app `084df64` (`gate-commit.sh app --owner D-1582` 02:15:13–
  02:28:29 UTC: lint 0, typecheck 0, build 0; pass stamp `app-21f6bcf525f3`; 4 files, +27 −2). Infra: the mirror and
  `drives/qt-changes-d1572.py` in the commit noted in the report.
- **Cleanup:** the throwaway `fx.equip.20270101013958` and its workspace `fx.p5.20270101014055` purged by full email
  (`purge-bench-accounts.py --only <email> --purge`, 02:17:43–02:18:06 UTC: 1 account, 1 workspace, 0 refused; the
  founder's `fx.mcptest.20261230115557` untouched); the stages `p5-api` and `p5-app` byte-compared with the committed
  trees and deleted; the AI app's token file deleted right after the Inspector run; the Playwright MCP's scratch
  scripts (`p5-setup.js`, `p5-token.js`, `p5-smoke.js`), its console logs, snapshots and download copies deleted; the
  `curl` copy of the zip and its extraction deleted; the browser parked on `about:blank`, the session server ending on
  its own clock at 02:34 UTC; `p5-01` and `p5-02` stay in `intelcost-infra/morning-report-2026-12-31/` (out of git,
  D-1259).
- **MCP impact:** workflow update (no tool changed; the contract 1.8.0 adds the nine prompts and the skill download).
  **Open for the founder:** his hand test of api `82b6165` is still owed; the D-1582 readings are his to strike; D-1577
  next.
