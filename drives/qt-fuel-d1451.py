"""D-1451 (the weekly fuel publish moves `equipment/current.json` itself, behind three checks), a quantity-table row
set. Through the worker's own `settle` and the fuel rules' `week_hold`, on the live release's 76 fuel rows; read only
(the pointer move is a stand-in that records its call; the Needs attention entry is written in a transaction rolled
back, so no row, alert or email stays). `./quantity-table.sh` runs it:

    docker compose exec -T api sh -lc "cd /srv && python drives/qt-fuel-d1451.py"

Worked by hand (DECISIONS D-1451): the next week is every live row a week later at 1 % more.
1. A normal week (every fuel and area, every move 1 %) moves the pointer: `settle` calls the move once, holds nothing.
2. A week with one region missing (diesel PADD 1A not returned) holds: "no new price for diesel PADD 1A"; no move.
3. A week with one 20 % jump (diesel PADD 3, 5.104 to 6.125) holds: "diesel PADD 3 moved +20.0% (5.104 → 6.125)".
4. A release that does not verify (the move refuses: a chunk differs from its manifest) holds, and says so.
5. A July week with no propane (EIA publishes it October to March) is not missing propane: it moves.
6. A held week writes one Needs attention entry, "Fuel week <date> not published: <reason>", not two.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

from datetime import date, timedelta


def check(wrong: list[str], rid: str, got: object, want: object) -> None:
    if got != want:
        wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")


def main() -> int:
    from sqlalchemy import func, select

    from app.core import publish
    from app.database import SyncSessionFactory
    from app.features.equipment import library
    from app.features.platform import attention
    from app.features.platform.models import PlatformAttention
    from app.worker.tasks import fuel as task

    def no_publish(*_a: object, **_k: object) -> None:
        raise AssertionError("the QT tried to publish or move a pointer")

    publish.publish = no_publish
    publish.point = no_publish  # nothing below may write the bucket

    wrong: list[str] = []
    live = library.rows("eq_fuel_weekly")
    newest = max(r["week_of"] for r in live if r["fuel"] == "diesel")
    week = newest + timedelta(days=7)

    def next_week(when: date, skip: tuple[str, str] | None = None, jump: tuple[str, str] | None = None,
                  fuels: tuple[str, ...] = ("diesel", "gasoline", "propane")) -> list[dict]:
        out = []
        for r in live:
            if (r["fuel"], r["area"]) == skip or r["fuel"] not in fuels:
                continue
            factor = 1.2 if (r["fuel"], r["area"]) == jump else 1.01
            out.append({"fuel": r["fuel"], "area": r["area"], "price": round(float(r["price"]) * factor, 3),
                        "week_of": when, "series": r["series"]})
        return out

    calls: list[str] = []

    def fake_point(release: str) -> str:
        calls.append(release)
        return f"old000000000 -> {release}"

    # 1
    moved, held = task.settle(live, next_week(week), "new000000001", fake_point)
    check(wrong, "d1451-normal-week-moves", (moved, held, calls), ("old000000000 -> new000000001", None, ["new000000001"]))
    # 2
    calls.clear()
    moved, held = task.settle(live, next_week(week, skip=("diesel", "PADD 1A")), "new000000002", fake_point)
    check(wrong, "d1451-missing-region-holds", (moved, held, calls), (None, "no new price for diesel PADD 1A", []))
    # 3
    calls.clear()
    padd3 = next(float(r["price"]) for r in live if (r["fuel"], r["area"]) == ("diesel", "PADD 3"))
    moved, held = task.settle(live, next_week(week, jump=("diesel", "PADD 3")), "new000000003", fake_point)
    check(wrong, "d1451-jump-20pct-holds", (moved, held, calls),
          (None, f"diesel PADD 3 moved +20.0% ({padd3:.3f} → {round(padd3 * 1.2, 3):.3f})", []))

    # 4
    def refusing_point(release: str) -> str:
        raise publish.PublishError(f"equipment/{release}/eq_class: differs from its manifest")

    moved, held = task.settle(live, next_week(week), "new000000004", refusing_point)
    check(wrong, "d1451-unverified-holds", (moved, (held or "").startswith("the release does not verify")), (None, True))
    # 5
    calls.clear()
    july = date(week.year + 1, 7, 6)
    moved, held = task.settle(live, next_week(july, fuels=("diesel", "gasoline")), "new000000005", fake_point)
    check(wrong, "d1451-propane-out-of-season-moves", (moved, held), ("old000000000 -> new000000005", None))

    # 6
    reason = f"diesel PADD 3 moved +20.0% ({padd3:.3f} → {round(padd3 * 1.2, 3):.3f})"
    line = f"Fuel week {week.isoformat()} not published: {reason}"
    with SyncSessionFactory() as session:
        try:
            first = attention.hold_fuel_week(session, week.isoformat(), reason, "new000000003")
            session.flush()
            second = attention.hold_fuel_week(session, week.isoformat(), reason, "new000000003")
            session.flush()
            open_rows = session.scalar(
                select(func.count()).select_from(PlatformAttention).where(
                    PlatformAttention.line == line, PlatformAttention.resolved_at.is_(None)))
        finally:
            session.rollback()
    check(wrong, "d1451-held-once", (first, second, open_rows), (True, False, 1))

    for w in wrong:
        print(w)
    print(f"weekly fuel pointer (D-1451): 6 rows, {'all right' if not wrong else f'{len(wrong)} wrong'} (a normal week "
          f"of {week.isoformat()} moves; a missing region, a 20% jump and an unverified release hold; propane out of "
          f"season moves; a held week is one entry)")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
