"""D-1596 (F59, the founder's check 8 of 2027-01-01), quantity-table rows: the six paths a line with no sheet takes.

    python drives/qt-genreq-d1596.py        (the rows; a summary on stderr, one JSON line on stdout)
    python drives/qt-genreq-d1596.py clean  (what a run that stopped short left behind)

`./quantity-table.sh` runs the first after the change-set rows. In the api's own process (httpx over ASGI: the real
routes, the real database), on throwaways made here and removed at the end: account `fx.qtgenreq.<stamp>@bench.intelcost.io`,
workspace `fx.qt-genreq.<stamp>` with one project, and one registered client `QT general requirements <stamp>`.

The flag (the founder's first condition): the `general_requirements` feature flag is SQL-only (D-1593), so the drive adds
its own throwaway workspace's id to the flag row's list when it starts, removes that one id at the end, and fails itself
when the row does not read afterwards exactly as it read before. It never creates the row: a bench without it fails the
rows ("no general_requirements flag row") rather than seeding one. The marker on the throwaway's own classification node
is written the same way (no route sets it before step d).

The rows, the six paths step a's smoke left out (plan §19):

- typed: a general requirement line in SF and one in LF with a typed quantity (`typed_over`, the override a person types
  with its reason) keep it through a duration save, a driver save and a rename, and are never marked stale; the project's
  item list, its detail list and the line's own read answer with no sheet.
- change set: after the real sign-in with View and suggest changes, a set with a sub-item list and a cost component on a
  sheetless line is pending and leaves the line byte-identical; accepted through the app's route, the sub-items carry the
  parent's origin, no sheet and quantities from the typed one, and the component is on the line; undone, the line reads
  as before.
- share: a share link's guest bundle lists the sheetless lines among its item details, each with no sheet.
- undo: a package deleted with its contents, one of them a sheetless line, restored from its snapshot brings the line back
  under its own uuid, its quantity and its driver; a custom folder holding one deleted moves it to Unfiled, and restored
  files it back.
- unfiled: a sheetless line moved out of Unfiled into a folder, and Unfiled renamed to a real folder takes one along.
- assembly: an assembly saved from a manual line with no sheet (a sub-item and a component) applied to a sheetless line
  adds its sub-item with no sheet, reading the typed quantity, and copies its component. The second tab's live update is
  the project-frame announce, proven by hand in the browser (D-1596).
- The throwaways are removed and the flag row reads as it was found.

stderr: FAIL lines and the summary. stdout: one JSON line {checks, wrong, mcp_calls}. An api without the AI apps feature
or with AGENT_ENABLED off prints one SKIPPED line (and the shell fails on it). The guard is imported first.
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
from typing import Any
from urllib.parse import parse_qs, urlsplit

FOUNDER = {e.lower() for e in guard.FOUNDER_EMAILS}
STATELESS = "2026-07-28"
META = {"io.modelcontextprotocol/protocolVersion": STATELESS, "io.modelcontextprotocol/clientCapabilities": {}}
REDIRECT = "http://127.0.0.1:45814/callback"
CLIENT = "QT general requirements "
EMAIL_PREFIX = "fx.qtgenreq."
WORKSPACE_PREFIX = "fx.qt-genreq."
FLAG_KEY = "general_requirements"
ITEM_KEYS = (
    "name",
    "unit",
    "origin",
    "sheet_uuid",
    "sheet_uuids",
    "folder_uuid",
    "layer_uuid",
    "classification_ref_id",
    "manual_quantity_override",
    "override_reason",
    "effective_quantity",
    "is_stale",
    "applied_assembly",
)
"""What a line reads as, before and after a set that is undone."""


def err(line: str) -> None:
    print(line, file=sys.stderr, flush=True)


FLAG_READ = "SELECT enabled_globally, enabled_for_workspace_ids FROM feature_flag WHERE key = :k"
FLAG_ADD = (
    "UPDATE feature_flag SET enabled_for_workspace_ids = array_append(enabled_for_workspace_ids, CAST(:i AS BIGINT))"
    " WHERE key = :k AND NOT (CAST(:i AS BIGINT) = ANY(enabled_for_workspace_ids))"
)
FLAG_REMOVE = (
    "UPDATE feature_flag SET enabled_for_workspace_ids = array_remove(enabled_for_workspace_ids, CAST(:i AS BIGINT))"
    " WHERE key = :k"
)


async def flag_row(session: Any) -> tuple[bool, list[int]] | None:
    """The flag row as it stands: on for everyone, and the internal workspace ids it names."""
    from sqlalchemy import text

    found = (await session.execute(text(FLAG_READ), {"k": FLAG_KEY})).first()
    if found is None:
        return None
    return bool(found[0]), [int(x) for x in (found[1] or [])]


async def flag_remove(session: Any, workspace_ids: list[int]) -> None:
    """Only the given ids out of the flag row's list; every other id stays as it is."""
    from sqlalchemy import text

    for ws_id in workspace_ids:
        await session.execute(text(FLAG_REMOVE), {"i": ws_id, "k": FLAG_KEY})


