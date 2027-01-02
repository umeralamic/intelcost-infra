"""D-1613 (F59 step e, plan §10 A1), quantity-table rows: general requirements read and changed over MCP.

    python drives/qt-genreq-mcp-d1613.py        (the rows; a summary on stderr, one JSON line on stdout)
    python drives/qt-genreq-mcp-d1613.py clean  (what a run that stopped short left behind)

In the api's own process (httpx over ASGI: the real routes, the real database), on throwaways made here and removed at
the end: account `fx.qtgenreq.<stamp>@bench.intelcost.io`, workspace `fx.qt-genreq.<stamp>` with one project, one
registered client `QT general requirements <stamp>`; the `general_requirements` flag names the throwaway workspace for
the run (array_append at the start, array_remove at the end; no other workspace's entry is touched). The sign-in is the
real one with View and suggest changes, as `qt-changes-d1572.py` makes it. The figures are the engine's through the
takeoff runner (D-1574), so the runner image must carry the app commit with D-1608's words.

The rows:

- `get_general_requirements` on a workspace the flag does not name answers `available` false, and a
  `general_requirement` change there is refused `general_requirements_off`; the flag on and the project's switch off,
  `enabled` false and the same refusal.
- The switch on (job type gc_all_trades) and a typed duration of 12 + 1 + 1 weeks through the app's routes; two lines
  made through the line route under the flagged CSI 01 node: a one-time line of 64 labor hours with no rate (in a
  project with no wage set: `needs_basis`, "needs the laborer's rate", words "One time · 1 visit") and a time line at
  500.00 a week landing in other (14 weeks, 7,000.00, "Time · 500.00/wk"). The read carries both, the duration (14
  priced weeks) and the check block (weeks 14, direct cost 0, no table, no band).
- Before any duration is typed (D-1614, the founder's answer 1 of 2027-01-02): a set with a first duration of 14 + 1 + 1
  accepted, 16 priced weeks; undone, the project reads `duration` null and the time line's row is what it was, waiting
  for a duration, with no typed zeros left.
- A set with the one-time line's hourly wage typed at 30.00: pending as a change on the line, the review read's
  `current` holds the stored driver, nothing landed; previewed, the direct cost moves by 1,920.00 (64 h × 30.00, no
  wage set so no burden); accepted, the line reads calculated, 64 man-hours, 1,920.00, words "One time · 1 visit ·
  64 h × 30.00/h (typed)" and the wage used (Laborer, 30.00, typed), and `get_estimate_summary` reads 8,920.00;
  undone, the line needs its rate again and the stored params are as they were.
- A set with no target, the duration 14 + 1 + 1: pending as "Project duration" (no target, no package); previewed,
  the time line moves by 1,000.00 and nothing landed; accepted, 16 priced weeks, the line 16 WK and 8,000.00, the check
  block's weeks 16; undone, 14 and 7,000.00.
- A kind change with whole params (amount 2,500.00): accepted, 2,500.00 and "Amount · 2,500.00"; undone, the one-time
  driver as before. The time line turned off: accepted, state off, words "off", cost 0; undone, 7,000.00 again.
- Refusals: driver and duration in one payload, a duration with a target, a new kind without its params, a percent
  driver without a basis (`invalid_arguments`); a time scope package the project has not (`not_found`); a plain manual
  line (`not_general_requirement`). Nothing is left awaiting review: the app's list is empty and every set reads
  undone.
- The Bid Form over MCP (F60, plan §10 B), on the same throwaway, its own flag named for it: `get_bid_form` off, not
  started, then started; a bid item proposed, accepted (source ai) and undone; the time line (7,000.00) put on it,
  its figures the runner's: cost 7,000.00, one line, and undone back to spread; an update of one field alone; and the
  refusals (off, not started, an unknown section, a taken number, a heading or an unknown item as a link's target, left
  out with no reason, a field the form has not, a target on a bid item).
- The throwaways are removed and the flags forget the workspace.

The runner window (12 computed estimates a minute per connection, D-1574 7) is a product limit these rows reach:
a read whose `computed_note` names it is waited out once for the window to turn, as an AI app does, and the summary
says how long.

stderr: this side's FAIL lines and its summary. stdout: one JSON line with the counts. An api without the AI apps
feature or with AGENT_ENABLED off prints one SKIPPED line. The guard is imported first.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import asyncio
import base64
import hashlib
import importlib.util
import json
import os
import random
import re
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
BID_FLAG_KEY = "bid_form"


def err(line: str) -> None:
    print(line, file=sys.stderr, flush=True)


async def flag_workspace(workspace_id: int, on: bool, key: str = FLAG_KEY) -> None:
    """The flag names the throwaway workspace (on) or forgets it (off): one element of the array, no other's."""
    from sqlalchemy import func, select, update

    from app.database import SessionFactory
    from app.features.flag.models import FeatureFlag

    async with SessionFactory() as session:
        flag_id = await session.scalar(select(FeatureFlag.id).where(FeatureFlag.key == key))
        if flag_id is None:
            if on:
                session.add(FeatureFlag(key=key, description="General requirements (F59)" if key == FLAG_KEY else "Bid Form (F60)", enabled_globally=False, enabled_for_workspace_ids=[workspace_id]))
        else:
            change = func.array_append if on else func.array_remove
            await session.execute(
                update(FeatureFlag).where(FeatureFlag.id == flag_id).values(enabled_for_workspace_ids=change(FeatureFlag.enabled_for_workspace_ids, workspace_id))
            )
        await session.commit()


