"""D-1550 (F58 Phase 1), quantity-table rows: the hand-worked shapes read back through the MCP endpoint.

    python drives/qt-mcp-d1550.py        < cases.json > mcp-py.json
    python drives/qt-mcp-d1550.py clean  (what a run that stopped short left behind)

`./quantity-table.sh` runs the first after the api's engine pass. In the api's own process (httpx over ASGI: the real
routes, the real database, the real bench bucket for the blank pages), on throwaways made here and removed at the end:
account `fx.qtmcp.<stamp>@bench.intelcost.io`, workspace `fx.qt-mcp.<stamp>` with one project, a blank page for each page
size and scale the named rows use (its files deleted under that workspace's prefixes), and one registered client
`QT MCP rows <stamp>`. The rows of browser/lib/quantity-cases.mjs that have a name, and the generated rows on the same
pages and scales, are stored through the takeoff routes as the app stores them: an ellipse's or an arc's outline sampled
as the app samples it (its figure still comes from its parameters), a deduct owned by the section it sits in, the
modifiers set as the item dialog sets them (a 1.25 slope as the pitch 9/12; a height over a volume as a height set after
it, which clears the volume, as the api never holds both). `outside-entirely` cannot be stored: the api refuses a deduct
that misses its section (409), and that refusal is its row.

The sign-in is the real one: the client registered (RFC 7591), /oauth/authorize, the consent read while the workspace's
AI apps are off (`apps_off`), the owner's switch turned on, consent approved View only, the code exchanged with its PKCE
verifier. Then over the MCP endpoint at protocol 2026-07-28 (stateless): tools/list names the contract's read tools (a
View only grant sees no write tool, D-1572; the write tools are the change-set rows' drive, qt-changes-d1572.py);
list_takeoff_items lists every stored item, none stale; get_takeoff_item, for each named row, gives the same quantity
and unit, and each mark's points in sheet points (the stored point times the page, 2 places), its deduct flag and its
own measure (the api's engine on that shape at the sheet's scale, 4 places). Those reads stay under the 120 calls a
minute a grant may make; then get_guide is called until the limit refuses one (`rate_limited`, the wait in seconds and
"Too many calls. Try again in ..."). The refresh token turns into a new pair that works; the person's Disconnect then
refuses the new access token (401) and the new refresh token (invalid_grant); the call log holds one row per call.

stdout: {"rows": [{"id", "qty", "unit"}], "chosen": n} for the browser's pass, which compares each quantity with the
browser's engine, the api's (python.json) and the hand answer, to the 4 places the tools give, and each unit with what
the modifiers make. stderr: this side's FAIL lines and its summary. An api tree without the AI apps feature (F58 stays on
f58-mcp until it is merged) or with AGENT_ENABLED off prints one SKIPPED line and no rows. The guard is imported first.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import asyncio
import base64
import hashlib
import importlib.util
import json
import math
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
REDIRECT = "http://127.0.0.1:45813/callback"
ELLIPSE_SAMPLES = 64  # the app's outline samples (src/lib/takeoff/engine/shapes.ts)
ARC_SAMPLES = 48
POINTS_MOST = 500  # get_takeoff_item's points a mark (POINTS_PER_MARK_MOST)
UNITS = {"lf": "LF", "sf": "SF", "count": "EA"}
CLIENT = "QT MCP rows "
REFUSED = {"outside-entirely": (409, "Subtract has no overlap")}
"""Rows no item can hold: the api refuses their deduct as it refuses the app's, and that refusal is the row."""


def err(line: str) -> None:
    print(line, file=sys.stderr, flush=True)


def outline(shape: dict[str, Any]) -> list[list[float]]:
    """A shape's points as the app stores them: an ellipse's or an arc's outline sampled, else its own."""
    if shape["vertices"]:
        return [list(p) for p in shape["vertices"]]
    meta = shape.get("meta") or {}
    if meta.get("kind") == "ellipse":
        cx, cy, rx, ry = meta["cx"], meta["cy"], abs(meta["rx"]), abs(meta["ry"])
        steps = [2 * math.pi * i / ELLIPSE_SAMPLES for i in range(ELLIPSE_SAMPLES)]
        return [[cx + rx * math.cos(t), cy + ry * math.sin(t)] for t in steps]
    if meta.get("kind") == "arc":
        # The app's arcRadii: rx and ry when stored (D-275), else legacy's one r both ways.
        rx, ry = (abs(meta.get("rx", 0)), abs(meta.get("ry", 0))) if "rx" in meta or "ry" in meta else (abs(meta["r"]),) * 2
        steps = [meta["a0"] + meta["sweep"] * i / ARC_SAMPLES for i in range(ARC_SAMPLES + 1)]
        return [[meta["cx"] + rx * math.cos(t), meta["cy"] + ry * math.sin(t)] for t in steps]
    raise ValueError("a shape with no points and no outline")


