"""D-1531 (F57 C, E and F: batches into a price list, each project's price lists, framing priced from the lists), a
quantity-table row set. Through the api's own `app/features/materials/batch.py` (`save_batch`, `undo_batch`,
`import_setting`, `save_project_lists`, `project_lists`), `service.py` (`list_order`, `resolve_many`), `lists.py`
(`framing_items`) and `app/features/takeoff/framing_sync.py` (`fits`, `fitting`, `two_fit_label`), in the api container,
on a made-up user, workspace and project in one session that is rolled back at the end: nothing stays.
`./quantity-table.sh` runs it:

    docker compose exec -T api sh -lc "cd /srv && python drives/qt-pricelists-d1531.py"

Keys are made up (`qt:<name>`), so IntelCost's release never prices them. Worked by hand (DECISIONS D-1531):

E, each project's price lists (5):
1. Nothing chosen: the workspace's order, Workspace prices then A then B. K4 (A $20, B $15) is A's $20.
2. Chosen B, A: K4 is B's $15.
3. Chosen B only: K5 (only in A) has no list price; A prices nothing there.
4. Chosen B only: K6 (Workspace prices $7, B $6) is B's $6, Workspace prices placed last.
5. Chosen Workspace prices, B: K6 is $7.
6. "Use the workspace order" (none): K4 is A's $20 again, and the read says not own.
7. A list chosen twice is refused.
8. The read: own, and the chosen lists in order with the rest after them.

C, batches (§3.2, §3.3):
9. Add to A: K4 changed to $22 (same key, no maker), two new items: 2 made, 1 changed, A holds 4 items.
10. Two rows of the same key, maker and product: refused, nothing saved.
11. A CSV's mapping is kept for A, and read back.
12. Undo: A holds K4 $20 and K5 again (2 items), the two new ones gone.
13. Replace A with one row: A holds 1 item; 2 replaced.
14. Undo the replace: A holds K4 $20 and K5 again, with their own uuids.
15. Two batches into A, the first undone first: refused (the later is still in place).
16. An item the batch made, edited after it: undo refused, the edit kept.

F, framing through the lists (§5):
17. A STICK of 2x10 covering 16 LF fits a 16 ft piece group, not a 12 ft one.
18. An LF item fits "lf" pricing and not "piece"; an MBF item fits "mbf".
19. "2 X 10" is the same size as 2x10; 2x12 is not.
20. Two fitting items in the same list: the first, and two fit; in two lists: the first, not two.
21. The notice's words: "2x10 16 ft", "2x10 per LF".
22. A framing item with no node looks under 06.01: the 06.01 item found, a 22.02.03 item and one with no size not.
23. The project chose B, A: B's item comes before A's.
24. The project chose B: A's item is not offered.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import asyncio
import uuid as uuid_module
from datetime import timedelta
from types import SimpleNamespace


def check(wrong: list[str], rid: str, got: object, want: object) -> None:
    if got != want:
        wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")


async def run(wrong: list[str]) -> int:
    from sqlalchemy import func, select, update

    from app.core.errors import ConflictError
    from app.database import SessionFactory
    from app.features.auth.models import User
    from app.features.classification import service as classification_service
    from app.features.classification.models import WorkspaceClassification
    from app.features.materials import batch, lists, service
    from app.features.materials.models import MatImportBatch, MatPrice
    from app.features.materials.schemas import BatchIn, ListIn, PriceIn
    from app.features.project.models import Project
    from app.features.takeoff.framing_sync import fits, fitting, two_fit_label
    from app.features.workspace.models import Workspace

    rows = 0
    async with SessionFactory() as session:
        try:
            stamp = uuid_module.uuid4().hex[:10]
            user = User(email=f"qt.pricelists31.{stamp}@bench.invalid", password_hash="!", full_name="quantity table")
            session.add(user)
            await session.flush()
            ws = Workspace(name="quantity table (rolled back)", slug=f"qt-pricelists31-{stamp}", owner_id=user.id)
            session.add(ws)
            await session.flush()
            w = ws.id
            proj = Project(workspace_id=w, name="quantity table project", created_by_id=user.id)
            session.add(proj)
            await session.flush()

            k4, k5, k6 = "qt:k4", "qt:k5", "qt:k6"

            async def price(key: str):
                return (await service.resolve_many(w, session, proj.id, [key]))[key]

            def body(key: str, amount: float, plist=None, **more):
                return PriceIn(mat_key=key, name=key, unit_price=amount, sell_unit="EA", list_uuid=plist, **more)

            async def item(key: str, amount: float, plist=None, **more):
                return await service.save_price(w, session, None, body(key, amount, plist, **more), user)

            async def choose(order):
                return await batch.save_project_lists(w, session, proj.id, order, user)

            async def count(list_id):
                return await session.scalar(
                    select(func.count()).select_from(MatPrice).where(MatPrice.workspace_id == w, MatPrice.project_id.is_(None), MatPrice.list_id == list_id)
                )

            async def priced_in(list_id, key):
                return await session.scalar(select(MatPrice.unit_price).where(MatPrice.workspace_id == w, MatPrice.list_id == list_id, MatPrice.mat_key == key))

            a = await lists.add_list(w, session, ListIn(name="Proof A"), user)
            b = await lists.add_list(w, session, ListIn(name="Proof B"), user)
            a_id = await service.list_id_of(w, session, a.uuid)
            await item(k4, 20, a.uuid)
            await item(k4, 15, b.uuid)
            await item(k5, 30, a.uuid)
            await item(k6, 7)
            await item(k6, 6, b.uuid)

            # E: each project's price lists.
            r = await price(k4)
            check(wrong, "e-lists-1-workspace-order", (r.unit_price, r.list_name), (20.0, "Proof A"))
            await choose([b.uuid, a.uuid])
            r = await price(k4)
            check(wrong, "e-lists-2-chosen-order", (r.unit_price, r.list_name), (15.0, "Proof B"))
            await choose([b.uuid])
            r = await price(k5)
            check(wrong, "e-lists-3-unchosen-prices-nothing", r.source in ("project", "workspace"), False)
            r = await price(k6)
            check(wrong, "e-lists-4-default-last", (r.unit_price, r.list_name), (6.0, "Proof B"))
            await choose([None, b.uuid])
            r = await price(k6)
            check(wrong, "e-lists-5-default-placed", (r.unit_price, r.list_name), (7.0, "Workspace prices"))
            back = await choose(None)
            r = await price(k4)
            check(wrong, "e-lists-6-reset", (r.unit_price, back.own), (20.0, False))
            try:
                await choose([a.uuid, a.uuid])
                check(wrong, "e-lists-7-twice-refused", "saved", "refused")
            except ConflictError:
                pass
            read = await choose([b.uuid, None])
            check(wrong, "e-lists-8-read", (read.own, [x.name for x in read.lists if x.chosen], [x.name for x in read.lists if not x.chosen]), (True, ["Proof B", "Workspace prices"], ["Proof A"]))
            await choose(None)

            # C: batches into a price list.
            new1, new2 = f"item:{uuid_module.uuid4()}", f"item:{uuid_module.uuid4()}"
            saved = await batch.save_batch(
                w, session, BatchIn(list_uuid=a.uuid, mode="add", source="grid", rows=[body(k4, 22), body(new1, 1), body(new2, 2)]), user
            )
            check(wrong, "c-batch-9-add", (saved.made, saved.changed, saved.replaced, await count(a_id), float(await priced_in(a_id, k4) or 0)), (2, 1, 0, 4, 22.0))
            try:
                await batch.save_batch(w, session, BatchIn(list_uuid=a.uuid, rows=[body("qt:dup", 1), body("qt:dup", 2)]), user)
                check(wrong, "c-batch-10-repeat-refused", "saved", "refused")
            except ConflictError:
                check(wrong, "c-batch-10-repeat-refused", await count(a_id), 4)
            first = saved
            mapped = await batch.save_batch(
                w, session, BatchIn(list_uuid=b.uuid, source="csv", rows=[body("qt:csv", 3)], mapping={"Desc": "name", "Cost": "unit_price", "Spare": ""}), user
            )
            kept = await batch.import_setting(w, session, b.uuid)
            check(wrong, "c-batch-11-mapping-kept", kept.mapping, {"Desc": "name", "Cost": "unit_price", "Spare": ""})
            await batch.undo_batch(w, session, mapped.uuid, user)
            await batch.undo_batch(w, session, first.uuid, user)
            check(wrong, "c-batch-12-undo", (await count(a_id), float(await priced_in(a_id, k4) or 0), await priced_in(a_id, new1)), (2, 20.0, None))
            uuids_before = sorted(str(u) for u in (await session.scalars(select(MatPrice.uuid).where(MatPrice.workspace_id == w, MatPrice.list_id == a_id))).all())
            replaced = await batch.save_batch(w, session, BatchIn(list_uuid=a.uuid, mode="replace", rows=[body("qt:only", 5)]), user)
            check(wrong, "c-batch-13-replace", (await count(a_id), replaced.replaced, replaced.made), (1, 2, 1))
            await batch.undo_batch(w, session, replaced.uuid, user)
            uuids_after = sorted(str(u) for u in (await session.scalars(select(MatPrice.uuid).where(MatPrice.workspace_id == w, MatPrice.list_id == a_id))).all())
            check(wrong, "c-batch-14-undo-replace", (await count(a_id), float(await priced_in(a_id, k4) or 0), uuids_after == uuids_before), (2, 20.0, True))
            one = await batch.save_batch(w, session, BatchIn(list_uuid=a.uuid, rows=[body("qt:one", 1)]), user)
            two = await batch.save_batch(w, session, BatchIn(list_uuid=a.uuid, rows=[body("qt:two", 1)]), user)
            try:
                await batch.undo_batch(w, session, one.uuid, user)
                check(wrong, "c-batch-15-later-first", "undone", "refused")
            except ConflictError as error:
                check(wrong, "c-batch-15-later-first", str(error.detail if hasattr(error, "detail") else error) == batch.LATER_FIRST or batch.LATER_FIRST in str(error), True)
            made_at = await session.scalar(select(MatImportBatch.created_at).where(MatImportBatch.uuid == two.uuid))
            await session.execute(update(MatPrice).where(MatPrice.workspace_id == w, MatPrice.mat_key == "qt:two").values(updated_at=made_at + timedelta(seconds=60), unit_price=9))
            try:
                await batch.undo_batch(w, session, two.uuid, user)
                check(wrong, "c-batch-16-edited-since", "undone", "refused")
            except ConflictError:
                check(wrong, "c-batch-16-edited-since", float(await priced_in(a_id, "qt:two") or 0), 9.0)

            # F: framing through the lists, pure.
            def stick(size: str, unit: str, coverage: float | None = None, list_id: int | None = None, rid: int = 0) -> MatPrice:
                return MatPrice(id=rid, mat_key=f"qt:{size}:{unit}", size_spec=size, sell_unit=unit, coverage=coverage, takeoff_unit="LF", list_id=list_id, unit_price=1)

            s16 = stick("2x10", "STICK", 16)
            check(wrong, "f-fit-17-piece-length", (fits(s16, "2x10", "piece", 16), fits(s16, "2x10", "piece", 12)), (True, False))
            lf, mbf = stick("2x10", "LF"), stick("2x10", "MBF")
            check(wrong, "f-fit-18-units", (fits(lf, "2x10", "lf", 16), fits(lf, "2x10", "piece", 16), fits(mbf, "2x10", "mbf", 16)), (True, False, True))
            check(wrong, "f-fit-19-size", (fits(s16, "2 X 10", "piece", 16), fits(s16, "2x12", "piece", 16)), (True, False))
            one_list = [stick("2x10", "STICK", 16, 7, 1), stick("2x10", "EA", 16, 7, 2)]
            two_lists = [stick("2x10", "STICK", 16, 7, 1), stick("2x10", "EA", 16, 8, 2)]
            got1, twice1 = fitting(one_list, "2x10", "piece", 16)
            got2, twice2 = fitting(two_lists, "2x10", "piece", 16)
            check(wrong, "f-fit-20-two-fit", (got1 is one_list[0], twice1, got2 is two_lists[0], twice2), (True, True, True, False))
            group = SimpleNamespace(bought_length_ft=16.0)
            check(wrong, "f-fit-21-label", (two_fit_label({"size": "2x10"}, group, "piece"), two_fit_label({"size": "2x10"}, group, "lf")), ("2x10 16 ft", "2x10 per LF"))  # type: ignore[arg-type]

            # F: the items a framing item may take, by node and the project's lists.
            await classification_service.ensure_seeded(w, session, "csi")
            code_of = {
                c: u
                for c, u in (
                    await session.execute(
                        select(WorkspaceClassification.code, WorkspaceClassification.uuid).where(
                            WorkspaceClassification.workspace_id == w, WorkspaceClassification.system == "csi"
                        )
                    )
                ).all()
            }
            under = sorted(c for c in code_of if c.startswith("06.01."))
            rough = code_of[under[0]] if under else code_of["06.01"]
            lum = dict(sell_unit="STICK", coverage=16, takeoff_unit="LF", size_spec="2x10")
            await service.save_price(w, session, None, PriceIn(mat_key="qt:lum-a", name="2x10 A", unit_price=12, list_uuid=a.uuid, classification_ref_id=rough, **lum), user)
            await service.save_price(w, session, None, PriceIn(mat_key="qt:lum-b", name="2x10 B", unit_price=14, list_uuid=b.uuid, classification_ref_id=rough, **lum), user)
            await service.save_price(w, session, None, PriceIn(mat_key="qt:lum-pipe", name="2x10 pipe", unit_price=1, classification_ref_id=code_of["22.02.03"], **lum), user)
            await service.save_price(w, session, None, PriceIn(mat_key="qt:lum-nosize", name="no size", unit_price=1, sell_unit="STICK", classification_ref_id=rough), user)
            keys = [r.mat_key for r in await lists.framing_items(w, session, proj.id, None)]
            check(wrong, "f-items-22-node", (keys, "qt:lum-pipe" in keys, "qt:lum-nosize" in keys), (["qt:lum-a", "qt:lum-b"], False, False))
            await choose([b.uuid, a.uuid])
            keys = [r.mat_key for r in await lists.framing_items(w, session, proj.id, None)]
            check(wrong, "f-items-23-project-order", keys, ["qt:lum-b", "qt:lum-a"])
            await choose([b.uuid])
            keys = [r.mat_key for r in await lists.framing_items(w, session, proj.id, None)]
            check(wrong, "f-items-24-unchosen", keys, ["qt:lum-b"])
            rows = 24
        finally:
            await session.rollback()
    return rows


def main() -> int:
    wrong: list[str] = []
    rows = asyncio.run(run(wrong))
    for line in wrong:
        print(line)
    if wrong or rows == 0:
        print(f"price lists (D-1531): {len(wrong)} wrong of {rows} rows")
        return 1
    print(f"price lists (D-1531): {rows} rows right (each project's lists and order, Workspace prices last or placed, reset; a batch added, refused, mapped, undone, replaced and undone, later first, edited since; framing fits by size, length and unit, two fit, its words, by node and the project's lists; rolled back)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
