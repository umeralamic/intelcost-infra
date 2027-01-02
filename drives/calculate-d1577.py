"""D-1577 option B, D-1621, by hand: a Calculate through the takeoff runner against the one the button stored, and its
accept and undo, row by row, on a throwaway project.

    docker compose exec -T api sh -lc "cd /srv && PYTHONPATH=/srv python drives/calculate-d1577.py <project uuid>"
    docker compose exec -T api sh -lc "cd /srv && PYTHONPATH=/srv python drives/calculate-d1577.py <project uuid> --accept <sheet uuid>"

The first reads only: for each sheet with a saved Calculate, what the runner answers (the refusal, or the lines that
would change, by sheet), the bundle's size and the time it took. Press Calculate in the app first: every sheet then
reads "nothing would change", which is the runner's lines equal to the button's.

`--accept` writes, on a project of an `fx.` throwaway workspace alone. It moves three of the sheet's stored lines (a
quantity, one retired, one on another sheet of the job when there is one) so the Calculate has something to give back,
then: proposes it, twice (one set); previews nothing; accepts; compares every table of the project after the accept and
the undo; undoes; accepts a second set after a surface moved (refused `stale`); undoes after a line was edited (refused
`changed_since`). The set rows it makes are deleted at the end and the lines put back. The guard is imported first.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import asyncio
import json
import sys
import time
import uuid as uuid_module
from types import SimpleNamespace
from typing import Any

from project_fingerprint import _schema
from sqlalchemy import select, text

import app.models_registry  # noqa: F401
from app.core import outbox
from app.core.dependencies import resolve_workspace
from app.core.errors import AppError
from app.database import SessionFactory
from app.features.agent import calculate, changes, runner
from app.features.agent.models import AgentChangeSet
from app.features.auth.models import User
from app.features.drawing.models import DrawingSheet
from app.features.earthwork.models import EarthworkResult
from app.features.project.models import Project
from app.features.workspace.capabilities import WorkspaceRole
from app.features.workspace.models import Workspace, WorkspaceMember

OWN_RECORD = ("agent_", "takeoff_item_history", "item_history", "audit", "notification", "project_visit", "work_session")
"""What a decision leaves on purpose: the set, each item's history steps, the log. Not compared."""

wrong: list[str] = []
checks = 0


def check(name: str, got: object, want: object) -> None:
    global checks
    checks += 1
    good = got == want
    print(f"{'right' if good else 'WRONG'}  {name}" + ("" if good else f": got {got!r}, want {want!r}"))
    if not good:
        wrong.append(name)


async def rows_of(session: Any, schema: Any, pid: int) -> dict[str, dict[str, str]]:
    """Every table's rows of the project by id, `updated_at` aside."""
    out: dict[str, dict[str, str]] = {}
    for table, source in schema.sources.items():
        if table.startswith(OWN_RECORD) or "id" not in schema.columns[table]:
            continue
        found = await session.execute(text(f"select t.id, (to_jsonb(t) - 'updated_at')::text {source}"), {"pid": pid})
        out[table] = {str(ref): row for ref, row in found}
    return out


def moved(a: dict[str, dict[str, str]], b: dict[str, dict[str, str]]) -> dict[str, str]:
    out = {}
    for table in sorted(set(a) | set(b)):
        was, now = a.get(table, {}), b.get(table, {})
        new, gone = len(now.keys() - was.keys()), len(was.keys() - now.keys())
        other = [k for k in was.keys() & now.keys() if was[k] != now[k]]
        if new or gone or other:
            fields: set[str] = set()
            for k in other:
                x, y = json.loads(was[k]), json.loads(now[k])
                fields |= {f for f in x if x[f] != y.get(f)}
            out[table] = f"+{new} -{gone} ~{len(other)}" + (f" ({', '.join(sorted(fields))})" if fields else "")
    return out


async def run(session: Any, ctx: Any, project: Any, sheet: Any) -> tuple[dict[str, Any], str]:
    at = time.monotonic()
    read = await calculate.bundle(session, ctx, project, sheet)
    built = time.monotonic()
    size = len(json.dumps(read))
    answer = await runner.calculate(read)
    return answer, f"bundle {size / 1e6:.2f} MB in {built - at:.1f} s, run in {time.monotonic() - built:.1f} s"


