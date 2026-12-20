"""D-1528 (F57 Phase 1: price lists, the pricing order, the manufacturer lock), a quantity-table row set.
Through `app/features/materials/service.py`'s own `save_price` and `resolve_many` and `lists.py`'s `add_list`,
`order_lists` and `save_list`, in the api container, on a made-up user and workspace in one session that is rolled
back at the end: nothing stays. `./quantity-table.sh` runs it:

    docker compose exec -T api sh -lc "cd /srv && python drives/qt-pricelists-d1528.py"

K is the first key of IntelCost's live release that has a price (its national price P, no project: factor 1). Worked
by hand (DECISIONS D-1528 2-4):
1. No price list item: K is IntelCost's, at P.
2. Workspace prices (the default list) has K generic $10, MakerA $9, MakerB $8.50: the generic item, $10.
3. K2 in Workspace prices from MakerA $9 and MakerB $8.50 only: the lowest, MakerB $8.50.
4. K3 in list A (first) from MakerA $20 and MakerB $19, in list B from MakerA $21 and generic $15: list A's lowest,
   MakerB $19.
5. B moved before A: list B's generic, $15.
6. Locked to MakerA, A first: list A's MakerA, $20; B first: list B's MakerA, $21 (the lock reads across lists).
7. Locked to MakerC (no item): no price, source none, no IntelCost fallback, though K3 is IntelCost's.
8. Locked to "makera": case ignored, $21 (B first).
9. List B archived: it prices nothing, K3 = list A's MakerB $19; locked to MakerA, $20.
10. K2 also in list A at $1: Workspace prices comes first, still $8.50.
11. The same (list, key, manufacturer, product) saved again, case changed: replaced, not added (one row, $9.25).
12. Each answer's list, manufacturer and basis: "Price list Proof A · MakerB" (named list), "Workspace price" (default).
13-16. The picker from a UniFormat or NRM line (D-1529 6), an item at CSI 22.02.03: UniFormat D20 (a top level, its
   crosswalk 22.11 and its children's 22.xx) narrows to Division 22 and finds it "Under it"; D2020 (mapped 22.02) finds
   it "Under it"; D10 Conveying (Division 14) does not show it; NRM 1 "5 Services" (no row of its own, its children's
   divisions) narrows to divisions that include 22 and finds it.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import asyncio
import uuid as uuid_module


def check(wrong: list[str], rid: str, got: object, want: object) -> None:
    if got != want:
        wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")


async def run(wrong: list[str]) -> int:
    from sqlalchemy import func, select

    from app.database import SessionFactory
    from app.features.auth.models import User
    from app.features.classification import service as classification_service
    from app.features.classification.models import WorkspaceClassification
    from app.features.materials import library, lists, service
    from app.features.materials.line_sync import basis_of
    from app.features.materials.models import MatPrice
    from app.features.materials.schemas import ListIn, PriceIn
    from app.features.workspace.models import Workspace

    view = await asyncio.to_thread(library.view)
    keys = sorted(k for k, r in view.latest.items() if r.get("unit_price") is not None)
    k, k2, k3 = keys[0], keys[1], keys[2]
    p = round(float(view.latest[k]["unit_price"]), 4)
    rows = 0
    async with SessionFactory() as session:
        try:
            stamp = uuid_module.uuid4().hex[:10]
            user = User(email=f"qt.pricelists.{stamp}@bench.invalid", password_hash="!", full_name="quantity table")
            session.add(user)
            await session.flush()
            ws = Workspace(name="quantity table (rolled back)", slug=f"qt-pricelists-{stamp}", owner_id=user.id)
            session.add(ws)
            await session.flush()
            w = ws.id

            async def price(key: str, maker: str | None = None):
                return (await service.resolve_many(w, session, None, [key], maker))[key]

            async def item(key: str, amount: float, maker: str | None = None, plist=None, product: str | None = None):
                body = PriceIn(mat_key=key, name=key, unit_price=amount, sell_unit="EA", manufacturer=maker, product=product, list_uuid=plist)
                return await service.save_price(w, session, None, body, user)

            r = await price(k)
            check(wrong, "pl-order-1-intelcost", (r.source, r.unit_price), ("intelcost", p))
            await item(k, 10)
            await item(k, 9, "MakerA", product="A-100")
            await item(k, 8.5, "MakerB")
            r = await price(k)
            check(wrong, "pl-order-2-generic-first", (r.unit_price, r.manufacturer, r.list_name), (10.0, None, "Workspace prices"))
            await item(k2, 9, "MakerA")
            await item(k2, 8.5, "MakerB")
            r = await price(k2)
            check(wrong, "pl-order-3-lowest", (r.unit_price, r.manufacturer), (8.5, "MakerB"))
            a = await lists.add_list(w, session, ListIn(name="Proof A"), user)
            b = await lists.add_list(w, session, ListIn(name="Proof B"), user)
            await item(k3, 20, "MakerA", a.uuid)
            await item(k3, 19, "MakerB", a.uuid)
            await item(k3, 21, "MakerA", b.uuid)
            await item(k3, 15, None, b.uuid)
            r = await price(k3)
            check(wrong, "pl-order-4-first-list", (r.unit_price, r.manufacturer, r.list_name), (19.0, "MakerB", "Proof A"))
            check(wrong, "pl-order-12-basis-named", (basis_of(r) or "").split(" · ")[:2], ["Price list Proof A", "MakerB"])
            r = await price(k3, "MakerA")
            check(wrong, "pl-lock-6a-first-list", (r.unit_price, r.list_name, r.locked), (20.0, "Proof A", True))
            await lists.order_lists(w, session, [b.uuid, a.uuid])  # type: ignore[list-item]
            r = await price(k3)
            check(wrong, "pl-order-5-reordered", (r.unit_price, r.manufacturer, r.list_name), (15.0, None, "Proof B"))
            r = await price(k3, "MakerA")
            check(wrong, "pl-lock-6b-across-lists", (r.unit_price, r.list_name), (21.0, "Proof B"))
            r = await price(k3, "MakerC")
            check(wrong, "pl-lock-7-no-fallback", (r.source, r.unit_price, r.locked), ("none", None, True))
            r = await price(k3, "makera")
            check(wrong, "pl-lock-8-case", r.unit_price, 21.0)
            await lists.save_list(w, session, b.uuid, ListIn(name="Proof B", archived=True), user)  # type: ignore[arg-type]
            r = await price(k3)
            check(wrong, "pl-order-9-archived", (r.unit_price, r.list_name), (19.0, "Proof A"))
            r = await price(k3, "MakerA")
            check(wrong, "pl-lock-9-archived", r.unit_price, 20.0)
            await item(k2, 1, None, a.uuid)
            r = await price(k2)
            check(wrong, "pl-order-10-default-first", (r.unit_price, r.list_name), (8.5, "Workspace prices"))
            check(wrong, "pl-order-12-basis-default", (basis_of(r) or "").split(" · ")[:2], ["Workspace price", "MakerB"])
            await item(k, 9.25, "makera", product="a-100")
            n = await session.scalar(
                select(func.count()).select_from(MatPrice).where(MatPrice.workspace_id == w, MatPrice.mat_key == k, func.lower(MatPrice.manufacturer) == "makera")
            )
            amount = await session.scalar(
                select(MatPrice.unit_price).where(MatPrice.workspace_id == w, MatPrice.mat_key == k, func.lower(MatPrice.manufacturer) == "makera")
            )
            check(wrong, "pl-item-11-replaced", (n, float(amount or 0)), (1, 9.25))

            # D-1529 6: a top level of another system narrows to its CSI divisions.
            for system in ("csi", "uniformat", "nrm1"):
                await classification_service.ensure_seeded(w, session, system)
            code_of = {
                (s, c): u
                for s, c, u in (
                    await session.execute(
                        select(WorkspaceClassification.system, WorkspaceClassification.code, WorkspaceClassification.uuid).where(
                            WorkspaceClassification.workspace_id == w
                        )
                    )
                ).all()
            }
            pipe = PriceIn(mat_key="qt_pvc_pipe", name="QT PVC pipe 2 in", unit_price=30, sell_unit="STICK", classification_ref_id=code_of[("csi", "22.02.03")])
            await service.save_price(w, session, None, pipe, user)

            async def narrowed(system: str, code: str):
                got = await lists.picker(w, session, code_of[(system, code)], None, None, False, None, False)
                row = next((i for i in got.items if i.mat_key == "qt_pvc_pipe"), None)
                return got.node_code, row.relation if row else None

            check(wrong, "pl-pick-13-d20-division", await narrowed("uniformat", "D20"), ("22", "child"))
            check(wrong, "pl-pick-14-d2020-mapped", await narrowed("uniformat", "D2020"), ("22.02", "child"))
            check(wrong, "pl-pick-15-d10-hidden", (await narrowed("uniformat", "D10"))[1], None)
            services, rel = await narrowed("nrm1", "5")
            check(wrong, "pl-pick-16-nrm1-services", ("22" in (services or "").split(", "), rel), (True, "child"))
            rows = 19
        finally:
            await session.rollback()
    return rows


def main() -> int:
    wrong: list[str] = []
    rows = asyncio.run(run(wrong))
    for line in wrong:
        print(line)
    if wrong:
        print(f"price lists (D-1528): {len(wrong)} wrong of {rows} rows")
        return 1
    print(f"price lists (D-1528): {rows} rows right (pricing order, generic first, lowest, list order, archived, the manufacturer lock across two lists, no fallback, case, replace; a UniFormat and an NRM top level narrowed to their CSI divisions; rolled back)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
