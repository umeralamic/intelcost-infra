"""D-1572 (F58 Phase 2, change sets), quantity-table rows: a set proposed over MCP and decided in the app.

    python drives/qt-changes-d1572.py        (the rows; a summary on stderr, one JSON line on stdout)
    python drives/qt-changes-d1572.py clean  (what a run that stopped short left behind)

`./quantity-table.sh` runs the first after the MCP rows (D-1550). In the api's own process (httpx over ASGI: the real
routes, the real database, the real bench bucket for the blank page), on throwaways made here and removed at the end:
account `fx.qtchanges.<stamp>@bench.intelcost.io`, workspace `fx.qt-changes.<stamp>` with one project, one blank page
(its files deleted under the workspace's prefixes), one price list item, one assembly saved from a source item, a
second bid package, and one registered client `QT change sets <stamp>`.

The sign-in is the real one with View and suggest changes: the client registered (RFC 7591), /oauth/authorize asking
both scopes, the consent read while AI apps are off (`apps_off`), the owner's switch turned on, consent approved
`suggest`, the code exchanged with its PKCE verifier; tools/list names the contract's tools, the three write tools
included. Then the rows of D-1572 8:

- `propose_estimate_changes` before the owner allows suggested changes is refused `suggest_off`; the switch on, a set
  of six changes on the AI twin (a material component added with a price pick, a price pick on a material component,
  a labour component's crew and production with a spread, a classification, an applied assembly, a sub-item list) is
  pending and leaves the item byte-identical (its detail, sub-items, components, spread, rates and history).
- A second set (a classification and a workspace crew) is pending; a set whose bid packages leave the item out is
  refused `outside_bid_package`; the second set withdrawn (`withdraw_change_set`, idempotent), the crew never made.
- The first set accepted through the app route lands every change through the commands: the AI twin equals the hand
  twin, on which the same six edits were made through the routes a person uses, in the same order (components, the
  spread, classification, the applied-assembly marks, the line's rates, sub-items); the item's history carries `via`
  naming the set.
- The set undone restores the AI twin to its state before the set (uuids aside); the set reads `undone`.

Then the rows of D-1573 8, proposed assemblies on the same rails (a second source item with a sub-item, a component on
the sub-item priced from the list and a labour component on top, saved as an assembly by the app's route):

- `propose_assembly` form `new` with the same parts is pending: its row reads in full through `GET …/assembly/{uuid}`
  (`pending`), and is out of the library, of `list_assemblies`, of Apply and where-used, and of `get_assembly` by name;
  accepted, it is live and listed, and applied to a twin it equals the hand-made assembly applied to another (the
  assembly marks aside); `get_assembly` reads it with its sub-items, components and where-used; the set undone deletes
  it and the twin keeps its copies.
- Form `from_item` on the same source accepted equals the hand-made assembly (uuids, name and times aside); undone, gone.
- Form `edit` of the hand-made assembly by name (a new name, a sub-item kept by name and one added, the components
  replaced, tags) leaves the live assembly untouched while pending; accepted, the live row keeps its uuid and the kept
  sub-item its uuid, the pending row is gone, `list_assemblies` shows the new sub-items; undone, the assembly reads as
  before the edit (the components' uuids aside).
- A rejected and a withdrawn proposal leave no row; a priced proposal with no price and no crew carries `missing_price`
  and `no_crew`; a folder and a classification land on the pending row; a `{ref:…}` formula, a key not of the form and
  an unknown folder are refused `invalid_arguments`; an edit of a starter assembly `starter_read_only`.
- A component's formula reads QTY, its host's net quantity, as the app's component env does: a proposed assembly's
  component `ceil(QTY / 8)` is pending with the formula kept; a component formula that does not read (`QTY *`) is
  refused `invalid_arguments` in an assembly and in a `cost_components` change alike, and QTY in a sub-item's formula
  is refused, since a sub-item never has it.
- The throwaways are removed.

Then the rows of D-1574 11, the computed figures through the takeoff runner (plan §9.7):

- `get_estimate_summary` answers the project's totals (pricing rules 2 on a new project); the five priced changes
  previewed as drafts (`preview_estimate_changes` with `changes`, nothing proposed) move the direct cost by the
  hand-worked figure for the shapes: materials 0.1 + 1 + 1 times the 290.8224 SF rectangle at 12.5 with the line's SF
  wastage, and the Masons' crew at 290.8224 / 50 crew-hours times 48 times the crew's heads (the applied assembly's
  crew carries roles without a wage in a workspace with no wage set, D-747: flagged "missing data: wage for …", priced
  nothing); the twin is the line that moved, by the same figure; nothing landed. `list_estimate_lines` and
  `check_estimate` carry the same computed total and the twin's figures and attention; `run_calculate` on a page with no
  saved Calculate is refused `no_calculate`.
- Just before the first set is accepted: `get_estimate_summary` with `include_pending` names the set with its six changes
  and the summary with them applied; `preview_estimate_changes` on the pending set reads "before" equal to the summary
  and "after" equal to the summary with the set applied; the set accepted, the summary equals that "after" to the cent
  and beyond (the same engine on the same rows); nothing landed from either preview.

Then the rows of D-1578 6 and D-1579 (Phase 3 pieces 2 and 4), the runs, on the same throwaway:

- Every IntelCost workflow in `list_workflows` carries `use_when`. Two runs added through the app's route wait at
  positions 1 and 2; the order route puts the second first and `get_runs` shows it; an unnamed `claim_run` takes the
  top (the second), Working on attempt 1; `update_run` with a question but no `waiting_for_you` is refused
  `invalid_arguments`; with `waiting_for_you` the run reads Waiting for you with the question, in the tool's answer and
  in the app's list, its lease cleared; the next unnamed `claim_run` passes it over and takes the other, a third finds
  nothing waiting; `update_run` status `working` resumes it with the question cleared and attempts unchanged;
  `start_run` with a workflow by slug and a sheet scope answers a Working run at position 3, `started`.
- A set proposed for a run carries the run on the app's change-set read and counts on the run; the run's effect route
  equals the set's own effect route, and is refused `not_pending` for a run with no set awaiting review; the run
  reported done reads Ready to review, then Done once the set is withdrawn; a done run cannot be cancelled and a
  working run cannot be removed (409 each); the started run cancelled refuses the AI's next report `not_working` and is
  removed; the other two end done and nothing awaits review.

The two engines read those stored inputs and nothing else (D-1572 8): identical inputs are identical lines in both;
the totals are compared with the grid's by hand (`drives/runner-compare-d1574.py`). stderr: this side's FAIL lines and
its summary. stdout: one JSON line with the counts. An api without the AI apps feature or with AGENT_ENABLED off prints
one SKIPPED line. The guard is imported first.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import asyncio
import base64
import hashlib
import importlib.util
import json
import os
import random
import secrets
import sys
import uuid as uuid_module
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

FOUNDER = {e.lower() for e in guard.FOUNDER_EMAILS}
STATELESS = "2026-07-28"
META = {"io.modelcontextprotocol/protocolVersion": STATELESS, "io.modelcontextprotocol/clientCapabilities": {}}
REDIRECT = "http://127.0.0.1:45814/callback"
CLIENT = "QT change sets "
EMAIL_PREFIX = "fx.qtchanges."
WORKSPACE_PREFIX = "fx.qt-changes."
RECT = [[0.1, 0.1], [0.4, 0.1], [0.4, 0.3], [0.1, 0.3]]
"""The twins' one shape, in page fractions: the same quantity on both."""
RATE_FIELDS = (
    "wastage_pct_override",
    "unit_man_hours",
    "hourly_wage",
    "unit_material_cost",
    "unit_equipment_cost",
    "equipment_cost",
    "subcontract_cost",
    "notes",
)
SPREAD_FIELDS = ("prod_per_day", "prod_unit", "company_activity_id", "tier_id", "user_edited", "note")
DROP_COMPONENT = {"uuid", "item_uuid", "created_by_uuid"}
"""What two equal components on different items differ in."""
CHILD_KEYS = ("formula_text", "unit", "unit_pinned", "classification_ref_id", "position", "effective_quantity", "formula_qty", "formula_error")
ITEM_KEYS = ("classification_ref_id", "class_folder_uuid", "applied_assembly", "applied_assembly_uuid", "unit", "effective_quantity", "is_locked")
ASSEMBLY_DROP = {"uuid", "name", "created_at", "pending", "proposed_for"}
"""What two equal assemblies saved from the same item differ in."""


def err(line: str) -> None:
    print(line, file=sys.stderr, flush=True)