async def remove(workspace_uuids: list[str], emails: list[str], client_ids: list[str]) -> tuple[int, tuple[int, int, int]]:
    """The throwaways gone: each `fx.qt-genreq.` workspace forgotten by the flag, every prefix of it cleared (it holds no
    files; the clearing is a check), its row deleted (its rows cascade: the change sets and changes included); the
    accounts' call log rows, then the accounts (their grants and tokens cascade); the registered clients. Returns the
    files left and what is left of each."""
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
    for ws_id, _ws_uuid, name in found:
        if name.startswith(WORKSPACE_PREFIX):
            await flag_workspace(ws_id, False)
            await flag_workspace(ws_id, False, BID_FLAG_KEY)
    async with SessionFactory() as session:
        for ws_id, ws_uuid, name in found:
            if not name.startswith(WORKSPACE_PREFIX):
                continue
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
    """Every `fx.qt-genreq.` workspace, `fx.qtgenreq.` account and `QT general requirements` client a run that stopped
    short left."""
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
    print(f"General requirements MCP throwaways removed: {len(spaces)} workspaces, {len(emails)} accounts, {len(clients)} clients; left {left[0]} workspaces, {left[1]} accounts, {left[2]} clients, {files} files")
    return 0 if (files, left) == (0, (0, 0, 0)) else 1


def computed(line: dict[str, Any]) -> dict[str, Any]:
    return dict(line.get("computed") or {})


def priced_by(line: dict[str, Any]) -> dict[str, Any]:
    return dict(line.get("priced_by") or {})


def weeks_of(read: dict[str, Any]) -> float | None:
    duration = read.get("duration") or {}
    return float(duration["priced_weeks"]) if duration.get("priced_weeks") is not None else None


