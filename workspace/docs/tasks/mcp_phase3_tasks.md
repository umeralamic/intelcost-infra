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