async def remove(workspace_uuids: list[str], emails: list[str], client_ids: list[str]) -> tuple[int, tuple[int, int, int]]:
    """The throwaways gone: each `fx.qt-changes.` workspace's page preparation settled, every prefix of it cleared, its
    row deleted (its rows cascade: the change sets and changes included); the accounts' call log rows, then the accounts
    (their grants and tokens cascade); the registered clients. Returns the files left and what is left of each."""
    from sqlalchemy import delete, select

    from app.core import storage
    from app.database import SessionFactory
    from app.features.agent.models import AgentCallLog, OAuthClient
    from app.features.auth.models import User
    from app.features.deletion import erase
    from app.features.drawing.models import RenderJobState, SheetRenderJob
    from app.features.workspace.models import Workspace

    files = 0
    ids = [uuid_module.UUID(str(u)) for u in workspace_uuids]
    users = [e for e in emails if e.startswith(EMAIL_PREFIX) and e.lower() not in FOUNDER]
    clients = [c for c in client_ids if c]
    async with SessionFactory() as session:
        found = (await session.execute(select(Workspace.id, Workspace.uuid, Workspace.name).where(Workspace.uuid.in_(ids)))).all() if ids else []
        for ws_id, ws_uuid, name in found:
            if not name.startswith(WORKSPACE_PREFIX):
                continue
            for _ in range(90):
                busy = await session.scalar(
                    select(SheetRenderJob.id)
                    .where(SheetRenderJob.workspace_id == ws_id, SheetRenderJob.state.in_([RenderJobState.QUEUED, RenderJobState.RUNNING]))
                    .limit(1)
                )
                if busy is None:
                    break
                await asyncio.sleep(2)
            prefixes = erase.workspace_prefixes(ws_uuid)
            for prefix in prefixes:
                storage.delete_prefix(prefix, workspace_uuid=ws_uuid)
            files += sum(len(storage.list_keys(prefix)) for prefix in prefixes)
            await session.execute(delete(Workspace).where(Workspace.id == ws_id))
        if users:
            user_ids = list(await session.scalars(select(User.id).where(User.email.in_(users))))
            if user_ids:
                await session.execute(delete(AgentCallLog).where(AgentCallLog.user_id.in_(user_ids)))
            await session.execute(delete(User).where(User.email.in_(users)))
        if clients:
            await session.execute(delete(OAuthClient).where(OAuthClient.client_id.in_(clients), OAuthClient.client_name.like(CLIENT + "%")))
        await session.commit()
        left_ws = len((await session.execute(select(Workspace.id).where(Workspace.uuid.in_(ids)))).all()) if ids else 0
        left_users = len((await session.execute(select(User.id).where(User.email.in_(users)))).all()) if users else 0
        left_clients = len((await session.execute(select(OAuthClient.id).where(OAuthClient.client_id.in_(clients)))).all()) if clients else 0
    return files, (left_ws, left_users, left_clients)


async def clean() -> int:
    """Every `fx.qt-changes.` workspace, `fx.qtchanges.` account and `QT change sets` client a run that stopped short left."""
    from sqlalchemy import select

    import app.models_registry  # noqa: F401
    from app.database import SessionFactory
    from app.features.agent.models import OAuthClient
    from app.features.auth.models import User
    from app.features.workspace.models import Workspace

    async with SessionFactory() as session:
        spaces = [str(u) for u in await session.scalars(select(Workspace.uuid).where(Workspace.name.like(WORKSPACE_PREFIX + "%")))]
        emails = list(await session.scalars(select(User.email).where(User.email.like(EMAIL_PREFIX + "%@bench.intelcost.io"))))
        clients = list(await session.scalars(select(OAuthClient.client_id).where(OAuthClient.client_name.like(CLIENT + "%"), OAuthClient.kind == "dcr")))
    files, left = await remove(spaces, emails, clients)
    print(f"Change-set throwaways removed: {len(spaces)} workspaces, {len(emails)} accounts, {len(clients)} clients; left {left[0]} workspaces, {left[1]} accounts, {left[2]} clients, {files} files")
    return 0 if (files, left) == (0, (0, 0, 0)) else 1


def shape_component(row: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in row.items() if k not in DROP_COMPONENT}


def shape_rates(line: dict[str, Any] | None) -> dict[str, Any]:
    return {k: (line.get(k) if line else None) for k in RATE_FIELDS}


def shape(snapshot: dict[str, Any]) -> dict[str, Any]:
    """A twin's state as it compares with the other twin's, or with its own earlier state: no uuids, no times. Its
    sub-items' components and rates too (D-1573: an assembly's component may sit on a sub-item)."""
    item = snapshot["item"]
    return {
        "item": {k: item.get(k) for k in ITEM_KEYS},
        "children": [{"name": c.get("name_base") or c["name"], **{k: c.get(k) for k in CHILD_KEYS}} for c in snapshot["children"]],
        "components": [shape_component(c) for c in snapshot["components"]],
        "child_components": [[shape_component(c) for c in group] for group in snapshot["child_components"]],
        "spread": [{k: s.get(k) for k in SPREAD_FIELDS} for s in snapshot["spread"]],
        "rates": shape_rates(snapshot["line"]),
        "child_rates": [shape_rates(line) for line in snapshot["child_lines"]],
    }


def unmarked(shaped: dict[str, Any]) -> dict[str, Any]:
    """A shaped twin without the applied assembly's marks: two twins placed from two assemblies compare (D-1573 8)."""
    return {**shaped, "item": {**shaped["item"], "applied_assembly": None, "applied_assembly_uuid": None}}


def assembly_parts(read: dict[str, Any], keep: bool) -> dict[str, Any]:
    """An assembly's full read (`GET …/assembly/{uuid}`) as it compares with another's saved from the same item (`keep`
    False: no uuids, name or times) or with its own earlier state (`keep` True: only the components' uuids are new).
    Each component names its sub-item by position."""
    children = [c["uuid"] for c in read["children"]]
    return {
        **{k: v for k, v in read.items() if keep or k not in ASSEMBLY_DROP},
        "children": [c if keep else {k: v for k, v in c.items() if k != "uuid"} for c in read["children"]],
        "components": [
            {k: v for k, v in c.items() if k not in ("uuid", "child_uuid")} | {"child": children.index(c["child_uuid"]) if c.get("child_uuid") else None}
            for c in read["components"]
        ],
        "equipment_links": [{k: v for k, v in link.items() if k != "uuid"} for link in read["equipment_links"]],
    }


def exact(snapshot: dict[str, Any]) -> str:
    """The same item before and after a pending set: everything it reads, uuids included, the history's length."""
    return json.dumps({k: v for k, v in snapshot.items() if k != "history"} | {"history": len(snapshot["history"])}, sort_keys=True, default=str)