async def run(out: Any) -> int:
    if importlib.util.find_spec("app.features.agent") is None or importlib.util.find_spec("app.features.genreq") is None:
        err("SKIPPED  general requirements over MCP (D-1613): this api has no AI apps or no general requirements feature")
        out.write(json.dumps({"skipped": "no AI apps or general requirements feature in this api", "checks": 0}))
        return 0
    import logging

    import httpx

    logging.disable(logging.INFO)  # no request lines: they name the throwaway ids
    logging.getLogger("app.features.auth.tier").setLevel(logging.ERROR)  # no country on the bench: expected

    import app.models_registry  # noqa: F401
    from app.config import settings

    if not settings.agent_enabled:
        err("SKIPPED  general requirements over MCP (D-1613): AGENT_ENABLED is off on this api")
        out.write(json.dumps({"skipped": "AGENT_ENABLED is off", "checks": 0}))
        return 0
    from sqlalchemy import select

    from app.database import SessionFactory
    from app.features.workspace.models import Workspace
    from app.main import app

    stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    email = f"{EMAIL_PREFIX}{stamp}@bench.intelcost.io"
    if email in FOUNDER:  # never: the pattern cannot be a founder's, refused all the same
        raise SystemExit("qt-genreq-mcp: a founder account")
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
        project_name = "fx.qt-genreq project"
        project = (await client.post(f"{w}/project", headers=h, json={"name": project_name})).json()["uuid"]
        base = f"{w}/project/{project}"
        async with SessionFactory() as session:
            ws_id = await session.scalar(select(Workspace.id).where(Workspace.uuid == uuid_module.UUID(workspace_uuid)))
        if ws_id is None:
            raise RuntimeError("the throwaway workspace has no row")

        async def must(method: str, url: str, want: int, **kw: Any) -> Any:
            """A route a person's edit takes: its answer, or the failure it was."""
            r = await client.request(method, url, headers=h, **kw)
            if r.status_code != want:
                raise RuntimeError(f"{method} {url.split('/project/')[-1] if '/project/' in url else url.rsplit('/', 2)[-1]}: {r.status_code} {r.text[:200]}")
            return r.json() if r.content else None

        # The sign-in, as an AI app makes it, asking View and suggest changes; the owner allows apps and suggestions.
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
        check("genreq-mcp-signin-register", reg.status_code, 201)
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
        check("genreq-mcp-signin-authorize", r.status_code, 302)
        request_id = parse_qs(urlsplit(r.headers.get("location", "")).query).get("request", [""])[0]
        setting = await must("PUT", f"{w}/agent", 200, json={"apps_allowed": True})
        setting = await must("PUT", f"{w}/agent", 200, json={"suggest_allowed": True})
        check("genreq-mcp-signin-owner-allows", (setting["apps_allowed"], setting["suggest_allowed"]), (True, True))
        r = await client.post(f"/api/oauth/request/{request_id}/approve", headers=h, json={"workspaces": [workspace_uuid], "access": "suggest"})
        check("genreq-mcp-signin-approve", r.status_code, 200)
        q = parse_qs(urlsplit(r.json().get("redirect", "")).query)
        r = await client.post(
            "/oauth/token",
            data={"client_id": client_id, "resource": settings.agent_public_url, "grant_type": "authorization_code", "code": q.get("code", [""])[0], "redirect_uri": REDIRECT, "code_verifier": verifier},
        )
        pair = r.json()
        check("genreq-mcp-signin-token", (r.status_code, pair.get("token_type"), pair.get("scope")), (200, "Bearer", "intelcost.read intelcost.write"))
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
            answer (the writes window) is waited out once for its `retry_after`, as an AI app does."""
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

        async def read(name: str = "get_general_requirements") -> dict[str, Any]:
            """The general requirements read with the engine's figures. The runner window (12 computed estimates a
            minute per connection, D-1574 7: a read spends one, a preview two) is a product limit these rows reach
            (ten reads, two previews and a summary in under a minute): a read whose `computed_note` names it is
            waited out once for the window to turn, as an AI app does; the wait is counted in the summary."""
            nonlocal waited
            for attempt in (1, 2):
                data, refused = await tool(name, {"project": project})
                if refused is not None:
                    raise RuntimeError(f"{name} refused {refused}")
                note = str(data.get("computed_note") or "")
                if "computed estimates" not in note or attempt == 2:
                    return data
                found = re.search(r"(\d+) seconds", note)
                pause = min(65, max(1, int(found.group(1)) if found else 60)) + 1
                waited += pause
                await asyncio.sleep(pause)
            raise RuntimeError(f"{name}: unreachable")

        def line_of(data: dict[str, Any], item_uuid: str) -> dict[str, Any]:
            return next((x for x in data.get("lines") or [] if x.get("item_uuid") == item_uuid), {})

        async def propose(title: str, changes: list[dict[str, Any]]) -> tuple[dict[str, Any], str | None]:
            return await tool("propose_estimate_changes", {"project": project, "title": title, "changes": changes})

        async def decide(set_uuid: str, what: str) -> dict[str, Any]:
            return dict(await must("POST", f"{base}/agent/change-set/{set_uuid}/{what}", 200, json={}))

        r = await mcp("tools/list")
        listed = {t["name"] for t in r.json()["result"]["tools"]}
        check("genreq-mcp-tool-listed", "get_general_requirements" in listed, True)
        duration_change = {"kind": "general_requirement", "payload": {"duration": {"field_weeks": 14, "startup_weeks": 1, "closeout_weeks": 1, "days_per_week": 5, "hours_per_day": 8}}, "note": "two more field weeks"}

        # Before the flag names the workspace: not available; a change refused. Then the flag on, the switch still off.
        data, refused = await tool("get_general_requirements", {"project": project})
        check("genreq-mcp-not-available", (refused, data.get("available"), data.get("enabled")), (None, False, False))
        data, refused = await propose("QT flag off", [duration_change])
        check("genreq-mcp-flag-off-refused", refused, "general_requirements_off")
        await flag_workspace(ws_id, True)
        data, refused = await tool("get_general_requirements", {"project": project})
        check("genreq-mcp-switch-off", (refused, data.get("available"), data.get("enabled"), (data.get("settings") or {}).get("enabled")), (None, True, False, False))
        data, refused = await propose("QT switch off", [duration_change])
        check("genreq-mcp-switch-off-refused", refused, "general_requirements_off")

        # The switch on, the duration typed, two lines under the flagged CSI 01 node, and a plain manual line.
        nodes = await must("GET", f"{w}/classification", 200, params={"system": "csi"})  # seeds the tree (D-58)
        under_01 = sorted((x for x in nodes if not x.get("archived") and str(x.get("code") or "").replace(" ", "").startswith("01")), key=lambda x: x["sort_key"])
        if not under_01:
            raise RuntimeError("no CSI 01 node in the throwaway's tree")
        root = under_01[0]
        on = await must("PUT", f"{base}/genreq/settings", 200, json={"enabled": True, "job_type": "gc_all_trades"})
        check("genreq-mcp-switch-on", (on["enabled"], on["job_type"], on["nodes_flagged"] >= 1), (True, "gc_all_trades", True))
        mob = await must("POST", f"{base}/genreq/line", 201, json={"node_uuid": root["uuid"], "name": "QT mobilization", "driver": {"driver_kind": "one_time", "params": {"visits": 1, "labor_hours": 64}}})
        power = await must("POST", f"{base}/genreq/line", 201, json={"node_uuid": root["uuid"], "name": "QT temporary power", "driver": {"driver_kind": "time", "params": {"rate": 500, "rate_unit": "week", "cost_kind": "other"}}})
        mob_uuid, power_uuid = str(mob["item_uuid"]), str(power["item_uuid"])

        async def power_item() -> dict[str, Any]:
            """The time line's own row, without the stamps a write moves."""
            rows = await must("GET", f"{base}/takeoff/item", 200)
            rows = rows["items"] if isinstance(rows, dict) else rows
            row = next(x for x in rows if str(x["uuid"]) == power_uuid)
            return {k: v for k, v in row.items() if k not in ("updated_at", "version", "revision")}

        check("genreq-mcp-lines-made", (mob["origin"], (mob["driver"] or {}).get("driver_kind"), power["origin"], (power["driver"] or {}).get("driver_kind")), ("general_requirement", "one_time", "general_requirement", "time"))
        plain = await must("POST", f"{base}/takeoff/item", 201, json={"name": "QT plain line", "type": "count", "unit": "EA", "origin": "manual"})
        plain_uuid = str(plain["uuid"])

        # 0 (D-1614): a first duration, accepted and undone, leaves no duration, not typed zeros.
        before = await must("GET", f"{base}/genreq", 200)
        item_before = await power_item()
        data, refused = await propose("QT first duration", [duration_change])
        check("genreq-mcp-first-duration-proposed", (before["duration"], refused, data.get("status")), (None, None, "pending"))
        set_0 = str(data.get("change_set"))
        decided = await decide(set_0, "accept")
        landed = await must("GET", f"{base}/genreq", 200)
        check("genreq-mcp-first-duration-landed", (decided["change_set"]["status"], float(landed["duration"]["priced_weeks"]), (await power_item())["manual_quantity_override"]), ("accepted", 16.0, 16.0))
        undone = await decide(set_0, "undo")
        after = await must("GET", f"{base}/genreq", 200)
        check("genreq-mcp-first-duration-undone", (undone["change_set"]["status"], after["duration"], after), ("undone", None, before))
        check("genreq-mcp-first-duration-line-as-before", await power_item(), item_before)
        rw = await read()
        check("genreq-mcp-first-duration-waits", (weeks_of(rw), computed(line_of(rw, power_uuid)).get("state"), computed(line_of(rw, power_uuid)).get("cost")), (None, "needs_duration", 0.0))
        # Then the duration a person types.
        dur = await must("PUT", f"{base}/genreq/duration", 200, json={"field_weeks": 12, "startup_weeks": 1, "closeout_weeks": 1, "days_per_week": 5, "hours_per_day": 8})
        check("genreq-mcp-duration-typed", (float(dur["priced_weeks"]), dur["source"]), (14.0, "typed"))

        r0 = await read()
        m0, p0 = line_of(r0, mob_uuid), line_of(r0, power_uuid)
        check("genreq-mcp-read", (r0.get("enabled"), (r0.get("settings") or {}).get("job_type"), weeks_of(r0), len(r0.get("lines") or []), r0.get("computed_note"), (r0.get("workspace") or {}).get("table_rows")), (True, "gc_all_trades", 14.0, 2, None, 0))
        check("genreq-mcp-read-one-time", (priced_by(m0).get("kind"), priced_by(m0).get("state"), computed(m0).get("state"), computed(m0).get("note"), priced_by(m0).get("words"), m0.get("wage"), computed(m0).get("cost"), m0.get("starter")), ("one_time", "on", "needs_basis", "needs the laborer's rate", "One time · 1 visit", None, 0.0, None))
        check("genreq-mcp-read-time", (priced_by(p0).get("kind"), computed(p0).get("qty"), computed(p0).get("unit"), computed(p0).get("cost"), computed(p0).get("state"), priced_by(p0).get("words")), ("time", 14.0, "WK", 7000.0, "calculated", "Time · 500.00/wk"))
        chk0 = r0.get("check") or {}
        check("genreq-mcp-read-check", (chk0.get("job_type"), chk0.get("weeks"), chk0.get("direct_cost"), chk0.get("has_table"), chk0.get("band"), r0.get("packages") is not None), ("gc_all_trades", 14.0, 0.0, False, None, True))

        # A: the one-time line's hourly wage typed at 30.00.
        data, refused = await propose("QT wage", [{"kind": "general_requirement", "target": mob_uuid, "payload": {"driver": {"params": {"hourly_wage": 30}}}, "note": "the laborer's rate typed"}])
        ch = dict((data.get("changes_list") or [{}])[0])
        check("genreq-mcp-wage-proposed", (refused, data.get("status"), data.get("changes"), ch.get("kind"), ch.get("target"), ch.get("target_label"), ch.get("affects_every_project"), ch.get("capability")), (None, "pending", 1, "general_requirement", mob_uuid, "QT mobilization", False, "canEditEstimates"))
        set_a = str(data.get("change_set"))
        review = await must("GET", f"{base}/agent/change-set/{set_a}", 200)
        row_a = dict(review["changes"][0])
        check("genreq-mcp-wage-review", (((row_a.get("current") or {}).get("driver") or {}).get("params"), ((row_a.get("payload") or {}).get("driver") or {}).get("params"), ((row_a.get("payload") or {}).get("driver") or {}).get("driver_kind")), ({"visits": 1, "labor_hours": 64}, {"visits": 1, "labor_hours": 64, "hourly_wage": 30}, "one_time"))
        r1 = await read()
        m1 = line_of(r1, mob_uuid)
        check("genreq-mcp-wage-nothing-landed", (computed(m1).get("state"), priced_by(m1).get("params")), ("needs_basis", {"visits": 1, "labor_hours": 64}))
        pv, refused = await tool("preview_estimate_changes", {"project": project, "change_set": set_a})
        eff = pv.get("effect") or {}
        moved = next((x for x in eff.get("lines") or [] if x.get("item_uuid") == mob_uuid), {})
        check("genreq-mcp-wage-preview", (refused, pv.get("changes_applied"), pv.get("applied"), (eff.get("direct_cost") or {}).get("delta"), moved.get("delta"), (moved.get("after") or {}).get("cost")), (None, 1, False, 1920.0, 1920.0, 1920.0))
        decided = await decide(set_a, "accept")
        c_a = dict(decided["change_set"]["changes"][0])
        check("genreq-mcp-wage-accepted", (decided["change_set"]["status"], c_a.get("state"), (((c_a.get("before") or {}).get("driver") or {}).get("params") or {}).get("hourly_wage"), (((c_a.get("after") or {}).get("driver") or {}).get("params") or {}).get("hourly_wage")), ("accepted", "accepted", None, 30))
        r2 = await read()
        m2 = line_of(r2, mob_uuid)
        check("genreq-mcp-wage-landed", (computed(m2).get("state"), computed(m2).get("man_hours"), computed(m2).get("cost"), computed(m2).get("labor_cost"), priced_by(m2).get("words"), m2.get("wage")), ("calculated", 64.0, 1920.0, 1920.0, "One time · 1 visit · 64 h × 30.00/h (typed)", {"craft": "Laborer", "rate": 30, "source": "typed"}))
        summary, refused = await tool("get_estimate_summary", {"project": project})
        check("genreq-mcp-wage-summary", (refused, ((summary.get("totals") or {}).get("direct") or {}).get("item_cost")), (None, 8920.0))
        undone = await decide(set_a, "undo")
        r3 = await read()
        m3 = line_of(r3, mob_uuid)
        check("genreq-mcp-wage-undone", (undone["change_set"]["status"], computed(m3).get("state"), priced_by(m3).get("params"), computed(m3).get("cost")), ("undone", "needs_basis", {"visits": 1, "labor_hours": 64}, 0.0))

        # B: the project's duration, a change with no target.
        data, refused = await propose("QT duration", [duration_change])
        ch = dict((data.get("changes_list") or [{}])[0])
        check("genreq-mcp-duration-proposed", (refused, data.get("status"), ch.get("kind"), ch.get("target"), ch.get("target_label"), ch.get("bid_package"), ch.get("affects_every_project")), (None, "pending", "general_requirement", None, "Project duration", None, False))
        set_b = str(data.get("change_set"))
        review = await must("GET", f"{base}/agent/change-set/{set_b}", 200)
        row_b = dict(review["changes"][0])
        check("genreq-mcp-duration-review", float((((row_b.get("current") or {}).get("duration") or {}).get("field_weeks")) or 0), 12.0)
        pv, refused = await tool("preview_estimate_changes", {"project": project, "change_set": set_b})
        eff = pv.get("effect") or {}
        moved = next((x for x in eff.get("lines") or [] if x.get("item_uuid") == power_uuid), {})
        check("genreq-mcp-duration-preview", (refused, pv.get("changes_applied"), (eff.get("direct_cost") or {}).get("delta"), moved.get("delta"), (moved.get("after") or {}).get("qty"), (moved.get("after") or {}).get("cost")), (None, 1, 1000.0, 1000.0, 16.0, 8000.0))
        still = await must("GET", f"{base}/genreq", 200)
        check("genreq-mcp-duration-preview-nothing-landed", float(still["duration"]["priced_weeks"]), 14.0)
        decided = await decide(set_b, "accept")
        c_b = dict(decided["change_set"]["changes"][0])
        check("genreq-mcp-duration-accepted", (decided["change_set"]["status"], float((((c_b.get("before") or {}).get("duration") or {}).get("field_weeks")) or 0), float((((c_b.get("after") or {}).get("duration") or {}).get("field_weeks")) or 0)), ("accepted", 12.0, 14.0))
        r4 = await read()
        p4 = line_of(r4, power_uuid)
        check("genreq-mcp-duration-landed", (weeks_of(r4), computed(p4).get("qty"), computed(p4).get("cost"), (r4.get("check") or {}).get("weeks")), (16.0, 16.0, 8000.0, 16.0))
        undone = await decide(set_b, "undo")
        r5 = await read()
        p5 = line_of(r5, power_uuid)
        check("genreq-mcp-duration-undone", (undone["change_set"]["status"], weeks_of(r5), computed(p5).get("qty"), computed(p5).get("cost")), ("undone", 14.0, 14.0, 7000.0))

        # C: a kind change with whole params; the time line turned off.
        data, refused = await propose("QT amount", [{"kind": "general_requirement", "target": mob_uuid, "payload": {"driver": {"driver_kind": "amount", "params": {"amount": 2500}}}}])
        check("genreq-mcp-kind-proposed", (refused, data.get("status")), (None, "pending"))
        set_c = str(data.get("change_set"))
        decided = await decide(set_c, "accept")
        r6 = await read()
        m6 = line_of(r6, mob_uuid)
        check("genreq-mcp-kind-landed", (decided["change_set"]["status"], priced_by(m6).get("kind"), priced_by(m6).get("params"), computed(m6).get("state"), computed(m6).get("cost"), priced_by(m6).get("words")), ("accepted", "amount", {"amount": 2500}, "calculated", 2500.0, "Amount · 2,500.00"))
        undone = await decide(set_c, "undo")
        r7 = await read()
        m7 = line_of(r7, mob_uuid)
        check("genreq-mcp-kind-undone", (undone["change_set"]["status"], priced_by(m7).get("kind"), priced_by(m7).get("params"), computed(m7).get("state")), ("undone", "one_time", {"visits": 1, "labor_hours": 64}, "needs_basis"))
        data, refused = await propose("QT off", [{"kind": "general_requirement", "target": power_uuid, "payload": {"driver": {"state": "off"}}}])
        check("genreq-mcp-off-proposed", (refused, data.get("status")), (None, "pending"))
        set_d = str(data.get("change_set"))
        decided = await decide(set_d, "accept")
        r8 = await read()
        p8 = line_of(r8, power_uuid)
        check("genreq-mcp-off-landed", (decided["change_set"]["status"], priced_by(p8).get("state"), computed(p8).get("state"), priced_by(p8).get("words"), computed(p8).get("cost")), ("accepted", "off", "off", "off", 0.0))
        undone = await decide(set_d, "undo")
        r9 = await read()
        p9 = line_of(r9, power_uuid)
        check("genreq-mcp-off-undone", (undone["change_set"]["status"], priced_by(p9).get("state"), computed(p9).get("state"), computed(p9).get("cost")), ("undone", "on", "calculated", 7000.0))

        # The refusals.
        for rid, changes, want in (
            ("genreq-mcp-refused-both", [{"kind": "general_requirement", "target": mob_uuid, "payload": {"driver": {"params": {"hourly_wage": 30}}, "duration": {"field_weeks": 10}}}], "invalid_arguments"),
            ("genreq-mcp-refused-duration-with-target", [{"kind": "general_requirement", "target": mob_uuid, "payload": {"duration": {"field_weeks": 10}}}], "invalid_arguments"),
            ("genreq-mcp-refused-kind-without-params", [{"kind": "general_requirement", "target": mob_uuid, "payload": {"driver": {"driver_kind": "amount"}}}], "invalid_arguments"),
            ("genreq-mcp-refused-percent-without-basis", [{"kind": "general_requirement", "target": mob_uuid, "payload": {"driver": {"driver_kind": "percent", "params": {"percent": 1}}}}], "invalid_arguments"),
            ("genreq-mcp-refused-unknown-package", [{"kind": "general_requirement", "target": power_uuid, "payload": {"driver": {"time_scope_layer_uuid": str(uuid_module.uuid4())}}}], "not_found"),
            ("genreq-mcp-refused-plain-line", [{"kind": "general_requirement", "target": plain_uuid, "payload": {"driver": {"params": {"hourly_wage": 30}}}}], "not_general_requirement"),
        ):
            data, refused = await propose("QT refused", changes)
            check(rid, refused, want)
        # D (F60): the Bid Form read and changed. The time line is 14 weeks × 500.00 = 7,000.00.
        def bid_item(**fields: Any) -> dict[str, Any]:
            return {"kind": "bid_item", "payload": {"op": "create", "fields": fields}}

        def bid_link(target: str, **payload: Any) -> dict[str, Any]:
            return {"kind": "bid_link", "target": target, "payload": payload}

        data, refused = await tool("get_bid_form", {"project": project})
        check("bidform-mcp-not-available", (refused, data.get("available")), (None, False))
        data, refused = await propose("QT bid form off", [bid_link(power_uuid, disposition="spread")])
        check("bidform-mcp-off-refused", refused, "bid_form_off")
        await flag_workspace(ws_id, True, BID_FLAG_KEY)
        data, refused = await tool("get_bid_form", {"project": project})
        check("bidform-mcp-not-started", (refused, data.get("available"), data.get("started")), (None, True, False))
        data, refused = await propose("QT bid form not started", [bid_link(power_uuid, disposition="spread")])
        check("bidform-mcp-not-started-refused", refused, "bid_form_not_started")
        started = await must("POST", f"{base}/bid-form", 201, json={})
        section = str(started["sections"][0]["uuid"])
        b0 = await read("get_bid_form")
        places = {str(x["item_uuid"]): x["place"] for x in b0.get("not_on_an_item") or []}
        check("bidform-mcp-read", (b0.get("started"), len(b0.get("sections") or []), b0["sections"][0]["items"], places.get(power_uuid), places.get(plain_uuid), b0.get("computed_note")), (True, 1, [], "spread", "waiting", None))

        data, refused = await propose("QT bid item", [bid_item(section_uuid=section, number="1", description="QT site power", unit="LS", owner_qty=1)])
        ch = dict((data.get("changes_list") or [{}])[0])
        check("bidform-mcp-item-proposed", (refused, data.get("status"), ch.get("kind"), ch.get("target"), ch.get("target_label"), ch.get("capability")), (None, "pending", "bid_item", None, "1 · QT site power", "canEditEstimates"))
        set_e = str(data.get("change_set"))
        check("bidform-mcp-item-nothing-landed", (await must("GET", f"{base}/bid-form", 200))["items"], [])
        decided = await decide(set_e, "accept")
        rows = (await must("GET", f"{base}/bid-form", 200))["items"]
        check("bidform-mcp-item-landed", (decided["change_set"]["status"], [(x["number"], x["description"], x["unit"], float(x["owner_qty"]), x["source"]) for x in rows]), ("accepted", [("1", "QT site power", "LS", 1.0, "ai")]))
        item_uuid = str(rows[0]["uuid"])

        data, refused = await propose("QT bid link", [bid_link(power_uuid, bid_item_uuid=item_uuid)])
        check("bidform-mcp-link-proposed", (refused, data.get("status")), (None, "pending"))
        set_f = str(data.get("change_set"))
        review = await must("GET", f"{base}/agent/change-set/{set_f}", 200)
        row_f = dict(review["changes"][0])
        check("bidform-mcp-link-review", ((row_f.get("current") or {}).get("where"), (row_f.get("payload") or {}).get("where")), (None, "on bid item 1 · QT site power"))
        decided = await decide(set_f, "accept")
        b1 = await read("get_bid_form")
        on = dict(b1["sections"][0]["items"][0])
        figures = dict(on.get("computed") or {})
        check("bidform-mcp-link-landed", (decided["change_set"]["status"], [x["item_uuid"] for x in on.get("lines") or []], figures.get("cost"), figures.get("total") == (b1.get("computed") or {}).get("total"), (b1.get("computed") or {}).get("estimate_total") == (b1.get("computed") or {}).get("total")), ("accepted", [power_uuid], 7000.0, True, True))

        data, refused = await propose("QT bid item unit", [{"kind": "bid_item", "payload": {"op": "update", "bid_item": item_uuid, "fields": {"unit": "EA"}}}])
        check("bidform-mcp-update-proposed", (refused, data.get("status")), (None, "pending"))
        set_g = str(data.get("change_set"))
        await decide(set_g, "accept")
        row = dict((await must("GET", f"{base}/bid-form", 200))["items"][0])
        check("bidform-mcp-update-landed", (row["unit"], row["number"], row["description"], float(row["owner_qty"])), ("EA", "1", "QT site power", 1.0))
        await decide(set_g, "undo")
        row = dict((await must("GET", f"{base}/bid-form", 200))["items"][0])
        check("bidform-mcp-update-undone", (row["unit"], row["description"]), ("LS", "QT site power"))

        for rid, changes, want in (
            ("bidform-mcp-refused-section", [bid_item(section_uuid=str(uuid_module.uuid4()), number="9", description="x")], "not_found"),
            ("bidform-mcp-refused-number", [bid_item(section_uuid=section, number="1", description="x")], "number_taken"),
            ("bidform-mcp-refused-field", [bid_item(section_uuid=section, number="9", description="x", price=5)], "invalid_arguments"),
            ("bidform-mcp-refused-item-target", [{**bid_item(section_uuid=section, number="9"), "target": power_uuid}], "invalid_arguments"),
            ("bidform-mcp-refused-unknown-item", [bid_link(power_uuid, bid_item_uuid=str(uuid_module.uuid4()))], "not_found"),
            ("bidform-mcp-refused-no-reason", [bid_link(power_uuid, disposition="left_out")], "invalid_arguments"),
        ):
            data, refused = await propose("QT refused", changes)
            check(rid, refused, want)
        undone = await decide(set_f, "undo")
        links = (await must("GET", f"{base}/bid-form", 200))["links"]
        check("bidform-mcp-link-undone", (undone["change_set"]["status"], links), ("undone", []))
        undone = await decide(set_e, "undo")
        check("bidform-mcp-item-undone", (undone["change_set"]["status"], (await must("GET", f"{base}/bid-form", 200))["items"]), ("undone", []))

        pending_sets = await must("GET", f"{base}/agent/change-set", 200)  # the app's list: awaiting review
        every_set = await must("GET", f"{base}/agent/change-set", 200, params={"status": "all"})
        check("genreq-mcp-nothing-pending", ([x["uuid"] for x in pending_sets], sorted(x["status"] for x in every_set)), ([], ["undone"] * 8))
    except Exception as exc:  # a setup failure is a failed row set, never a pass
        wrong.append(f"FAIL  genreq-mcp-setup: {type(exc).__name__}: {str(exc)[:300]}")
    finally:
        await client.aclose()
        files, left = await remove([workspace_uuid] if workspace_uuid else [], [email], [client_id])
        check("genreq-mcp-throwaways-removed", (files, left), (0, (0, 0, 0)))
    out.write(json.dumps({"checks": n, "wrong": len(wrong), "mcp_calls": calls}))
    for line in wrong:
        err(line)
    err(f"General requirements over MCP (D-1613, this side): {n} checks, {calls} MCP calls{f', {waited} s waited for a product window' if waited else ''}, {'all right' if not wrong else f'{len(wrong)} wrong'}")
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
