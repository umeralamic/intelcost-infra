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
- The throwaways are removed.

The two engines read those stored inputs and nothing else (D-1572 8): identical inputs are identical lines in both;
the direct comparison of totals comes with runner v0. stderr: this side's FAIL lines and its summary. stdout: one JSON
line with the counts. An api without the AI apps feature or with AGENT_ENABLED off prints one SKIPPED line. The guard
is imported first.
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


def shape(snapshot: dict[str, Any]) -> dict[str, Any]:
    """A twin's state as it compares with the other twin's, or with its own earlier state: no uuids, no times."""
    item = snapshot["item"]
    line = snapshot["line"]
    return {
        "item": {k: item.get(k) for k in ITEM_KEYS},
        "children": [{"name": c.get("name_base") or c["name"], **{k: c.get(k) for k in CHILD_KEYS}} for c in snapshot["children"]],
        "components": [shape_component(c) for c in snapshot["components"]],
        "spread": [{k: s.get(k) for k in SPREAD_FIELDS} for s in snapshot["spread"]],
        "rates": {k: (line.get(k) if line else None) for k in RATE_FIELDS},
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
            return {
                "item": detail,
                "children": sorted((x for x in items if x.get("parent_uuid") == item), key=lambda x: (x["position"], x["uuid"])),
                "components": sorted((x for x in components if x["item_uuid"] == item), key=lambda x: (x["position"], x["uuid"])),
                "spread": [x for x in spreads if x["item_uuid"] == item],
                "line": lines[0] if lines else None,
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
            """A tool's structured answer and the code it refused with, or None when it answered."""
            r = await mcp("tools/call", {"name": name, "arguments": arguments}, name)
            if r.status_code != 200:
                raise RuntimeError(f"{name}: {r.status_code} {r.text[:200]}")
            result = r.json()["result"]
            data = dict(result.get("structuredContent") or {})
            if result.get("isError"):
                return data, str(data.get("error", {}).get("code"))
            return data, None

        mine = (await client.get("/api/agent/grant", headers=h)).json()
        check("changes-grant-access", [g.get("access") for g in mine], ["suggest"])
        r = await mcp("tools/list")
        check("changes-tools-list", sorted(t["name"] for t in r.json()["result"]["tools"]), sorted(contract["tools"]))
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

        # Accepted through the app route: every change lands, and the twins are equal.
        decided = await must("POST", f"{base}/agent/change-set/{set1}/accept", 200, json={})
        check(
            "changes-accepted",
            (decided["change_set"]["status"], len(decided["done"]), decided["skipped"], decided["kept_machines"], sorted(c["state"] for c in decided["change_set"]["changes"])),
            ("accepted", 6, [], [], ["accepted"] * 6),
        )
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
    except Exception as exc:  # a setup failure is a failed row set, never a pass
        wrong.append(f"FAIL  changes-setup: {type(exc).__name__}: {str(exc)[:300]}")
    finally:
        await client.aclose()
        files, left = await remove([workspace_uuid] if workspace_uuid else [], [email], [client_id])
        check("changes-throwaways-removed", (files, left), (0, (0, 0, 0)))
    out.write(json.dumps({"checks": n, "wrong": len(wrong), "mcp_calls": calls}))
    for line in wrong:
        err(line)
    err(f"Change sets (D-1572, this side): {n} checks, {calls} MCP calls, {'all right' if not wrong else f'{len(wrong)} wrong'}")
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