async def run(out: Any) -> int:
    if importlib.util.find_spec("app.features.agent") is None:
        err("SKIPPED  change sets (D-1572): this api has no AI apps feature")
        out.write(json.dumps({"skipped": "no AI apps feature in this api", "checks": 0}))
        return 0
    import logging

    import httpx

    logging.disable(logging.INFO)  # no request lines: they name the throwaway ids
    logging.getLogger("app.features.auth.tier").setLevel(logging.ERROR)  # no country on the bench: expected

    import app.features.agent as agent_feature
    import app.models_registry  # noqa: F401
    from app.config import settings

    if not settings.agent_enabled:
        err("SKIPPED  change sets (D-1572): AGENT_ENABLED is off on this api")
        out.write(json.dumps({"skipped": "AGENT_ENABLED is off", "checks": 0}))
        return 0
    from sqlalchemy import select

    from app.database import SessionFactory
    from app.features.wage_calculator.scope import load_book
    from app.features.workspace.models import Workspace
    from app.main import app
    from app.wagecalc.rates import table_for

    contract = json.loads((Path(agent_feature.__file__).parent / "contract.json").read_text())

    stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    email = f"{EMAIL_PREFIX}{stamp}@bench.intelcost.io"
    if email in FOUNDER:  # never: the pattern cannot be a founder's, refused all the same
        raise SystemExit("qt-changes: a founder account")
    wrong: list[str] = []
    n = 0

    def check(rid: str, got: object, want: object) -> None:
        nonlocal n
        n += 1
        if got != want:
            wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")

    def differences(a: dict[str, Any], b: dict[str, Any]) -> list[str]:
        """Where two shaped states differ, one line a part, for a FAIL that says what."""
        out_: list[str] = []
        for key in a:
            if a[key] != b[key]:
                out_.append(f"{key}: {json.dumps(a[key], sort_keys=True, default=str)[:400]} != {json.dumps(b[key], sort_keys=True, default=str)[:400]}")
        return out_

    # A TEST-NET address per run, so the registration limit per address is not spent by the bench's own.
    transport = httpx.ASGITransport(app=app, client=(f"192.0.2.{random.randint(1, 254)}", 4000))
    client = httpx.AsyncClient(transport=transport, base_url="http://qt", timeout=120)
    workspace_uuid = ""
    client_id = ""
    calls = 0
    waited = 0
    try:
        password = "Qt-" + secrets.token_urlsafe(18)
        made = await client.post("/api/auth/register", json={"email": email, "password": password, "full_name": "QT change sets"})
        if made.status_code != 201:
            raise RuntimeError(f"register: {made.status_code}")
        app_token = (await client.post("/api/auth/login", json={"email": email, "password": password})).json()["access_token"]
        h = {"Authorization": f"Bearer {app_token}"}
        r = await client.post("/api/workspace", headers=h, json={"name": f"{WORKSPACE_PREFIX}{stamp}"})
        workspace_uuid = r.json()["uuid"]
        w = f"/api/workspace/{workspace_uuid}"
        project = (await client.post(f"{w}/project", headers=h, json={"name": "fx.qt-changes project"})).json()["uuid"]
        base = f"{w}/project/{project}"

        async def must(method: str, url: str, want: int, **kw: Any) -> Any:
            """A route a person's edit takes: its answer, or the failure it was."""
            r = await client.request(method, url, headers=h, **kw)
            if r.status_code != want:
                raise RuntimeError(f"{method} {url.split('/project/')[-1] if '/project/' in url else url.rsplit('/', 2)[-1]}: {r.status_code} {r.text[:200]}")
            return r.json() if r.content else None

        # One blank page, its size read when it is prepared, at 0.1 ft a point.
        made_sheet = await must("POST", f"{base}/drawing/sheet/new", 201, json={"name": "fx change sets page", "width_in": 8.5, "height_in": 11})
        sheet = str(made_sheet["sheet_uuid"])
        for _ in range(90):
            listed = {s["uuid"]: s for s in await must("GET", f"{base}/drawing/sheet", 200)}
            if listed.get(sheet, {}).get("width_pt"):
                break
            await asyncio.sleep(2)
        else:
            raise RuntimeError("the blank page has no size after 180 s")
        await must("PUT", f"{base}/drawing/sheet/{sheet}/scale", 200, json={"feet_per_pt": 0.1, "label": "0.1 ft per point"})

        # Two classification nodes (the tree seeded on its first read, D-58), a price list item, a crew of the book.
        nodes = sorted((x for x in await must("GET", f"{w}/classification", 200, params={"system": "csi"}) if not x.get("archived")), key=lambda x: x["sort_key"])
        if len(nodes) < 2:
            raise RuntimeError(f"{len(nodes)} classification nodes")
        node1, node2 = nodes[0], nodes[1]
        price = await must("POST", f"{w}/material-prices", 201, json={"mat_key": f"fx-qt-changes-{stamp}", "name": "QT change-set brick", "unit_price": 12.5, "sell_unit": "EA"})
        pick = {"item_uuid": str(price["uuid"])}
        async with SessionFactory() as session:
            ws_id = await session.scalar(select(Workspace.id).where(Workspace.uuid == uuid_module.UUID(workspace_uuid)))
            if ws_id is None:
                raise RuntimeError("the throwaway workspace has no row")
            book = await load_book(ws_id, session)
        table = table_for("commercial")  # a project with no type is commercial (scope._table)
        crew = next((c for c in book.crews_in(table) if c.members), None)
        if crew is None:
            raise RuntimeError(f"no {table} crew with members in the book")
        group = str(uuid_module.uuid4())
        crew_rows = [
            {
                "role": book.ref.crafts.get(code, {}).get("craft_name", code),
                "count": count,
                "hourly_wage": 48.0,
                "crew_code": crew.code,
                "craft_code": code,
                "crew_group": group,
                "crew_name": crew.name,
                "rate_source": "manual",
            }
            for code, count in crew.members
        ]
        craft = crew.members[0][0]
        production = {"crew": crew_rows, "production_rate": "50", "production_basis": "units_per_hr", "crew_day_hours": "8"}
        spread = {"prod_per_day": "400", "prod_unit": "SF", "user_edited": True, "note": "QT change sets"}

        async def make_item(name: str) -> str:
            body = {"name": name, "type": "sf", "unit": "SF", "sheet_uuid": sheet, "geometry": {"geom_type": "sf", "vertices_json": RECT, "sheet_uuid": sheet}}
            return str((await must("POST", f"{base}/takeoff/item", 201, json=body))["uuid"])

        async def add_component(item: str, fields: dict[str, Any]) -> dict[str, Any]:
            return dict(await must("POST", f"{base}/estimate/components", 201, json={"item_uuid": item, **fields}))

        def component_fields(row: dict[str, Any]) -> dict[str, Any]:
            """A component as `ComponentSave` takes it back: the read's fields the save knows."""
            from app.features.estimate.schemas import ComponentFields

            return {k: row[k] for k in ComponentFields.model_fields if k in row}

        # The source item: a material component priced from the list and a labour component with the crew, saved as an
        # assembly (its components come along, legacy's), on a classified item.
        source = await make_item("fx change-set source")
        await must("PATCH", f"{base}/takeoff/item/{source}", 200, json={"classification_ref_id": node1["uuid"]})
        await add_component(source, {"kind": "material", "name": "Assembly brick", "pricing_mode": "unit", "qty_formula": "parent", "unit": "SF", "material_pick": pick})
        await add_component(source, {"kind": "labor", "name": "Assembly crew", "pricing_mode": "unit", "qty_formula": "parent", "unit": "SF", **production})
        template = await must("POST", f"{w}/assembly/from-item", 201, json={"project_uuid": project, "item_uuid": source, "name": f"QT change-set assembly {stamp}"})
        check("changes-template-components", len(template.get("components", [])), 2)

        # The twins: the same shape, a material component without a price and a labour component without a crew.
        hand, ai = await make_item("fx change-set hand"), await make_item("fx change-set ai")
        twins: dict[str, dict[str, str]] = {}
        for item in (hand, ai):
            m0 = await add_component(item, {"kind": "material", "name": "Brick", "pricing_mode": "unit", "qty_formula": "parent", "unit": "SF"})
            l0 = await add_component(item, {"kind": "labor", "name": "Masons", "pricing_mode": "unit", "qty_formula": "parent", "unit": "SF"})
            twins[item] = {"m0": str(m0["uuid"]), "l0": str(l0["uuid"])}
        other_package = await must("POST", f"{base}/takeoff/layer", 201, json={"name": "QT other package"})

        async def snapshot(item: str) -> dict[str, Any]:
            detail = await must("GET", f"{base}/takeoff/item/{item}", 200)
            items = await must("GET", f"{base}/takeoff/item", 200)
            components = await must("GET", f"{base}/estimate/components", 200)
            spreads = await must("GET", f"{base}/estimate/spreads", 200)
            costs = await must("GET", f"{base}/estimate/costs", 200)
            history = await must("GET", f"{base}/takeoff/item/{item}/history", 200)
            lines = [x for x in costs["lines"] if x["item_uuid"] == item]
            children = sorted((x for x in items if x.get("parent_uuid") == item), key=lambda x: (x["position"], x["uuid"]))

            def of(host: str) -> list[dict[str, Any]]:
                return sorted((x for x in components if x["item_uuid"] == host), key=lambda x: (x["position"], x["uuid"]))

            return {
                "item": detail,
                "children": children,
                "components": of(item),
                "child_components": [of(c["uuid"]) for c in children],
                "spread": [x for x in spreads if x["item_uuid"] == item],
                "line": lines[0] if lines else None,
                "child_lines": [next((x for x in costs["lines"] if x["item_uuid"] == c["uuid"]), None) for c in children],
                "history": history,
            }

        # The sign-in, as an AI app makes it, asking View and suggest changes.
        verifier = secrets.token_urlsafe(48)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        reg = await client.post(
            "/oauth/register",
            json={
                "client_name": CLIENT + stamp,
                "redirect_uris": [REDIRECT],
                "token_endpoint_auth_method": "none",
                "grant_types": ["authorization_code", "refresh_token"],
                "response_types": ["code"],
            },
        )
        check("changes-signin-register", reg.status_code, 201)
        client_id = reg.json()["client_id"]
        state = secrets.token_urlsafe(12)
        r = await client.get(
            "/oauth/authorize",
            params={
                "response_type": "code",
                "client_id": client_id,
                "redirect_uri": REDIRECT,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "state": state,
                "resource": settings.agent_public_url,
                "scope": "intelcost.read intelcost.write",
            },
        )
        check("changes-signin-authorize", r.status_code, 302)
        request_id = parse_qs(urlsplit(r.headers.get("location", "")).query).get("request", [""])[0]
        consent = (await client.get(f"/api/oauth/request/{request_id}", headers=h)).json()
        check("changes-signin-access-options", sorted(consent.get("access_options", [])), ["suggest", "view"])
        standing = {str(x["uuid"]): x["standing"] for x in consent.get("workspaces", [])}.get(workspace_uuid)
        check("changes-signin-apps-off", standing, "apps_off")
        setting = await must("PUT", f"{w}/agent", 200, json={"apps_allowed": True})
        check("changes-signin-owner-turns-on", (setting["apps_allowed"], setting["suggest_allowed"]), (True, False))
        r = await client.post(f"/api/oauth/request/{request_id}/approve", headers=h, json={"workspaces": [workspace_uuid], "access": "suggest"})
        check("changes-signin-approve", r.status_code, 200)
        q = parse_qs(urlsplit(r.json().get("redirect", "")).query)
        r = await client.post(
            "/oauth/token",
            data={"client_id": client_id, "resource": settings.agent_public_url, "grant_type": "authorization_code", "code": q.get("code", [""])[0], "redirect_uri": REDIRECT, "code_verifier": verifier},
        )
        pair = r.json()
        check("changes-signin-token", (r.status_code, pair.get("token_type"), pair.get("scope")), (200, "Bearer", "intelcost.read intelcost.write"))
        bearer = pair["access_token"]
        next_id = 0

        async def mcp(method: str, params: dict[str, Any] | None = None, name: str | None = None) -> httpx.Response:
            nonlocal next_id, calls
            next_id += 1
            calls += 1
            headers = {
                "Authorization": f"Bearer {bearer}",
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                "MCP-Protocol-Version": STATELESS,
                "Mcp-Method": method,
            }
            if name is not None:
                headers["Mcp-Name"] = name
            body = {"jsonrpc": "2.0", "id": next_id, "method": method, "params": {**(params or {}), "_meta": META}}
            return await client.post("/mcp", headers=headers, content=json.dumps(body))

        async def tool(name: str, arguments: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
            """A tool's structured answer and the code it refused with, or None when it answered. The writes
            window (30 a minute per connection) is a product limit this drive's run rows reach: a `rate_limited`
            answer is waited out for its `retry_after`, once, as an AI app does; the wait is counted in the summary."""
            nonlocal waited
            for attempt in (1, 2):
                r = await mcp("tools/call", {"name": name, "arguments": arguments}, name)
                if r.status_code != 200:
                    raise RuntimeError(f"{name}: {r.status_code} {r.text[:200]}")
                result = r.json()["result"]
                data = dict(result.get("structuredContent") or {})
                if not result.get("isError"):
                    return data, None
                code = str(data.get("error", {}).get("code"))
                if code != "rate_limited" or attempt == 2:
                    return data, code
                pause = min(65, max(1, int(data.get("error", {}).get("retry_after") or 60)))
                waited += pause
                await asyncio.sleep(pause)
            raise RuntimeError(f"{name}: unreachable")

        mine = (await client.get("/api/agent/grant", headers=h)).json()
        check("changes-grant-access", [g.get("access") for g in mine], ["suggest"])
        r = await mcp("tools/list")
        check("changes-tools-list", sorted(t["name"] for t in r.json()["result"]["tools"]), sorted(contract["tools"]))
        # The prompts (D-1582 8): the contract's, by name; one workflow prompt with the project filled in names the
        # workflow, the project and start_run; a prompt the server lacks is a protocol error (-32602), as an unknown tool.
        r = await mcp("prompts/list")
        check("prompts-list", sorted(p["name"] for p in r.json()["result"]["prompts"]), sorted(contract.get("prompts", {})))
        r = await mcp("prompts/get", {"name": "find-legends", "arguments": {"project": "fx.qt-changes project"}}, "find-legends")
        said = str((((r.json().get("result") or {}).get("messages") or [{}])[0].get("content") or {}).get("text") or "")
        check("prompts-get-find-legends", (r.status_code, 'workflow "Find Legends"' in said, 'project "fx.qt-changes project"' in said, "start_run" in said and "builtin:find-legends" in said), (200, True, True, True))
        r = await mcp("prompts/get", {"name": "no-such-prompt"}, "no-such-prompt")
        check("prompts-get-unknown", (r.status_code, (r.json().get("error") or {}).get("code")), (400, -32602))
        account, refused = await tool("get_account", {})
        check("changes-account-access", (refused, account.get("access"), [x.get("suggest_allowed") for x in account.get("workspaces", []) if str(x.get("uuid")) == workspace_uuid]), (None, "suggest", [False]))

        # The six changes on the AI twin, in the order the person's edits take on the hand twin.
        m0, l0 = twins[ai]["m0"], twins[ai]["l0"]
        changes = [
            {"kind": "cost_components", "target": ai, "payload": {"op": "add", "fields": {"kind": "material", "name": "Mortar", "pricing_mode": "unit", "qty_formula": "parent * 0.1", "unit": "SF"}, "material_pick": pick}, "note": "mortar priced from the list"},
            {"kind": "price_pick", "target": ai, "payload": {"component": m0, "material_pick": pick}},
            {"kind": "crew_production", "target": ai, "payload": {"component": l0, "fields": production, "spread": spread}},
            {"kind": "classification", "target": ai, "payload": {"classification": node2["code"]}},
            {"kind": "apply_assembly", "target": ai, "payload": {"assembly": template["name"]}},
            {"kind": "sub_items", "target": ai, "payload": {"sub_items": [{"name": "Sub A", "formula_text": "parent * 2", "unit": "SF"}, {"name": "Sub B", "formula_text": "perimeter", "unit": "LF", "classification": node1["code"]}]}},
        ]
        proposal = {"project": project, "title": "QT change set", "changes": changes}

        # Refused while the owner has not allowed suggested changes; then the switch on.
        data, refused = await tool("propose_estimate_changes", proposal)
        check("changes-suggest-off", refused, "suggest_off")
        setting = await must("PUT", f"{w}/agent", 200, json={"suggest_allowed": True})
        check("changes-suggest-on", (setting["apps_allowed"], setting["suggest_allowed"]), (True, True))

        before = await snapshot(ai)

        # ---- The computed figures (D-1574 11) ---------------------------------------------------------------------
        # The runner's summary before anything is proposed; then the five priced changes previewed as drafts: the
        # direct cost moves by the hand-worked figure for the shapes (materials 0.1 + 1 + 1 times the area at 12.5 with
        # the line's SF wastage; one labour component, the Masons' crew at area / 50 crew-hours times 48 times the crew's
        # heads, no burden without a wage set; the applied assembly's crew carries roles without a wage in a workspace
        # with no wage set, D-747, so the engine flags it and prices nothing for it), the twin is the line that moved,
        # and nothing landed. The lines and the check carry the same computed figures; a page with no saved Calculate
        # refuses run_calculate.
        s0, refused = await tool("get_estimate_summary", {"project": project})
        totals0 = s0.get("totals") or {}
        check("runner-summary", (refused, s0.get("pricing_rules"), s0.get("untrusted"), isinstance((totals0.get("direct") or {}).get("item_cost"), float), isinstance((totals0.get("bid") or {}).get("total"), float)), (None, 2, True, True, True))
        direct0, bid0 = (totals0.get("direct") or {}).get("item_cost"), (totals0.get("bid") or {}).get("total")
        costs0 = await must("GET", f"{base}/estimate/costs", 200)
        sf_wastage = float((costs0.get("unit_wastage") or {}).get("SF") or 0)
        heads = sum(int(count) for _, count in crew.members)
        area = 0.3 * 612 * 0.1 * 0.2 * 792 * 0.1  # RECT on the 8.5 x 11 in page at 0.1 ft a point: 18.36 x 15.84 ft
        hand_materials = (area * 0.1 + area + area) * 12.5 * (1 + sf_wastage / 100)
        hand_labour = (area / 50) * 48 * heads
        hand_delta = round(hand_materials + hand_labour, 2)
        draft, refused = await tool("preview_estimate_changes", {"project": project, "title": "QT preview", "changes": changes[:5]})
        eff = draft.get("effect") or {}
        draft_direct, draft_bid = eff.get("direct_cost") or {}, eff.get("bid_total") or {}
        check("preview-draft", (refused, draft.get("status"), draft.get("changes_applied"), draft.get("skipped"), draft.get("applied"), draft.get("change_set"), draft.get("flags")), (None, "not proposed", 5, [], False, None, {}))
        check("preview-draft-before-is-summary", (draft_direct.get("before"), draft_bid.get("before")), (direct0, bid0))
        check("preview-draft-hand-figure", abs((draft_direct.get("delta") or 0) - hand_delta) <= 0.011, True)
        if abs((draft_direct.get("delta") or 0) - hand_delta) > 0.011:
            wrong.append(f"FAIL  preview-draft-hand-figure-where: {draft_direct}, hand {hand_delta} (materials {hand_materials:.4f}, labour {hand_labour:.4f}, heads {heads}, SF wastage {sf_wastage})")
        twin_line = next((x for x in eff.get("lines") or [] if x.get("item_uuid") == ai), None)
        check("preview-draft-twin-line", (twin_line is not None, (twin_line or {}).get("target"), abs(((twin_line or {}).get("delta") or 0) - hand_delta) <= 0.011), (True, True, True))
        twin_after = (twin_line or {}).get("after") or {}
        check("preview-draft-assembly-crew-unrated", any("missing data: wage for" in str(t).lower() for t in twin_after.get("attention") or []), True)
        if not any("missing data: wage for" in str(t).lower() for t in twin_after.get("attention") or []):
            wrong.append(f"FAIL  preview-draft-twin-after-where: {json.dumps(twin_after, default=str)[:600]}")
        check("preview-draft-nothing-landed", exact(await snapshot(ai)) == exact(before), True)
        lines_data, refused = await tool("list_estimate_lines", {"project": project, "limit": 50})
        twin_row = next((x for x in lines_data.get("lines") or [] if isinstance(x.get("quantity_from"), dict) and x["quantity_from"].get("takeoff_item") == ai), None)
        twin_attention = ((twin_row or {}).get("computed") or {}).get("attention") or []
        check("runner-lines-computed", (refused, (lines_data.get("computed") or {}).get("direct_cost"), ((twin_row or {}).get("computed") or {}).get("cost"), any(str(t).startswith("Missing price") for t in twin_attention)), (None, direct0, 0.0, True))
        checked, refused = await tool("check_estimate", {"project": project})
        noprice = next((a for a in checked.get("attention") or [] if a.get("category") == "noprice"), {})
        check("runner-check-totals", (refused, ((checked.get("totals") or {}).get("direct") or {}).get("item_cost"), any(e.get("item") == ai for e in noprice.get("examples") or []), isinstance(checked.get("not_checked"), list) and len(checked.get("not_checked") or []) > 0), (None, direct0, True, True))
        data, refused = await tool("run_calculate", {"project": project, "sheet": sheet})
        check("run-calculate-no-calculate", refused, "no_calculate")

        data, refused = await tool("propose_estimate_changes", proposal)
        check("changes-proposed", (refused, data.get("status"), data.get("changes"), data.get("pending"), data.get("flags"), [c["kind"] for c in data.get("changes_list", [])]), (None, "pending", 6, 6, {}, [c["kind"] for c in changes]))
        set1 = str(data.get("change_set"))
        default_package = next((x["uuid"] for x in await must("GET", f"{base}/takeoff/layer", 200) if x["is_default"]), None)
        check("changes-proposed-packages", sorted({str(c.get("bid_package")) for c in data.get("changes_list", [])}), [str(default_package)])
        pending = await snapshot(ai)
        check("changes-pending-byte-identical", exact(pending) == exact(before), True)
        if exact(pending) != exact(before):
            wrong.append(f"FAIL  changes-pending-byte-identical-where: {differences(shape(before), shape(pending))}")

        # The same six edits by hand on the hand twin, through the routes a person uses, in the same order.
        hm0, hl0 = twins[hand]["m0"], twins[hand]["l0"]
        await add_component(hand, {"kind": "material", "name": "Mortar", "pricing_mode": "unit", "qty_formula": "parent * 0.1", "unit": "SF", "material_pick": pick})
        read_m0 = next(x for x in await must("GET", f"{base}/estimate/components", 200) if x["uuid"] == hm0)
        await must("PUT", f"{base}/estimate/components/{hm0}", 200, json={**component_fields(read_m0), "material_pick": pick})
        read_l0 = next(x for x in await must("GET", f"{base}/estimate/components", 200) if x["uuid"] == hl0)
        await must("PUT", f"{base}/estimate/components/{hl0}", 200, json={**component_fields(read_l0), **production})
        await must("PUT", f"{base}/estimate/spreads/{hand}", 200, json=spread)
        await must("PATCH", f"{base}/takeoff/item/{hand}", 200, json={"classification_ref_id": node2["uuid"]})
        applied = await must("POST", f"{w}/assembly/{template['uuid']}/apply", 200, json={"project_uuid": project, "item_uuid": hand})
        check("changes-hand-apply", (applied.get("components_copied"), applied.get("rates_copied")), (2, True))
        await must("PUT", f"{base}/takeoff/item/{hand}/sub-items", 200, json={"sub_items": changes[5]["payload"]["sub_items"][:1] + [{**changes[5]["payload"]["sub_items"][1], "classification_ref_id": node1["uuid"]}]})

        # A second set, pending; a scope that leaves the twin out, refused; the second set withdrawn, twice.
        crew_name = f"QT crew {stamp}"
        data, refused = await tool(
            "propose_estimate_changes",
            {
                "project": project,
                "title": "QT second set",
                "changes": [
                    {"kind": "classification", "target": ai, "payload": {"classification": node1["uuid"]}},
                    {"kind": "workspace_crew", "payload": {"op": "create", "table_type": table, "name": crew_name, "division": "QT", "members": [{"craft_code": craft, "count": 2}]}},
                ],
            },
        )
        check("changes-second-proposed", (refused, data.get("status"), data.get("changes"), [c.get("affects_every_project") for c in data.get("changes_list", [])]), (None, "pending", 2, [False, True]))
        set2 = str(data.get("change_set"))
        data, refused = await tool("propose_estimate_changes", {"project": project, "title": "QT outside", "bid_packages": [other_package["name"]], "changes": [{"kind": "classification", "target": ai, "payload": {"classification": node1["code"]}}]})
        check("changes-outside-package", (refused, ai in str(data.get("error", {}).get("message", "")) or "fx change-set ai" in str(data.get("error", {}).get("message", ""))), ("outside_bid_package", True))
        data, refused = await tool("withdraw_change_set", {"change_set": set2})
        check("changes-withdrawn", (refused, data.get("status"), data.get("pending")), (None, "withdrawn", 0))
        data, refused = await tool("withdraw_change_set", {"change_set": set2})
        check("changes-withdrawn-again", (refused, data.get("status")), (None, "withdrawn"))
        data, refused = await tool("list_change_sets", {"project": project, "status": "withdrawn"})
        check("changes-listed-withdrawn", (refused, [x.get("change_set") for x in data.get("change_sets", [])]), (None, [set2]))
        data, refused = await tool("list_change_sets", {"project": project, "status": "pending"})
        check("changes-listed-pending", (refused, [x.get("change_set") for x in data.get("change_sets", [])]), (None, [set1]))
        data, refused = await tool("list_change_sets", {"project": project})
        check("changes-listed-every-state-newest-first", (refused, [x.get("change_set") for x in data.get("change_sets", [])]), (None, [set2, set1]))
        catalog = await must("GET", f"{w}/wage-calculator/crew-settings/crews", 200, params={"table": table})
        check("changes-withdrawn-crew-never-made", [c["crew_name"] for c in catalog if c["crew_name"] == crew_name], [])
        sets = await must("GET", f"{base}/agent/change-set", 200)
        check("changes-app-list", [(x["uuid"], x["status"], len(x["changes"])) for x in sets], [(set1, "pending", 6)])

        # The pending set previewed just before it is accepted, and the summary with it applied (D-1574 11): the
        # preview's "before" is the summary now, its "after" equals the summary with the pending set applied, and, once
        # the set is accepted below, the summary of what landed. Nothing landed from either.
        s1, refused = await tool("get_estimate_summary", {"project": project, "include_pending": True})
        totals1, with_pending = s1.get("totals") or {}, s1.get("with_pending") or {}
        pending_effect = with_pending.get("effect") or {}
        check("summary-with-pending", (refused, [(x.get("change_set"), x.get("changes_applied")) for x in with_pending.get("change_sets") or []], with_pending.get("skipped"), (with_pending.get("summary") or {}).get("pricing_rules")), (None, [(set1, 6)], [], 2))
        still = await snapshot(ai)
        p_set, refused = await tool("preview_estimate_changes", {"project": project, "change_set": set1})
        eff_set = p_set.get("effect") or {}
        set_direct, set_bid = eff_set.get("direct_cost") or {}, eff_set.get("bid_total") or {}
        check("preview-pending", (refused, p_set.get("status"), p_set.get("changes_applied"), p_set.get("skipped"), p_set.get("applied"), p_set.get("change_set")), (None, "pending", 6, [], False, set1))
        check("preview-pending-before-is-summary", (set_direct.get("before"), set_bid.get("before")), ((totals1.get("direct") or {}).get("item_cost"), (totals1.get("bid") or {}).get("total")))
        check("preview-pending-equals-with-pending", (set_direct.get("after"), set_bid.get("after")), ((pending_effect.get("direct_cost") or {}).get("after"), (pending_effect.get("bid_total") or {}).get("after")))
        check("preview-pending-moves", (set_direct.get("after") or 0) > (set_direct.get("before") or 0), True)
        check("preview-pending-nothing-landed", exact(await snapshot(ai)) == exact(still), True)

        # Accepted through the app route: every change lands, and the twins are equal.
        decided = await must("POST", f"{base}/agent/change-set/{set1}/accept", 200, json={})
        check(
            "changes-accepted",
            (decided["change_set"]["status"], len(decided["done"]), decided["skipped"], decided["kept_machines"], sorted(c["state"] for c in decided["change_set"]["changes"])),
            ("accepted", 6, [], [], ["accepted"] * 6),
        )
        s2, refused = await tool("get_estimate_summary", {"project": project})
        totals2 = s2.get("totals") or {}
        check("preview-pending-after-is-accepted-summary", (refused, set_direct.get("after"), set_bid.get("after")), (None, (totals2.get("direct") or {}).get("item_cost"), (totals2.get("bid") or {}).get("total")))
        after_ai, after_hand = await snapshot(ai), await snapshot(hand)
        check("changes-accepted-sub-items", [c.get("name_base") or c["name"] for c in after_ai["children"]], ["Sub A", "Sub B"])
        check("changes-accepted-components", [c["name"] for c in after_ai["components"]], [c["name"] for c in after_hand["components"]])
        check("changes-accepted-equals-hand", shape(after_ai) == shape(after_hand), True)
        if shape(after_ai) != shape(after_hand):
            wrong.append(f"FAIL  changes-accepted-equals-hand-where: {differences(shape(after_ai), shape(after_hand))}")
        check("changes-accepted-marks", (after_ai["item"].get("applied_assembly"), str(after_ai["item"].get("applied_assembly_uuid")), after_ai["item"].get("classification_ref_id")), (template["name"], template["uuid"], node2["uuid"]))
        via = [e.get("via") for e in after_ai["history"] if e.get("via")]
        check("changes-history-via", (len(via) > 0, {str(v.get("change_set")) for v in via}, all(v.get("app") and v.get("proposed_by") for v in via)), (True, {set1}, True))
        data, refused = await tool("list_change_sets", {"change_set": set1})
        check("changes-listed-accepted", (refused, data.get("status"), data.get("accepted"), data.get("pending"), sorted(c["state"] for c in data.get("changes_list", []))), (None, "accepted", 6, 0, ["accepted"] * 6))

        # Undone: the AI twin as it was before the set, uuids aside.
        undone = await must("POST", f"{base}/agent/change-set/{set1}/undo", 200, json={})
        check("changes-undone", (undone["change_set"]["status"], len(undone["done"]), undone["skipped"]), ("undone", 6, []))
        restored = await snapshot(ai)
        check("changes-undone-equals-before", shape(restored) == shape(before), True)
        if shape(restored) != shape(before):
            wrong.append(f"FAIL  changes-undone-equals-before-where: {differences(shape(before), shape(restored))}")
        check("changes-undone-history-via", sum(1 for e in restored["history"] if e.get("via")) > len(via), True)
        data, refused = await tool("list_change_sets", {"project": project, "status": "undone"})
        check("changes-listed-undone", (refused, [x.get("change_set") for x in data.get("change_sets", [])]), (None, [set1]))

        # ---- Proposed assemblies (D-1573 8), on the same rails --------------------------------------------------
        # The hand-made assembly: a second source with a sub-item, a material on the sub-item priced from the list and a
        # labour component on top, saved by the app's route.
        source2 = await make_item("fx assembly source")
        await must("PUT", f"{base}/takeoff/item/{source2}/sub-items", 200, json={"sub_items": [{"name": "Sub E", "formula_text": "parent * 3", "unit": "SF"}]})
        sub_e = next(x["uuid"] for x in await must("GET", f"{base}/takeoff/item", 200) if x.get("parent_uuid") == source2)
        brick_on_sub = {"kind": "material", "name": "Brick on Sub E", "pricing_mode": "unit", "qty_formula": "parent", "unit": "SF", "material_pick": pick}
        crew_on_top = {"kind": "labor", "name": "Crew on top", "pricing_mode": "unit", "qty_formula": "parent", "unit": "SF", **production}
        await add_component(sub_e, brick_on_sub)
        await add_component(source2, crew_on_top)
        hand_assembly = await must("POST", f"{w}/assembly/from-item", 201, json={"project_uuid": project, "item_uuid": source2, "name": f"QT hand assembly {stamp}"})
        check("assembly-hand-parts", (len(hand_assembly["children"]), len(hand_assembly["components"]), hand_assembly["pending"]), (1, 2, False))
        folder = await must("POST", f"{w}/assembly/folder", 201, json={"name": f"QT folder {stamp}"})

        def assembly_of(data: dict[str, Any]) -> dict[str, Any]:
            return dict(data.get("assembly") or {})

        # Form new, the hand-made assembly's twin: pending, read in full, out of sight everywhere else.
        new_name = f"QT proposed assembly {stamp}"
        new_spec = {
            "project": project,
            "form": "new",
            "name": new_name,
            "type": hand_assembly["type"],
            "unit": hand_assembly["unit"],
            "sub_items": [{"name": "Sub E", "formula_text": "parent * 3", "unit": "SF"}],
            "components": [{**brick_on_sub, "sub_item": "Sub E"}, crew_on_top],
            "note": "the hand-made assembly's twin",
        }
        data, refused = await tool("propose_assembly", new_spec)
        new_change = dict(data.get("change") or {})
        check(
            "assembly-new-proposed",
            (refused, data.get("status"), data.get("changes"), data.get("flags"), assembly_of(data).get("form"), assembly_of(data).get("priced"), new_change.get("kind"), new_change.get("affects_every_project"), new_change.get("capability"), [float(m["unit_price"]) if m.get("unit_price") is not None else None for m in (data.get("pricing") or {}).get("materials", [])]),
            (None, "pending", 1, [], "new", True, "assembly_new", True, "canEditTakeoff", [12.5]),
        )
        set_new, pending_new = str(data.get("change_set")), str(assembly_of(data).get("pending"))
        check("assembly-new-target-is-pending-row", new_change.get("target"), pending_new)
        read_pending = await must("GET", f"{w}/assembly/{pending_new}", 200)
        check(
            "assembly-pending-read",
            (read_pending["pending"], read_pending["proposed_for"], read_pending["name"], [c["name"] for c in read_pending["children"]], sorted((c["name"], c["mat_key"]) for c in read_pending["components"])),
            (True, None, new_name, ["Sub E"], [("Brick on Sub E", price["mat_key"]), ("Crew on top", None)]),
        )
        lib = await must("GET", f"{w}/assembly", 200)
        mine = {a["uuid"] for a in lib["mine"]}
        check("assembly-pending-out-of-library", (pending_new in mine, hand_assembly["uuid"] in mine), (False, True))
        data, refused = await tool("list_assemblies", {"workspace": workspace_uuid, "include_starter": False})
        listed = {a["uuid"]: a for a in data.get("assemblies", [])}
        check(
            "assembly-pending-out-of-list",
            (refused, pending_new in listed, [s["name"] for s in listed.get(hand_assembly["uuid"], {}).get("sub_items", [])], sorted(c.get("sub_item") or "" for c in listed.get(hand_assembly["uuid"], {}).get("components", []))),
            (None, False, ["Sub E"], ["", "Sub E"]),
        )
        r = await client.post(f"{w}/assembly/{pending_new}/apply", headers=h, json={"project_uuid": project, "item_uuid": ai})
        check("assembly-pending-no-apply", r.status_code, 404)
        r = await client.get(f"{w}/assembly/{pending_new}/usage", headers=h)
        check("assembly-pending-no-usage", r.status_code, 404)
        data, refused = await tool("get_assembly", {"assembly": new_name, "workspace": workspace_uuid})
        check("assembly-pending-not-named", refused, "not_found")
        data, refused = await tool("propose_assembly", {"project": project, "form": "edit", "assembly": new_name, "tags": ["qt"]})
        check("assembly-pending-not-editable", refused, "not_found")

        # Accepted: live and listed; applied to a twin it equals the hand-made assembly applied to another.
        decided = await must("POST", f"{base}/agent/change-set/{set_new}/accept", 200, json={})
        change_new = decided["change_set"]["changes"][0]
        check("assembly-new-accepted", (decided["change_set"]["status"], change_new["state"], (change_new.get("after") or {}).get("assembly"), (change_new.get("assembly") or {}).get("pending")), ("accepted", "accepted", pending_new, pending_new))
        live_new = await must("GET", f"{w}/assembly/{pending_new}", 200)
        lib = await must("GET", f"{w}/assembly", 200)
        check("assembly-new-live", (live_new["pending"], live_new["proposed_for"], pending_new in {a["uuid"] for a in lib["mine"]}), (False, None, True))
        hand2, ai2 = await make_item("fx assembly hand twin"), await make_item("fx assembly ai twin")
        applied_hand = await must("POST", f"{w}/assembly/{hand_assembly['uuid']}/apply", 200, json={"project_uuid": project, "item_uuid": hand2})
        applied_ai = await must("POST", f"{w}/assembly/{pending_new}/apply", 200, json={"project_uuid": project, "item_uuid": ai2})
        check("assembly-applied-counts", ((applied_hand["added_sub_items"], applied_hand["components_copied"]), (applied_ai["added_sub_items"], applied_ai["components_copied"])), ((1, 2), (1, 2)))
        s_hand, s_ai = await snapshot(hand2), await snapshot(ai2)
        check(
            "assembly-applied-marks",
            (s_hand["item"].get("applied_assembly"), str(s_hand["item"].get("applied_assembly_uuid")), s_ai["item"].get("applied_assembly"), str(s_ai["item"].get("applied_assembly_uuid"))),
            (hand_assembly["name"], hand_assembly["uuid"], new_name, pending_new),
        )
        check("assembly-applied-equals-hand", unmarked(shape(s_ai)) == unmarked(shape(s_hand)), True)
        if unmarked(shape(s_ai)) != unmarked(shape(s_hand)):
            wrong.append(f"FAIL  assembly-applied-equals-hand-where: {differences(unmarked(shape(s_hand)), unmarked(shape(s_ai)))}")
        data, refused = await tool("get_assembly", {"assembly": new_name, "workspace": workspace_uuid})
        check(
            "assembly-get",
            (refused, data.get("uuid"), data.get("from"), [s["name"] for s in data.get("sub_items", [])], sorted((c["name"], c.get("sub_item") or "", (c.get("material_pick") or {}).get("mat_key")) for c in data.get("components", [])), (data.get("usage") or {}).get("items"), (data.get("usage") or {}).get("projects")),
            (None, pending_new, "workspace", ["Sub E"], [("Brick on Sub E", "Sub E", price["mat_key"]), ("Crew on top", "", None)], 1, 1),
        )
        # Undone: the assembly is gone; the twin keeps its copies (D-112 Q5).
        undone = await must("POST", f"{base}/agent/change-set/{set_new}/undo", 200, json={})
        r = await client.get(f"{w}/assembly/{pending_new}", headers=h)
        check("assembly-new-undone", (undone["change_set"]["status"], r.status_code, shape(await snapshot(ai2)) == shape(s_ai)), ("undone", 404, True))

        # Form from_item on the same source: accepted, it equals the hand-made assembly.
        data, refused = await tool("propose_assembly", {"project": project, "form": "from_item", "item": source2, "name": f"QT proposed from item {stamp}", "note": "the source saved by the app"})
        check("assembly-from-item-proposed", (refused, data.get("status"), assembly_of(data).get("form"), assembly_of(data).get("item"), assembly_of(data).get("priced")), (None, "pending", "from_item", source2, True))
        set_from, pending_from = str(data.get("change_set")), str(assembly_of(data).get("pending"))
        decided = await must("POST", f"{base}/agent/change-set/{set_from}/accept", 200, json={})
        from_live = await must("GET", f"{w}/assembly/{pending_from}", 200)
        hand_read = await must("GET", f"{w}/assembly/{hand_assembly['uuid']}", 200)
        check("assembly-from-item-equals-hand", (decided["change_set"]["status"], assembly_parts(from_live, False) == assembly_parts(hand_read, False)), ("accepted", True))
        if assembly_parts(from_live, False) != assembly_parts(hand_read, False):
            wrong.append(f"FAIL  assembly-from-item-equals-hand-where: {differences(assembly_parts(hand_read, False), assembly_parts(from_live, False))}")
        undone = await must("POST", f"{base}/agent/change-set/{set_from}/undo", 200, json={})
        r = await client.get(f"{w}/assembly/{pending_from}", headers=h)
        check("assembly-from-item-undone", (undone["change_set"]["status"], r.status_code), ("undone", 404))

        # Form edit of the hand-made assembly by name: untouched while pending; accepted, the same uuid; undone, as before.
        before_edit = await must("GET", f"{w}/assembly/{hand_assembly['uuid']}", 200)
        edited_name = f"QT edited assembly {stamp}"
        data, refused = await tool(
            "propose_assembly",
            {
                "project": project,
                "form": "edit",
                "assembly": hand_assembly["name"],
                "name": edited_name,
                "tags": ["qt"],
                "sub_items": [{"name": "Sub E", "formula_text": "parent * 4", "unit": "SF"}, {"name": "Sub F", "formula_text": "perimeter", "unit": "LF"}],
                "components": [crew_on_top],
            },
        )
        check("assembly-edit-proposed", (refused, data.get("status"), assembly_of(data).get("form"), assembly_of(data).get("assembly"), dict(data.get("change") or {}).get("target"), assembly_of(data).get("priced")), (None, "pending", "edit", hand_assembly["uuid"], hand_assembly["uuid"], True))
        set_edit, pending_edit = str(data.get("change_set")), str(assembly_of(data).get("pending"))
        pe = await must("GET", f"{w}/assembly/{pending_edit}", 200)
        check(
            "assembly-edit-pending-read",
            (pe["pending"], pe["proposed_for"], pe["name"], [(c["name"], c["formula_text"], c["unit"]) for c in pe["children"]], [c["name"] for c in pe["components"]], pe["tags"]),
            (True, hand_assembly["uuid"], edited_name, [("Sub E", "parent * 4", "SF"), ("Sub F", "perimeter", "LF")], ["Crew on top"], ["qt"]),
        )
        check("assembly-edit-live-untouched", await must("GET", f"{w}/assembly/{hand_assembly['uuid']}", 200) == before_edit, True)
        decided = await must("POST", f"{base}/agent/change-set/{set_edit}/accept", 200, json={})
        after_edit = await must("GET", f"{w}/assembly/{hand_assembly['uuid']}", 200)
        r = await client.get(f"{w}/assembly/{pending_edit}", headers=h)
        check(
            "assembly-edit-accepted",
            (decided["change_set"]["status"], r.status_code, after_edit["uuid"], after_edit["name"], [(c["name"], c["formula_text"], c["unit"]) for c in after_edit["children"]], [c["name"] for c in after_edit["components"]], after_edit["tags"], after_edit["children"][0]["uuid"] == before_edit["children"][0]["uuid"]),
            ("accepted", 404, hand_assembly["uuid"], edited_name, [("Sub E", "parent * 4", "SF"), ("Sub F", "perimeter", "LF")], ["Crew on top"], ["qt"], True),
        )
        data, refused = await tool("list_assemblies", {"workspace": workspace_uuid, "query": "edited assembly"})
        check("assembly-edit-listed-sub-items", (refused, [(a["uuid"], [s["name"] for s in a["sub_items"]]) for a in data.get("assemblies", [])]), (None, [(hand_assembly["uuid"], ["Sub E", "Sub F"])]))
        undone = await must("POST", f"{base}/agent/change-set/{set_edit}/undo", 200, json={})
        restored_read = await must("GET", f"{w}/assembly/{hand_assembly['uuid']}", 200)
        check("assembly-edit-undone", (undone["change_set"]["status"], assembly_parts(restored_read, True) == assembly_parts(before_edit, True)), ("undone", True))
        if assembly_parts(restored_read, True) != assembly_parts(before_edit, True):
            wrong.append(f"FAIL  assembly-edit-undone-where: {differences(assembly_parts(before_edit, True), assembly_parts(restored_read, True))}")
        data, refused = await tool("list_change_sets", {"change_set": set_edit})
        check("assembly-edit-listed", (refused, data.get("status"), [(c["kind"], (c.get("assembly") or {}).get("form"), (c.get("assembly") or {}).get("pending"), c["state"]) for c in data.get("changes_list", [])]), (None, "undone", [("assembly_edit", "edit", pending_edit, "undone")]))

        # Rejected and withdrawn: no row left. Flags, a folder and a classification on the pending row. The refusals.
        data, refused = await tool("propose_assembly", {"project": project, "form": "new", "name": f"QT rejected {stamp}", "type": "count", "folder": folder["name"], "classification": node1["code"]})
        set_rej, pending_rej = str(data.get("change_set")), str(assembly_of(data).get("pending"))
        pr = await must("GET", f"{w}/assembly/{pending_rej}", 200)
        check("assembly-rejected-proposed", (refused, assembly_of(data).get("priced"), pr["unit"], pr["folder_uuid"], pr["classification_ref_id"]), (None, False, "EA", folder["uuid"], node1["uuid"]))
        decided = await must("POST", f"{base}/agent/change-set/{set_rej}/reject", 200, json={})
        r = await client.get(f"{w}/assembly/{pending_rej}", headers=h)
        check("assembly-rejected-no-row", (decided["change_set"]["status"], r.status_code), ("rejected", 404))
        unpriced = [{"kind": "material", "name": "Unpriced", "pricing_mode": "unit", "qty_formula": "parent", "unit": "SF"}, {"kind": "labor", "name": "No crew", "pricing_mode": "unit", "qty_formula": "parent", "unit": "SF"}]
        data, refused = await tool("propose_assembly", {"project": project, "form": "new", "name": f"QT flags {stamp}", "components": unpriced})
        check("assembly-flags", (refused, sorted(data.get("flags") or []), data.get("pricing")), (None, ["missing_price", "no_crew"], None))
        set_wd, pending_wd = str(data.get("change_set")), str(assembly_of(data).get("pending"))
        data, refused = await tool("withdraw_change_set", {"change_set": set_wd})
        r = await client.get(f"{w}/assembly/{pending_wd}", headers=h)
        check("assembly-withdrawn-no-row", (refused, data.get("status"), r.status_code), (None, "withdrawn", 404))
        data, refused = await tool("propose_assembly", {"project": project, "form": "new", "name": "QT ref", "sub_items": [{"name": "Bad", "formula_text": "{ref:abc} * 2", "unit": "SF"}]})
        check("assembly-ref-refused", refused, "invalid_arguments")
        # A component's formula reads QTY, its host's net quantity (the app's component env); a sub-item's never has it.
        data, refused = await tool("propose_assembly", {"project": project, "form": "new", "name": f"QT component QTY {stamp}", "components": [{"kind": "material", "name": "Bags", "pricing_mode": "unit", "qty_formula": "ceil(QTY / 8)", "unit": "EA", "material_pick": pick}]})
        pending_qty = str(assembly_of(data).get("pending"))
        read = await must("GET", f"{w}/assembly/{pending_qty}", 200)
        check("assembly-component-qty-reads", (refused, [c.get("qty_formula") for c in read["components"]]), (None, ["ceil(QTY / 8)"]))
        data, refused = await tool("withdraw_change_set", {"change_set": str(data.get("change_set"))})
        check("assembly-component-qty-withdrawn", (refused, data.get("status")), (None, "withdrawn"))
        data, refused = await tool("propose_assembly", {"project": project, "form": "new", "name": "QT unread", "components": [{"kind": "material", "name": "Bad", "pricing_mode": "unit", "qty_formula": "QTY *", "unit": "EA"}]})
        check("assembly-component-unread-refused", refused, "invalid_arguments")
        data, refused = await tool("propose_assembly", {"project": project, "form": "new", "name": "QT sub QTY", "sub_items": [{"name": "Bad", "formula_text": "QTY * 2", "unit": "SF"}]})
        check("assembly-sub-item-qty-refused", refused, "invalid_arguments")
        data, refused = await tool("propose_estimate_changes", {"project": project, "title": "QT unread component", "changes": [{"kind": "cost_components", "target": ai, "payload": {"op": "add", "fields": {"kind": "material", "name": "Bad", "pricing_mode": "unit", "qty_formula": "QTY *", "unit": "EA"}}}]})
        check("change-component-unread-refused", refused, "invalid_arguments")
        data, refused = await tool("propose_assembly", {"project": project, "form": "from_item", "item": source2, "name": "QT wrong keys", "sub_items": []})
        check("assembly-form-keys-refused", refused, "invalid_arguments")
        data, refused = await tool("propose_assembly", {"project": project, "form": "new", "name": "QT no folder", "folder": f"no such folder {stamp}"})
        check("assembly-folder-refused", refused, "invalid_arguments")
        if lib["starter"]:
            data, refused = await tool("propose_assembly", {"project": project, "form": "edit", "assembly": lib["starter"][0]["uuid"], "name": "QT starter edit"})
            check("assembly-starter-read-only", refused, "starter_read_only")
        sets = await must("GET", f"{base}/agent/change-set", 200)
        lib = await must("GET", f"{w}/assembly", 200)
        check("assembly-nothing-pending", ([x["uuid"] for x in sets], sorted(a["uuid"] for a in lib["mine"])), ([], sorted([template["uuid"], hand_assembly["uuid"]])))

        # Runs (D-1578 6, D-1579): two added in the app and ordered, taken top to bottom by the AI, one waiting for the
        # person and resumed, one started from a request, a run's effect; nothing lands, nothing is left awaiting review.
        wf_rows, refused = await tool("list_workflows", {"group": "intelcost"})
        check("runs-use-when-on-every-workflow", (refused, len(wf_rows.get("workflows", [])), all(bool(x.get("use_when")) for x in wf_rows.get("workflows", []))), (None, 8, True))
        queued = await must("POST", f"{base}/agent/run", 201, json={"workflows": ["builtin:review-takeoff", "builtin:review-estimate"], "scope": {"kind": "project"}})
        run_a, run_b = str(queued[0]["uuid"]), str(queued[1]["uuid"])
        check("runs-added", [(x["status"], x["label"], x["position"], x["mine"], x["question"]) for x in queued], [("waiting", "Waiting", 1, True, None), ("waiting", "Waiting", 2, True, None)])
        ordered = await must("POST", f"{base}/agent/run/order", 200, json={"runs": [run_b, run_a]})
        check("runs-reordered", sorted((x["uuid"], x["position"]) for x in ordered if x["status"] == "waiting"), sorted([(run_b, 1), (run_a, 2)]))
        data, refused = await tool("get_runs", {"project": project})
        check("runs-listed", (refused, data.get("waiting"), sorted((x["uuid"], x["position"], x["status"]) for x in data.get("runs", []))), (None, 2, sorted([(run_a, 2, "waiting"), (run_b, 1, "waiting")])))
        taken, refused = await tool("claim_run", {"project": project})
        run_row = taken.get("run") or {}
        check("runs-claim-takes-top", (refused, run_row.get("uuid"), run_row.get("status"), run_row.get("attempts"), taken.get("started"), (taken.get("workflow") or {}).get("key")), (None, run_b, "working", 1, False, "builtin:review-estimate"))
        question = "Which bid package should the review cover, Site or Building?"
        data, refused = await tool("update_run", {"run": run_b, "status": "working", "question": question})
        check("runs-question-needs-waiting-for-you", refused, "invalid_arguments")
        data, refused = await tool("update_run", {"run": run_b, "status": "waiting_for_you", "question": question})
        run_row = data.get("run") or {}
        check("runs-waiting-for-you", (refused, run_row.get("status"), data.get("label"), run_row.get("question"), run_row.get("lease_until")), (None, "waiting_for_you", "Waiting for you", question, None))
        listed = await must("GET", f"{base}/agent/run", 200)
        check("runs-app-shows-question", [(x["status"], x["label"], x["question"]) for x in listed if x["uuid"] == run_b], [("waiting_for_you", "Waiting for you", question)])
        taken, refused = await tool("claim_run", {"project": project})
        run_row = taken.get("run") or {}
        check("runs-claim-passes-waiting-for-you", (refused, run_row.get("uuid"), run_row.get("status")), (None, run_a, "working"))
        data, refused = await tool("claim_run", {"project": project})
        check("runs-nothing-left-waiting", (refused, data.get("run")), (None, None))
        data, refused = await tool("update_run", {"run": run_b, "status": "working", "progress": {"message": "Site it is"}})
        run_row = data.get("run") or {}
        check("runs-resumed", (refused, run_row.get("status"), run_row.get("question"), run_row.get("attempts"), (run_row.get("progress") or {}).get("message")), (None, "working", None, 1, "Site it is"))
        started, refused = await tool("start_run", {"workflow": "find-legends", "project": project, "scope": {"kind": "sheets", "sheets": [sheet]}})
        run_row = started.get("run") or {}
        run_c = str(run_row.get("uuid"))
        check("runs-started-from-request", (refused, started.get("started"), run_row.get("status"), run_row.get("position"), (started.get("workflow") or {}).get("key"), [s.get("uuid") for s in (started.get("scope") or {}).get("sheets", [])]), (None, True, "working", 3, "builtin:find-legends", [sheet]))
        data, refused = await tool("propose_estimate_changes", {"project": project, "title": "QT run set", "run": run_a, "changes": [{"kind": "classification", "target": ai, "payload": {"classification": node1["code"]}}]})
        set_run = str(data.get("change_set"))
        check("runs-set-proposed", (refused, data.get("status"), data.get("changes")), (None, "pending", 1))
        sets = await must("GET", f"{base}/agent/change-set", 200)
        check("runs-set-carries-run", [(x["uuid"], x.get("run")) for x in sets], [(set_run, run_a)])
        data, refused = await tool("get_runs", {"project": project, "status": "working"})
        check("runs-set-counted", [(x["change_sets"], x["pending_sets"], x["label"]) for x in data.get("runs", []) if x["uuid"] == run_a], [(1, 1, "Working")])
        r = await client.get(f"{base}/agent/run/{run_b}/effect", headers=h)
        check("runs-effect-needs-pending-set", (r.status_code, r.json().get("code")), (409, "not_pending"))
        eff_run = await must("GET", f"{base}/agent/run/{run_a}/effect", 200)
        eff_one = await must("GET", f"{base}/agent/change-set/{set_run}/effect", 200)
        check("runs-effect-equals-set-effect", (eff_run["run"], eff_run["change_sets"], eff_run["changes_applied"], eff_run["skipped"], eff_run["direct_cost"], eff_run["bid_total"], eff_run["lines_changed"]), (run_a, 1, eff_one["changes_applied"], eff_one["skipped"], eff_one["direct_cost"], eff_one["bid_total"], eff_one["lines_changed"]))
        data, refused = await tool("update_run", {"run": run_a, "status": "done", "result": {"summary": "QT run done"}})
        check("runs-done-ready-to-review", (refused, (data.get("run") or {}).get("status"), data.get("label")), (None, "done", "Ready to review"))
        data, refused = await tool("withdraw_change_set", {"change_set": set_run})
        check("runs-set-withdrawn", (refused, data.get("status")), (None, "withdrawn"))
        listed = await must("GET", f"{base}/agent/run", 200)
        check("runs-done-after-withdraw", [x["label"] for x in listed if x["uuid"] == run_a], ["Done"])
        r = await client.post(f"{base}/agent/run/{run_a}/cancel", headers=h)
        check("runs-cancel-done-refused", (r.status_code, r.json().get("code")), (409, "not_active"))
        r = await client.delete(f"{base}/agent/run/{run_b}", headers=h)
        check("runs-remove-working-refused", (r.status_code, r.json().get("code")), (409, "working"))
        cancelled = await must("POST", f"{base}/agent/run/{run_c}/cancel", 200)
        check("runs-started-cancelled", (cancelled["status"], cancelled["label"]), ("cancelled", "Cancelled"))
        data, refused = await tool("update_run", {"run": run_c, "progress": {"message": "late"}})
        check("runs-cancelled-report-refused", refused, "not_working")
        await must("DELETE", f"{base}/agent/run/{run_c}", 204)
        data, refused = await tool("update_run", {"run": run_b, "status": "done", "result": {"issues": []}})
        check("runs-second-done", (refused, data.get("label")), (None, "Done"))
        listed = await must("GET", f"{base}/agent/run", 200)
        check("runs-final-list", sorted((x["uuid"], x["status"]) for x in listed), sorted([(run_a, "done"), (run_b, "done")]))
        sets = await must("GET", f"{base}/agent/change-set", 200)
        check("runs-nothing-pending", [x["uuid"] for x in sets], [])
    except Exception as exc:  # a setup failure is a failed row set, never a pass
        wrong.append(f"FAIL  changes-setup: {type(exc).__name__}: {str(exc)[:300]}")
    finally:
        await client.aclose()
        files, left = await remove([workspace_uuid] if workspace_uuid else [], [email], [client_id])
        check("changes-throwaways-removed", (files, left), (0, (0, 0, 0)))
    out.write(json.dumps({"checks": n, "wrong": len(wrong), "mcp_calls": calls}))
    for line in wrong:
        err(line)
    err(f"Change sets, proposed assemblies, computed figures and runs (D-1572, D-1573, D-1574, D-1578, D-1579, this side): {n} checks, {calls} MCP calls{f', {waited} s waited for the writes window' if waited else ''}, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["clean"]:
        sys.exit(asyncio.run(clean()))
    # stdout carries only the counts: anything else the api prints goes to stderr.
    real = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)
    try:
        code = asyncio.run(run(real))
    finally:
        real.flush()
    sys.exit(code)
