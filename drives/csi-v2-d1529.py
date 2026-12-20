"""D-1529: CSI template v2 switched on the bench, and its proof per workspace. In the api container:

    docker compose exec -T api sh -lc "cd /srv && python drives/csi-v2-d1529.py snapshot before"
    docker compose exec -T api sh -lc "cd /srv && python drives/csi-v2-d1529.py apply"
    docker compose exec -T api sh -lc "cd /srv && python drives/csi-v2-d1529.py snapshot after"
    docker compose exec -T api sh -lc "cd /srv && python drives/csi-v2-d1529.py compare before after"
    docker compose exec -T api sh -lc "cd /srv && python drives/csi-v2-d1529.py rehearse-back before"

snapshot NAME   every CSI-seeded workspace's seed version, CSI nodes (uuid, code, name, parent, sort key, seed),
                takeoff items' and folders' classification (a digest of every uuid -> node), and each node's crews by
                node in both crew tables (default, suggested, source, from where), to /tmp/csi-v2-NAME.json.
apply           turns the flag `csi_template_v2` on for every workspace and brings each seeded CSI tree to v2 at once
                through the api's own `follow_csi_template`; prints each workspace's added and skipped codes.
compare A B     per workspace: the nodes B has beyond A are exactly v2's added codes (those the tree could take), each
                under its template parent; every node of A is in B unchanged; items and folders keep their
                classification; every node of A has the same crews. Exit 1 on any difference.
rehearse-back A the way back, in one transaction rolled back: the flag off, each tree followed to v1, then compared to
                snapshot A (it must equal it). Nothing stays.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import asyncio
import hashlib
import json
import sys
from typing import Any

FLAG = "csi_template_v2"
FOUNDER = {u.lower() for u in guard.FOUNDER_WORKSPACE_UUIDS}


def _path(name: str) -> str:
    return f"/tmp/csi-v2-{name}.json"


async def _workspaces(session: Any) -> list[tuple[int, str, str]]:
    from sqlalchemy import select

    from app.features.classification.models import WorkspaceClassificationSeed
    from app.features.workspace.models import Workspace

    rows = await session.execute(
        select(Workspace.id, Workspace.uuid, Workspace.name)
        .join(WorkspaceClassificationSeed, WorkspaceClassificationSeed.workspace_id == Workspace.id)
        .where(WorkspaceClassificationSeed.system == "csi")
        .order_by(Workspace.id)
    )
    # A founder workspace is never opened from a drive (D-667, D-891): it follows the flag through the api on its
    # own next use, and its proof is the read-only SQL listing in the run's report.
    return [(i, str(u), n) for i, u, n in rows.all() if str(u).lower() not in FOUNDER]


def _digest(pairs: list[tuple[Any, Any]]) -> dict[str, Any]:
    body = "\n".join(f"{a}={b}" for a, b in sorted((str(a), str(b)) for a, b in pairs))
    return {"rows": len(pairs), "sha": hashlib.sha256(body.encode()).hexdigest()[:16]}


async def _state(session: Any) -> dict[str, Any]:
    from sqlalchemy import select

    from app.features.classification.models import WorkspaceClassification, WorkspaceClassificationSeed
    from app.features.takeoff.models import TakeoffFolder, TakeoffItem
    from app.features.wage_calculator.scope import load_book

    out: dict[str, Any] = {}
    for w, wuuid, name in await _workspaces(session):
        version = await session.scalar(
            select(WorkspaceClassificationSeed.template_version).where(
                WorkspaceClassificationSeed.workspace_id == w, WorkspaceClassificationSeed.system == "csi"
            )
        )
        rows = (
            await session.scalars(
                select(WorkspaceClassification).where(
                    WorkspaceClassification.workspace_id == w, WorkspaceClassification.system == "csi"
                )
            )
        ).all()
        uuid_of = {r.id: str(r.uuid) for r in rows}
        book = await load_book(w, session)
        nodes: dict[str, Any] = {}
        crews: dict[str, Any] = {}
        for r in rows:
            nodes[str(r.uuid)] = [r.code, r.name, uuid_of.get(r.parent_id) if r.parent_id else None, r.sort_key, r.is_seed]
            per: dict[str, Any] = {}
            for table in ("residential", "commercial"):
                found = book.resolved("csi", r.code, table)
                default, suggested = book.crews_for("csi", r.code, table)
                per[table] = [default, list(suggested), found.source, found.system, found.code]
            crews[str(r.uuid)] = per
        items = (
            await session.execute(
                select(TakeoffItem.uuid, TakeoffItem.classification_ref_id).where(TakeoffItem.workspace_id == w)
            )
        ).all()
        folders = (
            await session.execute(
                select(TakeoffFolder.uuid, TakeoffFolder.classification_ref_id).where(TakeoffFolder.workspace_id == w)
            )
        ).all()
        out[wuuid] = {
            "name": name,
            "version": version,
            "nodes": nodes,
            "crews": crews,
            "items": _digest(items),
            "folders": _digest(folders),
        }
    return out


async def _set_flag(session: Any, on: bool) -> None:
    from sqlalchemy import select

    from app.features.flag.models import FeatureFlag

    flag = await session.scalar(select(FeatureFlag).where(FeatureFlag.key == FLAG))
    if flag is None:
        flag = FeatureFlag(
            key=FLAG,
            description="D-1529: CSI template v2 (F57's material nodes). Off: v1; each tree drops its unused added nodes.",
            enabled_globally=on,
            enabled_for_workspace_ids=[],
        )
        session.add(flag)
    else:
        flag.enabled_globally = on
    await session.flush()


async def _follow_all(session: Any, version: int) -> list[str]:
    from app.features.classification import service

    lines: list[str] = []
    for w, wuuid, name in await _workspaces(session):
        done = await service.follow_csi_template(w, session, version)
        if done is None:
            lines.append(f"{wuuid} {name}: already v{version}")
            continue
        lines.append(
            f"{wuuid} {name}: v{done.version_before} -> v{done.version_after}; added {len(done.added)}, removed "
            f"{len(done.removed)}, skipped {len(done.skipped)}"
            + (f" ({'; '.join(done.skipped)})" if done.skipped else "")
        )
    return lines


def _compare(a: dict[str, Any], b: dict[str, Any], expected: dict[str, str | None]) -> list[str]:
    """Differences between snapshot A and B per workspace. `expected` is v2's added code -> parent code."""
    wrong: list[str] = []
    for wuuid, before in a.items():
        after = b.get(wuuid)
        tag = f"{wuuid} ({before['name']})"
        if after is None:
            wrong.append(f"{tag}: missing after")
            continue
        for key in ("items", "folders"):
            if before[key] != after[key]:
                wrong.append(f"{tag}: {key} changed {before[key]} -> {after[key]}")
        for uuid, node in before["nodes"].items():
            if after["nodes"].get(uuid) != node:
                wrong.append(f"{tag}: node {node[0]} changed {node} -> {after['nodes'].get(uuid)}")
            if after["crews"].get(uuid) != before["crews"][uuid]:
                wrong.append(f"{tag}: crews of {node[0]} changed")
        new = {u: n for u, n in after["nodes"].items() if u not in before["nodes"]}
        code_of = {u: n[0] for u, n in after["nodes"].items()}
        for u, n in new.items():
            code = n[0]
            if code not in expected:
                wrong.append(f"{tag}: added {code}, not a v2 node")
            elif code_of.get(n[2]) != expected[code]:
                wrong.append(f"{tag}: {code} under {code_of.get(n[2])}, expected {expected[code]}")
            if not n[4]:
                wrong.append(f"{tag}: {code} added without is_seed")
    return wrong