async def remove(workspace_uuids: list[str], emails: list[str], client_ids: list[str]) -> tuple[int, tuple[int, int, int]]:
    """The throwaways gone: each `fx.qt-genreq.` workspace's prefixes cleared and its row deleted (its rows cascade: the
    project, the lines, their drivers, the change sets), its id taken out of the flag row; the accounts' call log rows,
    then the accounts (their grants and tokens cascade); the registered clients. Returns the files left and what is left
    of each."""
    from sqlalchemy import delete, select

    from app.core import storage
    from app.database import SessionFactory
    from app.features.agent.models import AgentCallLog, OAuthClient
    from app.features.auth.models import User
    from app.features.deletion import erase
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
            prefixes = erase.workspace_prefixes(ws_uuid)
            for prefix in prefixes:
                storage.delete_prefix(prefix, workspace_uuid=ws_uuid)
            files += sum(len(storage.list_keys(prefix)) for prefix in prefixes)
            await flag_remove(session, [int(ws_id)])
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
    """Every `fx.qt-genreq.` workspace (its id out of the flag row too), `fx.qtgenreq.` account and `QT general
    requirements` client a run that stopped short left."""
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
    print(f"General requirements throwaways removed: {len(spaces)} workspaces, {len(emails)} accounts, {len(clients)} clients; left {left[0]} workspaces, {left[1]} accounts, {left[2]} clients, {files} files")
    return 0 if (files, left) == (0, (0, 0, 0)) else 1


def line_state(row: dict[str, Any]) -> tuple[Any, ...]:
    """What the six paths watch on a line: no sheet, not stale, the quantity a person typed and its reason."""
    return (row["sheet_uuid"], row["sheet_uuids"], row["is_stale"], row["manual_quantity_override"], row["override_reason"], row["effective_quantity"], row["unit"])


def shape(snapshot: dict[str, Any]) -> dict[str, Any]:
    """A line as it compares with its own earlier state: its fields, its sub-items' and its components' names."""
    return {
        "item": {k: snapshot["item"].get(k) for k in ITEM_KEYS},
        "children": [(c.get("name_base") or c["name"], c["sheet_uuid"], c["effective_quantity"]) for c in snapshot["children"]],
        "components": [c["name"] for c in snapshot["components"]],
    }


def exact(snapshot: dict[str, Any]) -> str:
    """The same line before and after a pending set: everything it reads, uuids included."""
    return json.dumps(snapshot, sort_keys=True, default=str)


