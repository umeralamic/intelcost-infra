# F58 Phase 3: AI Workflows and Runs

**Status:** in progress since 2026-12-31, on the founder's word after the Phase 2 push ("start Phase 3 per plan §10, one
report per piece"). Built in five pieces, in the plan's order, each with its gates, the quantity table, a smoke and a
report; committed locally on `umer-dev`, pushed only on his "push". **Decision:** D-1578 (the pieces, the data model
made exact, scopes and rights, versions, defaults, the run mechanics). **Plan:**
[MCP_AI_APPS_PLAN.md](MCP_AI_APPS_PLAN.md) §10 (labels D-1547, button D-1546, files D-1548, runs D-1554), §11 safety.
**Owed from before:** the founder's hand test of api `82b6165` precedes any staging promotion that includes it.

## The pieces

| # | Side | What | Contract |
|---|---|---|---|
| 1 | api | Migration `d1578a9c4e21`: `agent_workflow_folder`, `agent_workflow`, `agent_workflow_version`, `agent_run` (schema only, new tables only). The eight IntelCost workflow files under `app/features/agent/workflows/<folder>/<slug>.md` (D-1548), read by `agent/workflows.py`; the contract gate refuses one that names a missing tool. Tools `list_workflows` and `get_workflow`; `get_guide` topic `workflows`. The panel's workflow routes: the tree, create, read, update, delete, versions, restore, duplicate, folders | 1.4.0, 30 tools |
| 2 | api | Runs: `agent/runs.py` (queue with the defaults resolved per project, claim with a 15-minute lease, update, expiry, cancel, retry, remove, list), tools `get_runs`, `claim_run`, `update_run`, a `run` input on `propose_estimate_changes` and `propose_assembly` so a run's sets carry `run_uuid`; the run routes; `agent.run.changed`; the beat task `expire_agent_runs`; a decision on a run's last pending set finishes the run | 1.5.0, 33 tools |
| 3 | app | The toolbar button "AI Workflows" (D-1546; the one exception to D-1425), the panel (`FloatingPanel`, `Tabs` with counts), the Workflows tab: the shared tree (`components/ui/tree.tsx`), the three groups, search, "+" Folder and Workflow, the row menu (Edit, Duplicate to workspace, Duplicate to mine, Move, Delete, History), the editor (Name, Instructions, Defaults, What to return), versions with Restore; Settings › AI agents' "Set up AI Workflows" | none |
| 4 | app | The Runs tab: tick workflows, pick the scope, "Send to AI"; rows with status, app, progress, result, error, live on `agent.run.changed`; Cancel, Retry, Review (Review AI work on the run's sets), Remove | none |
| 5 | api, app | The MCP prompts from the workflow files (`prompts/list`, `prompts/get`), `get_guide` wording for runs, the Claude skill zip built by the api (never committed, D-1259) and "Download for Claude" in the panel | prompts capability; tools unchanged |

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