def owner_of(adds: list[dict[str, Any]], hole: dict[str, Any]) -> int:
    """The section a deduct sits in: the first whose box holds the deduct's centre."""
    points = outline(hole)
    hx, hy = sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)
    for i, shape in enumerate(adds):
        xs, ys = [p[0] for p in outline(shape)], [p[1] for p in outline(shape)]
        if min(xs) <= hx <= max(xs) and min(ys) <= hy <= max(ys):
            return i
    return 0


def modifiers(case: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """The item dialog's fields for a row's `mods`, and any set after the item is made."""
    mods = case.get("mods") or {}
    first: dict[str, Any] = {}
    later: dict[str, Any] = {}
    if "volumeDepthFt" in mods:
        first["volume_depth_ft"] = mods["volumeDepthFt"]
        if "volumeWidthFt" in mods:
            first["volume_width_ft"] = mods["volumeWidthFt"]
    if "heightFt" in mods:
        (later if first else first)["height_ft"] = mods["heightFt"]
    if "pitchFactor" in mods:
        rise = 12 * math.sqrt(mods["pitchFactor"] ** 2 - 1)
        first.update(pitch_mode="riseRun", pitch_entry=f"{rise:g}/12")
    if "resultUnit" in mods:
        first["result_unit"] = mods["resultUnit"]
    return first, later


async def remove(workspace_uuids: list[str], emails: list[str], client_ids: list[str]) -> tuple[int, tuple[int, int, int]]:
    """The throwaways gone: each `fx.qt-mcp.` workspace's page preparation settled, every prefix of it cleared, its row
    deleted (its rows, the AI apps ones included, cascade); the accounts' call log rows, then the accounts (their grants
    and tokens cascade); the registered clients. Returns the files left and the workspaces, accounts and clients left."""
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
    users = [e for e in emails if e.startswith("fx.qtmcp.") and e.lower() not in FOUNDER]
    clients = [c for c in client_ids if c]
    async with SessionFactory() as session:
        found = (await session.execute(select(Workspace.id, Workspace.uuid, Workspace.name).where(Workspace.uuid.in_(ids)))).all() if ids else []
        for ws_id, ws_uuid, name in found:
            if not name.startswith("fx.qt-mcp."):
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
    """Every `fx.qt-mcp.` workspace, `fx.qtmcp.` account and `QT MCP rows` client a run that stopped short left."""
    from sqlalchemy import select

    import app.models_registry  # noqa: F401
    from app.database import SessionFactory
    from app.features.agent.models import OAuthClient
    from app.features.auth.models import User
    from app.features.workspace.models import Workspace

    async with SessionFactory() as session:
        spaces = [str(u) for u in await session.scalars(select(Workspace.uuid).where(Workspace.name.like("fx.qt-mcp.%")))]
        emails = list(await session.scalars(select(User.email).where(User.email.like("fx.qtmcp.%@bench.intelcost.io"))))
        clients = list(await session.scalars(select(OAuthClient.client_id).where(OAuthClient.client_name.like(CLIENT + "%"), OAuthClient.kind == "dcr")))
    files, left = await remove(spaces, emails, clients)
    print(f"MCP row throwaways removed: {len(spaces)} workspaces, {len(emails)} accounts, {len(clients)} clients; left {left[0]} workspaces, {left[1]} accounts, {left[2]} clients, {files} files")
    return 0 if (files, left) == (0, (0, 0, 0)) else 1


async def run(out: Any) -> int:
    if importlib.util.find_spec("app.features.agent") is None:
        err("SKIPPED  MCP rows (D-1550): this api has no AI apps feature (F58 stays on f58-mcp until it is merged)")
        out.write(json.dumps({"skipped": "no AI apps feature in this api", "rows": [], "chosen": 0}))
        return 0
    import logging

    import httpx

    logging.disable(logging.INFO)  # no request lines: they name the throwaway ids
    logging.getLogger("app.features.auth.tier").setLevel(logging.ERROR)  # no country on the bench: expected

    import app.features.agent as agent_feature
    import app.models_registry  # noqa: F401
    from app.config import settings

    if not settings.agent_enabled:
        err("SKIPPED  MCP rows (D-1550): AGENT_ENABLED is off on this api")
        out.write(json.dumps({"skipped": "AGENT_ENABLED is off", "rows": [], "chosen": 0}))
        return 0
    from sqlalchemy import func, select

    from app.database import SessionFactory
    from app.features.agent.models import AgentCallLog
    from app.features.auth.models import User
    from app.features.takeoff import quantity
    from app.features.takeoff.models import TakeoffItemType
    from app.main import app

    cases = json.load(sys.stdin)

    def key(c: dict[str, Any]) -> tuple[float, float, float]:
        return (float(c["page"][0]), float(c["page"][1]), float(c["fpp"]))

    named = [c for c in cases if not c["id"].startswith("gen-")]
    combos = sorted({key(c) for c in named})
    chosen = named + [c for c in cases if c["id"].startswith("gen-") and key(c) in set(combos)]
    contract = json.loads((Path(agent_feature.__file__).parent / "contract.json").read_text())

    stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    email = f"fx.qtmcp.{stamp}@bench.intelcost.io"
    if email in FOUNDER:  # never: the pattern cannot be a founder's, refused all the same
        raise SystemExit("qt-mcp: a founder account")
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
    read_one = 0
    rows: list[dict[str, Any]] = []
    try:
        password = "Qt-" + secrets.token_urlsafe(18)
        made = await client.post("/api/auth/register", json={"email": email, "password": password, "full_name": "QT MCP"})
        if made.status_code != 201:
            raise RuntimeError(f"register: {made.status_code}")
        app_token = (await client.post("/api/auth/login", json={"email": email, "password": password})).json()["access_token"]
        h = {"Authorization": f"Bearer {app_token}"}
        r = await client.post("/api/workspace", headers=h, json={"name": f"fx.qt-mcp.{stamp}"})
        workspace_uuid = r.json()["uuid"]
        w = f"/api/workspace/{workspace_uuid}"
        project = (await client.post(f"{w}/project", headers=h, json={"name": "fx.qt-mcp project"})).json()["uuid"]
        base = f"{w}/project/{project}"

        # A blank page for each page size and scale; its size in points is read when it is prepared.
        sheets: dict[tuple[float, float, float], str] = {}
        for width, height, fpp in combos:
            r = await client.post(
                f"{base}/drawing/sheet/new",
                headers=h,
                json={"name": f"fx {width:g} x {height:g} pt at {fpp:.6g} ft/pt", "width_in": width / 72, "height_in": height / 72},
            )
            if r.status_code != 201:
                raise RuntimeError(f"new page: {r.status_code} {r.text[:120]}")
            sheets[(width, height, fpp)] = str(r.json()["sheet_uuid"])
        sizes: dict[tuple[float, float, float], tuple[float, float]] = {}
        for _ in range(90):
            listed_sheets = {s["uuid"]: s for s in (await client.get(f"{base}/drawing/sheet", headers=h)).json()}
            sizes = {
                k: (float(listed_sheets[u]["width_pt"]), float(listed_sheets[u]["height_pt"]))
                for k, u in sheets.items()
                if listed_sheets.get(u, {}).get("width_pt")
            }
            if len(sizes) == len(sheets):
                break
            await asyncio.sleep(2)
        else:
            raise RuntimeError(f"{len(sheets) - len(sizes)} of {len(sheets)} new pages have no size after 180 s")
        for k, (wpt, hpt) in sizes.items():
            check(f"mcp-page-{k[0]:g}x{k[1]:g}", (round(wpt, 6), round(hpt, 6)), (k[0], k[1]))
        for k, u in sheets.items():
            r = await client.put(f"{base}/drawing/sheet/{u}/scale", headers=h, json={"feet_per_pt": k[2], "label": f"{k[2]:.6g} ft per point"})
            if r.status_code != 200:
                raise RuntimeError(f"scale: {r.status_code} {r.text[:120]}")

        # Each row an item: its first section with the item, then its other sections, then its deducts.
        stored: dict[str, tuple[str, list[tuple[dict[str, Any], list[list[float]], bool]]]] = {}
        made_items = 0

        async def store(c: dict[str, Any]) -> tuple[str, list[tuple[dict[str, Any], list[list[float]], bool]]] | None:
            """The row's item and the shapes sent, in the order the api keeps them; None for a refused row."""
            nonlocal made_items
            s = sheets[key(c)]
            adds = [x for x in c["shapes"] if x.get("role") != "subtract"]
            holes = [x for x in c["shapes"] if x.get("role") == "subtract"]
            first, later = modifiers(c)

            def shape_body(x: dict[str, Any], deduct: bool = False, owner: str | None = None) -> dict[str, Any]:
                body: dict[str, Any] = {"geom_type": c["type"], "vertices_json": outline(x), "sheet_uuid": s}
                if x.get("meta") is not None:
                    body["shape_meta"] = x["meta"]
                if deduct:
                    body.update(role="subtract", owner_uuid=owner)
                return body

            g0 = shape_body(adds[0])
            r = await client.post(
                f"{base}/takeoff/item",
                headers=h,
                json={"name": c["id"], "type": c["type"], "unit": UNITS[c["type"]], "sheet_uuid": s, "geometry": g0, **first},
            )
            if r.status_code != 201:
                raise RuntimeError(f"item: {r.status_code} {r.text[:160]}")
            made_items += 1
            item = str(r.json()["uuid"])
            sent = [(adds[0], g0["vertices_json"], False)]
            if len(adds) > 1 or holes:
                detail = (await client.get(f"{base}/takeoff/item/{item}", headers=h)).json()
                sections = [str(detail["geometries"][0]["uuid"])]
                for x in adds[1:]:
                    g = shape_body(x)
                    r = await client.post(f"{base}/takeoff/item/{item}/geometry", headers=h, json=g)
                    if r.status_code != 201:
                        raise RuntimeError(f"section: {r.status_code} {r.text[:160]}")
                    sections.append(str(r.json()["uuid"]))
                    sent.append((x, g["vertices_json"], False))
                for x in holes:
                    g = shape_body(x, True, sections[owner_of(adds, x)])
                    r = await client.post(f"{base}/takeoff/item/{item}/geometry", headers=h, json=g)
                    if c["id"] in REFUSED:
                        check(f"mcp-{c['id']}-refused", (r.status_code, r.json().get("detail")), REFUSED[c["id"]])
                        return None
                    if r.status_code != 201:
                        raise RuntimeError(f"deduct: {r.status_code} {r.text[:160]}")
                    sent.append((x, g["vertices_json"], True))
            if later:
                r = await client.patch(f"{base}/takeoff/item/{item}", headers=h, json=later)
                if r.status_code != 200:
                    raise RuntimeError(f"set after: {r.status_code} {r.text[:160]}")
            return item, sent

        for c in chosen:
            try:
                kept = await store(c)
            except RuntimeError as refused:
                wrong.append(f"FAIL  mcp-{c['id']}-stored: {refused}")
                continue
            if kept is not None:
                stored[c["id"]] = kept

        # The sign-in, as an AI app makes it.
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
        check("mcp-signin-register", reg.status_code, 201)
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
                "scope": "intelcost.read",
            },
        )
        check("mcp-signin-authorize", r.status_code, 302)
        request_id = parse_qs(urlsplit(r.headers.get("location", "")).query).get("request", [""])[0]

        async def standing() -> str | None:
            body = (await client.get(f"/api/oauth/request/{request_id}", headers=h)).json()
            return {str(x["uuid"]): x["standing"] for x in body.get("workspaces", [])}.get(workspace_uuid)

        check("mcp-signin-apps-off", await standing(), "apps_off")
        check("mcp-signin-owner-turns-on", (await client.put(f"{w}/agent", headers=h, json={"apps_allowed": True})).status_code, 200)
        check("mcp-signin-standing", await standing(), "ok")
        r = await client.post(f"/api/oauth/request/{request_id}/approve", headers=h, json={"workspaces": [workspace_uuid], "access": "view"})
        back = urlsplit(r.json().get("redirect", ""))
        q = parse_qs(back.query)
        check(
            "mcp-signin-approve",
            (f"{back.scheme}://{back.netloc}{back.path}", q.get("state", [None])[0], q.get("iss", [None])[0], bool(q.get("code"))),
            (REDIRECT, state, settings.agent_issuer.rstrip("/"), True),
        )

        async def token(form: dict[str, str]) -> httpx.Response:
            return await client.post("/oauth/token", data={"client_id": client_id, "resource": settings.agent_public_url, **form})

        r = await token({"grant_type": "authorization_code", "code": q.get("code", [""])[0], "redirect_uri": REDIRECT, "code_verifier": verifier})
        pair = r.json()
        check(
            "mcp-signin-token",
            (r.status_code, pair.get("token_type"), str(pair.get("access_token", "")).startswith(settings.agent_prefix), bool(pair.get("refresh_token")), pair.get("scope")),
            (200, "Bearer", True, True, "intelcost.read"),
        )
        bearer = pair["access_token"]
        next_id = 0

        async def mcp(method: str, params: dict[str, Any] | None = None, name: str | None = None, key_: str | None = None) -> httpx.Response:
            nonlocal next_id, calls
            next_id += 1
            calls += 1
            headers = {
                "Authorization": f"Bearer {key_ or bearer}",
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                "MCP-Protocol-Version": STATELESS,
                "Mcp-Method": method,
            }
            if name is not None:
                headers["Mcp-Name"] = name
            body = {"jsonrpc": "2.0", "id": next_id, "method": method, "params": {**(params or {}), "_meta": META}}
            return await client.post("/mcp", headers=headers, content=json.dumps(body))

        async def tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
            r = await mcp("tools/call", {"name": name, "arguments": arguments}, name)
            if r.status_code != 200:
                raise RuntimeError(f"{name}: {r.status_code} {r.text[:200]}")
            result = r.json()["result"]
            if result.get("isError"):
                raise RuntimeError(f"{name}: {result['content'][0]['text'][:200]}")
            return dict(result["structuredContent"])

        r = await mcp("tools/list")
        # A View only grant lists the contract's read tools; the write tools stay out of its sight (D-1572 7).
        readable = sorted(name for name, tool_ in contract["tools"].items() if tool_.get("scope", "intelcost.read") == "intelcost.read")
        check("mcp-tools-list", sorted(t["name"] for t in r.json()["result"]["tools"]), readable)

        listed: dict[str, dict[str, Any]] = {}
        cursor = None
        total = None
        while True:
            data = await tool("list_takeoff_items", {"project": project, "limit": 100, **({"cursor": cursor} if cursor else {})})
            listed.update({row["uuid"]: row for row in data["items"]})
            total, cursor = data["total"], data.get("next_cursor")
            if not cursor:
                break
        # Every item made is listed, a refused row's (its section kept, its deduct refused) included.
        check("mcp-list-total", (total, len(listed)), (made_items, made_items))
        check("mcp-list-none-stale", sorted(row["name"] for row in listed.values() if row["stale"]), [])

        for c in chosen:
            if c["id"] not in stored:
                continue
            item, sent = stored[c["id"]]
            row = listed.get(item)
            if row is None:
                wrong.append(f"FAIL  mcp-{c['id']}: not listed")
                continue
            rows.append({"id": c["id"], "qty": row["quantity"], "unit": row["unit"]})
            if c["id"].startswith("gen-"):
                continue
            read_one += 1
            try:
                got = await tool("get_takeoff_item", {"project": project, "item": item})
            except RuntimeError as refused:
                wrong.append(f"FAIL  mcp-{c['id']}-get: {refused}")
                continue
            check(f"mcp-{c['id']}-get", (got["item"]["quantity"], got["item"]["unit"]), (row["quantity"], row["unit"]))
            check(f"mcp-{c['id']}-marks", (len(got["marks"]), got["total_marks"]), (len(sent), len(sent)))
            wpt, hpt = sizes[key(c)]
            for j, ((shape, vertices, deduct), mark) in enumerate(zip(sent, got["marks"], strict=False)):
                check(f"mcp-{c['id']}-points-{j}", mark["points"], [[round(x * wpt, 2), round(y * hpt, 2)] for x, y in vertices[:POINTS_MOST]])
                check(f"mcp-{c['id']}-deduct-{j}", mark["deduct"], deduct)
                own = quantity.compute(TakeoffItemType(c["type"]), vertices, shape.get("meta"), c["fpp"], (wpt, hpt))
                want = float(len(vertices)) if c["type"] == "count" else round(own, 4)
                check(f"mcp-{c['id']}-measured-{j}", (mark["measured"], mark["measured_unit"]), (want, UNITS[c["type"]]))

        # The grant's calls past the minute's 120 are refused with the wait (11.7). At most two windows' worth: the minute
        # can turn once during the loop and start the count again. tools/list and the token routes are not counted, so
        # the rows after this still run.
        limited: dict[str, Any] = {}
        for _ in range(2 * settings.agent_rate_reads_per_minute + 1):
            r = await mcp("tools/call", {"name": "get_guide", "arguments": {}}, "get_guide")
            result = r.json().get("result", {})
            if result.get("isError"):
                limited = dict(result.get("structuredContent", {}).get("error", {}))
                break
        check("mcp-rate-limited", limited.get("code"), "rate_limited")
        wait = limited.get("retry_after")
        check(
            "mcp-rate-limited-wait",
            (isinstance(wait, int) and 0 < wait <= 60, str(limited.get("message", "")).startswith("Too many calls. Try again in ")),
            (True, True),
        )

        # A refresh turns into a new pair that works; the person's Disconnect then refuses both new tokens.
        r = await token({"grant_type": "refresh_token", "refresh_token": pair["refresh_token"]})
        fresh = r.json()
        check("mcp-refresh-rotates", (r.status_code, fresh.get("refresh_token") not in (None, pair["refresh_token"])), (200, True))
        check("mcp-refresh-works", (await mcp("tools/list", key_=fresh.get("access_token"))).status_code, 200)
        mine = (await client.get("/api/agent/grant", headers=h)).json()
        check("mcp-grant-listed", len(mine), 1)
        if mine:
            check("mcp-disconnect", (await client.delete(f"/api/agent/grant/{mine[0]['uuid']}", headers=h)).status_code, 204)
        check("mcp-disconnect-refuses-access", (await mcp("tools/list", key_=fresh.get("access_token"))).status_code, 401)
        r = await token({"grant_type": "refresh_token", "refresh_token": str(fresh.get("refresh_token"))})
        check("mcp-disconnect-refuses-refresh", (r.status_code, r.json().get("error")), (400, "invalid_grant"))

        # One call log row a call that signed in (the refused one has no account): `ok`, and the one `rate_limited`.
        async with SessionFactory() as session:
            uid = await session.scalar(select(User.id).where(User.email == email))
            logged = (
                await session.execute(
                    select(AgentCallLog.outcome, func.count()).where(AgentCallLog.user_id == uid).group_by(AgentCallLog.outcome)
                )
            ).all()
        check("mcp-call-log", dict(logged), {"ok": calls - 2, "rate_limited": 1})
    except Exception as exc:  # a setup failure is a failed row set, never a pass
        wrong.append(f"FAIL  mcp-setup: {type(exc).__name__}: {str(exc)[:240]}")
    finally:
        await client.aclose()
        files, left = await remove([workspace_uuid] if workspace_uuid else [], [email], [client_id])
        check("mcp-throwaways-removed", (files, left), (0, (0, 0, 0)))
    out.write(json.dumps({"rows": rows, "chosen": len([c for c in chosen if c["id"] not in REFUSED]), "read_one": read_one}))
    for line in wrong:
        err(line)
    err(
        f"MCP rows (D-1550, this side): {n} checks on {len(rows)} items stored through the takeoff routes "
        f"({read_one} read one by one), {calls} MCP calls, {'all right' if not wrong else f'{len(wrong)} wrong'}"
    )
    return 1 if wrong else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["clean"]:
        sys.exit(asyncio.run(clean()))
    # stdout carries only the rows: anything else the api prints goes to stderr.
    real = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)
    try:
        code = asyncio.run(run(real))
    finally:
        real.flush()
    sys.exit(code)