async def main(argv: list[str]) -> int:
    from app.database import SessionFactory
    from app.features.classification import templates

    mode = argv[1] if len(argv) > 1 else ""
    async with SessionFactory() as session:
        if mode == "snapshot":
            state = await _state(session)
            await session.rollback()
            with open(_path(argv[2]), "w", encoding="utf-8") as fh:
                json.dump(state, fh, sort_keys=True)
            for wuuid, s in state.items():
                print(f"{wuuid} {s['name']}: v{s['version']}, {len(s['nodes'])} CSI nodes, items {s['items']}, folders {s['folders']}")
            print(f"snapshot {argv[2]}: {len(state)} workspaces -> {_path(argv[2])}")
            return 0
        if mode == "apply":
            await _set_flag(session, True)
            for line in await _follow_all(session, templates.CSI_V2):
                print(line)
            await session.commit()
            print(f"apply: flag {FLAG} on for every workspace, every seeded CSI tree at v2 (committed)")
            return 0
        if mode == "compare":
            with open(_path(argv[2]), encoding="utf-8") as fh:
                a = json.load(fh)
            with open(_path(argv[3]), encoding="utf-8") as fh:
                b = json.load(fh)
            expected = {n.code: n.parent_code for n in await asyncio.to_thread(templates.added_in_v2)}
            wrong = _compare(a, b, expected)
            for wuuid, s in b.items():
                added = sorted(n[0] for u, n in s["nodes"].items() if u not in a.get(wuuid, {}).get("nodes", {}))
                print(f"{wuuid} {s['name']}: v{a[wuuid]['version']} -> v{s['version']}, {len(added)} added ({len(expected)} in v2)")
            for line in wrong:
                print(f"FAIL  {line}")
            print(f"compare {argv[2]} {argv[3]}: {len(b)} workspaces, {len(wrong)} differences")
            return 1 if wrong else 0
        if mode == "rehearse-back":
            with open(_path(argv[2]), encoding="utf-8") as fh:
                a = json.load(fh)
            try:
                await _set_flag(session, False)
                for line in await _follow_all(session, templates.TEMPLATE_VERSION):
                    print(line)
                back = await _state(session)
            finally:
                await session.rollback()
            wrong = []
            for wuuid, before in a.items():
                got = back.get(wuuid)
                if got is None:
                    wrong.append(f"{wuuid}: missing")
                    continue
                for key in ("version", "nodes", "crews", "items", "folders"):
                    if got[key] != before[key]:
                        extra = sorted(set(got["nodes"]) - set(before["nodes"])) if key == "nodes" else ""
                        wrong.append(f"{wuuid} ({before['name']}): {key} differs from {argv[2]} {extra}")
            for line in wrong:
                print(f"FAIL  {line}")
            print(f"rehearse-back: the flag off and every tree followed to v1, then rolled back; {len(wrong)} differences from {argv[2]}")
            return 1 if wrong else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main(sys.argv)))
