"""D-1574 11, by hand: the takeoff runner's figures for a project, to set against the Estimating grid's, and the
project's saved Calculates rechecked through the runner. Read-only: nothing is written to the project, the api or
the bucket.

    docker compose exec -T api sh -lc "cd /srv && PYTHONPATH=/srv python drives/runner-compare-d1574.py <project uuid>"

Prints the runner's direct cost (the grid's headline), the bid total and its lines, the cost by kind, the counts and
the needs-attention counts, the top-level groups, and for each saved Calculate of the project the rebuild's cut, fill
and net, whether they give the stored numbers (`matches_stored`), whether the sheet's lines read stale, and whether
the engine moved on since the result was computed (`behind_engine`). The bundle is built as the MCP tools build it
(`app.features.agent.bundle.build`), for the workspace's owner. A Calculate's lines
against the button's are `calculate-d1577.py`'s. The guard is imported first (D-667): a protected
project is refused before any read.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import asyncio
import json
import sys
import uuid as uuid_module

from sqlalchemy import select
from sqlalchemy.orm import undefer

import app.models_registry  # noqa: F401
from app.core.dependencies import resolve_workspace
from app.database import SessionFactory
from app.features.agent import bundle as bundles
from app.features.agent import runner
from app.features.auth.models import User
from app.features.drawing.models import DrawingSheet
from app.features.earthwork import lines as earthwork_lines
from app.features.earthwork.models import EarthworkResult
from app.features.project.models import Project
from app.features.workspace.capabilities import WorkspaceRole
from app.features.workspace.models import Workspace, WorkspaceMember


def _stored_numbers(result: dict[str, object]) -> dict[str, object] | None:
    """The stored result's totals and regions as the engine compares them (`sameNumbers`, D-423); none when it kept no
    totals. Here since D-1621: the worker proposes a Calculate now and no longer rechecks one."""
    cut, fill, regions = result.get("cutCY"), result.get("fillCY"), result.get("regions")
    if not isinstance(cut, int | float) or not isinstance(fill, int | float):
        return None
    kept = [r for r in regions if isinstance(r, dict)] if isinstance(regions, list) else []
    return {"cutCY": cut, "fillCY": fill, "regions": [{k: r.get(k) for k in ("id", "cutCY", "fillCY")} for r in kept]}


def money(value: object) -> str:
    return "n/a" if value is None else f"{float(str(value)):,.2f}"


async def main(project_uuid: str) -> int:
    async with SessionFactory() as session:
        project = await session.scalar(select(Project).where(Project.uuid == uuid_module.UUID(project_uuid)))
        if project is None:
            print("no such project")
            return 1
        workspace = await session.get(Workspace, project.workspace_id)
        if workspace is None:
            print("the project's workspace is gone")
            return 1
        owner = await session.scalar(
            select(User)
            .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
            .where(WorkspaceMember.workspace_id == workspace.id, WorkspaceMember.role == WorkspaceRole.OWNER)
            .limit(1)
        )
        if owner is None:
            print("the workspace has no owner")
            return 1
        ctx = await resolve_workspace(session, owner, workspace.uuid)
        built = await bundles.build(session, ctx, project)
        out = await runner.estimate(built, "division")
        totals = out["totals"]
        direct = totals["direct"]
        print(f"project {project.name} ({project.uuid}) in {workspace.name}, pricing rules {project.pricing_rules}")
        print(f"runner app_commit {out['app_commit']}, computed_at {out['computed_at']}, group_by {out['project']['group_by']}")
        print(f"direct cost (the grid's headline): {money(direct['item_cost'])}")
        print(
            f"bid total: {money(totals['bid']['total'])} ({totals['bid']['rates']} rates); overtime premium "
            f"{money(totals['overtime_premium'])}; pay items {money(totals['pay_items'])}; rental tax {totals['rental_tax']}"
        )
        print("bid lines: " + "; ".join(f"{line['label']} {money(line['amount'])}" for line in totals["bid"]["lines"]))
        print(
            f"labour {money(direct['labor_cost'])}, burden {money(direct['labor_burden'])}, material "
            f"{money(direct['total_material_cost'])}, equipment {money(direct['equipment_cost'])}, shared equipment "
            f"{money(direct['shared_equipment_cost'])}, subcontract {money(direct['subcontract_cost'])}, disposal "
            f"{money(direct['disposal_cost'])}, other {money(direct['other_cost'])}; man-hours {money(direct['total_man_hours'])}"
        )
        print("counts: " + json.dumps(out["counts"]) + "; retired: " + json.dumps(out["retired"]))
        print("attention: " + json.dumps(out["attention_counts"]) + f"; unallocated machines: {len(out['unallocated'])}")
        for group in out["groups"]:
            print(f"  group {group['name']}: {money(group['total']['item_cost'])} ({len(group['line_keys'])} lines)")
            for child in group["children"]:
                print(f"    {child['name']}: {money(child['total']['item_cost'])} ({len(child['line_keys'])} lines)")
        form = out.get("bid_form")
        if form is None:
            print("bid form: none")
        else:
            walk = "; ".join(f"{name} {money(amount)}" for name, amount in form["tie_out"].items())
            print(f"bid form total: {money(form['total'])}; finished {form['finished']}; waiting {form['waiting']}")
            print(f"  walk: {walk}")
            for section in form["sections"]:
                print(f"  section total {money(section['total'])}, {len(section['items'])} items")
                for item in section["items"]:
                    print(
                        f"    takeoff qty {item['takeoff_qty']}, unit price {money(item['unit_price'])}, total "
                        f"{money(item['total'])}, flags {item['flags']}"
                    )
        stale = await earthwork_lines.stale_sheet_ids(workspace.id, session, project.id)
        rows = (
            await session.execute(
                select(EarthworkResult, DrawingSheet)
                .join(DrawingSheet, DrawingSheet.id == EarthworkResult.sheet_id)
                .options(undefer(EarthworkResult.inputs))
                .where(EarthworkResult.project_id == project.id)
                .order_by(DrawingSheet.page_number)
            )
        ).all()
        if not rows:
            print("saved Calculates: none")
        for result, sheet in rows:
            label = " - ".join(part for part in (sheet.sheet_number, sheet.sheet_name) if part) or f"Page {sheet.page_number}"
            stored = result.result or {}
            if result.inputs is None:
                print(f"calculate {label}: no kept inputs (saved before IntelCost kept them)")
                continue
            answer = await asyncio.to_thread(runner.recheck_sync, result.inputs, _stored_numbers(stored), result.version_key)
            if not answer.get("ok"):
                print(f"calculate {label}: {answer.get('error')}: {answer.get('message')}")
                continue
            print(
                f"calculate {label} ({result.version_key}, computed {result.computed_at:%Y-%m-%d}): stored cut "
                f"{stored.get('cutCY')} fill {stored.get('fillCY')}; rebuilt cut {answer['cut_cy']:.4f} fill "
                f"{answer['fill_cy']:.4f} net {answer['net_cy']:.4f} {answer['units']}; matches_stored "
                f"{answer['matches_stored']}; stale {sheet.id in stale}; behind_engine {answer['behind_engine']} "
                f"(engine {answer['engine_version']}); regions {len(answer['regions'])}; warnings {len(answer['warnings'])}"
            )
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(asyncio.run(main(sys.argv[1])))