async def run(out: Any) -> int:
    if importlib.util.find_spec("app.features.agent") is None:
        err("SKIPPED  general requirements, the six sheetless paths (D-1596): this api has no AI apps feature")
        out.write(json.dumps({"skipped": "no AI apps feature in this api", "checks": 0}))
        return 0
    import logging

    import httpx

    logging.disable(logging.INFO)  # no request lines: they name the throwaway ids
    logging.getLogger("app.features.auth.tier").setLevel(logging.ERROR)  # no country on the bench: expected

    import app.models_registry  # noqa: F401
    from app.config import settings

    if not settings.agent_enabled:
        err("SKIPPED  general requirements, the six sheetless paths (D-1596): AGENT_ENABLED is off on this api")
        out.write(json.dumps({"skipped": "AGENT_ENABLED is off", "checks": 0}))
        return 0
    from sqlalchemy import select, text, update

    from app.database import SessionFactory
    from app.features.classification.models import WorkspaceClassification
    from app.features.workspace.models import Workspace
    from app.main import app

    stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    email = f"{EMAIL_PREFIX}{stamp}@bench.intelcost.io"
    if email in FOUNDER:  # never: the pattern cannot be a founder's, refused all the same
        raise SystemExit("qt-genreq: a founder account")
    wrong: list[str] = []
    n = 0

    def check(rid: str, got: object, want: object) -> None:
        nonlocal n
        n += 1
        if got != want:
            wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")

    # A TEST-NET address per run, so the registration limit per address is not spent by the bench's own.
    transport = httpx.ASGITransport(app=app, client=(f"192.0.2.{random.randint(1, 254)}", 4000))
    client = httpx.AsyncClient(transport=transport, base_url="http://qt", timeout=120)
    workspace_uuid = ""
    client_id = ""
    calls = 0
    waited = 0
    flag_before: tuple[bool, list[int]] | None = None
    flagged: int | None = None
    try:
        password = "Qt-" + secrets.token_urlsafe(18)
        made = await client.post("/api/auth/register", json={"email": email, "password": password, "full_name": "QT general requirements"})
        if made.status_code != 201:
            raise RuntimeError(f"register: {made.status_code}")
        app_token = (await client.post("/api/auth/login", json={"email": email, "password": password})).json()["access_token"]
        h = {"Authorization": f"Bearer {app_token}"}
        r = await client.post("/api/workspace", headers=h, json={"name": f"{WORKSPACE_PREFIX}{stamp}"})
        workspace_uuid = r.json()["uuid"]
        w = f"/api/workspace/{workspace_uuid}"
        project = (await client.post(f"{w}/project", headers=h, json={"name": "fx.qt-genreq project"})).json()["uuid"]
        base = f"{w}/project/{project}"

        async def must(method: str, url: str, want: int, **kw: Any) -> Any:
            """A route a person's edit takes: its answer, or the failure it was."""
            r = await client.request(method, url, headers=h, **kw)
            if r.status_code != want:
                raise RuntimeError(f"{method} {url.split('/project/')[-1] if '/project/' in url else url.rsplit('/', 2)[-1]}: {r.status_code} {r.text[:200]}")
            return r.json() if r.content else None

        # The flag: off for a workspace the row does not name (404, nothing of the feature shows); then this throwaway's
        # own id appended to the row, once, and nothing else on it touched.
        r = await client.get(f"{w}/genreq", headers=h)
        check("genreq-flag-off-404", r.status_code, 404)
        async with SessionFactory() as session:
            ws_id = await session.scalar(select(Workspace.id).where(Workspace.uuid == uuid_module.UUID(workspace_uuid)))
            if ws_id is None:
                raise RuntimeError("the throwaway workspace has no row")
            flag_before = await flag_row(session)
            if flag_before is None:
                raise RuntimeError("no general_requirements flag row: the flag is SQL-only (D-1593), and this drive never seeds one")
            await session.execute(text(FLAG_ADD), {"i": int(ws_id), "k": FLAG_KEY})
            await session.commit()
            flagged = int(ws_id)
            now = await flag_row(session)
        check("genreq-flag-adds-own-id-only", now, (flag_before[0], [*flag_before[1], flagged]))
        lists = await must("GET", f"{w}/genreq", 200)
        check("genreq-flag-on-200", (sorted(lists.keys()), lists["nodes_flagged"]), (["nodes_flagged", "prices", "rates", "templates"], 0))

        # The marker on the throwaway's own tree: the first division carries it, so every line on it is a general
        # requirement (plan §3.3; no route writes it before step d). Then the project's switch.
        nodes = sorted(await must("GET", f"{w}/classification", 200, params={"system": "csi"}), key=lambda x: x["sort_key"])
        gr_node = next((x for x in nodes if x.get("parent_uuid") is None), None)
        if gr_node is None:
            raise RuntimeError("no division in the throwaway's classification tree")
        async with SessionFactory() as session:
            await session.execute(
                update(WorkspaceClassification)
                .where(WorkspaceClassification.workspace_id == flagged, WorkspaceClassification.uuid == uuid_module.UUID(gr_node["uuid"]))
                .values(general_requirements=True)
            )
            await session.commit()
        marked = next(x for x in await must("GET", f"{w}/classification", 200, params={"system": "csi"}) if x["uuid"] == gr_node["uuid"])
        check("genreq-node-marked", marked.get("general_requirements"), True)
        saved = await must("PUT", f"{base}/genreq/settings", 200, json={"enabled": True})
        check("genreq-settings-on", (saved["enabled"], saved["mode"], saved["nodes_flagged"]), (True, "built_up", 1))

        async def make_line(name: str, unit: str, driver: dict[str, Any], layer_uuid: str | None = None) -> dict[str, Any]:
            body: dict[str, Any] = {"node_uuid": gr_node["uuid"], "name": name, "unit": unit, "driver": driver}
            if layer_uuid is not None:
                body["layer_uuid"] = layer_uuid
            return dict(await must("POST", f"{base}/genreq/line", 201, json=body))

        async def items() -> dict[str, dict[str, Any]]:
            return {x["uuid"]: x for x in await must("GET", f"{base}/takeoff/item", 200)}

        async def details() -> dict[str, dict[str, Any]]:
            return {x["uuid"]: x for x in await must("GET", f"{base}/takeoff/item/detail", 200)}

        async def one(item_uuid: str) -> dict[str, Any]:
            return dict(await must("GET", f"{base}/takeoff/item/{item_uuid}", 200))

        async def snapshot(item_uuid: str) -> dict[str, Any]:
            detail = await one(item_uuid)
            listed = await must("GET", f"{base}/takeoff/item", 200)
            components = await must("GET", f"{base}/estimate/components", 200)
            children = sorted((x for x in listed if x.get("parent_uuid") == item_uuid), key=lambda x: (x["position"], x["uuid"]))
            return {
                "item": detail,
                "children": children,
                "components": sorted((x for x in components if x["item_uuid"] == item_uuid), key=lambda x: (x["position"], x["uuid"])),
            }

        # ---- typed: an SF and an LF line with a typed quantity, never stale, kept through every write ------------
        typed_driver = {"driver_kind": "one_time", "params": {"rate": 100, "unit": "each"}, "state": "on", "typed_over": True}
        sf = await make_line("QT typed SF", "SF", typed_driver)
        lf = await make_line("QT typed LF", "LF", typed_driver)
        sf_uuid, lf_uuid = str(sf["item_uuid"]), str(lf["item_uuid"])
        check("typed-lines-created", (sf["origin"], sf["unit"], lf["unit"], sf["driver"]["typed_over"], sf["layer_uuid"] is not None), ("general_requirement", "SF", "LF", True, True))
        await must("PUT", f"{base}/takeoff/item/{sf_uuid}/quantity", 200, json={"manual_quantity_override": 2500, "override_reason": "QT typed"})
        await must("PUT", f"{base}/takeoff/item/{lf_uuid}/quantity", 200, json={"manual_quantity_override": 640.5, "override_reason": "QT typed"})
        typed_sf = (None, [], False, 2500.0, "QT typed", 2500.0, "SF")
        typed_lf = (None, [], False, 640.5, "QT typed", 640.5, "LF")
        listed = await items()
        check("typed-sf", line_state(listed[sf_uuid]), typed_sf)
        check("typed-lf", line_state(listed[lf_uuid]), typed_lf)
        # What rewrites every driver-made quantity leaves a typed line alone: a duration, the driver saved again, a rename.
        duration = await must("PUT", f"{base}/genreq/duration", 200, json={"field_weeks": 10, "startup_weeks": 1, "closeout_weeks": 1, "float_weeks": 1})
        check("typed-duration-weeks", (float(duration["priced_weeks"]), float(duration["weeks_with_float"])), (12.0, 13.0))
        await must("PUT", f"{base}/genreq/line/{sf_uuid}/driver", 200, json=typed_driver)
        await must("PATCH", f"{base}/takeoff/item/{sf_uuid}", 200, json={"name": "QT typed SF, renamed"})
        listed, det = await items(), await details()
        check("typed-kept", (line_state(listed[sf_uuid]), line_state(listed[lf_uuid])), (typed_sf, typed_lf))
        check("typed-reads-sheetless", (det[sf_uuid]["sheet_uuid"], det[sf_uuid]["is_stale"], det[lf_uuid]["effective_quantity"], (await one(sf_uuid))["name"]), (None, False, 640.5, "QT typed SF, renamed"))

        # ---- change set: the sign-in as an AI app makes it, View and suggest changes ---------------------------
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
        check("signin-register", reg.status_code, 201)
        client_id = reg.json()["client_id"]
        r = await client.get(
            "/oauth/authorize",
            params={
                "response_type": "code",
                "client_id": client_id,
                "redirect_uri": REDIRECT,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "state": secrets.token_urlsafe(12),
                "resource": settings.agent_public_url,
                "scope": "intelcost.read intelcost.write",
            },
        )
        check("signin-authorize", r.status_code, 302)
        request_id = parse_qs(urlsplit(r.headers.get("location", "")).query).get("request", [""])[0]
        await must("PUT", f"{w}/agent", 200, json={"apps_allowed": True, "suggest_allowed": True})
        r = await client.post(f"/api/oauth/request/{request_id}/approve", headers=h, json={"workspaces": [workspace_uuid], "access": "suggest"})
        check("signin-approve", r.status_code, 200)
        q = parse_qs(urlsplit(r.json().get("redirect", "")).query)
        r = await client.post(
            "/oauth/token",
            data={"client_id": client_id, "resource": settings.agent_public_url, "grant_type": "authorization_code", "code": q.get("code", [""])[0], "redirect_uri": REDIRECT, "code_verifier": verifier},
        )
        pair = r.json()
        check("signin-token", (r.status_code, pair.get("token_type"), pair.get("scope")), (200, "Bearer", "intelcost.read intelcost.write"))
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
            """A tool's structured answer and the code it refused with, or None when it answered. A `rate_limited`
            answer (the writes window) is waited out for its `retry_after`, once, as an AI app does."""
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

        # A set on the sheetless SF line: two sub-items reading the typed quantity and a material component. Pending, it
        # leaves the line byte-identical; accepted, the sub-items carry the parent's origin and no sheet; undone, as before.
        before = await snapshot(sf_uuid)
        changes = [
            {"kind": "sub_items", "target": sf_uuid, "payload": {"sub_items": [{"name": "QT sub A", "formula_text": "parent * 2", "unit": "SF"}, {"name": "QT sub B", "formula_text": "parent / 10", "unit": "EA"}]}},
            {"kind": "cost_components", "target": sf_uuid, "payload": {"op": "add", "fields": {"kind": "material", "name": "QT component", "pricing_mode": "unit", "qty_formula": "parent", "unit": "SF"}}},
        ]
        data, refused = await tool("propose_estimate_changes", {"project": project, "title": "QT sheetless set", "changes": changes})
        check("changeset-proposed", (refused, data.get("status"), data.get("changes"), data.get("pending"), [c["kind"] for c in data.get("changes_list", [])]), (None, "pending", 2, 2, ["sub_items", "cost_components"]))
        set1 = str(data.get("change_set"))
        check("changeset-pending-byte-identical", exact(await snapshot(sf_uuid)) == exact(before), True)
        decided = await must("POST", f"{base}/agent/change-set/{set1}/accept", 200, json={})
        check("changeset-accepted", (decided["change_set"]["status"], len(decided["done"]), decided["skipped"]), ("accepted", 2, []))
        after = await snapshot(sf_uuid)
        check(
            "changeset-accepted-sub-items-sheetless",
            [(c.get("name_base") or c["name"], c["origin"], c["sheet_uuid"], c["sheet_uuids"], c["effective_quantity"], c["unit"]) for c in after["children"]],
            [("QT sub A", "general_requirement", None, [], 5000.0, "SF"), ("QT sub B", "general_requirement", None, [], 250.0, "EA")],
        )
        check("changeset-accepted-component", ([c["name"] for c in after["components"]], line_state(after["item"])), (["QT component"], typed_sf))
        undone = await must("POST", f"{base}/agent/change-set/{set1}/undo", 200, json={})
        restored = await snapshot(sf_uuid)
        check("changeset-undone-as-before", (undone["change_set"]["status"], len(undone["done"]), shape(restored) == shape(before)), ("undone", 2, True))
        if shape(restored) != shape(before):
            wrong.append(f"FAIL  changeset-undone-as-before-where: {json.dumps(shape(before), default=str)[:500]} != {json.dumps(shape(restored), default=str)[:500]}")

        # ---- share: the guest bundle of a share link lists the sheetless lines among its item details ------------
        link = await must("POST", f"{base}/share-link", 201)
        r = await client.get(f"/api/share/{link['token']}/bundle")
        bundle = r.json() if r.status_code == 200 else {}
        shown = {x["uuid"]: x for x in bundle.get("items", [])}
        check(
            "share-bundle-sheetless-lines",
            (r.status_code, link["enabled"], sf_uuid in shown, lf_uuid in shown, shown.get(sf_uuid, {}).get("sheet_uuid"), shown.get(sf_uuid, {}).get("effective_quantity"), shown.get(lf_uuid, {}).get("unit")),
            (200, True, True, True, None, 2500.0, "LF"),
        )

        # ---- undo: a package deleted with its contents, a sheetless line among them, restored whole ---------------
        package = await must("POST", f"{base}/takeoff/layer", 201, json={"name": "QT other package"})
        in_package = await make_line("QT line in a package", "LS", {"driver_kind": "amount", "params": {"amount": 1200}, "state": "on", "typed_over": False}, package["uuid"])
        pk_uuid = str(in_package["item_uuid"])
        listed = await items()
        check("package-line", (listed[pk_uuid]["layer_uuid"], listed[pk_uuid]["sheet_uuid"], listed[pk_uuid]["manual_quantity_override"], listed[pk_uuid]["override_reason"]), (package["uuid"], None, 1.0, "General requirement: amount"))
        token = (await must("GET", f"{base}/takeoff/layer/{package['uuid']}/snapshot", 200, params={"with_contents": "true"}))["token"]
        gone = await must("DELETE", f"{base}/takeoff/layer/{package['uuid']}", 200, params={"with_contents": "true"})
        r = await client.get(f"{base}/takeoff/item/{pk_uuid}", headers=h)
        genreq = await must("GET", f"{base}/genreq", 200)
        check("package-deleted-with-line", (gone["detail"], r.status_code, [str(x["item_uuid"]) for x in genreq["lines"] if str(x["item_uuid"]) == pk_uuid]), ("Layer deleted.", 404, []))
        await must("POST", f"{base}/takeoff/structure/restore", 200, json={"token": token})
        back = await one(pk_uuid)
        genreq = await must("GET", f"{base}/genreq", 200)
        driver_back = next((x["driver"] for x in genreq["lines"] if str(x["item_uuid"]) == pk_uuid), None)
        check(
            "package-restored-line-whole",
            (back["uuid"], back["sheet_uuid"], back["layer_uuid"], back["manual_quantity_override"], back["name"], (driver_back or {}).get("driver_kind"), (driver_back or {}).get("params")),
            (pk_uuid, None, package["uuid"], 1.0, "QT line in a package", "amount", {"amount": 1200}),
        )

        # A custom folder holding a sheetless line: deleted, the line is unfiled; restored, it is filed there again.
        folder = await must("POST", f"{base}/takeoff/folder", 201, json={"name": "QT folder"})
        moved = await must("PATCH", f"{base}/takeoff/item/{lf_uuid}", 200, json={"folder_uuid": folder["uuid"]})
        check("unfiled-moved-out", (moved["folder_uuid"], moved["sheet_uuid"], moved["effective_quantity"]), (folder["uuid"], None, 640.5))
        ftoken = (await must("GET", f"{base}/takeoff/folder/{folder['uuid']}/snapshot", 200))["token"]
        await must("DELETE", f"{base}/takeoff/folder/{folder['uuid']}", 200)
        listed = await items()
        check("folder-deleted-line-unfiled", (listed[lf_uuid]["folder_uuid"], line_state(listed[lf_uuid])), (None, typed_lf))
        await must("POST", f"{base}/takeoff/structure/restore", 200, json={"token": ftoken})
        folders = {f["uuid"]: f for f in await must("GET", f"{base}/takeoff/folder", 200)}
        listed = await items()
        check("folder-restored-line-filed", (folder["uuid"] in folders, listed[lf_uuid]["folder_uuid"], line_state(listed[lf_uuid])), (True, folder["uuid"], typed_lf))

        # ---- unfiled: Unfiled renamed to a real folder takes the sheetless line that was unfiled along -------------
        was_unfiled = await must("POST", f"{base}/takeoff/folder/from-unfiled", 201, json={"name": "QT was unfiled"})
        listed = await items()
        check("unfiled-renamed-takes-line", (listed[sf_uuid]["folder_uuid"], listed[sf_uuid]["sheet_uuid"], listed[lf_uuid]["folder_uuid"]), (was_unfiled["uuid"], None, folder["uuid"]))

        # ---- assembly: saved from a manual line with no sheet, applied to the sheetless SF line --------------------
        source = await must("POST", f"{base}/takeoff/item", 201, json={"name": "QT sheetless source", "type": "sf", "unit": "SF", "origin": "manual"})
        src = str(source["uuid"])
        check("assembly-source-sheetless", (source["sheet_uuid"], source["origin"], source["is_stale"]), (None, "manual", False))
        await must("PUT", f"{base}/takeoff/item/{src}/sub-items", 200, json={"sub_items": [{"name": "QT assembly sub", "formula_text": "parent * 3", "unit": "SF"}]})
        await must("POST", f"{base}/estimate/components", 201, json={"item_uuid": src, "kind": "material", "name": "QT assembly material", "pricing_mode": "unit", "qty_formula": "parent", "unit": "SF"})
        assembly = await must("POST", f"{w}/assembly/from-item", 201, json={"project_uuid": project, "item_uuid": src, "name": f"QT sheetless assembly {stamp}"})
        check("assembly-from-sheetless-source", (len(assembly["children"]), len(assembly["components"])), (1, 1))
        applied = await must("POST", f"{w}/assembly/{assembly['uuid']}/apply", 200, json={"project_uuid": project, "item_uuid": sf_uuid})
        with_assembly = await snapshot(sf_uuid)
        check(
            "assembly-applied-to-sheetless-line",
            (applied["added_sub_items"], applied["components_copied"], shape(with_assembly)["children"], shape(with_assembly)["components"], with_assembly["item"]["applied_assembly"], line_state(with_assembly["item"])),
            (1, 1, [("QT assembly sub", None, 7500.0)], ["QT assembly material"], assembly["name"], typed_sf),
        )

        # The whole project still reads: four top-level lines with no sheet (the three general requirement lines and
        # the manual source), their sub-items, the costs, and the three lines in the general requirements read.
        det = await details()
        costs = await must("GET", f"{base}/estimate/costs", 200)
        genreq = await must("GET", f"{base}/genreq", 200)
        sheetless = [x for x in det.values() if x["sheet_uuid"] is None and x.get("parent_uuid") is None]
        check("project-reads-whole", (len(sheetless), isinstance(costs.get("lines"), list), sorted(x["name"] for x in genreq["lines"])), (4, True, ["QT line in a package", "QT typed LF", "QT typed SF, renamed"]))
    except Exception as exc:  # a setup failure is a failed row set, never a pass
        wrong.append(f"FAIL  genreq-setup: {type(exc).__name__}: {str(exc)[:300]}")
    finally:
        await client.aclose()
        files, left = await remove([workspace_uuid] if workspace_uuid else [], [email], [client_id])
        check("genreq-throwaways-removed", (files, left), (0, (0, 0, 0)))
        if flagged is not None:
            async with SessionFactory() as session:
                await flag_remove(session, [flagged])  # once more, should the workspace row have been gone already
                await session.commit()
                check("genreq-flag-row-as-found", await flag_row(session), flag_before)
    out.write(json.dumps({"checks": n, "wrong": len(wrong), "mcp_calls": calls}))
    for line in wrong:
        err(line)
    err(f"General requirements, the six sheetless paths (D-1596, this side): {n} checks, {calls} MCP calls{f', {waited} s waited for the writes window' if waited else ''}, {'all right' if not wrong else f'{len(wrong)} wrong'}")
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