async def main(project_uuid: str, accept: str | None) -> int:
    async with SessionFactory() as session:
        project = await session.scalar(select(Project).where(Project.uuid == uuid_module.UUID(project_uuid)))
        workspace = await session.get(Workspace, project.workspace_id) if project else None
        if project is None or workspace is None:
            print("no such project")
            return 1
        owner = await session.scalar(
            select(User)
            .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
            .where(WorkspaceMember.workspace_id == workspace.id, WorkspaceMember.role == WorkspaceRole.OWNER, User.email.like("fx.%"))
            .limit(1)
        )
        if owner is None:
            print("REFUSED: the project's workspace has no fx. throwaway owner")
            return 1
        if accept and not workspace.name.startswith("fx"):
            print("REFUSED: --accept writes only in an fx. throwaway workspace")
            return 1
        ctx = await resolve_workspace(session, owner, workspace.uuid)
        sheets = (
            await session.scalars(
                select(DrawingSheet)
                .join(EarthworkResult, EarthworkResult.sheet_id == DrawingSheet.id)
                .where(EarthworkResult.project_id == project.id)
                .order_by(DrawingSheet.page_number)
            )
        ).all()
        for sheet in sheets:
            if accept and str(sheet.uuid) != accept:
                continue
            label = calculate.reads.sheet_label(sheet)
            answer, took = await run(session, ctx, project, sheet)
            why = calculate.refused(answer, label)
            print(f"{label} ({sheet.uuid}): {took}")
            if why:
                print(f"  refused {why[0]}: {why[1]}")
                continue
            payload = await calculate.proposal(session, ctx, project, sheet, answer)
            print(f"  before {payload['before']}\n  after  {payload['after']}\n  nothing to do {calculate.nothing_to_do(payload)}, behind the engine {payload['behind_engine']}, older {payload['older_members']}")
            for part in payload["sheets"]:
                print(f"  {part['kind']} {part['label']}{' (own)' if part['own'] else ''}: {part['unchanged']} the same, {len(part['lines'])} change")
                for line in part["lines"][:8]:
                    print(f"    {line['change']}: {line['name']} {line['before']} -> {line['after']} {line['unit']}")
        if not accept:
            return 0

        sheet = next(s for s in sheets if str(s.uuid) == accept)
        schema = await _schema(session)
        original = await rows_of(session, schema, project.id)
        answer, _ = await run(session, ctx, project, sheet)
        payload = await calculate.proposal(session, ctx, project, sheet, answer)
        check("start: the button's lines are the runner's", calculate.nothing_to_do(payload), True)
        own = (
            await session.execute(
                text(
                    "select id from takeoff_item where sheet_id = :s and project_id = :p and source_type::text ilike 'earthwork_computed' "
                    "and not earthwork_retired and earthwork_role is not null and calculated_quantity > 0 order by id limit 2"
                ),
                {"s": sheet.id, "p": project.id},
            )
        ).scalars().all()
        member = next((uuid_module.UUID(s["uuid"]) for s in payload["sheets"] if not s["own"] and s["kind"] == "sheet" and s["unchanged"]), None)
        other = None
        if member:
            other = await session.scalar(
                text(
                    "select i.id from takeoff_item i join drawing_sheet d on d.id = i.sheet_id where d.uuid = :m and i.project_id = :p "
                    "and i.source_type::text ilike 'earthwork_computed' and i.earthwork_builder = 'grading' and not i.earthwork_retired "
                    "and i.calculated_quantity > 0 order by i.id limit 1"
                ),
                {"m": member, "p": project.id},
            )
        move = text("update takeoff_item set calculated_quantity = calculated_quantity * 1.1 where id = any(:ids)")
        await session.execute(move, {"ids": [own[0], *([other] if other else [])]})
        await session.execute(text("update takeoff_item set earthwork_retired = true where id = :id"), {"id": own[1]})
        await session.commit()
        session.expire_all()
        for held in (project, sheet, workspace, owner):
            await session.refresh(held)
        ctx = await resolve_workspace(session, owner, workspace.uuid)
        before = await rows_of(session, schema, project.id)
        answer, _ = await run(session, ctx, project, sheet)
        payload = await calculate.proposal(session, ctx, project, sheet, answer)
        check("lines proposed", calculate.counts(payload), {"lines": 3 if other else 2, "sheets": 2 if other else 1})
        none = SimpleNamespace(id=None)
        made = await calculate.propose(session, ctx, project, payload, none, "D-1577 drive")
        again = await calculate.propose(session, ctx, project, payload, none, "D-1577 drive")
        check("proposed twice, one set", again.uuid, made.uuid)
        await session.commit()
        ref = made.uuid
        check("pending changes no row", moved(before, await rows_of(session, schema, project.id)), {})
        at = time.monotonic()
        await changes.accept(session, ctx, project.uuid, ref, None)
        await session.commit()
        await outbox.adrain(session)
        print(f"accepted in {time.monotonic() - at:.1f} s")
        session.expire_all()
        for held in (project, sheet, workspace, owner):
            await session.refresh(held)
        after = await rows_of(session, schema, project.id)
        print(f"the accept moved: {moved(before, after)}")
        kept = await session.scalar(text("select pg_column_size(c.restore) from agent_change c join agent_change_set s on s.id = c.change_set_id where s.uuid = :u"), {"u": ref})
        print(f"undo record {kept} bytes stored")
        ctx = await resolve_workspace(session, owner, workspace.uuid)
        answer, _ = await run(session, ctx, project, sheet)
        check("after the accept nothing would change", calculate.nothing_to_do(await calculate.proposal(session, ctx, project, sheet, answer)), True)

        # An edit since refuses the undo; taken back, the undo runs.
        await session.execute(move, {"ids": [own[0]]})
        await session.commit()
        code = None
        try:
            await changes.undo(session, ctx, project.uuid, ref, None)
        except AppError as refusal:
            code = refusal.code
        await session.rollback()
        outbox.discard(session)
        for held in (project, sheet, workspace, owner):
            await session.refresh(held)
        check("undo after an edit", code, "changed_since")
        row = json.loads(after["takeoff_item"][str(own[0])])
        await session.execute(text("update takeoff_item set calculated_quantity = :q where id = :id"), {"q": row["calculated_quantity"], "id": own[0]})
        await session.commit()
        session.expire_all()
        for held in (project, sheet, workspace, owner):
            await session.refresh(held)
        ctx = await resolve_workspace(session, owner, workspace.uuid)
        await changes.undo(session, ctx, project.uuid, ref, None)
        await session.commit()
        await outbox.adrain(session)
        session.expire_all()
        for held in (project, sheet, workspace, owner):
            await session.refresh(held)
        check("undone: every table as before the accept", moved(before, await rows_of(session, schema, project.id)), {})

        # A surface that moved since refuses the accept, by sheet name.
        ctx = await resolve_workspace(session, owner, workspace.uuid)
        answer, _ = await run(session, ctx, project, sheet)
        second = await calculate.propose(session, ctx, project, await calculate.proposal(session, ctx, project, sheet, answer), none, "D-1577 drive")
        await session.commit()
        second_ref = second.uuid
        shape = (
            await session.execute(
                text(
                    "select g.id, g.vertices_json from takeoff_geometry g join takeoff_item i on i.id = g.takeoff_item_id where g.sheet_id = :s "
                    "and i.type = 'BOUNDARY' and json_array_length(g.vertices_json) > 1 order by g.id limit 1"
                ),
                {"s": sheet.id},
            )
        ).one()
        nudged = [[shape.vertices_json[0][0] + 0.001, *shape.vertices_json[0][1:]], *shape.vertices_json[1:]]
        put = text("update takeoff_geometry set vertices_json = cast(:v as json) where id = :id")
        await session.execute(put, {"v": json.dumps(nudged), "id": shape.id})
        await session.commit()
        said = None
        try:
            await changes.accept(session, ctx, project.uuid, second_ref, None)
        except AppError as refusal:
            said = (refusal.code, calculate.reads.sheet_label(sheet) in refusal.message)
        await session.rollback()
        outbox.discard(session)
        for held in (project, sheet, workspace, owner):
            await session.refresh(held)
        check("accept after a surface moved", said, ("stale", True))
        await session.execute(put, {"v": json.dumps(shape.vertices_json), "id": shape.id})
        # Everything back as the drive found it.
        for ident in [own[0], own[1], *([other] if other else [])]:
            row = json.loads(original["takeoff_item"][str(ident)])
            await session.execute(
                text("update takeoff_item set calculated_quantity = :q, earthwork_retired = :r where id = :id"),
                {"q": row["calculated_quantity"], "r": row["earthwork_retired"], "id": ident},
            )
        for gone in (ref, second_ref):
            await session.execute(AgentChangeSet.__table__.delete().where(AgentChangeSet.uuid == gone))
        await session.commit()
        check("left as found", moved(original, await rows_of(session, schema, project.id)), {})
    print(f"{checks} checks, {'all right' if not wrong else 'WRONG: ' + ', '.join(wrong)}")
    return 1 if wrong else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) not in (1, 3) or (len(args) == 3 and args[1] != "--accept"):
        print(__doc__)
        sys.exit(2)
    sys.exit(asyncio.run(main(args[0], args[2] if len(args) == 3 else None)))
