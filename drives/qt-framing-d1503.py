"""F55 framing members (D-1503), quantity-table rows. Run by `./quantity-table.sh`:

    python drives/qt-framing-d1503.py < framing.json > framing-py.json

The cases of `browser/lib/framing-cases.mjs` through the api's own `app/features/takeoff/framing.py`: each row's
sections laid out, grouped, totalled and priced in its pricing mode. The browser compares them with the app's
`src/lib/takeoff/framing` and with the answers worked by hand. A row with a `direction` (D-1510) gives each section as
its shape_meta stores it, read by `section_from`. Pure: nothing is read or written.
"""

import json
import sys
from typing import Any


def row(case: dict[str, Any]) -> dict[str, Any]:
    from app.features.takeoff import framing as f

    try:
        s = f.settings_of(case["framing"], case.get("pitch"))
        if "direction" in case:
            # D-1510: each section read from its shape_meta, as the api's sync reads it.
            sections = [
                made
                for sec in case["sections"]
                for made in [
                    f.section_from(
                        [tuple(p) for p in sec["ring"]],
                        [[tuple(p) for p in hole] for hole in sec.get("openings") or []],
                        sec["meta"],
                        case["direction"],
                        lambda x, y, w=sec["page"][0], h=sec["page"][1]: (x * w, y * h),
                    )
                ]
                if made is not None
            ]
        else:
            sections = [
                f.Section(
                    ring=[tuple(p) for p in sec["ring"]],
                    openings=[[tuple(p) for p in hole] for hole in sec.get("openings") or []],
                    angle_deg=sec.get("angleDeg"),
                    # D-1508: a drawn member, its two ends in feet.
                    line=(tuple(sec["line"][0]), tuple(sec["line"][1])) if sec.get("line") else None,
                    # D-1510: split lines, each two ends in feet.
                    splits=[(tuple(a), tuple(b)) for a, b in sec.get("splits") or []],
                    # D-1514: doubles, each a point in feet.
                    doubles=[tuple(p) for p in sec.get("doubles") or []],
                )
                for sec in case["sections"]
            ]
        pieces = f.layout(sections, s)
        groups = f.groups(pieces, s)
        totals = f.totals(groups, pieces)
        pricing = case["framing"].get("pricing") or "piece"
        priced = [f.priced(g, pricing) for g in groups]
        return {
            "id": case["id"],
            "groups": [
                [
                    g.kind,
                    g.length_ft,
                    g.count,
                    g.pieces,
                    g.bought,
                    g.bought_length_ft,
                    g.lf,
                    g.bf,
                    list(g.cuts) if g.cuts else None,
                ]
                for g in groups
            ],
            "totals": [totals.pieces, totals.lf, totals.bf, totals.members],
            "priced": [[q, unit] for q, unit in priced],
        }
    except Exception as error:  # noqa: BLE001  (a row's failure is its answer, read by the browser)
        return {"id": case["id"], "error": f"{type(error).__name__}: {error}"}


def main() -> None:
    json.dump([row(c) for c in json.load(sys.stdin)], sys.stdout)


if __name__ == "__main__":
    main()
