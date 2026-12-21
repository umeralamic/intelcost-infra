"""The shared quantity table through the api's quantity engine (D-61, kept by D-68).

Reads the cases on stdin (written by `browser/quantity-table.mjs` with GEN=1), prints each
row's figure as the api stores it. Pure: no database, no network. `./quantity-table.sh`
runs both halves.

    docker compose exec -T api sh -lc "cd /srv && python drives/quantity-table.py" <cases.json

With `register`, it reads F18's registration rows instead and fits each through the api's
`earthwork/register.py` (D-188). With `site`, F19's join and placement rows through
`earthwork/site.py` (D-231). With `credits`, F14's credit rows through the api's
`ai/meter.py` (D-236): metering, the estimate, holds, settlement, refunds and refills. With
`seed`, the assembly seed rows through the api's component copy (D-243). With `subitems`,
the sub-item formula rows through `sub_items.py` and `formula.py` (D-244, D-245). With
`scaleundo`, the scale undo rows (D-642): the one mode that opens the database, for a temporary
table of the calibration column's own type, never committed. With `roles`, the wage roles a
determination lists (D-753 option C): its rows are here, it reads no stdin, and it prints one line.
With `wages`, the wage core (D-1032: W1 open shop, W7 foreman, W12 escalation) on Harris County TX,
read from the bench's loaded BLS tables (it reads the database, never writes); one line, as `roles`.
With `prevailing`, prevailing wage by classification (D-1038: W3 subtypes and the operator that follows
its machine, W4 not covered, W7 foreman) on Mohave County AZ's Highway WD; one line, as `wages`.
With `union`, union agreements (D-1041: W5, an agreement's craft through the burden engine, cash fringe
taxed and plan fringe not, a craft not in it at commercial x (1 + F)) in Mohave County AZ; one line.
With `hidden`, an earthwork activity hidden from suggestions (D-759): on a temporary workspace made
and rolled back in one transaction, every starter line role maps to the same activity, default
production and tier with its activity hidden as shown; it reads no stdin and prints one line.
With `onsite`, small quantities on machines already on site (D-1040) through `equipment/on_site.py`:
under and over the threshold, with and without a machine able to do the work; pure, one line.
With `pool`, one equipment pool per job (D-1115) through `equipment/pool.py` and the leftover hour; pure, one line.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)
import qt_ref  # noqa: E402  (F49 run 5: the libraries' tables from the bucket, D-1458)

import json
import math
import sys
from decimal import Decimal
from types import SimpleNamespace

from app.features.ai import meter
from app.features.assembly.models import COMPONENT_COPY_FIELDS as COPY_FIELDS
from app.features.assembly.models import AssemblyComponent, component_fields
from app.features.earthwork import georef, register, site
from app.features.estimate.models import TakeoffCostComponent
from app.features.takeoff import formula_system, quantity, sub_items
from app.features.takeoff.formula import FormulaEnv, evaluate
from app.features.takeoff.models import TakeoffItemType


def figure(case: dict) -> float:
    page = (float(case["page"][0]), float(case["page"][1]))
    fpp = float(case["fpp"])
    kind = TakeoffItemType(case["type"])
    shapes = case["shapes"]
    if kind is TakeoffItemType.SF:
        positives = [(s["vertices"], s["meta"]) for s in shapes if s.get("role") != "subtract"]
        deducts = [(s["vertices"], s["meta"]) for s in shapes if s.get("role") == "subtract"]
        base = quantity.area_on_sheet(positives, deducts, fpp, page)
    else:
        base = sum(quantity.compute(kind, s["vertices"], s["meta"], fpp, page) for s in shapes)
    mods = case.get("mods")
    if not mods:
        return base
    # A row with `mods` (D-360): the measured figure through the item's modifiers.
    return quantity.apply_modifiers(
        base,
        item_type=kind,
        height_ft=mods.get("heightFt"),
        pitch_factor=mods.get("pitchFactor"),
        folder_multiplier=1.0,
        layer_multiplier=1.0,
        volume_width_ft=mods.get("volumeWidthFt"),
        volume_depth_ft=mods.get("volumeDepthFt"),
        result_unit=mods.get("resultUnit"),
    )


def coordinates(case: dict) -> dict:
    """GPS Export's coordinates rows (D-672) through the api's `earthwork/georef.py`."""
    s = case["scale"]
    scale = georef.Scale(float(s[0]), float(s[1]), float(s[2]))
    points = [
        georef.ControlPoint(f"CP-{i + 1}", p[0], p[1], p[2], p[3], len(p) > 4 and bool(p[4]))
        for i, p in enumerate(case["points"])
    ]
    try:
        fit = georef.fit_georef(points, scale, case["units"], case.get("fitScale") is not False)
    except georef.FitError as error:
        return {"ok": False, "reason": error.reason}
    degrees = math.degrees(fit.rotation) % 360
    out: dict = {
        "ok": True,
        "rotationDeg": degrees - 360 if degrees > 180 else degrees,
        "scale": fit.scale,
        "maxResidual": max(fit.residuals),
        "rms": fit.rms,
    }
    # The fourth-monument check (D-674): the largest check point's miss.
    checks = [r for r, p in zip(fit.residuals, points, strict=True) if p.check]
    if checks:
        out["checkMiss"] = max(checks)
    if case.get("probe"):
        e, n = georef.plan_of(case["probe"][0], case["probe"][1], scale, case["units"])
        cos, sin = math.cos(fit.rotation) * fit.scale, math.sin(fit.rotation) * fit.scale
        grid_e, grid_n = cos * e - sin * n + fit.e0, sin * e + cos * n + fit.n0
        out["probe"] = f"{_short(grid_n)},{_short(grid_e)}"
    return out


def registration(case: dict) -> dict:
    if case.get("kind") == "georef":
        return coordinates(case)

    def scale(s: list) -> register.SheetScale:
        return register.SheetScale(float(s[0]), float(s[1]), float(s[2]))

    src, tgt = scale(case["src"]), scale(case["tgt"])
    pairs = [register.Pair((p[0][0], p[0][1]), (p[1][0], p[1][1])) for p in case["pairs"]]
    try:
        fit = register.fit_rigid(pairs, src, tgt, fit_scale=bool(case.get("fitScale")))
    except register.FitError as error:
        return {"ok": False, "reason": error.reason}
    degrees = math.degrees(fit.rotation) % 360
    out: dict = {
        "ok": True,
        "rotationDeg": degrees - 360 if degrees > 180 else degrees,
        "scale": fit.scale,
        "maxResidualFt": max(fit.residuals_ft),
    }
    if fit.distance is not None:
        out["diffPct"] = fit.distance.diff_pct
        out["level"] = fit.distance.level
    if case.get("probe"):
        x, y = register.map_point((case["probe"][0], case["probe"][1]), fit, src, tgt)
        out["probe"] = f"{_short(x)},{_short(y)}"
    return out


def site_row(case: dict) -> dict:
    """F19's join and placement rows through the api's `earthwork/site.py` (D-231)."""

    def scale(s: list) -> register.SheetScale:
        return register.SheetScale(float(s[0]), float(s[1]), float(s[2]))

    def degrees(rotation: float) -> float:
        d = math.degrees(rotation) % 360
        return d - 360 if d > 180 else d

    if case["kind"] == "place":
        b, f = case["base"], case["fit"]
        placed = site.place_member(
            site.Placement(math.radians(b["rotationDeg"]), b["scale"], b["tx"], b["ty"]),
            site.Placement(math.radians(f["rotationDeg"]), f["scale"], f["tx"], f["ty"]),
        )
        return {"rotationDeg": degrees(placed.rotation), "scale": placed.scale, "tx": placed.tx, "ty": placed.ty}
    src, tgt = scale(case["src"]), scale(case["tgt"])
    points = lambda line: [(float(x), float(y)) for x, y in line]  # noqa: E731
    centre = lambda key: tuple(case[key]) if case.get(key) else (0.5, 0.5)  # noqa: E731
    try:
        join = site.fit_join(
            points(case["source"]),
            src,
            points(case["target"]),
            tgt,
            fit_scale=bool(case.get("fitScale")),
            source_centre=centre("sourceCentre"),
            target_centre=centre("targetCentre"),
        )
    except register.FitError as error:
        return {"ok": False, "reason": error.reason}
    fit = join.fit
    out: dict = {
        "ok": True,
        "reversed": join.reversed,
        "rotationDeg": degrees(fit.rotation),
        "scale": fit.scale,
        "missFt": join.miss_ft,
    }
    if fit.distance is not None:
        out["diffPct"] = fit.distance.diff_pct
        out["level"] = fit.distance.level
    if case.get("probe"):
        x, y = register.map_point((case["probe"][0], case["probe"][1]), fit, src, tgt)
        out["probe"] = f"{_short(x)},{_short(y)}"
    return out


def _short(v: float) -> str:
    """As the browser's `+v.toFixed(9)` prints it."""
    text = f"{round(v, 9):.9f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _four(value: Decimal) -> str:
    return str(value.quantize(meter.FOUR))


def credit(case: dict) -> dict:
    def price(p: list) -> meter.Price:
        return meter.Price(Decimal(p[0]), Decimal(p[1]))

    if case["kind"] == "price":
        regime = meter.Regime(Decimal(case["regime"][0]), Decimal(case["regime"][1]))
        return {"credits": _four(meter.credits(case["tokensIn"], case["tokensOut"], price(case["price"]), regime))}
    if case["kind"] == "cost":
        cost = meter.cost_usd(case["tokensIn"], case["tokensOut"], price(case["price"]))
        return {"costUsd": str(cost.quantize(Decimal("0.00000001")))}
    if case["kind"] == "estimate":
        regime = meter.Regime(Decimal(case["regime"][0]), Decimal(case["regime"][1]))
        tokens_in = meter.input_tokens(case["provider"], case["promptChars"], case["width"], case["height"])
        est = meter.estimate(case["tool"], tokens_in, case["typicalOut"], price(case["price"]), regime)
        return {"tokensIn": tokens_in, "estimate": _four(est.estimate), "ceiling": _four(est.ceiling)}
    if case["kind"] == "chain":
        regime = meter.Regime(Decimal(case["regime"][0]), Decimal(case["regime"][1]))
        chain = [(name, price(p)) for name, p in case["chain"]]
        tokens_in, est = meter.chain_estimate(case["tool"], case["promptChars"], case["width"], case["height"], case["typicalOut"], chain, regime)
        return {"tokensIn": tokens_in, "estimate": _four(est.estimate), "ceiling": _four(est.ceiling)}
    if case["kind"] == "attempts":
        # The service's loop (D-252 5): each model in order until one answers.
        regime = meter.Regime(Decimal(case["regime"][0]), Decimal(case["regime"][1]))
        charges: list[str] = []
        answered = None
        for i, (tokens, p) in enumerate(zip(case["attempts"], case["prices"], strict=True)):
            charges.append(_four(meter.attempt_charge(tuple(tokens) if tokens else None, price(p), regime)))
            if tokens is not None:
                answered = i
                break
        return {"charges": charges, "answered": answered}
    inc, pur, held = (Decimal(v) for v in case["start"])
    wallet = meter.Wallet(inc, pur, held)
    charged = Decimal(0)
    refused = None
    for op in case["ops"]:
        if op[0] == "hold":
            caps = op[2] if len(op) > 2 else {}
            room = meter.Room(
                limit_left=Decimal(caps["limitLeft"]) if "limitLeft" in caps else None,
                trial_left=Decimal(caps["trialLeft"]) if "trialLeft" in caps else None,
            )
            try:
                wallet = meter.hold(wallet, Decimal(op[1]), room)
            except meter.RefusedError as error:
                refused = refused or error.reason
        elif op[0] == "settle":
            done = meter.settle(wallet, Decimal(op[1]), Decimal(op[2]))
            wallet, charged = done.wallet, charged + done.charged
        elif op[0] == "release":
            wallet = meter.release(wallet, Decimal(op[1]))
        elif op[0] == "refill":
            # Seats x the plan's credits per seat: Professional's 100 unless the row says (D-281).
            wallet = meter.refill(wallet, int(op[1]), Decimal(op[2] if len(op) > 2 else 100))
    return {
        "included": _four(wallet.included),
        "purchased": _four(wallet.purchased),
        "held": _four(wallet.held),
        "charged": _four(charged),
        "refused": refused,
    }


def seed(case: dict) -> list[dict]:
    """Seed from… an assembly (D-243): each template component through the api's copy, as
    `_copy_host_components` writes it onto the seeded sub-item."""
    out = []
    for row in case["template"]:
        template = AssemblyComponent(**{k: row[k] for k in COPY_FIELDS if k in row})
        copied = TakeoffCostComponent(**component_fields(template))
        out.append({k: _plain(getattr(copied, k)) for k in COPY_FIELDS})
    return out


def _plain(value: object) -> object:
    return float(value) if isinstance(value, Decimal) else value


def subitem(case: dict) -> float | dict:
    """A sub-item's formula against its drawn parent, as `recompute_children` reads it
    (D-244, D-245)."""
    kind = TakeoffItemType(case["type"])
    dims = {key: float(feet) for key, feet in case["dims"].items()}
    if kind is TakeoffItemType.COUNT:
        env = FormulaEnv(parent=float(case["count"]), count_ea=float(case["count"]), dims=dims)
    else:
        page = (float(case["page"][0]), float(case["page"][1]))
        runs = [
            SimpleNamespace(vertices_json=s, shape_meta={"closed": True} if kind is TakeoffItemType.SF else None, sheet_id=1, role="add", geom_type=kind, viewport_uuid=None, viewport_flag=None)
            for s in case["shapes"]
        ]
        # D-1412: the sheet as a frame (its page and sheet scale, no viewport).
        from app.features.takeoff import viewport as vp

        prims = sub_items.parent_primitives(kind, runs, {1: vp.Frame(page, float(case["fpp"]))})  # type: ignore[arg-type]
        parent = prims["area_sf"] if kind is TakeoffItemType.SF else prims["linear_ft"]
        env = FormulaEnv(parent=parent, dims=dims, **prims)  # type: ignore[arg-type]
    result = evaluate(case["formula"], env)
    return result.value if result.ok and result.value is not None else {"error": result.error}


def fx_system(case: dict) -> object:
    """A sub-item formula in the project's system (metric Phase E), as recompute reads it."""
    def floats(key: str) -> dict[str, float]:
        return {k: float(v) for k, v in (case.get(key) or {}).items()}

    env = FormulaEnv(
        parent=float(case["parent"]), dims=floats("dims"), subs=floats("subs"), refs=floats("refs")
    )
    result = formula_system.evaluate_in_system(
        case["formula"],
        env,
        system=case["system"],
        parent_unit=case.get("parentUnit"),
        result_unit=case.get("resultUnit"),
        sub_units=case.get("subUnits") or {},
        ref_units=case.get("refUnits") or {},
    )
    return result.value if result.ok and result.value is not None else {"error": result.error}


async def scale_undo(rows: list[dict]) -> list[dict]:
    """D-642: each scale stored and read back as the calibration's own column does it (a temporary
    table of the same type, on the app's own driver; nothing else is touched), the undo's value
    sent through the restore schema and JSON, and each figure through the api's engine."""
    from sqlalchemy import Column, MetaData, Numeric, Table, insert, select
    from sqlalchemy import text as sql

    from app.database import SessionFactory
    from app.features.drawing.schemas import CalibrationRestore

    held = Table("qt_scale", MetaData(), Column("v", Numeric(24, 12)), prefixes=["TEMPORARY"])
    out = []
    async with SessionFactory() as session:
        await session.execute(sql("CREATE TEMPORARY TABLE qt_scale (v numeric(24,12))"))

        async def stored(value: float) -> float:
            await session.execute(sql("DELETE FROM qt_scale"))
            await session.execute(insert(held).values(v=value))
            return float(await session.scalar(select(held.c.v)))

        def through_undo(value: float) -> float:
            # The app sends what it read; the api validates it into the restore schema.
            body = json.loads(json.dumps({"feet_per_norm": value}))
            return CalibrationRestore(
                p1_x_norm=0, p1_y_norm=0, p2_x_norm=1, p2_y_norm=0, real_distance_ft=1, **body
            ).feet_per_norm

        for row in rows:
            page = row["page"]
            (x1, y1), (x2, y2) = row["a"]["points"]
            # set_calibration's own arithmetic: feet over the points' distance in points.
            fpp_a = row["a"]["feet"] / math.hypot((x2 - x1) * page[0], (y2 - y1) * page[1])
            a = await stored(fpp_a)
            b = await stored(float(row["b"]["fpp"]))
            a_back = await stored(through_undo(a))
            b_again = await stored(through_undo(b))
            out.append(
                {
                    "id": row["id"],
                    "value": {
                        "fppA": a,
                        "fppB": b,
                        "fppA2": a_back,
                        "fppB2": b_again,
                        "qA": figure({**row, "fpp": a}),
                        "qB": figure({**row, "fpp": b}),
                        "qA2": figure({**row, "fpp": a_back}),
                        "qB2": figure({**row, "fpp": b_again}),
                    },
                }
            )
        await session.rollback()
    return out


# D-753 option C on zz WD check (D-753): AR20260046 (Heavy), Boone County AR (labour -27.431 %),
# Davis-Bacon, burdened, company defaults. Laborer's determination line $12.50 + $1.18; Pipelayer's
# $12.56 + $1.19. By hand: Pipelayer floor 12.56 + 1.19 + taxes (12.56 x 7.65 % + FUTA 0.021 +
# SUTA 0.07 = 1.0518) + workers' comp 14.50 % x 12.56 (1.8212) + insurance 3 % x 12.56 (0.3768) =
# $17.00; market $37.26 x 12.56 / 12.50 = $37.44; "higher of" prices $37.44; the determination
# alone ("wd_only") prices the floor $17.00. Laborer stays $37.26 (national 51.34 x 0.72569 over
# its $16.91 floor).
ROLE_CASES = [
    {"id": "role-c-pipelayer", "policy": "higher_of", "line": (12.56, 1.19, 0.0), "expect": {"floor": 17.00, "market": 37.44, "rate": 37.44}},
    {"id": "role-c-pipelayer-wd-only", "policy": "wd_only", "line": (12.56, 1.19, 0.0), "expect": {"floor": 17.00, "market": 37.44, "rate": 17.00}},
    {"id": "role-c-laborer-stays", "policy": "higher_of", "line": (12.50, 1.18, 0.0), "expect": {"floor": 16.91, "market": 37.26, "rate": 37.26}},
]


def roles() -> int:
    from app.wagecalc.data import RefData
    from app.wagecalc.rates import Settings, role_rate

    ref = RefData()
    wrong = []
    for c in ROLE_CASES:
        got = role_rate(ref, "CC-16", c["line"], 12.50, -0.27431, "AR", "prevailing_federal", False, Settings(public_policy=c["policy"]))
        for k, want in c["expect"].items():
            if round(got[k] * 100) != round(want * 100):
                wrong.append(f"FAIL  {c['id']}.{k}: {got[k]}, expected {want}")
    # D-1056: the pipelayer as the WD's Laborer group (W3) prices as D-753's role, max(WD $17.00,
    # $37.26 x 12.56 / 12.50) = $37.44; the Laborer's own line stays $37.26.
    from app.wagecalc.rates import prevailing_rate

    s = Settings(public_policy="higher_of")
    grouped = prevailing_rate(ref, "CC-16", (12.56, 1.19, 0.0), -0.27431, "AR", "prevailing_federal", False, s, 7.25, "LABORER: PIPELAYER", ratio=12.56 / 12.50)
    own = prevailing_rate(ref, "CC-16", (12.50, 1.18, 0.0), -0.27431, "AR", "prevailing_federal", False, s, 7.25, "LABORER: COMMON OR GENERAL")
    for rid, got_rate, want in (("role-group-pipelayer", grouped["rate"], 37.44), ("role-group-laborer", own["rate"], 37.26)):
        if round(got_rate * 100) != round(want * 100):
            wrong.append(f"FAIL  {rid}: {got_rate}, expected {want}")
    for w in wrong:
        print(w)
    print(f"wage roles: {len(ROLE_CASES) + 2} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# The wage core (WAGE_PLAN W1, W7, W12; D-1032), Harris County TX (ZIP 77002, county 48201, labour
# F = +17.771 %), open shop, private commercial, burdened, company defaults, bid date 2026-11-06, on the
# bench's loaded BLS tables (ECI CIU2022300000000I to 2026 Q3, OEWS May 2025). By hand: ECI Dec 2025
# 171.488 (2026-01-01 is 1/31 month into Q1: 171.4924), Sep 2026 175.430 carried 37 days at the 12-month
# 3.0 % = 175.9635: the national open-shop table +2.61 %; May 2025 = Q1 + 2/3 (Q2 - Q1) = 168.0367:
# OEWS +4.72 %. Base = max(residential base x (1 + min(0, F)) x 1.0261, OEWS p75 Houston x 1.0472, TX
# 7.25): laborer 25.94 -> 26.62, operator 37.21 -> 38.18, truck p75 30.97 -> 32.43 (residential 28.82),
# carpenter 32.08 -> 32.92, plumber 37.64 -> 38.62, painter 33.09 -> 33.95. Burdened = the burden engine
# on that base, not below the residential burdened rate x 1.0261: the floor wins for all but the truck
# (laborer 37.40 -> 38.38, operator 51.09 -> 52.42, carpenter 45.88 -> 47.08, plumber 51.49 -> 52.83,
# painter 45.39 -> 46.57); the truck's engine figure 32.43 + benefits 12 % 3.89 + taxes 2.78 + WC
# 8.49 % 2.75 + GL 3 % 0.97 = 42.83 (the plan's 44.88 used the residential ratio 38.87 / 28.09 instead).
# Foreman (W7): crew top x 1.10, operator crew 52.42 -> 57.66, laborer crew 38.38 -> 42.22; a crew's
# own 15 % on the operator crew 60.28.
WAGE_CASES = [
    {"id": "wage-laborer", "craft": "CC-16", "expect": {"base": 26.62, "burdened": 38.38, "rule": "residential_base"}},
    {"id": "wage-operator", "craft": "CC-11", "expect": {"base": 38.18, "burdened": 52.42, "rule": "residential_base"}},
    {"id": "wage-truck", "craft": "CC-31", "expect": {"base": 32.43, "burdened": 42.83, "rule": "oews_p75"}},
    {"id": "wage-carpenter", "craft": "CC-05", "expect": {"base": 32.92, "burdened": 47.08, "rule": "residential_base"}},
    {"id": "wage-plumber", "craft": "CC-25", "expect": {"base": 38.62, "burdened": 52.83, "rule": "residential_base"}},
    {"id": "wage-painter", "craft": "CC-20", "expect": {"base": 33.95, "burdened": 46.57, "rule": "residential_base"}},
]
WAGE_ESCALATION = {"ne_pct": 2.61, "oews_pct": 4.72}
# W14 (D-1087), the same place and date, direct, no WD lines (BLS alone), company defaults. By hand: the national
# open-shop laborer 25.94 x 1.17771 x 1.0261 = 31.3471; local BLS 19.88 x 1.0472 = 20.82, under the $22.00 minimum:
# 22.00; gap 42.49 %, weight 1/3 - 0.1249 x 0.0833 / 0.2 = 0.2813; base 22 + 9.3471 x 0.2813 = 24.63. Prevailing, no
# WD line: 24.6294 x 1.14 = 28.08. Union, nothing entered: 28.0775 x 1.14 = 32.01 (cap 38.04 x 1.17771 = 44.80).
W14_LABORER = {
    "open_shop": (24.63, "w14_open_shop"),
    "prevailing_federal": (28.08, "w14_prevailing"),
    "union_cba": (32.01, "w14_union"),
}
# D-1090: the pipelayer's open shop from its own BLS occupation, 47-2151 (Pipelayers). By hand: Houston metro median
# 21.71 x 1.0472 = 22.73 (over the $22.00 minimum); national 31.3471, gap 37.9 %, weight 1/3 - 0.0790 x 0.0833 / 0.2
# = 0.3004; base 22.734 + 8.613 x 0.3004 = 25.32 (the laborer's level is 24.63).
W14_PIPELAYER = 25.32
# D-1090: the WD truck driver is the Teamsters' general line, over a "DUMP TRUCK ONLY" line and over another craft's
# truck-driver line; a footnote's weekly benefit ($438.61 a week) adds to the fringe at 40 h: 15.09 + 10.97 = 26.06.
WD_TRUCK_LINES = [
    {"classification": "ELECTRICIAN: GROUND MAN TRUCK DRIVER", "base": 40.10, "fringe": 20.00},
    {"classification": "TRUCK DRIVERS:: DUMP TRUCK ONLY", "base": 32.00, "fringe": 0.0},
    {"classification": "TRUCK DRIVERS:: INCLUDES DUMP TRUCK, TRACTOR TRAILER (ERIE COUNTY)", "base": 47.18, "fringe": 15.09},
]
WD_WEEKLY = ("HEALTH AND WELFARE $438.61 PER WEEK", 15.09, 26.06)
WAGE_FOREMEN = [
    {"id": "foreman-operator-crew", "crew": ["CC-11", "CC-16"], "premium": None, "expect": 57.66},
    {"id": "foreman-laborer-crew", "crew": ["CC-16"], "premium": None, "expect": 42.22},
    {"id": "foreman-own-premium", "crew": ["CC-11", "CC-16"], "premium": 0.15, "expect": 60.28},
]


# D-1047 items 2 and 13, for every craft (and subtype) each wage mode prices, on both bases: (a) the
# breakdown's parts add to the rate within $0.01, with no "Unexplained difference" line (a raise to a
# minimum is its own named line); (b) a helper or tender is never paid more than its trade.
WAGE_HELPERS = [
    ("CC-36", "CC-35", "tile finisher <= tile setter"),
    ("CC-04", "CC-03", "bricklayer tender <= bricklayer"),
    ("CC-34", "CC-05", "carpenter helper <= carpenter"),
    ("CC-32", "CC-09", "electrician helper <= electrician"),
    ("CC-33", "CC-25", "pipe trades helper <= plumber"),
    ("CC-33", "CC-22", "pipe trades helper <= pipefitter"),
]


def wage_gates(ref, name: str, build) -> tuple[int, list[str]]:
    """`build(pricing_basis)` returns a rate set; one parts row and one helpers row per basis."""
    from app.wagecalc.rates import UNEXPLAINED, breakdown

    rows, wrong = 0, []
    for basis in ("burdened", "direct"):
        rs = build(basis)
        direct, lf = basis == "direct", rs["location"]["labor"]
        items = [(code, code, v) for code, v in rs["crafts"].items()]
        items += [(f"{code}:{key}", code, v) for code, subs in rs["subtypes"].items() for key, v in subs.items()]
        for label, code, v in items:
            parts = breakdown(ref, code, v, direct, lf)
            total = sum(part["amount"] for part in parts)
            if abs(total - v["rate"]) > 0.0101 or any(part["label"] == UNEXPLAINED for part in parts):
                shown = "; ".join(f"{part['label']} {part['amount']:.2f}" for part in parts)
                wrong.append(f"FAIL  {name}-parts-{basis}.{label}: {total:.2f} ({shown}), rate {v['rate']:.2f}")
        for helper, trade, said in WAGE_HELPERS:
            h, t = rs["crafts"][helper]["rate"], rs["crafts"][trade]["rate"]
            if h > t + 0.005:
                wrong.append(f"FAIL  {name}-helper-{basis}: {said}: {h:.2f} > {t:.2f}")
        rows += 2
    return rows, wrong


# The tile finisher on an open shop (D-1047 item 13): no national open-shop rate, so its own SOC's local
# market figure, BLS 47-3011 (helpers of tile and marble setters); Houston has no metro row, so Texas p75
# $21.35 x OEWS escalation 1.0472 = $22.36, through the burden engine, no national floor (it read the
# union-scale table's $32.26 before, above the tile setter's $30.89 base).
# D-1095: Houston has no metro row for 47-3011: Texas p75 $21.35 x Houston's construction ratio to Texas at p75 (1.007) =
# $21.50 x 1.0472 = $22.51, labelled as the metro's.
WAGE_TILE_FINISHER = {"base": 22.51, "rule": "oews_p75", "source": "Local market (Houston metro):"}


def wages() -> int:
    from datetime import date
    from decimal import Decimal

    from app.features.wage_calculator.labor import ForemanContext, price_foremen
    from app.wagecalc.data import RefData
    from app.wagecalc.market import load_market, month_end
    from app.wagecalc.rates import build_rate_set

    ref, market = RefData(), load_market()
    bid = date(2026, 11, 6)
    wrong = []
    esc = {
        "ne_pct": market.escalate(market.editions[ref.edition_id], bid).pct,
        "oews_pct": market.escalate(month_end(date(2025, 5, 1)), bid).pct,
    }
    for k, want in WAGE_ESCALATION.items():
        if round(esc[k] * 100) != round(want * 100):
            wrong.append(f"FAIL  wage-escalation.{k}: {esc[k]:.4f}, expected {want}")
    # The W1 rows price by rules 4, the rules a set saved before W14 keeps (D-1087).
    rs = build_rate_set(ref, project_type="commercial", zip5="77002", county_fips="48201", wage_determination="open_shop",
                        pricing_basis="burdened", market=market, bid_date=bid, edition_date=market.editions[ref.edition_id], rules=4)
    for wd_type, want in W14_LABORER.items():
        w = build_rate_set(ref, project_type="commercial", zip5="77002", county_fips="48201", wage_determination=wd_type,
                           pricing_basis="direct", market=market, bid_date=bid, edition_date=market.editions[ref.edition_id])
        got = w["crafts"]["CC-16"]
        if round(got["payable"] * 100) != round(want[0] * 100) or got["rule"] != want[1]:
            wrong.append(f"FAIL  w14-laborer-{wd_type}: {got['payable']} {got['rule']}, expected {want[0]} {want[1]}")
        # D-1089: no survey here, so the excavator is the operator's level x 1.215 (the company default) and every
        # other machine at the level; the crane is the Crane Operator craft's rate.
        subs, op = w["subtypes"]["CC-11"], w["crafts"]["CC-11"]
        if wd_type == "open_shop" and round(subs["excavator"]["base"] * 100) != round(op["base_exact"] * 1.215 * 100):
            wrong.append(f"FAIL  w14-excavator-{wd_type}: base {subs['excavator']['base']}, expected {op['base_exact']:.4f} x 1.215")
        if subs["dozer"]["payable"] != op["payable"]:
            wrong.append(f"FAIL  w14-dozer-{wd_type}: {subs['dozer']['payable']}, expected the level {op['payable']}")
        crane = w["crafts"][ref.craft_code("commercial", "Crane Operator")]
        if subs["crane"]["payable"] != crane["payable"]:
            wrong.append(f"FAIL  w14-crane-{wd_type}: {subs['crane']['payable']}, expected the Crane Operator's {crane['payable']}")
        pipe = w["subtypes"]["CC-16"]["pipelayer"]
        if wd_type == "open_shop" and round(pipe["payable"] * 100) != round(W14_PIPELAYER * 100):
            wrong.append(f"FAIL  w14-pipelayer-{wd_type}: {pipe['payable']}, expected {W14_PIPELAYER} (BLS 47-2151)")
    from app.wagecalc.wd.mapping import TRUCK, map_wd
    from app.wagecalc.wd.parser import WEEKLY_RE

    truck = map_wd(WD_TRUCK_LINES)[0][TRUCK]
    if truck["base"] != 47.18:
        wrong.append(f"FAIL  wd-truck-line: {truck['classification']} {truck['base']}, expected the general line 47.18")
    weekly = sum(float(x) for x in WEEKLY_RE.findall(WD_WEEKLY[0]))
    if round(WD_WEEKLY[1] + weekly / 40, 2) != WD_WEEKLY[2]:
        wrong.append(f"FAIL  wd-weekly-fringe: {WD_WEEKLY[1]} + {weekly}/40, expected {WD_WEEKLY[2]}")
    for c in WAGE_CASES:
        got = rs["crafts"][c["craft"]]
        for k, want in c["expect"].items():
            if (got.get(k) != want) if isinstance(want, str) else round(got[k] * 100) != round(want * 100):
                wrong.append(f"FAIL  {c['id']}.{k}: {got.get(k)}, expected {want}")
    for c in WAGE_FOREMEN:
        crew = [{"craft_code": code, "count": 1, "hourly_wage": rs["crafts"][code]["rate"]} for code in c["crew"]]
        crew.append({"foreman": True, "count": 1, "rate_source": "wage_set", **({"foreman_premium": c["premium"]} if c["premium"] is not None else {})})
        context = ForemanContext(premium=Decimal("0.10"), laborer=Decimal(str(rs["crafts"]["CC-16"]["rate"])), determination=None)
        got = (price_foremen(crew, context) or [])[-1]["hourly_wage"]
        if round(got * 100) != round(c["expect"] * 100):
            wrong.append(f"FAIL  {c['id']}: {got}, expected {c['expect']}")
    tile = rs["crafts"]["CC-36"]
    if round(tile["base"] * 100) != round(WAGE_TILE_FINISHER["base"] * 100) or tile["rule"] != WAGE_TILE_FINISHER["rule"] \
            or not (tile.get("source") or [""])[0].startswith(WAGE_TILE_FINISHER["source"]):
        wrong.append(f"FAIL  wage-tile-finisher: {tile['base']} {tile['rule']} {(tile.get('source') or [''])[0]!r}, expected {WAGE_TILE_FINISHER}")
    gate_rows, gate_wrong = wage_gates(ref, "wages", lambda basis: build_rate_set(
        ref, project_type="commercial", zip5="77002", county_fips="48201", wage_determination="open_shop",
        pricing_basis=basis, market=market, bid_date=bid, edition_date=market.editions[ref.edition_id]))
    wrong += gate_wrong
    for w in wrong:
        print(w)
    rows = len(WAGE_CASES) + len(WAGE_FOREMEN) + len(WAGE_ESCALATION) + 1 + 3 + gate_rows
    print(f"wages: {rows} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# Prevailing wage by classification (WAGE_PLAN W3, W4, W7; D-1038), Mohave County AZ (ZIP 85360, county
# 04015, labour F = -19.587 %), Davis-Bacon, public, burdened, company defaults, on Highway WD AZ20260046
# mod 1 (SAM.gov, 2026-05-18; its lines below as the parser reads them). Engine burden on base: Social
# Security 6.2 % + Medicare 1.45 %, FUTA 0.6 % on the first $7,000 and AZ SUTA 2.0 % on the first $8,000 (a
# year of 2,000 hours: 0.021 + 0.08 = $0.101/hr), workers' comp per craft (laborer 14.50 %, operator and
# truck 8.49 %, carpenter 5.04 %), insurance 3 %; fringe untaxed. By hand:
#   dozer 35.56 + 18.12 + taxes 2.8213 + WC 3.0190 + GL 1.0668 = 60.59 (WD; over 55.08);
#   motor grader 36.64 + 18.12 + 2.9040 + 3.1107 + 1.0992 = 61.87 (WD);
#   carpenter (excludes formwork) 35.89 + 14.98 + 2.8466 + 1.8089 + 1.0767 = 56.60 (WD; over 52.80);
#   laborer 22.35 + 0.60 -> 28.67, excavator 31.27 + 6.90 -> 44.26, dump truck 25.78 + 0.69 -> 31.51: each
#   raised to the commercial rate x (1 + F), 41.28, 55.08, 46.60; plumber not listed (licensed, never
#   conformed): not covered, 60.66 = commercial x (1 + F); foreman = crew top (grader 61.87) x 1.10 = 68.06.
# The plan's 61.41, 62.73, 57.43 and 69.00 took FUTA and SUTA on the whole base (2.6 % uncapped): the engine
# caps them at their wage bases, $0.82 to $0.94 less. Paychecks: dozer 35.56 + 18.12 = 53.68 (over
# commercial base 49.51 x 0.80413 = 39.81), laborer 22.95 raised to commercial 38.04 x 0.80413 = 30.59.
MOHAVE_46 = [
    ("CARPENTER, EXCLUDES FORMWORK CONCRETE", 35.89, 14.98),
    ("POWER EQUIPMENT OPERATOR: BULLDOZER", 35.56, 18.12),
    ("POWER EQUIPMENT OPERATOR: BOBCAT/SKID STEER/SKID LOADER", 32.29, 18.12),
    ("POWER EQUIPMENT OPERATOR: MOTOR GRADER/BLADE", 36.64, 18.12),
    ("LABORER: GRADE SETTER", 29.91, 9.26),
    ("LABORER: PIPELAYER", 30.88, 9.26),
    ("CARPENTER: FORMWORK CONCRETE", 31.98, 9.26),
    ("TRUCK DRIVER: WATER", 30.88, 9.26),
    ("TRUCK DRIVER: DUMP", 25.78, 0.69),
    ("POWER EQUIPMENT OPERATOR: LOADER/FRONT END LOADER", 30.15, 0.81),
    ("POWER EQUIPMENT OPERATOR: EXCAVATOR/TRACKHOE", 31.27, 6.90),
    ("PAINTER: PAVEMENT MARKING", 24.60, 6.34),
    ("LABORER: GENERAL", 22.35, 0.60),
    ("ELECTRICIAN", 29.00, 7.58),
]
PREVAILING_CASES = [
    {"id": "pw-laborer", "craft": "CC-16", "expect": {"rate": 41.28, "payable": 30.59, "rule": "raised_to_minimum"}},
    {"id": "pw-excavator", "craft": "CC-11", "expect": {"rate": 55.08, "rule": "raised_to_minimum"}},
    {"id": "pw-dozer", "craft": "CC-11", "subtype": "dozer", "expect": {"rate": 60.59, "payable": 53.68, "rule": "wd"}},
    {"id": "pw-motor-grader", "craft": "CC-11", "subtype": "motor_grader", "expect": {"rate": 61.87, "rule": "wd"}},
    {"id": "pw-dump-truck", "craft": "CC-31", "expect": {"rate": 46.60, "rule": "raised_to_minimum"}},
    {"id": "pw-carpenter", "craft": "CC-05", "expect": {"rate": 56.60, "rule": "wd"}},
    {"id": "pw-plumber", "craft": "CC-25", "expect": {"rate": 60.66, "rule": "not_covered"}},
]
PREVAILING_CREW = [
    # An operator row follows its machine (D-724 rule 5): the machine's subtype prices it (W3).
    {"id": "pw-crew-dozer", "machine": "DZ-CRAWL-D6", "craft": "CC-11", "expect": 60.59},
    {"id": "pw-crew-grader", "machine": "GR-14FT-160", "craft": "CC-11", "expect": 61.87},
    {"id": "pw-crew-excavator", "machine": "EX-CRAWL-30T", "craft": "CC-11", "expect": 55.08},
]
PREVAILING_FOREMAN = 68.06
# A union agreement loaded on the Mohave prevailing job (D-1047 item 1), the higher of the agreement and
# the WD line, the WD alone (never raised to national union scale: the agreement is the contractor's
# scale). Carpenter 40.00 + plan 15.00 -> 61.38 (the union mode's figure) over the WD's 56.60: the
# agreement. Laborer 25.00 + cash 8.00 -> 40.00 over the WD general laborer 22.35 + 0.60 (28.67
# unraised): the agreement, under the 41.28 national union scale it replaces. Electrician 25.00 + plan
# 5.00: 25.00 + 5.00 + taxes 1.9125 + 0.101 = 2.0135 + WC + GL 0.75 under the WD's 29.00 + 7.58 line
# (licensed, listed): the WD line, not raised, rule "wd".
PREVAILING_AGREEMENT = {"CC-05": (40.00, 15.00, 0.0), "CC-16": (25.00, 0.0, 8.00), "CC-09": (25.00, 5.00, 0.0)}
PREVAILING_AGREEMENT_CASES = [
    {"id": "pw-agreement-carpenter", "craft": "CC-05", "expect": {"rate": 61.38, "rule": "union_agreement"}},
    {"id": "pw-agreement-laborer", "craft": "CC-16", "expect": {"rate": 40.00, "rule": "union_agreement"}},
    {"id": "pw-agreement-electrician", "craft": "CC-09", "expect": {"rule": "wd"}},
]


def prevailing() -> int:
    from datetime import date
    from decimal import Decimal

    from app.features.wage_calculator.labor import ForemanContext, price_foremen
    from app.wagecalc.data import RefData
    from app.wagecalc.market import load_market
    from app.wagecalc.rates import build_rate_set
    from app.wagecalc.wd.mapping import machine_subtype, map_groups, map_wd

    ref, market = RefData(), load_market()
    lines = [{"classification": t, "base": b, "fringe": f} for t, b, f in MOHAVE_46]
    mapped, _ = map_wd(lines)
    entries, labels = {}, {}
    for name, m in mapped.items():
        try:
            code = ref.craft_code("commercial", name)
        except KeyError:
            continue
        entries[code] = (m["base"], m["fringe"] or 0.0, 0.0)
        labels[code] = m["classification"]
    found, _ = map_groups(lines)
    groups: dict = {}
    for (name, key), g in found.items():
        groups.setdefault(ref.craft_code("commercial", name), {})[key] = (g["classification"], (g["base"], g["fringe"] or 0.0, 0.0))
    def build(basis: str, data: str = "wage_data", agreement: dict | None = None):
        return build_rate_set(ref, project_type="public", zip5="85360", county_fips="04015", wage_determination="prevailing_federal",
                              pricing_basis=basis, basis=data, entries=entries if data == "wage_data" else None, market=market,
                              bid_date=date(2026, 11, 6), edition_date=market.editions[ref.edition_id], labels=labels, groups=groups,
                              agreement="Test agreement" if agreement else None, agreement_entries=agreement,
                              rules=4 if data == "wage_data" else 5)  # D-1038 / D-1047 rows: rules 4 (D-1087)

    rs = build("burdened")
    wrong = []
    if round(rs["location"]["labor"] * 100000) != -19587:
        wrong.append(f"FAIL  pw-labor-factor: {rs['location']['labor']}, expected -0.19587")
    for c in PREVAILING_CASES:
        got = rs["subtypes"][c["craft"]][c["subtype"]] if c.get("subtype") else rs["crafts"][c["craft"]]
        for k, want in c["expect"].items():
            if (got.get(k) != want) if isinstance(want, str) else round(got[k] * 100) != round(want * 100):
                wrong.append(f"FAIL  {c['id']}.{k}: {got.get(k)}, expected {want}")
    subtypes = {code: {k: Decimal(str(v["rate"])) for k, v in subs.items()} for code, subs in rs["subtypes"].items()}
    machines = {f"m{i}": machine_subtype(c["machine"]) or "" for i, c in enumerate(PREVAILING_CREW)}
    crew = [{"role": "Operator: Equipment Operator", "craft_code": c["craft"], "count": 1, "rate_source": "wage_set",
             "hourly_wage": rs["crafts"][c["craft"]]["rate"], "for_equipment": f"m{i}"} for i, c in enumerate(PREVAILING_CREW)]
    crew.append({"role": "Laborer", "craft_code": "CC-16", "count": 1, "rate_source": "wage_set", "hourly_wage": rs["crafts"]["CC-16"]["rate"]})
    crew.append({"role": "Foreman", "foreman": True, "count": 0.5, "rate_source": "wage_set"})
    context = ForemanContext(premium=Decimal("0.10"), laborer=Decimal(str(rs["crafts"]["CC-16"]["rate"])), determination=None,
                             subtypes=subtypes, machines=machines)
    priced = price_foremen(crew, context) or []
    for i, c in enumerate(PREVAILING_CREW):
        if round(priced[i]["hourly_wage"] * 100) != round(c["expect"] * 100):
            wrong.append(f"FAIL  {c['id']}: {priced[i]['hourly_wage']}, expected {c['expect']}")
    if round(priced[-1]["hourly_wage"] * 100) != round(PREVAILING_FOREMAN * 100):
        wrong.append(f"FAIL  pw-foreman: {priced[-1]['hourly_wage']}, expected {PREVAILING_FOREMAN}")
    # A union agreement on prevailing (D-1047 item 1): each craft it lists at max(agreement, WD line).
    both = build("burdened", agreement=PREVAILING_AGREEMENT)
    for c in PREVAILING_AGREEMENT_CASES:
        got = both["crafts"][c["craft"]]
        for k, want in c["expect"].items():
            if (got.get(k) != want) if isinstance(want, str) else round(got[k] * 100) != round(want * 100):
                wrong.append(f"FAIL  {c['id']}.{k}: {got.get(k)}, expected {want}")
    gate_rows = 0
    for name, data, agreement in (("prevailing", "wage_data", None), ("prevailing-no-wd", "national_average", None),
                                  ("prevailing-agreement", "wage_data", PREVAILING_AGREEMENT)):
        n, w = wage_gates(ref, name, lambda basis, d=data, a=agreement: build(basis, d, a))
        gate_rows += n
        wrong += w
    for w in wrong:
        print(w)
    rows = 1 + len(PREVAILING_CASES) + len(PREVAILING_CREW) + 1 + len(PREVAILING_AGREEMENT_CASES) + gate_rows
    print(f"prevailing: {rows} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# Union agreements (WAGE_PLAN W5; D-1041), Mohave County AZ (ZIP 85360, county 04015, labour F = -19.587 %),
# public, union, burdened, company defaults. An agreement's craft goes through the burden engine as a WD line
# (plan fringe untaxed, cash fringe a taxable wage) and is not raised to a market rate; a craft the agreement
# lacks is the commercial rate x (1 + F). Engine burden on base: Social Security 6.2 % + Medicare 1.45 % on
# the taxable wage (base + cash fringe), FUTA 0.6 % of $7,000 and AZ SUTA 2.0 % of $8,000 over 2,000 hours
# ($0.021 + $0.08 = $0.101/hr), workers' comp on base (carpenter 5.04 %, operator 8.49 %, laborer 14.50 %),
# insurance 3 % of base. By hand:
#   carpenter 40.00 + plan 15.00: taxes 2.48 + 0.58 + 0.101 = 3.161, WC 2.016, GL 1.20 -> 61.38;
#   operator 38.00 + plan 20.00: taxes 2.356 + 0.551 + 0.101 = 3.008, WC 3.2262, GL 1.14 -> 65.37;
#   laborer 25.00 + cash 8.00: taxable 33.00, taxes 2.046 + 0.4785 + 0.101 = 2.6255, WC 3.625, GL 0.75 -> 40.00
#   (under the commercial 41.28: the agreement's own figure, not raised);
#   laborer 25.00 + plan 8.00 (a second agreement): taxable 25.00, taxes 1.55 + 0.3625 + 0.101 = 2.0135 -> 39.39,
#   0.61 under the cash case: 7.65 % of the $8.00 fringe;
#   plumber and dump truck driver, not in the agreement: commercial x (1 + F), 60.66 and 46.60.
UNION_CASH = {"CC-05": (40.00, 15.00, 0.0), "CC-11": (38.00, 20.00, 0.0), "CC-16": (25.00, 0.0, 8.00)}
UNION_PLAN = {"CC-16": (25.00, 8.00, 0.0)}
UNION_CASES = [
    {"id": "un-carpenter", "set": "cash", "craft": "CC-05", "expect": {"rate": 61.38, "taxes": 3.16, "rule": "union_agreement"}},
    {"id": "un-operator", "set": "cash", "craft": "CC-11", "expect": {"rate": 65.37, "rule": "union_agreement"}},
    {"id": "un-laborer-cash-fringe", "set": "cash", "craft": "CC-16", "expect": {"rate": 40.00, "taxes": 2.63, "rule": "union_agreement"}},
    {"id": "un-laborer-plan-fringe", "set": "plan", "craft": "CC-16", "expect": {"rate": 39.39, "taxes": 2.01, "rule": "union_agreement"}},
    {"id": "un-plumber-not-in", "set": "cash", "craft": "CC-25", "expect": {"rate": 60.66, "rule": "not_in_agreement"}},
    {"id": "un-dump-truck-not-in", "set": "cash", "craft": "CC-31", "expect": {"rate": 46.60, "rule": "not_in_agreement"}},
]


def union() -> int:
    from datetime import date

    from app.wagecalc.data import RefData
    from app.wagecalc.market import load_market
    from app.wagecalc.rates import build_rate_set

    ref, market = RefData(), load_market()
    sets = {
        key: build_rate_set(ref, project_type="public", zip5="85360", county_fips="04015", wage_determination="union_cba",
                            pricing_basis="burdened", basis="wage_data", entries=entries, market=market, bid_date=date(2026, 11, 6),
                            edition_date=market.editions[ref.edition_id], agreement=f"Test agreement {key}", rules=4)
        for key, entries in (("cash", UNION_CASH), ("plan", UNION_PLAN))
    }
    wrong = []
    for c in UNION_CASES:
        got = sets[c["set"]]["crafts"][c["craft"]]
        for k, want in c["expect"].items():
            if (got.get(k) != want) if isinstance(want, str) else round(got[k] * 100) != round(want * 100):
                wrong.append(f"FAIL  {c['id']}.{k}: {got.get(k)}, expected {want}")
    first = (sets["cash"]["crafts"]["CC-05"].get("source") or [""])[0]
    if not first.startswith("Union agreement Test agreement cash:"):
        wrong.append(f"FAIL  un-source-line: {first!r}, expected it to name the agreement")
    gate_rows = 0
    for name, data in (("union", "wage_data"), ("union-no-agreement", "national_average")):
        n, w = wage_gates(ref, name, lambda basis, d=data: build_rate_set(
            ref, project_type="public", zip5="85360", county_fips="04015", wage_determination="union_cba", pricing_basis=basis,
            basis=d, entries=UNION_CASH if d == "wage_data" else None, market=market, bid_date=date(2026, 11, 6),
            edition_date=market.editions[ref.edition_id], agreement="Test agreement cash"))
        gate_rows += n
        wrong += w
    for w in wrong:
        print(w)
    rows = len(UNION_CASES) + 1 + gate_rows
    print(f"union: {rows} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# Typed values on a site machine across Apply tier (D-758 follow-up): A1's spread was EX-CRAWL-30T +
# ADT-30T with a typed week $7,000 on the excavator and day $900 + work day 9 on the truck.
TYPED_EX = {"own": {"rent_week": 7000}}
TYPED_ADT = {"own": {"rent_day": 900}, "own_fields": {"eq_hours_per_day": 9}}
OLD_SPREAD = [("EX-CRAWL-30T", "A1: EX-CRAWL-30T", TYPED_EX), ("ADT-30T", "A1: ADT-30T", TYPED_ADT)]
TYPED_CASES = [
    # Both classes stay (the new tier adds a second truck): each carries its values, the new truck none.
    {"id": "typed-stays", "new": ["EX-CRAWL-30T", "ADT-30T", "ADT-30T"], "expect": {"carried": {0: TYPED_EX, 1: TYPED_ADT}, "notice": None}},
    # The excavator's class leaves (the new tier has EX-CRAWL-45T): the truck carries, the excavator is named.
    {"id": "typed-leaves", "new": ["EX-CRAWL-45T", "ADT-30T"], "expect": {"carried": {1: TYPED_ADT}, "notice": "Your typed values for A1: EX-CRAWL-30T were not used: it is not in the new tier."}},
]


def typed() -> int:
    from app.features.equipment.production import LEFT_TIER, _not_used, carry_typed

    wrong = []
    for c in TYPED_CASES:
        carried, gone = carry_typed(OLD_SPREAD, c["new"])
        got = {"carried": carried, "notice": _not_used(gone, LEFT_TIER)}
        for k, want in c["expect"].items():
            if got[k] != want:
                wrong.append(f"FAIL  {c['id']}.{k}: {got[k]!r}, expected {want!r}")
    for w in wrong:
        print(w)
    print(f"site typed values: {len(TYPED_CASES)} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# Small quantities on machines already on site (D-1040, release 38): the api's `equipment/on_site.py`.
# The starter's first tiers, as release rows hold them: place and compact (A3, threshold 50 CCY) a small crawler
# dozer that paces, a single-drum roller and a quarter water truck; strip topsoil (A4, 100 BCY) one crawler dozer;
# haul off (A7, 50 LCY) two operated on-road dump trucks. A needed family is the dozer-or-excavator, the roller,
# or the machine's own type; the water truck is support, never needed and never priced on site.
_DOZER = {"eq_class_key": "QT-DOZER-SM", "units": 1, "paces": True, "category": "Earthwork", "type": "Crawler dozer"}
_ROLLER = {"eq_class_key": "QT-ROLLER", "units": 1, "category": "Compaction", "type": "Single-drum vibratory roller"}
_WATER = {"eq_class_key": "QT-WATER", "units": 0.25, "category": "Hauling", "type": "Water truck / tank"}
_TRUCKS = {"eq_class_key": "QT-TRUCK", "units": 2, "paces": True, "category": "Hauling", "type": "On-road dump truck"}
FILL_TIER = [_DOZER, _ROLLER, _WATER]
STRIP_TIER = [_DOZER]
EXPORT_TIER = [_TRUCKS]


def _on(key: str, category: str, type_: str, name: str, mode: str = "rental") -> dict:
    return {"eq_class_key": key, "eq_mode": mode, "name": name, "category": category, "type": type_}


SITE_EXCAVATOR = _on("QT-EX-20T", "Earthwork", "Hydraulic excavator", "Cut to fill: excavator")
SITE_DOZER = _on("QT-DOZER-MD", "Earthwork", "Crawler dozer", "Strip topsoil: dozer")
SITE_ROLLER = _on("QT-ROLLER-84", "Compaction", "Single-drum vibratory roller", "Subgrade: roller")
SITE_TRENCH_ROLLER = _on("QT-TRENCH", "Compaction", "Trench roller", "Storm: trench roller")
SITE_TRUCK = _on("QT-TRUCK-OP", "Hauling", "On-road dump truck", "Import: dump trucks", "operated")
SITE_ADT = _on("QT-ADT", "Hauling", "Articulated dump truck (ADT)", "Cut to fill: ADT")
ON_SITE_CASES = [
    # 20 CCY of fill, under 50, an excavator and a roller on other lines: the excavator stands in for the dozer
    # (one family), the roller for the roller, the water truck is left out. Basis "By machines on site: …".
    {"id": "onsite-fill-under-with", "qty": 20, "threshold": 50, "tier": FILL_TIER, "site": [SITE_EXCAVATOR, SITE_ROLLER],
     "expect": {"keys": ["QT-EX-20T", "QT-ROLLER-84", None], "modes": ["rental", "rental", None], "note": "By machines on site: Cut to fill: excavator, Subgrade: roller"}},
    # At the threshold is not under it, and over it: today's tier.
    {"id": "onsite-fill-at-threshold", "qty": 50, "threshold": 50, "tier": FILL_TIER, "site": [SITE_EXCAVATOR, SITE_ROLLER], "expect": {"keys": None}},
    {"id": "onsite-fill-over-with", "qty": 400, "threshold": 50, "tier": FILL_TIER, "site": [SITE_EXCAVATOR, SITE_ROLLER], "expect": {"keys": None}},
    # No soil roller on site: "a roller if any" (D-1040), the excavator alone, the roller left out.
    {"id": "onsite-fill-under-no-roller", "qty": 20, "threshold": 50, "tier": FILL_TIER, "site": [SITE_EXCAVATOR], "expect": {"keys": ["QT-EX-20T", None, None]}},
    # A walk-behind trench roller is not a soil roller: the excavator alone as well.
    {"id": "onsite-fill-under-trench-roller", "qty": 20, "threshold": 50, "tier": FILL_TIER, "site": [SITE_EXCAVATOR, SITE_TRENCH_ROLLER], "expect": {"keys": ["QT-EX-20T", None, None]}},
    # Under, nothing on site: today's tier.
    {"id": "onsite-fill-under-without", "qty": 20, "threshold": 50, "tier": FILL_TIER, "site": [], "expect": {"keys": None}},
    # 80 BCY of strip, under 100, a dozer on site: that dozer. 150 BCY: today's tier.
    {"id": "onsite-strip-under-with", "qty": 80, "threshold": 100, "tier": STRIP_TIER, "site": [SITE_DOZER],
     "expect": {"keys": ["QT-DOZER-MD"], "modes": ["rental"], "note": "By machines on site: Strip topsoil: dozer"}},
    {"id": "onsite-strip-over-with", "qty": 150, "threshold": 100, "tier": STRIP_TIER, "site": [SITE_DOZER], "expect": {"keys": None}},
    # 30 LCY of export, under 50, operated dump trucks on the import: those trucks, operated, at the tier's count
    # (the haul cycle sets it). Only an ADT on site (off-road, not a road truck): today's tier.
    {"id": "onsite-export-under-with", "qty": 30, "threshold": 50, "tier": EXPORT_TIER, "site": [SITE_ADT, SITE_TRUCK],
     "expect": {"keys": ["QT-TRUCK-OP"], "modes": ["operated"], "units": [2.0], "note": "By machines on site: Import: dump trucks"}},
    {"id": "onsite-export-under-adt-only", "qty": 30, "threshold": 50, "tier": EXPORT_TIER, "site": [SITE_ADT], "expect": {"keys": None}},
    # An activity with no threshold (every other one): off, whatever is on site.
    {"id": "onsite-no-threshold", "qty": 5, "threshold": None, "tier": STRIP_TIER, "site": [SITE_DOZER], "expect": {"keys": None}},
]


def onsite() -> int:
    from app.features.equipment import on_site

    wrong = []
    for c in ON_SITE_CASES:
        site = [on_site.SiteMachine(m["eq_class_key"], m["eq_mode"], m["name"], on_site.family(m["category"], m["type"])) for m in c["site"]]
        got_plan = on_site.plan(c["qty"], c["threshold"], c["tier"], site)
        got = {
            "keys": None if got_plan is None else [p["eq_class_key"] if p else None for p in got_plan],
            "modes": None if got_plan is None else [p["eq_mode"] if p else None for p in got_plan],
            "units": None if got_plan is None else [p["units"] for p in got_plan if p],
            "note": None if got_plan is None else on_site.note([p["name"] for p in got_plan if p]),
        }
        for k, want in c["expect"].items():
            if got[k] != want:
                wrong.append(f"FAIL  {c['id']}.{k}: {got[k]!r}, expected {want!r}")
    for w in wrong:
        print(w)
    print(f"machines on site: {len(ON_SITE_CASES)} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# One equipment pool per job (D-1115): the api's `equipment/pool.py` and `production._leftover`. Machines by kind,
# operating weight (lb), spread hours and rates; a needed machine pools into a host of its kind, equal or larger,
# suitable (a pipe crew's excavator at most the 36-45 t class, earthwork only when one sub does both) and no dearer
# than on its own. The 45-55 t rates are the release's (day 2,250, week 5,600, 4-week 14,000, mob 3,300).
_EX50 = {"day": 2250.0, "week": 5600.0, "four_week": 14000.0, "owned": 174.5, "gph": 8.02, "mob": 3300.0}
_EX20 = {"day": 950.0, "week": 2800.0, "four_week": 7000.0, "owned": 80.0, "gph": 4.5, "mob": 1100.0}
_D5 = {"day": 1300.0, "week": 4210.0, "four_week": 11000.0, "owned": 110.0, "gph": 5.0, "mob": 1200.0}
_D8 = {"day": 3200.0, "week": 9600.0, "four_week": 26000.0, "owned": 250.0, "gph": 12.0, "mob": 2600.0}
_PIPE_CAP = 90000.0


def _m(uuid, act, kind, weight, hours, rates, need=None, pipe=False, may_pool=True):  # type: ignore[no-untyped-def]
    return {"uuid": uuid, "act": act, "kind": kind, "weight": weight, "hours": hours, "rates": rates,
            "need": need or uuid, "pipe": pipe, "may_pool": may_pool}


_HOST50 = _m("EX-50T", 1, "hydraulic excavator", 106000.0, 210.08, _EX50)
POOL_CASES = [
    # Real bid A's 3 BCY cut: a 20-25 t excavator, 0.06 h, onto the 45-55 t loading the export (same 27 days booked).
    {"id": "pool-small-cut-onto-big", "machines": [_HOST50, _m("EX-20T", 2, "hydraulic excavator", 55000.0, 0.06, _EX20)],
     "expect": {"EX-20T": "EX-50T"}},
    # A pipe crew's 20 t excavator never onto the 45-55 t (over the 36-45 t cap), even when one sub does both.
    {"id": "pool-pipe-over-cap", "machines": [_HOST50, _m("PIPE-20T", 3, "hydraulic excavator", 55000.0, 7.0, _EX20, pipe=True)],
     "with_earthwork": True, "expect": {}},
    # Under the cap: onto the earthwork's 30-36 t when one sub does both; its own machine when not.
    {"id": "pool-pipe-under-cap-one-sub", "machines": [_m("EX-30T", 1, "hydraulic excavator", 75000.0, 40.0, _EX20), _m("PIPE-20T", 3, "hydraulic excavator", 55000.0, 7.0, _EX20, pipe=True)],
     "with_earthwork": True, "expect": {"PIPE-20T": "EX-30T"}},
    {"id": "pool-pipe-two-subs", "machines": [_m("EX-30T", 1, "hydraulic excavator", 75000.0, 40.0, _EX20), _m("PIPE-20T", 3, "hydraulic excavator", 55000.0, 7.0, _EX20, pipe=True)],
     "with_earthwork": False, "expect": {}},
    # The biggest of a kind is planned first: the D5 on the job hosts the D3's 30 h, never the other way round
    # (a smaller host is refused by `fits`, the row after the plan rows).
    {"id": "pool-smaller-onto-larger", "machines": [_m("D3", 1, "crawler dozer", 22000.0, 30.0, _D5), _m("D5", 2, "crawler dozer", 40000.0, 3.0, _D5)],
     "expect": {"D3": "D5"}},
    # Another kind never: a roller is not a dozer.
    {"id": "pool-other-kind", "machines": [_m("D8", 1, "crawler dozer", 80000.0, 100.0, _D8), _m("RL", 2, "single-drum vibratory roller", 20000.0, 3.0, _D5)],
     "expect": {}},
    # Not a pooled kind (a truck's fleet follows its cycle, D-1093): never planned.
    {"id": "pool-truck-not-pooled", "machines": [_m("ADT-1", 1, None, 50000.0, 100.0, _D8), _m("ADT-2", 2, None, 50000.0, 4.0, _D8)],
     "expect": {}},
    # The cost guard: a D5's 30 h onto a D8 booked for exactly 4 weeks costs a week of the D8 (9,600) and its fuel,
    # dearer than the D5's own week, fuel and delivery (4,210 + 1,200 + fuel): its own machine.
    {"id": "pool-cost-guard", "machines": [_m("D8", 1, "crawler dozer", 80000.0, 160.0, _D8), _m("D5", 2, "crawler dozer", 40000.0, 30.0, _D5)],
     "fuel": 3.5, "expect": {}},
    # The same D5 onto a D8 with room in its booking (150 h of 160): pooled.
    {"id": "pool-room-in-booking", "machines": [_m("D8", 1, "crawler dozer", 80000.0, 150.0, _D8), _m("D5", 2, "crawler dozer", 40000.0, 8.0, _D5)],
     "fuel": 3.5, "expect": {"D5": "D8"}},
    # The clearing's shared spread (D-972) is a host only.
    {"id": "pool-clearing-host-only", "machines": [_HOST50, _m("CLR-20T", 4, "hydraulic excavator", 55000.0, 6.0, _EX20, may_pool=False)],
     "expect": {}},
    # The same line twice on one spread is never its own host; two spreads of one class: the one with more hours hosts.
    {"id": "pool-same-class-more-hours", "machines": [_m("A", 1, "crawler dozer", 40000.0, 5.0, _D5, need="DZ-D5"), _m("B", 2, "crawler dozer", 40000.0, 36.0, _D5, need="DZ-D5")],
     "expect": {"A": "B"}},
]
# D-1121: the borrow-or-own weighing each machine with a suitable host carries, by hand. The cost guard: the D8's 160 h
# are 20 days, one 4-week (26,000); with the D5's 30 h, 190 h are 24 days, a 4-week and a week (35,600): extension
# 9,600, fuel 12 x 3.5 x 30 = 1,260, borrow 10,860. The D5's own: 30 h are 4 days, a week (4,210), fuel 5 x 3.5 x 30
# = 525, delivery and pickup 1,200: 5,935, its own machine. Room in the booking: 150 h and 158 h are 19 and 20 days,
# both the 4-week (26,000): extension 0, fuel 12 x 3.5 x 8 = 336; its own a day (1,300), fuel 140, 1,200: 2,640.
POOL_CHOICES = [
    ("pool-cost-guard", "D5", {"host": "D8", "extension": 9600.0, "borrow_fuel": 1260.0, "rental": 4210.0, "own_fuel": 525.0, "mob": 1200.0, "borrowed": False}),
    ("pool-room-in-booking", "D5", {"host": "D8", "extension": 0.0, "borrow_fuel": 336.0, "rental": 1300.0, "own_fuel": 140.0, "mob": 1200.0, "borrowed": True}),
]
# The cheapest days, weeks and 4-weeks covering the hours (8 h days, 5-day weeks, 20-day 4-weeks), on the 45-55 t.
POOL_RENTALS = [(0.0, 0.0), (0.06, 2250.0), (8.0, 2250.0), (8.01, 4500.0), (40.0, 5600.0), (48.0, 7850.0),
                (160.0, 14000.0), (210.08, 24100.0), (210.14, 24100.0)]
# The leftover hour (D-1115 item 3): a pooled pacing machine and the spread's work under an hour at its production.
POOL_LEFTOVERS = [
    {"id": "leftover-3bcy", "qty": 3.0, "prod": 4000.0, "pooled": [0], "expect": True},
    {"id": "leftover-1000bcy", "qty": 1000.0, "prod": 4000.0, "pooled": [0], "expect": False},
    {"id": "leftover-not-pooled", "qty": 3.0, "prod": 4000.0, "pooled": [], "expect": False},
    {"id": "leftover-only-a-truck-pooled", "qty": 3.0, "prod": 4000.0, "pooled": [1], "expect": False},
]


def pooled() -> int:
    from app.features.equipment import pool, production

    wrong = []
    plans = {}
    for c in POOL_CASES:
        ms = [pool.Machine(uuid=m["uuid"], activity_id=m["act"], position=0, need_key=m["need"], kind=m["kind"],
                           weight=m["weight"], hours=m["hours"], pipe=m["pipe"], mode="rental",
                           rates=pool.Rates(**m["rates"]), may_pool=m["may_pool"]) for m in c["machines"]]
        plans[c["id"]] = pool.plan(ms, _PIPE_CAP, c.get("with_earthwork", True), c.get("fuel", 0.0))
        got = plans[c["id"]].host
        if got != c["expect"]:
            wrong.append(f"FAIL  {c['id']}: {got!r}, expected {c['expect']!r}")
    for case, uuid, want_c in POOL_CHOICES:
        ch = plans[case].choice.get(uuid)
        got_c = None if ch is None else {k: getattr(ch, k) for k in want_c}
        if got_c is None or any(abs(got_c[k] - v) > 0.005 if isinstance(v, float) else got_c[k] != v for k, v in want_c.items()):
            wrong.append(f"FAIL  {case}-choice: {got_c!r}, expected {want_c!r}")
    small = pool.Machine(uuid="D3", activity_id=1, position=0, need_key="D3", kind="crawler dozer", weight=22000.0,
                         hours=30.0, pipe=False, mode="rental", rates=pool.Rates(**_D5))
    big = pool.Machine(uuid="D5", activity_id=2, position=0, need_key="D5", kind="crawler dozer", weight=40000.0,
                       hours=3.0, pipe=False, mode="rental", rates=pool.Rates(**_D5))
    if pool.fits(big, small, _PIPE_CAP, True):
        wrong.append("FAIL  pool-fits-smaller-host: a D3 hosts a D5's work")
    for hours, want in POOL_RENTALS:
        got_r = pool.rental(hours, pool.Rates(**{k: _EX50[k] for k in ("day", "week", "four_week")}))
        if got_r is None or abs(got_r - want) > 0.005:
            wrong.append(f"FAIL  pool-rental-{hours}h: {got_r!r}, expected {want!r}")
    tier = SimpleNamespace(machines=[{"paces": True}, {"paces": False}])
    act = SimpleNamespace(hours_per_day=8)
    for c in POOL_LEFTOVERS:
        got_l = production._leftover(act, tier, [(None, c["qty"], None)], {i: None for i in c["pooled"]}, c["prod"])  # type: ignore[arg-type]
        if got_l != c["expect"]:
            wrong.append(f"FAIL  {c['id']}: {got_l!r}, expected {c['expect']!r}")
    for w in wrong:
        print(w)
    n = len(POOL_CASES) + len(POOL_CHOICES) + 1 + len(POOL_RENTALS) + len(POOL_LEFTOVERS)
    print(f"equipment pool: {n} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# Quantities a line of each role is priced at (the starter's ranges: small, mid and large jobs).
HIDDEN_QTYS = (500.0, 10000.0, 250000.0)


async def hidden() -> int:
    """D-759: "Show in suggestions" off changes what is offered, never what prices. Resolves each
    starter role's activity, default production and tier on a workspace made for the check, with
    every activity shown and then hidden, inside one transaction that is rolled back."""
    import uuid as uuid_module

    from sqlalchemy import update

    from app.database import SessionFactory
    from app.features.auth.models import User
    from app.features.equipment import production as ew
    from app.features.equipment.models import EqCompanyActivity
    from app.features.workspace.models import Workspace

    async def resolve(session, ws_id: int, roles: list[str]) -> list[tuple]:
        out = []
        for role in roles:
            act = await ew._activity_for_role(ws_id, session, 0, role)
            if act is None:
                out.append((role, None))
                continue
            tiers = await ew._tiers(session, act.id)
            for q in HIDDEN_QTYS:
                prod = await ew._default_production(session, act.id, q)
                tier = ew.tier_for(tiers, prod) if prod is not None else None
                out.append((role, act.name, q, prod, ew.tier_label(tier) if tier else None))
        return out

    async with SessionFactory() as session:
        try:
            stamp = uuid_module.uuid4().hex[:10]
            user = User(email=f"qt.hidden.{stamp}@bench.invalid", password_hash="!", full_name="quantity table")
            session.add(user)
            await session.flush()
            ws = Workspace(name="quantity table (rolled back)", slug=f"qt-hidden-{stamp}", owner_id=user.id)
            session.add(ws)
            await session.flush()
            ws_id = ws.id
            await ew.adopt_starter(ws_id, session)
            st = await ew.starter(session)
            roles = sorted({m["earthwork_role"] for m in (st["ew_line_map"] if st else [])})
            shown = await resolve(session, ws_id, roles)
            await session.execute(
                update(EqCompanyActivity).where(EqCompanyActivity.workspace_id == ws_id).values(in_suggestions=False)
            )
            await session.flush()
            session.expire_all()
            hid = await resolve(session, ws_id, roles)
        finally:
            await session.rollback()
    mapped = sum(1 for r in shown if r[1] is not None and r[2] == HIDDEN_QTYS[0])
    wrong = [f"FAIL  hidden {a[0]}: shown {a[1:]}, hidden {b[1:]}" for a, b in zip(shown, hid, strict=True) if a != b]
    if mapped == 0:
        wrong.append("FAIL  hidden: no starter role mapped to an activity")
    for w in wrong:
        print(w)
    print(f"hidden activities: {len(roles)} roles ({mapped} mapped) at {len(HIDDEN_QTYS)} quantities, {'priced the same' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


async def parents() -> int:
    """D-764 B0: a line Calculate turns into a parent gives up its automatic components and its
    untouched spread; a person's own component stays on it. Two rows on the throwaway project "zz
    MyEq project" inside one transaction that is rolled back: a parent with an automatic and an edited
    component, and the release that Calculate runs."""
    from sqlalchemy import select

    from app.database import SessionFactory
    from app.features.drawing.models import DrawingSheet
    from app.features.equipment import production as ew
    from app.features.estimate.models import EstimateItemSpread, TakeoffCostComponent
    from app.features.project.models import Project
    from app.features.takeoff.models import TakeoffItem, TakeoffItemType

    wrong: list[str] = []
    async with SessionFactory() as session:
        try:
            project = await session.scalar(select(Project).where(Project.name == "zz MyEq project"))
            sheet = await session.scalar(select(DrawingSheet).where(DrawingSheet.project_id == project.id)) if project else None
            if project is None or sheet is None:
                print("FAIL  parents: the throwaway project zz MyEq project (or its sheet) is missing")
                return 1
            item = dict(workspace_id=project.workspace_id, project_id=project.id, sheet_id=sheet.id, created_by_id=project.created_by_id, type=TakeoffItemType.CY, unit="CY")
            parent = TakeoffItem(name="qt parent", **item)
            session.add(parent)
            await session.flush()
            child = TakeoffItem(name="qt sub-line", parent_item_id=parent.id, **item)
            session.add(child)
            comp = dict(workspace_id=project.workspace_id, project_id=project.id, takeoff_item_id=parent.id, pricing_mode="lump", created_by_id=project.created_by_id)
            session.add(TakeoffCostComponent(kind="equipment", name="qt tier machine", eq_auto=True, position=0, **comp))
            session.add(TakeoffCostComponent(kind="labor", name="qt edited crew", eq_auto=False, position=1, **comp))
            session.add(EstimateItemSpread(workspace_id=project.workspace_id, project_id=project.id, takeoff_item_id=parent.id, user_edited=False))
            await session.flush()
            gone = await ew.release_parents(project.workspace_id, session, project.id, [parent.id])
            left = [c.name for c in await session.scalars(select(TakeoffCostComponent).where(TakeoffCostComponent.takeoff_item_id == parent.id))]
            spread = await session.scalar(select(EstimateItemSpread).where(EstimateItemSpread.takeoff_item_id == parent.id))
            if gone != 1 or "qt tier machine" in left:
                wrong.append(f"FAIL  parents-automatic: {gone} removed, left {left}; expected the tier machine removed")
            if spread is not None:
                wrong.append("FAIL  parents-automatic: the untouched spread stayed on the parent")
            if left != ["qt edited crew"]:
                wrong.append(f"FAIL  parents-edited: left {left}; expected the edited crew kept, shown not counted")
        finally:
            await session.rollback()
    for w in wrong:
        print(w)
    print(f"parents: 2 rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


async def rebuild() -> int:
    """D-1110, D-1114: one Calculate settles the bid. The rebuild a choice applied in the results panel writes (the
    grading's lines alone, D-899) deletes only the lines the grading built (D-1114: each line carries its builder).
    For every choice that rebuilds (each method, both liner materials, proof roll, undercut), a Calculate's full line
    set, then the rebuild to another choice, must equal a full Calculate of that choice line for line. The lines
    other builders wrote (the construction layout, a tree removal Count's tree and stump, a section's clearing, a
    utility run) and a line no builder tagged must stay live. Before D-1110 the rebuild retired the layout and the
    trees ($1,514.66 on Real bid B with site soil); before D-1114 an allow-list kept the roles it named and retired an
    untagged line. On the throwaway "zz MyEq project", rolled back."""
    from sqlalchemy import select

    from app.database import SessionFactory
    from app.features.drawing.models import DrawingSheet
    from app.features.earthwork import lines as earthwork_lines
    from app.features.earthwork.schemas import LineWrite
    from app.features.project.models import Project
    from app.features.takeoff.models import TakeoffItem

    def line(region: str, role: str, name: str, qty: float, unit: str, **more: object) -> LineWrite:
        return LineWrite(region_id=region, role=role, name=name, quantity=qty, unit=unit, **more)

    def grade(*rows: tuple[str, ...] | tuple[str, str, float, str, str]) -> list[LineWrite]:
        return [line("qt:grade", r[0], r[1], r[2], r[3], variant=r[4] if len(r) > 4 else None, builder="grading") for r in rows]

    excavator = (("cut", "Cut", 1200.0, "BCY"), ("fill", "Fill", 800.0, "CCY"), ("cut_export", "Cut to export", 400.0, "BCY"))
    choices = {
        "method-excavator": grade(*excavator),
        "method-dozer-push": grade(("cut_push", "Cut, dozer push", 1200.0, "BCY"), ("fill_push", "Fill, dozer push", 800.0, "CCY"), ("cut_export", "Cut to export", 400.0, "BCY")),
        "method-scraper": grade(("cut_scraper", "Cut, scraper", 1200.0, "BCY"), ("fill_scraper", "Fill, scraper", 800.0, "CCY"), ("cut_export", "Cut to export", 400.0, "BCY")),
        "liner-site": grade(*excavator, ("replacement_fill", "Clay liner, site soil", 1019.0, "CCY", "liner:site"), ("liner_testing", "Liner testing", 1.0, "LS")),
        "liner-import": grade(*excavator, ("replacement_fill", "Clay liner, imported", 1019.0, "CCY", "liner:import"), ("soil_import", "Import clay", 1100.0, "LCY"), ("liner_testing", "Liner testing", 1.0, "LS")),
        "proof-roll": grade(*excavator, ("proof_roll", "Proof roll", 2.0, "ACRE")),
        "undercut": grade(*excavator, ("undercut_haul", "Undercut, haul off", 90.0, "BCY"), ("undercut_replace", "Undercut, replace", 90.0, "CCY")),
    }
    others = [
        line("layout:site", "layout_staking", "Construction layout, own crew: mass grading", 2.4, "HR", variant="own_crew", builder="layout"),
        line("layout:utilities", "layout_staking", "Construction layout, own crew: 50 LF of pipe", 0.4, "HR", variant="own_crew", builder="layout"),
        line("qt:trees", "tree_removal", "Tree removal, 12 in", 3.0, "EA", variant="count", size_in=12.0, builder="section"),
        line("qt:trees", "stump_removal", "Stump removal, 12 in", 3.0, "EA", variant="count", size_in=12.0, builder="section"),
        line("qt:clear", "clearing_haul", "Clearing debris, haul off", 40.0, "LCY", variant="clearing", builder="clearing"),
        line("util:storm", "utility_pipe", '24" RCP Wall B, 0-6 ft deep', 50.0, "LF", variant="rcp_c76_wall_b:24|1|0-6 ft", utility="storm", folder="utilities", run_lf=50.0, builder="utilities"),
        # A water main: D-1110's keep list left pressure and fused pipe off, so a rebuild retired it.
        line("util:water", "utility_pipe_pressure", '8" DI PC 350, 4 ft cover', 120.0, "LF", variant="di_c151_pc350:8|1|0-6 ft", utility="water", folder="utilities", run_lf=120.0, builder="utilities"),
        # A line no builder tagged (a line written before D-1114, here a site feature's silt fence): not the grading's.
        line("qt:other", "line_silt_fence", "Silt fence, no builder tagged", 300.0, "LF"),
    ]
    wrong: list[str] = []
    rows = 0
    async with SessionFactory() as session:
        try:
            project = await session.scalar(select(Project).where(Project.name == "zz MyEq project"))
            sheet = await session.scalar(select(DrawingSheet).where(DrawingSheet.project_id == project.id)) if project else None
            if project is None or sheet is None:
                print("FAIL  rebuild: the throwaway project zz MyEq project (or its sheet) is missing")
                return 1
            pid, sid, wid = project.id, sheet.id, project.workspace_id

            async def live() -> set[tuple[str | None, str | None, str, float]]:
                found = await session.scalars(
                    select(TakeoffItem).where(TakeoffItem.project_id == pid, TakeoffItem.sheet_id == sid, TakeoffItem.earthwork_role.is_not(None), TakeoffItem.earthwork_retired.is_(False))
                )
                return {(r.earthwork_role, r.earthwork_variant, r.name, round(float(r.calculated_quantity or 0), 4)) for r in found}

            uid = project.created_by_id

            async def calculate(lines: list[LineWrite], keep: bool = False) -> None:
                await earthwork_lines.write_lines(wid, session, project=project, sheet_id=sid, layer_id=None, user_id=uid, lines=lines, keep_utilities=keep)
                await session.flush()

            async def undo(nested) -> None:  # type: ignore[no-untyped-def]
                await nested.rollback()
                await session.refresh(project)

            # Each choice's full Calculate, once, in a savepoint rolled back.
            full: dict[str, set[tuple[str | None, str | None, str, float]]] = {}
            for name, grading in choices.items():
                nested = await session.begin_nested()
                await calculate([*grading, *others])
                full[name] = await live()
                await undo(nested)
                if len(full[name]) != len(grading) + len(others):
                    wrong.append(f"FAIL  rebuild-calculate-{name}: {len(full[name])} lines written, expected {len(grading) + len(others)}")
            # The base choice's Calculate, then the rebuild to each other choice and back, one after another (a write
            # here is about 30 s): each rebuild equals the full Calculate of the choice it rebuilt to.
            base = next(iter(choices))
            nested = await session.begin_nested()
            await calculate([*choices[base], *others])
            for other in list(choices)[1:]:
                for end in (other, base):
                    await calculate(choices[end], keep=True)
                    rebuilt = await live()
                    rows += 1
                    if rebuilt != full[end]:
                        wrong.append(f"FAIL  rebuild-to-{end} (via {other}): lost {sorted(map(str, full[end] - rebuilt))}, kept {sorted(map(str, rebuilt - full[end]))}")
            await undo(nested)
        finally:
            await session.rollback()
    for w in wrong:
        print(w)
    print(f"rebuild: {len(choices)} choices, {rows} rebuilds against a full Calculate, {len(others)} other lines, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# D-1091: order-size tiers on the defaults, by hand. RCP 24 in at its bulk base $41.70: 120 LF Small x1.20 = 50.04;
# 300 LF Standard x1.10 = 45.87; 800 LF Bulk 41.70. #57 stone $37.12: 6 t Small, one load short of the 10 t least
# load, x1.10 x 10 / 6 = 68.05; 30 t, two loads, the last 8 t billed at 10, x1.10 x 32 / 30 = 43.55. Concrete
# $163.46: 13 CY Small, two trucks, the last 3 CY short of 6, x1.10 + 3 x $40 / 13 = 189.04; 25 CY Standard x1.05 =
# 171.63. The compactor: a plate under 24 in, a trench roller from 24 in. Types: RCP rigid, PVC plastic, #57
# aggregate, cast-in-place concrete; a clay liner none.
ORDER_TIERS = [
    ("pipe:rcp_c76_wall_b:24", 41.70, 120, 50.04, "Small"),
    ("pipe:rcp_c76_wall_b:24", 41.70, 300, 45.87, "Standard"),
    ("pipe:rcp_c76_wall_b:24", 41.70, 800, 41.70, "Bulk"),
    ("stone:_57_stone", 37.12, 6, 68.05, "Small"),
    ("stone:_57_stone", 37.12, 30, 43.55, "Small"),
    ("cip:concrete", 163.46, 13, 189.04, "Small"),
    ("cip:concrete", 163.46, 25, 171.63, "Standard"),
]
ORDER_TYPES = {
    "pipe:rcp_c76_wall_b:24": "pipe_rigid",
    "pipe:pvc_d3034_sdr26:8": "pipe_plastic",
    "stone:_57_stone": "aggregate",
    "cip:concrete": "concrete",
    "fill:clay": None,
}


def _raised(make, cause: BaseException | None = None) -> BaseException:  # type: ignore[no-untyped-def]
    """An error as a library raises it: with its cause chained, as `raise ... from` leaves it."""
    try:
        if cause is None:
            raise make()
        try:
            raise cause
        except BaseException as inner:
            raise make() from inner
    except BaseException as exc:
        return exc


def _dns_error() -> BaseException:
    """What C16 hit on 2026-11-13: botocore's endpoint error over a DNS failure."""
    import socket

    from botocore.exceptions import EndpointConnectionError

    return _raised(lambda: EndpointConnectionError(endpoint_url="https://bench-bucket.s3.us-east-2.amazonaws.com/takeoff/x"), socket.gaierror(-2, "Name or service not known"))


def prepare() -> int:
    """D-1255: sheet preparation tries a passing network or storage error again after 30 s, 2 min
    and 5 min, and fails a real one at once. Rows: the classifier over each kind of error, while
    fetching the drawing and while storing the page; then one page through the real
    `prepare_sheet` task, its first store failing on a DNS error, back to "Preparing", then
    prepared. That page is a one-page drawing made for the row on the throwaway project "zz MyEq
    project", removed afterwards with its objects in storage."""
    from collections.abc import Callable
    from typing import Any

    from botocore.exceptions import ClientError, ReadTimeoutError
    from celery.exceptions import Retry, SoftTimeLimitExceeded
    import pymupdf
    from sqlalchemy import select

    from app.core import storage
    from app.database import SyncSessionFactory
    from app.features.drawing.models import DrawingFile, DrawingSheet, RenderStatus
    from app.features.project.models import Project
    from app.features.workspace.models import Workspace
    from app.worker.tasks import prepare as prep

    def s3(code: str, status: int) -> BaseException:
        return _raised(lambda: ClientError({"Error": {"Code": code, "Message": code}, "ResponseMetadata": {"HTTPStatusCode": status}}, "PutObject"))

    def unreadable() -> BaseException:
        try:
            pymupdf.open(stream=b"this is not a drawing", filetype="pdf")
        except Exception as exc:
            return exc
        raise AssertionError("pymupdf opened a non-PDF")

    wrong: list[str] = []
    # (row, error, retries so far, while fetching the drawing, expected wait or None: fail now)
    rows = [
        ("DNS failure, first try", _dns_error(), 0, False, 30),
        ("DNS failure, second try", _dns_error(), 1, False, 120),
        ("DNS failure, third try", _dns_error(), 2, False, 300),
        ("DNS failure, out of tries", _dns_error(), 3, False, None),
        ("DNS failure fetching the drawing", _dns_error(), 0, True, 30),
        ("read timeout", _raised(lambda: ReadTimeoutError(endpoint_url="https://bench-bucket/x")), 0, False, 30),
        ("connection reset", _raised(lambda: ConnectionResetError(104, "Connection reset by peer")), 1, False, 120),
        ("S3 503 ServiceUnavailable", s3("ServiceUnavailable", 503), 0, False, 30),
        ("S3 503 SlowDown", s3("SlowDown", 503), 0, False, 30),
        ("S3 500 InternalError", s3("InternalError", 500), 2, False, 300),
        ("S3 403 AccessDenied", s3("AccessDenied", 403), 0, False, None),
        ("S3 403 fetching the drawing", s3("AccessDenied", 403), 0, True, None),
        ("unreadable PDF", unreadable(), 0, True, None),
        ("the page's time limit", _raised(SoftTimeLimitExceeded), 0, False, None),
        ("not in storage yet, fetching", s3("NoSuchKey", 404), 0, True, 30),
        ("not in storage, storing the page", s3("NoSuchKey", 404), 0, False, None),
        ("source still being fetched elsewhere", _raised(lambda: prep.SourceBusyError("busy")), 1, True, 120),
    ]
    for name, exc, retries, fetching, expected in rows:
        got = prep.retry_after(exc, retries, fetching=fetching)
        if got != expected:
            wrong.append(f"FAIL  prepare-retry {name}: {got}, expected {expected}")

    # D-1263: a timeout is tried once more with twice the time; nothing else is, and a run that had twice the time is not.
    wrapped = RuntimeError("Director error: <class 'celery.exceptions.SoftTimeLimitExceeded'>: SoftTimeLimitExceeded()")
    slower = [
        ("the time limit, first run", _raised(SoftTimeLimitExceeded), False, True),
        ("the time limit inside MuPDF, first run", wrapped, False, True),
        ("the time limit, the run with twice the time", _raised(SoftTimeLimitExceeded), True, False),
        ("DNS failure", _dns_error(), False, False),
        ("S3 403 AccessDenied", s3("AccessDenied", 403), False, False),
        ("unreadable PDF", unreadable(), False, False),
    ]
    for name, exc, slow, expected_again in slower:
        got_again = prep.again_slower(exc, slow)
        if got_again != expected_again:
            wrong.append(f"FAIL  prepare-timeout {name}: {got_again}, expected {expected_again}")
    if prep.SLOW_LIMITS != (3000, 3600):
        wrong.append(f"FAIL  prepare-timeout twice the limits: {prep.SLOW_LIMITS}, expected (3000, 3600)")

    # Pages through the real task, each a one-page drawing on zz MyEq project, removed afterwards. Each row names
    # what fails on which try (1-based): the page's making (`make`), its store (`put`) or its file's fetch (`fetch`).
    real_put, real_after, real_one = storage.put_bytes, prep.retry_after, prep._prepare_one
    real_make, real_kept = prep._make_page, prep._kept_source

    with SyncSessionFactory() as session:
        project = session.scalar(select(Project).where(Project.name == "zz MyEq project"))
        if project is None:
            print("FAIL  prepare: the throwaway project zz MyEq project is missing")
            return 1
        ws_uuid = session.scalar(select(Workspace.uuid).where(Workspace.id == project.workspace_id))
        document = pymupdf.open()
        document.new_page(width=1728, height=1152)
        pdf = document.tobytes()

        def page_through(faults: dict[str, dict[int, Callable[[], BaseException]]], by_id: bool = False) -> tuple[Any, ...]:
            """One page through `prepare_sheet`, the faults injected by try; returns (tries, the waits D-1255
            gave, status before each try, each try's slow, the retries sent as (slow, soft, hard, countdown),
            the task's result, the sheet's status, its error)."""
            tries: list[int] = [0]
            waits: list[int | None] = []
            between: list[str] = []
            slows: list[bool] = []
            sent: list[tuple[Any, ...]] = []

            def fault(step: str) -> None:
                make = faults.get(step, {}).get(tries[0])
                if make is not None:
                    raise make()

            def flaky_put(key: str, body: bytes, content_type: str) -> None:
                fault("put")
                real_put(key, body, content_type)

            def flaky_make(document: Any, index: int) -> Any:
                fault("make")
                return real_make(document, index)

            def flaky_kept(*args: Any) -> str:
                fault("fetch")
                return real_kept(*args)

            def recording(exc: BaseException, retries: int, *, fetching: bool = False) -> int | None:
                wait = real_after(exc, retries, fetching=fetching)
                waits.append(wait)
                return wait

            def watched(task, sheet_id: int, first: bool = False, slow: bool = False) -> str:  # type: ignore[no-untyped-def]
                tries[0] += 1
                slows.append(slow)
                with SyncSessionFactory() as look:
                    between.append(look.scalar(select(DrawingSheet.render_status).where(DrawingSheet.id == sheet_id)).value)
                try:
                    return real_one(task, sheet_id, first, slow)
                except Retry as retry:
                    sent.append((retry.sig.kwargs.get("slow", False), retry.sig.options.get("soft_time_limit"), retry.sig.options.get("time_limit"), retry.sig.options.get("countdown")))
                    raise

            drawing = DrawingFile(workspace_id=project.workspace_id, project_id=project.id, created_by_id=project.created_by_id, display_name="qt prepare retry", page_count=1, content_type="application/pdf", byte_size=len(pdf))
            session.add(drawing)
            session.flush()
            source_key = storage.build_key("takeoff", ws_uuid, project.uuid, "source", f"{drawing.uuid}.pdf")
            drawing.storage_key = source_key
            # tile_version 0: a first preparation, so nothing of an earlier version is queued for clearing.
            sheet = DrawingSheet(workspace_id=project.workspace_id, project_id=project.id, file_id=drawing.id, page_number=1, sheet_name="qt prepare retry", render_status=RenderStatus.PENDING, tile_version=0)
            session.add(sheet)
            session.commit()
            sheet_id, sheet_uuid, file_uuid, project_uuid = sheet.id, sheet.uuid, drawing.uuid, project.uuid
            # The task's own log lines on the injected errors are expected; the rows say what happened.
            prep.logger.disabled = True
            try:
                real_put(source_key, pdf, "application/pdf")
                storage.put_bytes, prep.retry_after, prep._prepare_one = flaky_put, recording, watched
                prep._make_page, prep._kept_source = flaky_make, flaky_kept
                try:
                    # D-1270: the page by its uuid; an old integer id is still accepted for one release.
                    named: Any = sheet_id if by_id else str(sheet_uuid)
                    result = prep.prepare_sheet.apply(args=[named])
                    # Run eagerly, Celery tries a retried task again at once (the wait is the worker's);
                    # if it hands the retry back instead, it is run here.
                    if result.state == "RETRY":
                        result = prep.prepare_sheet.apply(args=[named], retries=1)
                finally:
                    storage.put_bytes, prep.retry_after, prep._prepare_one = real_put, real_after, real_one
                    prep._make_page, prep._kept_source = real_make, real_kept
                session.expire_all()
                done = session.get(DrawingSheet, sheet_id)
                return (tries[0], waits, between, slows, sent, result.result, done.render_status.value, done.render_error)
            finally:
                prep.logger.disabled = False
                for row in (session.get(DrawingSheet, sheet_id), session.get(DrawingFile, drawing.id)):
                    if row is not None:
                        session.delete(row)
                        session.flush()
                session.commit()
                for key in (source_key, prep.sheet_source_key(ws_uuid, project_uuid, file_uuid, 1)):
                    storage.delete_object(key)
                storage.delete_prefix(storage.build_key("takeoff", ws_uuid, project_uuid, str(sheet_uuid)) + "/", workspace_uuid=ws_uuid, project_uuid=project_uuid)
                prep._source_path(SimpleNamespace(uuid=file_uuid)).unlink(missing_ok=True)

        timeout = lambda: SoftTimeLimitExceeded()  # noqa: E731
        twice = (True, 3000, 3600, 10)
        pages = [
            # D-1255: the first store fails on DNS, the retry 30 s on prepares it.
            # Its retry carries the configured limits (1500 s soft, 1800 s hard), as every message does.
            ("one DNS failure then success", {"put": {1: _dns_error}}, (2, [30], ["pending", "pending"], [False, False], [(False, 1500, 1800, 30)], "ready", "ready", None)),
            # D-1263: the page's making stops at the time limit; the retry, with twice the limits, prepares it.
            ("a timeout then prepared with twice the time", {"make": {1: timeout}}, (2, [], ["pending", "pending"], [False, True], [twice], "ready", "ready", None)),
            # The second stop is not retried: the back-off is asked and says fail (None).
            ("a timeout twice: failed", {"make": {1: timeout, 2: timeout}}, (2, [None], ["pending", "pending"], [False, True], [twice], "failed", "failed", prep.TOO_LONG)),
            ("a timeout fetching the drawing then prepared", {"fetch": {1: timeout}}, (2, [], ["pending", "pending"], [False, True], [twice], "ready", "ready", None)),
            # A real error fails at once: no timeout retry, no wait.
            ("a refusal storing the page: failed at once", {"put": {1: lambda: s3("AccessDenied", 403)}}, (1, [None], ["pending"], [False], [], "failed", "failed", prep.NOT_PREPARED)),
            # The back-off is the timeout's apart: a DNS failure on the run with twice the time still waits 30 s, and its
            # retry keeps `slow` and twice the limits.
            ("a timeout, then DNS on the run with twice the time", {"make": {1: timeout}, "put": {2: _dns_error}}, (3, [30], ["pending", "pending", "pending"], [False, True, True], [twice, (True, 3000, 3600, 30)], "ready", "ready", None)),
        ]
        # D-1270: the old integer id still prepares the page (with a deprecation warning, checked below).
        pages.append(("one DNS failure then success, named by its old integer id", {"put": {1: _dns_error}}, (2, [30], ["pending", "pending"], [False, False], [(False, 1500, 1800, 30)], "ready", "ready", None)))
        for name, faults, expected_page in pages:
            got_page = page_through(faults, by_id=name.endswith("integer id"))
            if got_page != expected_page:
                wrong.append(f"FAIL  prepare-retry {name}: {got_page}, expected {expected_page} (tries, waits, status before each try, slow each try, retries sent, task, sheet, error)")
    if not prep.TOO_LONG.startswith(prep.NOT_PREPARED):
        wrong.append(f"FAIL  prepare-timeout the message: {prep.TOO_LONG!r} does not begin {prep.NOT_PREPARED!r}")
    # D-1270: the founder's words, exactly.
    if prep.TOO_LONG != "Couldn't prepare this page. Try again, or split the PDF.":
        wrong.append(f"FAIL  prepare-timeout the message: {prep.TOO_LONG!r}")
    killed_rows, killed_wrong = prepare_killed(pdf)
    wrong += killed_wrong
    for w in wrong:
        print(w)
    total = len(rows) + len(slower) + 1 + len(pages) + 2 + killed_rows
    print(f"prepare retry: {total} rows ({len(rows)} errors classified for the back-off, {len(slower)} for the timeout's retry, its limits, {len(pages)} pages through the real task, the message twice, {killed_rows} for a kill at the hard limit, D-1270), {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


def prepare_killed(pdf: bytes) -> tuple[int, list[str]]:
    """D-1270: a page, or Choose pages' thumbnails, killed at the hard limit, which no code in the run can catch.
    Rows: the hook (`on_failure` in the worker's main process) sends its note only for `TimeLimitExceeded`; a page
    killed once is back to "Preparing" and sent again in 130 s with twice the limits, its job row noting the kill;
    the sweep's `prepare_drawing_file` sends that page with twice the limits and the others as a Load; killed with
    twice the time it fails with the message, its row poisoned; a row still running past its run's hard limit and
    the lease counts as killed; `prepare_sheet`'s page by uuid, an old integer id with a warning; Choose pages'
    thumbnails killed once ("slow", again with twice the limits) and twice ("too_long", failed with the message), and
    stopped at the soft limit inside a page, once and again. On zz MyEq project, removed afterwards; nothing is sent
    to a worker (each send is recorded instead)."""
    import logging
    from datetime import UTC, datetime, timedelta
    from typing import Any

    from celery.exceptions import SoftTimeLimitExceeded, TimeLimitExceeded
    from sqlalchemy import delete, select

    from app.core import storage
    from app.database import SyncSessionFactory
    from app.features.drawing.models import DrawingFile, DrawingSheet, RenderJobState, RenderStatus, SheetRenderJob
    from app.features.project.models import PAGES_SLOW, PAGES_TOO_LONG, Project, ProjectFile, ProjectFilePage, pages_shown
    from app.features.workspace.models import Workspace
    from app.worker.tasks import prepare as prep

    wrong: list[str] = []
    count = [0]

    def check(name: str, got: Any, want: Any) -> None:
        count[0] += 1
        if got != want:
            wrong.append(f"FAIL  prepare-kill {name}: {got!r}, expected {want!r}")

    sent: list[tuple[str, Any, Any, dict[str, Any]]] = []

    def recorder(kind: str):  # type: ignore[no-untyped-def]
        def record(args: Any = (), kwargs: Any = None, **options: Any) -> None:
            kept = {k: v for k, v in options.items() if k in ("countdown", "soft_time_limit", "time_limit", "priority")}
            sent.append((kind, tuple(args), dict(kwargs or {}), kept))

        return record

    tasks = {"note": prep.prepare_killed, "pages note": prep.file_pages_killed, "page": prep.prepare_sheet, "pages": prep.prepare_file_pages}
    for kind, task in tasks.items():
        task.apply_async = recorder(kind)
    real_webp = prep._webp
    try:
        # 1. The hook, as Celery calls it in the main process: a hard kill only.
        prep.prepare_sheet.on_failure(TimeLimitExceeded(1800.0), "qt", ("u-1", None), {}, None)
        check("the hook on a kill", sent, [("note", ("u-1", False, None), {}, {})])
        sent.clear()
        # D-1536: a Load head sends its next page as it starts, so the note carries the rest only.
        prep.prepare_sheet.on_failure(TimeLimitExceeded(3600.0), "qt", ("u-2", ["u-3", "u-6"]), {"slow": True}, None)
        check("the hook on a kill with twice the time, a Load head's pages not yet sent carried", sent, [("note", ("u-2", True, ["u-6"]), {}, {})])
        sent.clear()
        prep.prepare_sheet.on_failure(SoftTimeLimitExceeded(), "qt", ("u-4", None), {}, None)
        prep.prepare_sheet.on_failure(RuntimeError("an error"), "qt", ("u-5", None), {}, None)
        check("the hook on a soft stop or an error: no note", sent, [])
        prep.prepare_file_pages.on_failure(TimeLimitExceeded(1800.0), "qt", ("f-1", "w-1"), {"slow": True}, None)
        check("the thumbnails' hook on a kill", sent, [("pages note", ("f-1", "w-1", True), {}, {})])
        sent.clear()

        twice = {"countdown": 130, "soft_time_limit": 3000, "time_limit": 3600}
        with SyncSessionFactory() as session:
            project = session.scalar(select(Project).where(Project.name == "zz MyEq project"))
            if project is None:
                return count[0], ["FAIL  prepare-kill: the throwaway project zz MyEq project is missing"]
            ws_uuid = session.scalar(select(Workspace.uuid).where(Workspace.id == project.workspace_id))
            drawing = DrawingFile(workspace_id=project.workspace_id, project_id=project.id, created_by_id=project.created_by_id, display_name="qt prepare kill", page_count=6, content_type="application/pdf", byte_size=len(pdf))
            session.add(drawing)
            session.flush()
            made = {}
            for n, name in enumerate("ABCDEF", start=1):
                # A is being prepared, B waits; C to F are ready until a row of theirs is made to run.
                status = {"A": RenderStatus.RENDERING, "B": RenderStatus.PENDING}.get(name, RenderStatus.READY)
                made[name] = DrawingSheet(workspace_id=project.workspace_id, project_id=project.id, file_id=drawing.id, page_number=n, sheet_name=f"qt prepare kill {name}", render_status=status, tile_version=0)
                session.add(made[name])
            session.commit()
            ids = {name: (sheet.id, str(sheet.uuid)) for name, sheet in made.items()}
            file_uuid = str(drawing.uuid)
            pkey = storage.build_key("takeoff", ws_uuid, project.uuid, "qt", f"pages-kill-{file_uuid}.pdf")
            pfile = ProjectFile(workspace_id=project.workspace_id, project_id=project.id, file_name="qt pages kill.pdf", storage_key=pkey, content_type="application/pdf", byte_size=len(pdf), part_size=len(pdf), uploaded_at=datetime.now(UTC), pages_status="preparing", pages_touched_at=datetime.now(UTC))
            session.add(pfile)
            session.commit()
            pfile_id, pfile_uuid, project_uuid = pfile.id, str(pfile.uuid), project.uuid
        try:

            def job(name: str) -> tuple[Any, ...]:
                with SyncSessionFactory() as look:
                    row = look.scalar(select(SheetRenderJob).where(SheetRenderJob.sheet_id == ids[name][0]).order_by(SheetRenderJob.id.desc()).limit(1))
                    sheet = look.get(DrawingSheet, ids[name][0])
                    return (sheet.render_status.value, sheet.render_error, row.state.value if row else None, row.attempts if row else None)

            def running(name: str, seconds: int, attempts: int) -> None:
                with SyncSessionFactory() as write:
                    sheet = write.get(DrawingSheet, ids[name][0])
                    sheet.render_status = RenderStatus.RENDERING
                    row = prep._job(write, sheet)
                    row.state, row.started_at, row.attempts = RenderJobState.RUNNING, datetime.now(UTC) - timedelta(seconds=seconds), attempts
                    write.commit()

            # 2. Page A, killed once at the hard limit without twice the time.
            running("A", 1801, 0)
            check("killed once: the note's answer", prep._killed(ids["A"][1], False), "again")
            check("killed once: back to Preparing, the row noting the kill", job("A"), ("pending", None, "queued", 1))
            check("killed once: sent again in 130 s with twice the limits", sent, [("page", (ids["A"][1], None), {"slow": True}, twice)])
            sent.clear()
            # 3. The sweep's send (and Retry's): A with twice the limits, B (never killed) as a Load.
            check("the sweep's prepare_drawing_file: pages sent", prep.prepare_drawing_file(file_uuid, str(ws_uuid)), 2)
            want = [("page", (ids["B"][1], []), {}, {"priority": prep.FIRST_PRIORITY}), ("page", (ids["A"][1], None), {"slow": True}, twice)]
            check("the sweep's prepare_drawing_file: B as a Load, A with twice the limits", sent, want)
            sent.clear()
            # 4. A killed again, with twice the time: failed with the message.
            running("A", 3601, 1)
            check("killed with twice the time: the note's answer", prep._killed(ids["A"][1], True), "failed")
            check("killed with twice the time: failed with the message, the row poisoned", job("A"), ("failed", prep.TOO_LONG, "poisoned", 2))
            check("killed with twice the time: nothing sent", sent, [])
            # 5. Dead runs the sweep notes itself (the note lost): past the run's hard limit and the lease.
            running("C", 1800 + 120 + 5, 0)
            running("D", 1000, 0)
            running("E", 2000, 1)
            running("F", 3600 + 120 + 5, 1)
            ours = {uuid: name for name, (_, uuid) in ids.items()}
            dead = sorted((ours[u], slow) for u, slow in prep._dead_runs(datetime.now(UTC)) if u in ours)
            check("dead runs: C past 1800 + 120 s, F with twice the time past 3600 + 120 s; D and E in time", dead, [("C", False), ("F", True)])
            with SyncSessionFactory() as write:
                # Out of the real sweep's sight at once.
                write.execute(delete(SheetRenderJob).where(SheetRenderJob.sheet_id.in_([ids[n][0] for n in "CDEF"])))
                write.commit()
            # 6. The page by its uuid; an old integer id with a warning.
            heard: list[str] = []

            class Heard(logging.Handler):
                def emit(self, record: logging.LogRecord) -> None:
                    heard.append(record.getMessage())

            handler = Heard()
            prep.logger.addHandler(handler)
            try:
                with SyncSessionFactory() as look:
                    check("prepare_sheet by uuid", prep._sheet_id(look, ids["B"][1]), ids["B"][0])
                    check("prepare_sheet by uuid: no warning", heard, [])
                    check("prepare_sheet by an old integer id", prep._sheet_id(look, ids["B"][0]), ids["B"][0])
                    told = [h.split(";")[-1].strip() for h in heard]
                    check("prepare_sheet by an old integer id: the deprecation warning", told, ["send its uuid (D-1270, accepted until the next release)"])
                    check("prepare_sheet by something else", prep._sheet_id(look, "not a sheet"), None)
            finally:
                prep.logger.removeHandler(handler)

            # 7. Choose pages' thumbnails killed: once "slow" and again with twice the limits; twice "too_long".
            def pages_status() -> str | None:
                with SyncSessionFactory() as look:
                    return look.get(ProjectFile, pfile_id).pages_status

            check("thumbnails killed once: the note's answer", prep.file_pages_killed(pfile_uuid, str(ws_uuid), False), "again")
            check("thumbnails killed once: slow, shown as preparing", (pages_status(), pages_shown(pages_status())), (PAGES_SLOW, ("preparing", None)))
            want_pages = [("pages", (pfile_uuid, str(ws_uuid)), {"slow": True}, {"countdown": 10, "soft_time_limit": 3000, "time_limit": 3600})]
            check("thumbnails killed once: sent again with twice the limits", sent, want_pages)
            sent.clear()
            check("thumbnails killed twice: the note's answer", prep.file_pages_killed(pfile_uuid, str(ws_uuid), True), "failed")
            check("thumbnails killed twice: too_long, shown as failed with the message", (pages_status(), pages_shown(pages_status())), (PAGES_TOO_LONG, ("failed", prep.TOO_LONG)))
            check("thumbnails killed twice: nothing sent", sent, [])
            # 8. Stopped at the soft limit inside a page (once caught as that page's error and run on to the kill):
            # once more with twice the limits, then failed. Each try's status is read as its first thumbnail is made.
            with SyncSessionFactory() as write:
                write.get(ProjectFile, pfile_id).pages_status = "preparing"
                write.commit()
            storage.put_bytes(pkey, pdf, "application/pdf")
            seen: list[str | None] = []

            def stopping(page: Any, zoom: float, quality: int = prep.WEBP_QUALITY) -> bytes:
                seen.append(pages_status())
                raise SoftTimeLimitExceeded()

            prep._webp = stopping
            prep.logger.disabled = True
            try:
                first = prep.prepare_file_pages.apply(args=[pfile_uuid, str(ws_uuid)])
                if first.state == "RETRY":
                    prep.prepare_file_pages.apply(args=[pfile_uuid, str(ws_uuid)], kwargs={"slow": True}, retries=1)
            finally:
                prep._webp = real_webp
                prep.logger.disabled = False
            check("thumbnails stopped inside a page: each try's status", seen, ["preparing", PAGES_SLOW])
            check("thumbnails stopped inside a page, twice: too_long", pages_status(), PAGES_TOO_LONG)
            check("pages shown: none yet, ready", (pages_shown(None), pages_shown("ready")), (("preparing", None), ("ready", None)))
        finally:
            with SyncSessionFactory() as clean:
                sheet_ids = [sheet_id for sheet_id, _ in ids.values()]
                clean.execute(delete(SheetRenderJob).where(SheetRenderJob.sheet_id.in_(sheet_ids)))
                clean.execute(delete(DrawingSheet).where(DrawingSheet.id.in_(sheet_ids)))
                clean.execute(delete(DrawingFile).where(DrawingFile.uuid == file_uuid))
                clean.execute(delete(ProjectFilePage).where(ProjectFilePage.project_file_id == pfile_id))
                clean.execute(delete(ProjectFile).where(ProjectFile.id == pfile_id))
                clean.commit()
            storage.delete_object(pkey)
            storage.delete_prefix(storage.build_key("takeoff", ws_uuid, project_uuid, "previews", pfile_uuid) + "/", workspace_uuid=ws_uuid, project_uuid=project_uuid)
    finally:
        for task in tasks.values():
            del task.apply_async
        prep._webp = real_webp
    return count[0], wrong


def orders() -> int:
    from types import SimpleNamespace

    from app.features.equipment.production import sized_compactor
    from app.features.materials import tiers

    wrong = []
    for key, base, total, want, name in ORDER_TIERS:
        kind = tiers.type_of(key)
        t = tiers.tier_for(kind or "", total)
        got = round(base * t.multiplier + t.add, 2)
        if got != want or t.name != name:
            wrong.append(f"FAIL  order-{key}-{total}: {got} {t.name}, expected {want} {name}")
    for key, kind in ORDER_TYPES.items():
        if tiers.type_of(key) != kind:
            wrong.append(f"FAIL  order-type-{key}: {tiers.type_of(key)}, expected {kind}")
    # The quantity formulas Calculate writes, read for the project total (QTY, ceil; nothing else runs).
    for text, qty, want in (("QTY", 49.74, 49.74), ("ceil(QTY / 8)", 49.74, 7.0), ("QTY * 27 * 108 / 2000", 2.0, 2.916), ("__import__(1)", 1.0, None)):
        got = tiers.line_qty(text, qty)
        if (got is None) != (want is None) or (got is not None and want is not None and round(got, 6) != want):
            wrong.append(f"FAIL  order-qty-{text}: {got}, expected {want}")
    # D-1097: the site condition. Urban at 0.55 (TxDOT 0-4416-1, 75 / 136 LF a day); a run's own over the project's;
    # 36 in RCP at 12-14 ft urban: 0.68 x 0.55 x the Houston tabs' depth pace at 13 ft (D-1141, refitted by D-1211:
    # 1 / exp(0.02733 x 5)) = 0.326231.
    from app.features.equipment.production import pipe_pace

    for variant, default, own, want in (
        ("rcp_c76_wall_b:24|1|0-6 ft|urban", False, None, 0.55),
        ("rcp_c76_wall_b:24|1|0-6 ft|open", True, None, 1.0),
        ("rcp_c76_wall_b:24|1|0-6 ft", True, None, 0.55),
        ("rcp_c76_wall_b:36|1|12-14 ft|urban", False, None, 0.326231),
        # D-1141 (refitted, D-1211: b 0.02733, c 0.10573): a line written before D-1229 (no depth of its own) by its
        # band's middle, 1 / exp(b max(0, d - 8) + c max(0, d - 20)); the deepest band the tabs price holds past 26 ft.
        ("pvc_d3034_sdr26:8|1|0-6 ft", False, None, 1.0),
        ("pvc_d3034_sdr26:8|1|10-12 ft", False, None, 0.921281),
        ("pvc_d3034_sdr26:8|1|16-18 ft", False, None, 0.781946),
        ("pvc_d3034_sdr26:8|1|20-22 ft", False, None, 0.63064),
        ("pvc_d3034_sdr26:8|1|24-26 ft", False, None, 0.370367),
        ("pvc_d3034_sdr26:8|1|26+ ft", False, None, 0.324224),
        # D-1229: a line at its own depth, whatever its band says. Three runs in the old open band "16+ ft" (which
        # read 18 ft for all three): 18 ft 1 / exp(0.02733 x 10) = 0.760864; 22 ft 1 / exp(0.02733 x 14 + 0.10573 x 2)
        # = 1 / exp(0.59408) = 0.552070; 26 ft 1 / exp(0.02733 x 18 + 0.10573 x 6) = 1 / exp(1.12632) = 0.324224.
        ("pvc_d3034_sdr26:8|1|16+ ft", False, 18.0, 0.760864),
        ("pvc_d3034_sdr26:8|1|16+ ft", False, 22.0, 0.55207),
        ("pvc_d3034_sdr26:8|1|16+ ft", False, 26.0, 0.324224),
        # The same 22 ft run named by the new 2 ft labels: the label does not move the price.
        ("pvc_d3034_sdr26:8|1|22-24 ft", False, 22.0, 0.55207),
    ):
        item = SimpleNamespace(earthwork_variant=variant, earthwork_crew=None, earthwork_depth_ft=own, earthwork_depth_max_ft=own)
        got = round(pipe_pace(item, default), 6)
        if got != want:
            wrong.append(f"FAIL  site-condition-{variant}-{default}-{own}: {got}, expected {want}")
    # D-1144: a trench box's 4 ft stackers: none to 8 ft, then one each 4 ft. A line written before D-1229 by its band's
    # deep end; since, by its trench's own deepest point (18 ft: 3; 22 ft: 4; 26 ft: 5, each in the old "16+ ft" band,
    # which gave none).
    from app.features.equipment.production import support_stackers

    for variant, deepest, want in (
        ("box|0|6-8 ft", None, 0),
        ("box|0|8-10 ft", None, 1),
        ("box|0|12-14 ft", None, 2),
        ("box|0|18-20 ft", None, 3),
        ("box|0|22-24 ft", None, 4),
        ("box|0|16+ ft", 18.0, 3),
        ("box|0|16+ ft", 22.0, 4),
        ("box|0|16+ ft", 26.0, 5),
        ("box|0|6-8 ft", 7.5, 0),
    ):
        got = support_stackers(SimpleNamespace(earthwork_variant=variant, earthwork_depth_ft=deepest, earthwork_depth_max_ft=deepest))
        if got != want:
            wrong.append(f"FAIL  trench-stackers-{variant}-{deepest}: {got}, expected {want}")
    # D-1105: a pressure main's pace by its own size and depth tables, never the storm drain's. 8 in PVC at 0-6 ft the
    # crew's rate; 12 in at 6-8 ft 0.97 x 0.85; ductile iron 12 in 0.34 (Michigan DOT, VDOT); 24 in 0.19; 30 in PVC
    # 0.53 (no 0.68 large-pipe pace); 8 in at 12-14 ft urban 0.55 x 0.55; fused 8 in at 8-10 ft 0.7.
    for variant, crew, want in (
        ("pvc_c900_dr18:8|1|0-6 ft", "pressure", 1.0),
        ("pvc_c900_dr18:12|1|6-8 ft", "pressure", 0.8245),
        ("di_c151_pc350:12|1|0-6 ft", "pressure", 0.34),
        ("di_c151_pc350:24|1|0-6 ft", "pressure", 0.19),
        ("pvc_c900_dr18:30|1|0-6 ft", "pressure", 0.53),
        ("pvc_c900_dr18:8|1|12-14 ft|urban", "pressure", 0.3025),
        ("hdpe_ips_dr11:8|1|8-10 ft", "fused", 0.7),
    ):
        got = round(pipe_pace(SimpleNamespace(earthwork_variant=variant, earthwork_crew=crew), False), 6)
        if got != want:
            wrong.append(f"FAIL  pressure-pace-{variant}: {got}, expected {want}")
    # D-1105: release 43's pressure kits: A18's production by run length (10 h day) and its short-run backhoe.
    from sqlalchemy import text as sql_text

    from app.database import sync_engine as rows_engine

    with rows_engine.connect() as conn:
        qt_ref.load(conn, "eqlib_ew_default", "eqlib_ew_tier_machine")
        prod = [float(v) for (v,) in conn.execute(sql_text("SELECT prod_per_day FROM eqlib_ew_default WHERE activity_key = 'A18' ORDER BY qty_from")).all()]
        short = sorted(k for (k,) in conn.execute(sql_text("SELECT equip_key FROM eqlib_ew_tier_machine WHERE activity_key = 'A18' AND tier_no = 0")).all())
        # D-1112 (release 44): the basis graded as its sources are; VDOT from a wiki copy and ADOT's storm rule at C.
        basis = {b for (b,) in conn.execute(sql_text("SELECT DISTINCT basis FROM eqlib_ew_default WHERE activity_key IN ('A18', 'A19')")).all()}
    if prod != [180.0, 280.0, 340.0, 380.0, 400.0, 420.0] or short != ["BH-STD-14FT", "CP-PLATE-REV", "TRK-PU-8808"]:
        wrong.append(f"FAIL  release-43-a18: {prod} {short}, expected 180-420 LF a day and a backhoe loader's short-run kit")
    if basis != {"D-1112: WSDOT B; VDOT wiki copy C; ADOT storm C, run length"}:
        wrong.append(f"FAIL  release-44-basis: {basis}")
    # D-1095: a metro with no row for an occupation scales the state's by its construction ratio: Lake Havasu's
    # pipelayer, Arizona median 30.16 x 0.888 = 26.78 (the median of the metro's 47- occupations over the state's).
    from app.wagecalc.market import load_market

    lh = load_market().oews_for("47-2151", "04015", None, "median")
    if lh is None or round(lh.value, 2) != 26.78 or not (lh.scaled_from or "").startswith("Arizona median $30.16 x 0.888"):
        wrong.append(f"FAIL  metro-scaled-pipelayer: {lh and lh.value} {lh and lh.scaled_from}, expected 26.78 from Arizona x 0.888")
    # D-1094: the Houston area's dump fees, clean soil and rubble $0, mixed C&D $34.17 a ton; others national.
    from sqlalchemy import text as sql

    from app.database import sync_engine

    with sync_engine.connect() as conn:
        qt_ref.load(conn, "matlib_mat_region_default")
        got_fees = dict(conn.execute(sql("SELECT mat_key, unit_price FROM matlib_mat_region_default WHERE cbsa = '26420'")).all())
    if {k: float(v) for k, v in got_fees.items() if k.startswith("disposal:")} != {"disposal:clean_soil": 0.0, "disposal:rubble": 0.0, "disposal:mixed_cd": 34.17}:
        wrong.append(f"FAIL  houston-dump-fees: {got_fees}")
    # D-1159: the Houston area's import soils at the pit: common fill $6.25/TON, select fill $11.50/CY, fill sand $16.66/TON (national x 0.98737, D-1160).
    if {k: float(v) for k, v in got_fees.items() if k.startswith("fill:")} != {"fill:common_borrow:fob": 6.25, "fill:select:fob": 11.5, "fill:sand:fob": 16.66}:
        wrong.append(f"FAIL  houston-import-fills: {got_fees}")
    for size, want in ((8, "CP-PLATE-REV"), (18, "CP-PLATE-REV"), (24, "CP-TRENCH-ROLLER"), (48, "CP-TRENCH-ROLLER")):
        got = sized_compactor([SimpleNamespace(earthwork_variant=f"rcp_c76_wall_b:{size}|1|6-8 ft")])
        if got != want:
            wrong.append(f"FAIL  compactor-{size}: {got}, expected {want}")
    # D-1275 (docs/tasks/large_rcp_tasks.md §4): storm RCP of 48 in and over on A96 (`utility_pipe_storm_large`), 42 in
    # and HDPE at 48 in on A32 (`utility_pipe_storm`), sanitary unchanged.
    from app.features.equipment.production import line_role

    for variant, region, want in (
        ("rcp_c76_wall_b:42|1|6-8 ft", "util:storm", "utility_pipe_storm"),
        ("rcp_c76_wall_b:48|1|6-8 ft", "util:storm", "utility_pipe_storm_large"),
        ("rcp_c76_wall_c:72|1|8-10 ft", "util:storm", "utility_pipe_storm_large"),
        ("hdpe_f2648_dual_wall:48|1|6-8 ft", "util:storm", "utility_pipe_storm"),
        ("rcp_c76_wall_b:48|1|6-8 ft", "util:sanitary", "utility_pipe_sewer"),
    ):
        item = SimpleNamespace(earthwork_role="utility_pipe", earthwork_crew=None, earthwork_region_id=region, earthwork_variant=variant)
        got = line_role(item)  # type: ignore[arg-type]
        if got != want:
            wrong.append(f"FAIL  large-rcp-role-{variant}-{region}: {got}, expected {want}")
    # A96's step with size, (60 / D)^k with k = ln(138.67 / 94.92) / ln(60 / 30) = 0.546872 (TxDOT 0-4416-1's two group
    # means), anchored at 60 in (the founder's answer, release 46), in place of D-1085's flat 0.68; on A32 the 0.68 as
    # before. Open site, 6-8 ft (no depth pace). 48 in (60/48)^k = 1.129789, 72 in (60/72)^k = 0.905103.
    for size, large, want in ((48, True, 1.129789), (60, True, 1.0), (72, True, 0.905103), (72, False, 0.68)):
        item = SimpleNamespace(earthwork_variant=f"rcp_c76_wall_b:{size}|1|6-8 ft", earthwork_crew=None, earthwork_depth_ft=None, earthwork_depth_max_ft=None)
        got = round(pipe_pace(item, False, large), 6)
        if got != want:
            wrong.append(f"FAIL  large-rcp-pace-{size}-{large}: {got}, expected {want}")
    # Release 46's A96: 94.92 LF an 8 h crew day at 60 in, 250-499 LF, on the 10 h basis 118.65, the other bands in A32's
    # proportion (x 118.65 / 170): 70, 130, 170, 210, 255, 285 -> 48.86, 90.73, 118.65, 146.57, 177.97, 198.91 LF a 10 h
    # day; its kit and crew (TxDOT 464-2's standard resource). MH per LF at 250-499 LF, 5 people (3 + 2 operators) x 10 h
    # / (118.65 x the step): 48 in 134.049 LF 0.3730, 60 in 118.65 LF 0.4214, 72 in 107.39 LF 0.4656.
    with rows_engine.connect() as conn:
        qt_ref.load(conn, "eqlib_ew_activity", "eqlib_ew_default", "eqlib_ew_line_map", "eqlib_ew_tier_crew", "eqlib_ew_tier_machine")
        a96 = [float(v) for (v,) in conn.execute(sql_text("SELECT prod_per_day FROM eqlib_ew_default WHERE activity_key = 'A96' ORDER BY qty_from")).all()]
        kit = [k for (k,) in conn.execute(sql_text("SELECT equip_key FROM eqlib_ew_tier_machine WHERE activity_key = 'A96' ORDER BY seq")).all()]
        crew = [(r, float(n)) for r, n in conn.execute(sql_text("SELECT role, count FROM eqlib_ew_tier_crew WHERE activity_key = 'A96' ORDER BY seq")).all()]
        mapped = conn.execute(sql_text("SELECT activity_key FROM eqlib_ew_line_map WHERE earthwork_role = 'utility_pipe_storm_large'")).scalar()
        # The crew note says the day length is read, not stated (TxDOT 0-4416-1 gives no hours): grade C.
        note = conn.execute(sql_text("SELECT notes FROM eqlib_ew_activity WHERE activity_key = 'A96'")).scalar() or ""
    if "day length grade C" not in note or "(60 / D)^0.547" not in note:
        wrong.append(f"FAIL  release-46-a96-note: {note[:120]}")
    if a96 != [48.86, 90.73, 118.65, 146.57, 177.97, 198.91] or kit != ["EX-CRAWL-50T", "WL-COMPACT-2Y", "CP-PLATE-REV", "TRK-PU-8808"] or crew != [("Foreman", 1.0), ("Pipelayer", 1.0), ("Laborer", 1.0)] or mapped != "A96":
        wrong.append(f"FAIL  release-46-a96: {a96} {kit} {crew} {mapped}")
    people = sum(n for _, n in crew) + 2
    for size, want_prod, want_mh in ((48, 134.049, 0.373), (60, 118.65, 0.4214), (72, 107.39, 0.4656)):
        item = SimpleNamespace(earthwork_variant=f"rcp_c76_wall_b:{size}|1|6-8 ft", earthwork_crew=None, earthwork_depth_ft=None, earthwork_depth_max_ft=None)
        prod = round((a96[2] if a96 else 0.0) * pipe_pace(item, False, True), 3)
        mh = round(people * 10 / prod, 4) if prod else None
        if prod != want_prod or mh != want_mh:
            wrong.append(f"FAIL  large-rcp-production-{size}: {prod} LF/day {mh} MH/LF, expected {want_prod} {want_mh}")
    for w in wrong:
        print(w)
    print(f"order sizes: {len(ORDER_TIERS) + len(ORDER_TYPES) + 28} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# D-1268: D2241 against C900 DR 18 at each shared size, by the wall area ratio (OD - t) t: new price and its ratio.
D1268_D2241 = {
    (21, 4): (3.71, 0.759),
    (21, 6): (8.52, 0.796),
    (21, 8): (13.66, 0.786),
    (21, 10): (23.96, 0.81),
    (21, 12): (31.86, 0.807),
    (26, 4): (3.02, 0.618),
    (26, 6): (6.96, 0.65),
    (26, 8): (11.14, 0.641),
    (26, 10): (19.52, 0.66),
    (26, 12): (25.97, 0.657),
}


def prices() -> int:
    """D-1268: the library's corrected prices (read only), the estimate line's cost at them, and the minimum
    charges' top-up through `materials/minimums.py`, every figure worked by hand."""
    from sqlalchemy import text as sql

    from app.database import sync_engine
    from app.features.materials import minimums

    wrong: list[str] = []
    with sync_engine.connect() as conn:
        qt_ref.load(conn, "matlib_mat_default", "matlib_release")
        lib = {
            k: (float(p), u, g)
            for k, p, u, g in conn.execute(
                sql(
                    "SELECT d.mat_key, d.unit_price, d.sell_unit, d.grade FROM matlib_mat_default d"
                    " JOIN matlib_release r ON r.id = d.release_id WHERE r.title = 'Q4 2026'"
                )
            ).all()
        }
    for key, want in (
        ("tracer_wire", (95.0, "ROLL", "C")),
        ("addon:pull_string", (0.08, "LF", "C")),
        ("addon_min:test_disinfect", (1500.0, "EA", "C")),
        ("addon_min:cctv", (1200.0, "EA", "C")),
        ("addon_min:pressure_test", (750.0, "EA", "C")),
    ):
        if lib.get(key) != want:
            wrong.append(f"FAIL  price-1268-{key}: {lib.get(key)}, expected {want}")
    # D2241 below C900 DR 18 at every size both exist, at the ratio worked by weight.
    for (sdr, n), (price, ratio) in D1268_D2241.items():
        d = lib.get(f"pipe:pvc_d2241_sdr{sdr}:{n}")
        c = lib.get(f"pipe:pvc_c900_dr18:{n}")
        if d is None or c is None or d[0] != price or not d[0] < c[0] or round(d[0] / c[0], 3) != ratio:
            wrong.append(f"FAIL  price-1268-d2241-sdr{sdr}-{n}: {d} vs C900 {c}, expected {price} ({ratio} of C900)")
    # The estimate line at the new prices (national, no location factor): the duct bank's 400 LF of pull string
    # (util-1268-duct-bank-pull-string) 400 x 0.08 = 32.00 (was 240.00); a 200 LF water main's one roll of tracer
    # (util-1268-water-tape-on) 95.00 (was 117.48).
    for name, got, want in (
        ("duct-bank-pull-string", round(400 * lib["addon:pull_string"][0], 2), 32.0),
        ("water-main-tracer", round(1 * lib["tracer_wire"][0], 2), 95.0),
    ):
        if got != want:
            wrong.append(f"FAIL  price-1268-{name}: {got}, expected {want}")

    # The minimum's top-up, per estimate (D-1268). Parts: (item id, key, system, name, LF, $).
    def part(i: int, key: str, system: str, lf: float, rate: float) -> minimums.Part:
        names = {"water": "Water", "fire": "Fire", "sanitary": "Sanitary"}
        return minimums.Part(item_id=i, mat_key=f"addon:{key}", system=system, system_name=names[system], lf=lf, amount=lf * rate)

    mins: dict[str, float | None] = {"test_disinfect": 1500.0, "cctv": 1200.0, "pressure_test": 750.0}

    def show(tops: list[minimums.TopUp]) -> str:
        return "; ".join(f"{t.variant} {t.amount:.2f} {t.name} | {t.basis}" for t in tops)

    for rid, parts, minimum, want in (
        # A short water main: 150 LF x $2.25 = $337.50 by the foot; the line $1,500 - $337.50 = $1,162.50.
        (
            "short-water-main",
            [part(11, "test_disinfect", "water", 150, 2.25)],
            mins,
            "test_disinfect|water 1162.50 Pressure test and disinfection, minimum charge (Water) | Minimum $1,500.00 a system a"
            " mobilization, less $337.50 by the foot (150.00 LF on 1 line)",
        ),
        # A long one: 800 LF x $2.25 = $1,800.00, over the minimum: no line.
        ("long-water-main", [part(11, "test_disinfect", "water", 800, 2.25)], mins, ""),
        # Per estimate: two sanitary lines on two sheets, 200 + 150 LF of CCTV x $2.00 = $700.00; one line $500.00.
        (
            "cctv-two-sheets",
            [part(21, "cctv", "sanitary", 200, 2.0), part(34, "cctv", "sanitary", 150, 2.0)],
            mins,
            "cctv 500.00 TV inspection (CCTV), minimum charge | Minimum $1,200.00 a mobilization, less $700.00 by the foot (350.00"
            " LF on 2 lines)",
        ),
        # Per system: water 150 LF ($337.50) and a fire line 100 LF ($225.00) each their own minimum.
        (
            "per-system",
            [part(11, "test_disinfect", "water", 150, 2.25), part(12, "test_disinfect", "fire", 100, 2.25)],
            mins,
            "test_disinfect|fire 1275.00 Pressure test and disinfection, minimum charge (Fire) | Minimum $1,500.00 a system a"
            " mobilization, less $225.00 by the foot (100.00 LF on 1 line); test_disinfect|water 1162.50 Pressure test and"
            " disinfection, minimum charge (Water) | Minimum $1,500.00 a system a mobilization, less $337.50 by the foot (150.00"
            " LF on 1 line)",
        ),
        # Pressure test: 1,000 LF x $1.00 met. D-1276 (D-1272 5): one a system now, like test and disinfection (was one an
        # estimate: 300 + 150 LF, $450, one line $300.00): water 300 LF ($300) short $450.00, fire 150 LF ($150) short
        # $600.00, each its own line.
        ("pressure-met", [part(5, "pressure_test", "water", 1000, 1.0)], mins, ""),
        (
            "pressure-short",
            [part(5, "pressure_test", "water", 300, 1.0), part(6, "pressure_test", "fire", 150, 1.0)],
            mins,
            "pressure_test|fire 600.00 Pressure test, minimum charge (Fire) | Minimum $750.00 a system a mobilization, less $150.00"
            " by the foot (150.00 LF on 1 line); pressure_test|water 450.00 Pressure test, minimum charge (Water) | Minimum"
            " $750.00 a system a mobilization, less $300.00 by the foot (300.00 LF on 1 line)",
        ),
        # No minimum priced: no line.
        ("unpriced", [part(11, "test_disinfect", "water", 150, 2.25)], {"test_disinfect": None}, ""),
    ):
        got = show(minimums.top_ups(parts, minimum))
        if got != want:
            wrong.append(f"FAIL  minimum-1268-{rid}: {got!r}, expected {want!r}")
    for w in wrong:
        print(w)
    print(f"price corrections: {5 + len(D1268_D2241) + 2 + 7} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


def answers() -> int:
    """D-1276 (Part 4a of the 2026-11-15 night run): the founder's pricing and engine answers, each worked by hand.

    - The minimum charges: a subcontract, at the founder's flat figure (the location factor out), the pressure test a
      system (the per-system row is `prices`' `minimum-1268-pressure-short`).
    - The pits on the job's pool: the pit's excavator by its depth, borrowed from the pipe crew's (no 2-day rental of
      its own); the same pit before (a host of its own).
    - The duct bank's pace: the trench at the crew's pace on its trench LF, the added conduits at 0.015 MH/LF.
    - The pull-in: on its run's crew with no minimum; a crossing priced alone at half a crew day; a standalone sleeve the
      bore sub's alone.
    """
    from app.features.equipment import pool, production
    from app.features.materials import minimums
    from app.features.materials.schemas import Resolved

    wrong: list[str] = []
    n = 0

    def check(rid: str, got: object, want: object) -> None:
        nonlocal n
        n += 1
        ok = abs(got - want) < 0.005 if isinstance(want, float) and isinstance(got, int | float) else got == want
        if not ok:
            wrong.append(f"FAIL  answer-1276-{rid}: {got!r}, expected {want!r}")

    # --- A.5 minimums: a subcontract; the flat figure. The library's $1,500 at Houston's material factor 0.98737 is
    # $1,481.055 resolved: flat takes it back to $1,500.00; a workspace's own $1,400 stays $1,400.
    check("minimum-kind", minimums.KIND, "subcontract")
    lib = Resolved(mat_key="addon_min:test_disinfect", unit_price=round(1500 * 0.98737, 4), sell_unit="EA", source="intelcost", factor=0.98737, location="Location factor, ZIP 77002")
    check("minimum-flat", minimums.flat(lib).unit_price, 1500.0)
    check("minimum-flat-says", minimums.flat(lib).location, minimums.FLAT)
    own = Resolved(mat_key="addon_min:test_disinfect", unit_price=1400.0, sell_unit="EA", source="workspace")
    check("minimum-own-kept", minimums.flat(own).unit_price, 1400.0)
    check("minimum-pressure-a-system", minimums.ADD_ONS["addon:pressure_test"][2], True)
    check("minimum-cctv-an-estimate", minimums.ADD_ONS["addon:cctv"][2], False)

    # --- A.4 pits on the pool. The pit's class by its depth on the pipe crew's rows (13-15 t to 10 ft, 20-25 t to 14 ft,
    # 30-36 t to 16 ft, past them 40 t): the 80 LF jack and bore's 6.54 ft pit (util-1269-jack-bore-80-of-600) a 13-15 t.
    rows = [("EX-CRAWL-13T", 10.0), ("EX-CRAWL-20T", 14.0), ("EX-CRAWL-30T", 16.0)]
    for depth, want in ((6.54, "EX-CRAWL-13T"), (12.0, "EX-CRAWL-20T"), (15.5, "EX-CRAWL-30T"), (18.0, "EX-CRAWL-40T")):
        check(f"pit-class-{depth:g}", production.pit_class(depth, rows)[0], want)
    # Two pits, a pit a crew-day of 8 h: the 13-15 t 16 h. The water main's crew (A18) on its 20-25 t booked 40 h (5 days,
    # a week $2,800). Borrowed: 56 h = 7 days, a week and 2 days $4,700, extension $1,900, its fuel 4.5 gph x $3.50 x 16 h
    # = $252.00: $2,152.00. Its own: 2 days $1,400 (under the week's $2,100), fuel 3.5 x 3.50 x 16 = $196.00, delivery and
    # pickup $1,100: $2,696.00. The pits take the pipe crew's machine: no 2-day rental and no delivery of their own.
    ex20 = pool.Rates(day=950.0, week=2800.0, four_week=7000.0, owned=80.0, gph=4.5, mob=1100.0)
    ex13 = pool.Rates(day=700.0, week=2100.0, four_week=5600.0, owned=60.0, gph=3.5, mob=1100.0)

    def plan(pit_pipe: bool) -> pool.Plan:
        ms = [
            pool.Machine(uuid="PIPE-20T", activity_id=18, position=0, need_key="EX-CRAWL-20T", kind="hydraulic excavator", weight=48500.0, hours=40.0, pipe=True, rates=ex20),
            pool.Machine(uuid="PIT-13T", activity_id=24, position=0, need_key="EX-CRAWL-13T", kind="hydraulic excavator", weight=30400.0, hours=16.0, pipe=pit_pipe, rates=ex13),
        ]
        return pool.plan(ms, 83100.0, False, 3.5)

    now = plan(True)
    check("pit-pooled", now.host, {"PIT-13T": "PIPE-20T"})
    ch = now.choice.get("PIT-13T")
    check("pit-pooled-borrow", round(ch.borrow, 2) if ch else None, 2152.0)
    check("pit-pooled-own", round(ch.own, 2) if ch else None, 2696.0)
    # Before D-1276 the Bore pit crew was not a pipe crew: with no one sub doing the earthwork too, no host fitted.
    check("pit-before-own-machine", plan(False).host, {})

    # --- A.6 the duct bank's pace: 4 x 4 in conduit, the line's LF a conduit's (util-1267-duct-bank-100lf-line).
    duct = SimpleNamespace(earthwork_role="utility_pipe", earthwork_region_id="util:electric", earthwork_variant="conduit_sch40:4|4|0–6 ft||a:pull_string+tape", earthwork_crew=None)
    check("duct-conduits", production.duct_conduits(duct), 4)
    water = SimpleNamespace(earthwork_role="utility_pipe", earthwork_region_id="util:water", earthwork_variant="pe_cts_sdr9:1|2|0–6 ft||short|t:water_service", earthwork_crew=None)
    check("duct-not-a-water-service", production.duct_conduits(water), None)
    # The crew's trench pace R a day on the trench, 4R on the line's conduit LF: at R = 500 LF a day, 100 LF of trench
    # (400 LF of conduit) 400 / 2,000 = 0.2 day (was 400 / 500 = 0.8, 4 x the trench); the 3 added conduits 0.015 x 3 x
    # 100 = 4.50 MH. 400 LF of trench (1,600 LF of conduit): 0.8 day (was 3.2), 0.015 x 3 x 400 = 18.00 MH.
    for trench, days, mh in ((100.0, 0.2, 4.5), (400.0, 0.8, 18.0)):
        conduit = 4 * trench
        check(f"duct-{trench:g}-days", round(conduit / production.duct_rate(500.0, 4), 4), days)
        check(f"duct-{trench:g}-mh", round(production.duct_extra_mh(4, conduit), 4), mh)

    # --- D-1279 (Q3; was Part 5 answer 3), the pull-in: half a crew day at least only when the job has no other pipe work
    # of that crew; else at the crew's pace, no minimum (the founder's later answer removed the 2 crew-hour minimum).
    # 80 LF of 8 in C900 at 500 LF a crew-day:
    # - the crew lays other pipe on the job (a 520 LF open stretch, or any other run): 80 / 500 = 0.16 day, at its pace;
    # - 200 LF: 200 / 500 = 0.4 day;
    # - no other pipe work of the crew (the crossing alone on the job): half a day, 160 LF a day.
    jb = SimpleNamespace(earthwork_role="utility_pipe", earthwork_region_id="util:water", earthwork_variant="pvc_c900_dr18:8|1|0–6 ft||a:tape+test_disinfect+tracer|jb:16|x:abcd1234", earthwork_crew=None, earthwork_run_lf=80.0)
    open_pipe = SimpleNamespace(earthwork_role="utility_pipe", earthwork_region_id="util:water", earthwork_variant="pvc_c900_dr18:8|1|0–6 ft||a:tape+test_disinfect+tracer", earthwork_crew=None, earthwork_run_lf=520.0)
    check("pull-in-crew-lays-pipe", production.crew_lays_pipe([(jb, 80.0, None), (open_pipe, 520.0, None)]), True)
    check("pull-in-crew-alone", production.crew_lays_pipe([(jb, 80.0, None)]), False)
    check("pull-in-on-job-days", round(80.0 / production.pull_in_floor(500.0, 80.0, False), 4), 0.16)
    check("pull-in-on-job-200lf-days", round(200.0 / production.pull_in_floor(500.0, 200.0, False), 4), 0.4)
    check("pull-in-alone-days", round(80.0 / production.pull_in_floor(500.0, 80.0, True), 4), 0.5)
    # --- D-1279 (Q22): the storm crew's excavator by band (a sizing class: 13 t, 20 t, 30 t, past them 40 t). A band other
    # than the main machine's with at least 5 crew-days on the job gets its own; the rest stay on the largest-pipe machine.
    # - a 20 t band of 6.0 days beside a 30 t main: its own 20 t;
    # - 4.9 days: stays on the 30 t;
    # - two 20 t lines of 2.5 days each: 5.0 days together, its own;
    # - the main machine sized past every line's own (one line's size, another's depth) and both bands at 6 days: the
    #   larger band (30 t) is the main machine, the 20 t band its own;
    # - a line of unknown depth (no class) stays on the main machine.
    T13, T20, T30, T40 = "EX-CRAWL-13T", "EX-CRAWL-20T", "EX-CRAWL-30T", "EX-CRAWL-40T"
    check("band-own-20t", production.excavator_bands([(1, T20, 6.0), (2, T30, 3.0)], T30), (T30, {T20: [1]}))
    check("band-under-5-days", production.excavator_bands([(1, T20, 4.9), (2, T30, 3.0)], T30), (T30, {}))
    check("band-lines-add-up", production.excavator_bands([(1, T20, 2.5), (3, T20, 2.5), (2, T30, 1.0)], T30), (T30, {T20: [1, 3]}))
    check("band-main-past-every-line", production.excavator_bands([(1, T20, 6.0), (2, T30, 6.0)], T40), (T30, {T20: [1]}))
    check("band-unknown-depth-on-main", production.excavator_bands([(1, None, 10.0), (2, T20, 6.0)], T30), (T30, {T20: [2]}))
    check("band-two-bands", production.excavator_bands([(1, T13, 5.0), (2, T20, 7.0), (3, T40, 1.0)], T40), (T40, {T13: [1], T20: [2]}))
    check("band-threshold", production.BAND_MIN_CREW_DAYS, 5.0)
    check("band-storm-crew", production.STORM_CREW, "A32")
    # --- D-1279 (Q22, the late pass): the 5 crew-days are a pre-filter only, counted on the library's 10 h crew day (the
    # crew's prod_basis_hours); on an 8 h project day a line's days count x 8 / 10. 6.0 days of 8 h (48 h) are 4.8 of
    # 10 h: no candidate; 6.25 days (50 h) are 5.0: a candidate.
    check("band-10h-day", production.BAND_DAY_HOURS, 10.0)
    check("band-48h-not-on-10h-day", production.excavator_bands([(1, T20, 6.0 * 8 / 10), (2, T30, 3.0 * 8 / 10)], T30), (T30, {}))
    check("band-50h-on-10h-day", production.excavator_bands([(1, T20, 6.25 * 8 / 10), (2, T30, 3.0 * 8 / 10)], T30), (T30, {T20: [1]}))
    # Both options priced, each machine with its own rental at the cheapest days/weeks/4-weeks (8 h a day), fuel and
    # delivery and pickup (pool.own_parts), diesel $3.50. A 30-36 t: day $1,200, week $3,600, 4-week $9,000, 6 gph,
    # delivery and pickup $1,500. A 20-25 t: $950, $2,800, $7,000, 4.5 gph, $1,100.
    ex30 = pool.Rates(day=1200.0, week=3600.0, four_week=9000.0, owned=95.0, gph=6.0, mob=1500.0)

    def option(rates: pool.Rates, hours: float) -> float:
        m = pool.Machine(uuid="x", activity_id=0, position=0, need_key="x", kind=None, weight=None, hours=hours, pipe=True, rates=rates)
        parts = pool.own_parts(m, 3.5)
        return round(sum(parts), 2) if parts else -1.0

    # The week minimum stays: 4 days (32 h) on the 30-36 t bill a week, $3,600 (4 days $4,800), + fuel 6 x 3.50 x 32 = $672
    # + $1,500 = $5,772.00.
    check("band-week-minimum-kept", option(ex30, 32.0), 5772.0)
    # (a) wins: 7 days of 24 in on a 20-25 t band, 3 days of 36 in. (a) one 30-36 t, 10 days (80 h): 2 weeks $7,200 + fuel
    # 6 x 3.50 x 80 = $1,680 + $1,500 = $10,380.00. (b) the 30-36 t 3 days (24 h): $3,600 (3 days = a week) + $504 + $1,500
    # = $5,604.00; the 20-25 t 7 days (56 h): a week and 2 days $4,700 + 4.5 x 3.50 x 56 = $882 + $1,100 = $6,682.00;
    # $12,286.00. One machine, $1,906.00 cheaper: its own second delivery and the band's week make (b) dearer.
    a1, b1 = option(ex30, 80.0), option(ex30, 24.0) + option(ex20, 56.0)
    check("cheaper-a-one-machine", a1, 10380.0)
    check("cheaper-a-per-band", round(b1, 2), 12286.0)
    check("cheaper-a-picked", production.cheaper_of_two(a1, [option(ex30, 24.0), option(ex20, 56.0)]), production.ONE_MACHINE)
    # (b) wins: 40 days of 24 in on the 20-25 t, 5 days of 36 in. (a) the 30-36 t 45 days (360 h): two 4-weeks and a week
    # $21,600 + fuel 6 x 3.50 x 360 = $7,560 + $1,500 = $30,660.00. (b) the 30-36 t 5 days (40 h): a week $3,600 + $840 +
    # $1,500 = $5,940.00; the 20-25 t 40 days (320 h): two 4-weeks $14,000 + 4.5 x 3.50 x 320 = $5,040 + $1,100 =
    # $20,140.00; $26,080.00. A machine per band, $4,580.00 cheaper.
    a2, b2 = option(ex30, 360.0), option(ex30, 40.0) + option(ex20, 320.0)
    check("cheaper-b-one-machine", a2, 30660.0)
    check("cheaper-b-per-band", round(b2, 2), 26080.0)
    check("cheaper-b-picked", production.cheaper_of_two(a2, [option(ex30, 40.0), option(ex20, 320.0)]), production.PER_BAND)
    # A tie keeps one machine; a machine of (b) with no price keeps one machine.
    check("cheaper-tie-one", production.cheaper_of_two(100.0, [60.0, 40.0]), production.ONE_MACHINE)
    check("cheaper-no-price-one", production.cheaper_of_two(100.0, [None, 10.0]), production.ONE_MACHINE)
    # --- D-1279 (the late pass): the underground fire line. Its section 21 11 00 stays in Division 21 in the tree, seeded on
    # the Utility subcontractor (Q21 had Fire Protection); its pipe line is the water crew's (the pressure crew's role).
    from app.features.classification import masterformat
    from app.features.classification import service as classification

    check("fire-line-sub", classification.SEEDED_SECTION_SUBS["21 11 00"], "Utility")
    check("fire-line-in-division-21", masterformat.TYPE_CODE["fire_water"], "21 11 00")
    fire = SimpleNamespace(earthwork_role="utility_pipe", earthwork_region_id="util:fire_water", earthwork_variant="pvc_c900_dr18:8|1|0–6 ft", earthwork_crew="pressure")
    main = SimpleNamespace(earthwork_role="utility_pipe", earthwork_region_id="util:water", earthwork_variant="pvc_c900_dr18:8|1|0–6 ft", earthwork_crew="pressure")
    check("fire-line-water-crew", production.line_role(fire), production.line_role(main))
    # A standalone sleeve: no carrier, no pull-in, no crew of ours (the bore sub's line).
    sleeve = SimpleNamespace(earthwork_role="utility_pipe", earthwork_region_id="util:other", earthwork_variant="steel_casing_375:16|1|0–6 ft||t:casing|sleeve:16|x:abcd1234", earthwork_crew=None)
    check("sleeve-trenchless", production.line_role(sleeve), "utility_pipe_trenchless")
    check("sleeve-no-pull-in", production.pull_in(sleeve), None)

    for w in wrong:
        print(w)
    print(f"Part 4a answers (D-1276): {n} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# D-1286 (B7): the text-parse rows are retired (D-1434). They called `d1286_parse_rent` and `d1286_parse_owned` in the
# folded migration d1287c6e2a91, which the staging rebaseline deletes (api 8d0fd35); the parser ran once, inside that
# migration, and no live code calls it. Retired: 32 rental and 7 owned text forms. Kept: the bench's stored dates
# (below) and the live fuel rows (B6). No table of values is added (CLAUDE.md hard rule 15).
D1286_RETIRED = 39
"""The parser rows retired by D-1434: 32 rental text forms, 7 owned."""

D1286_STORED_DIGEST = "15038395da2c2c4a7afff3af6cbacd7c"
"""md5 of every class's `equip_key|rent_as_of|owned_as_of` in key order, read on the bench at 18:40 UTC 2026-11-29
right after a one-off run of the deleted parser (from git, d5c2101) agreed with all 642 stored rows (D-1434)."""


def d1286() -> int:
    """D-1286 (step 2 of the 2026-11-15 night run): the bench's stored rate dates as the parse left them; B6's catch-up
    (over 8 days) and amber (over 10) at their edges, the series by state, the off-road deduction and the
    release-snapshot fallback, each worked by hand. The text-parse rows are retired (D-1434). Pure functions only;
    reads eqlib, writes nothing."""
    from datetime import date

    from sqlalchemy import text as sql

    from app.database import sync_engine
    from app.features.equipment import fuel

    wrong: list[str] = []
    n = 0
    # The bench's stored dates, unchanged since the parse wrote them (read only): every class, its digest; a date
    # only where the text is not blank; an owned date only FEMA's 2025 schedule or EP 1110-1-8's 2022 pamphlet.
    with sync_engine.connect() as conn:
        qt_ref.load(conn, "eqlib_eq_class")
        rows = conn.execute(
            sql(
                "SELECT equip_key, rent_date, rent_as_of, owned_rate_year, owned_as_of FROM eqlib_eq_class"
                " ORDER BY equip_key"
            )
        ).all()
        digest = conn.execute(
            sql(
                "SELECT md5(string_agg(equip_key || '|' || coalesce(rent_as_of::text, '-') || '|'"
                " || coalesce(owned_as_of::text, '-'), ',' ORDER BY equip_key)) FROM eqlib_eq_class"
            )
        ).scalar()
    n += 1
    if len(rows) != 642 or digest != D1286_STORED_DIGEST:
        wrong.append(f"FAIL  b7-stored-dates: {len(rows)} classes, digest {digest}, expected 642 and {D1286_STORED_DIGEST}")
    n += 1
    blank = [r.equip_key for r in rows if (r.rent_as_of is None) != (not (r.rent_date or "").strip())]
    blank += [r.equip_key for r in rows if (r.owned_as_of is None) != (not (r.owned_rate_year or "").strip())]
    if blank:
        wrong.append(f"FAIL  b7-stored-blank-is-null: {len(blank)} classes differ ({blank[:5]})")
    n += 1
    owned_dates = {r.owned_as_of for r in rows if r.owned_as_of is not None}
    late = [r.equip_key for r in rows if r.rent_as_of is not None and r.rent_as_of > date(2026, 11, 16)]
    if not owned_dates <= {date(2025, 7, 1), date(2022, 12, 1)} or late:
        wrong.append(f"FAIL  b7-stored-owned-and-no-future: owned {sorted(owned_dates)}, rental after 2026-11-16 {late[:5]}")

    # B6: the catch-up past 8 days and the amber flag past 10, at their edges (today 2026-11-16, EIA's Mondays).
    today = date(2026, 11, 16)
    for rid, got, want in (
        ("b6-catch-up-8-days", fuel.needs_catch_up(date(2026, 11, 8), today), False),
        ("b6-catch-up-9-days", fuel.needs_catch_up(date(2026, 11, 7), today), True),
        ("b6-catch-up-no-week", fuel.needs_catch_up(None, today), True),
        ("b6-amber-10-days", fuel.is_stale(date(2026, 11, 6), today), False),
        ("b6-amber-11-days", fuel.is_stale(date(2026, 11, 5), today), True),
        # The plan's eq-diesel-age: newest 2026-11-02 on 2026-11-15: 13 days, amber and caught up.
        ("b6-eq-diesel-age-amber", fuel.is_stale(date(2026, 11, 2), date(2026, 11, 15)), True),
        ("b6-eq-diesel-age-catch-up", fuel.needs_catch_up(date(2026, 11, 2), date(2026, 11, 15)), True),
    ):
        n += 1
        if got != want:
            wrong.append(f"FAIL  {rid}: {got}, expected {want}")

    # The suggested diesel by state from a weekly table of made-up prices (week of 2026-11-02), off-road = on-highway
    # less the federal 24.4 c and the state's excise (FHWA MF-121T): TX and LA PADD 3 5.912 - (24.4 + 20.0)/100 = 5.468;
    # NY PADD 1B 6.450 - (24.4 + 24.4)/100 = 5.962; IL PADD 2 6.000 - 0.784 = 5.216; CO PADD 4 6.200 - 0.466 = 5.734;
    # WA PADD 5 less CA 6.600 - 0.738 = 5.862; FL PADD 1C 6.100 - 0.651 = 5.449; CA its own series 7.400 - 0.685 = 6.715;
    # MA with no PADD 1A row: its parent PADD 1 6.400 - 0.484 = 5.916; no state: the US 6.292 - 0.244 = 6.048.
    week = date(2026, 11, 2)
    prices = {"US": 6.292, "PADD 1": 6.4, "PADD 1B": 6.45, "PADD 1C": 6.1, "PADD 2": 6.0, "PADD 3": 5.912, "PADD 4": 6.2}
    prices |= {"PADD 5": 6.9, "PADD 5 less CA": 6.6, "CA": 7.4}
    table = [{"fuel": "diesel", "area": a, "price": p, "week_of": week, "series": "on-highway all types"} for a, p in prices.items()]
    for state, area, want in (
        ("TX", "PADD 3", 5.468),
        ("Texas", "PADD 3", 5.468),
        ("LA", "PADD 3", 5.468),
        ("NY", "PADD 1B", 5.962),
        ("IL", "PADD 2", 5.216),
        ("CO", "PADD 4", 5.734),
        ("WA", "PADD 5 less CA", 5.862),
        ("FL", "PADD 1C", 5.449),
        ("CA", "CA", 6.715),
        ("MA", "PADD 1", 5.916),
        (None, "US", 6.048),
    ):
        n += 1
        s = fuel.suggested_diesel(table, state, today, None)
        if not s or s["area"] != area or round(s["price"], 3) != want or s["from"] != "eia" or s["age_days"] != 14 or not s["stale"]:
            wrong.append(f"FAIL  b6-suggested-{state}: {s and (s['area'], s['price'], s['from'], s['age_days'], s['stale'])}, expected {area} {want}")
    # The label, as the field shows it.
    n += 1
    s = fuel.suggested_diesel(table, "TX", today, None)
    if not s or s["label"] != "EIA weekly, Gulf Coast (PADD 3), week of Nov 2 2026":
        wrong.append(f"FAIL  b6-suggested-label: {s and s['label']!r}")
    # The fallback: no week stored, the release snapshot (EIA US average on-highway $6.276, week of Oct 19 2026, from
    # eq_setting's note) less the Texas excise: 6.276 - 0.444 = 5.832, labelled; always flagged. No snapshot: nothing.
    snap = fuel.snapshot_diesel({"fuel_price_diesel_suggested": {"value": 6.276, "note": "EIA US avg on-highway diesel, week of Oct 19 2026 (EIA-GDU). Replace with local/off-road price. [EIA-GDU]"}})
    n += 3
    if not snap or snap["week_of"] != "2026-10-19" or snap["price"] != 6.276:
        wrong.append(f"FAIL  b6-snapshot-read: {snap}")
    s = fuel.suggested_diesel([], "TX", today, snap)
    want_label = "Release snapshot, no EIA week stored: US average, week of Oct 19 2026"
    if not s or round(s["price"], 3) != 5.832 or s["from"] != "snapshot" or not s["stale"] or s["label"] != want_label or s["age_days"] != 28:
        wrong.append(f"FAIL  b6-fallback-snapshot: {s}")
    if fuel.suggested_diesel([], "TX", today, None) is not None:
        wrong.append("FAIL  b6-fallback-none: a suggestion with no week and no snapshot")
    # The bench's own snapshot row reads the same (read only).
    n += 1
    with sync_engine.connect() as conn:
        qt_ref.load(conn, "eqlib_eq_setting")
        row = conn.execute(sql("SELECT value, note FROM eqlib_eq_setting WHERE key = 'fuel_price_diesel_suggested'")).one()
    bench = fuel.snapshot_diesel({"fuel_price_diesel_suggested": {"value": row.value, "note": row.note}})
    if not bench or bench["price"] != 6.276 or bench["week_of"] != "2026-10-19":
        wrong.append(f"FAIL  b6-bench-snapshot: {bench}")
    # The table's status: newest 2026-11-02 on 2026-11-16, 14 days: caught up and amber.
    n += 1
    st = fuel.fuel_status(table, today)
    if st != {"newest_week": "2026-11-02", "age_days": 14, "stale": True, "catch_up": True}:
        wrong.append(f"FAIL  b6-status: {st}")
    for w in wrong:
        print(w)
    print(f"rate dates and diesel (D-1286): {n} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}; {D1286_RETIRED} parser rows retired (D-1434), {n} kept")
    return 1 if wrong else 0


# D-1287 (Plan B B2, B3, B8): the state table as migration d1287c6e2a91 loaded it on the bench, the api's rental-extras
# figures in code, the job type a state rule may name, the bundle's rule for a loaded, an unread and an unlisted state,
# and the ratios at the library's medians. Read only.
# D-1312 (night run from 2026-11-17, task 3; migration d1312b6e4a70): the states read from each state's own tax
# authority on 2026-11-17 and loaded at B, each flag from its source (morning-report-2026-11-21/d1312/
# RENTAL-TAX-STATES.md): OH the Texas flags, the waiver C (OAC 5703-9-52, 5703-9-63); NY an optional waiver not taxed
# (TSB-A-10(18)S); PA an operated hire taxed, the whole charge (SUT Bulletin 2021-05); GA an optional waiver and a
# carrier's haul not taxed, C (LR SUT-2016-17); IL the dealer's delivery not taxed unless inseparably linked (Pub-113-L
# Q15). AZ stays F; LA and OK are listed at F. TX untouched.
D1287_TX = (True, True, True, True, False, True)  # rentals, operated exempt, waiver, lessor delivery, third-party, fees
# D-1319 (migration d1319c4e8a21; D-1316 Q2, Q4): a lessor's charge read at grade C is taxed and marked in `inferred`; a
# third-party haul is never taxed. GA's and IL's waiver taxed; AZ loaded at B on A.R.S. §42-5071, its waiver, dealer's
# delivery and operated hire taxed as assumed. Each state: rules, read on, the fields marked.
D1312_LOADED = {
    "OH": ((True, True, True, True, False, True), "2026-11-17", ["waiver_taxable"]),
    "NY": ((True, True, False, True, False, True), "2026-11-17", []),
    "PA": ((True, False, True, True, False, True), "2026-11-17", []),
    "GA": ((True, True, True, True, False, True), "2026-11-18", ["waiver_taxable", "third_party_haul_taxable"]),
    "IL": ((True, True, True, False, False, True), "2026-11-18", ["waiver_taxable"]),
    "AZ": ((True, False, True, True, False, True), "2026-11-18", ["operated_single_charge_exempt", "waiver_taxable", "lessor_delivery_taxable"]),
}
D1312_NOT_READ = ("LA", "OK")
# D-1324 (migration d1324a7c3e51): each loaded state's citation alone, the Bid summary tip's last line (was a table in
# the app); LA and OK, not read, have none.
D1324_CITATIONS = {
    "TX": "34 TAC §3.294",
    "OH": "ORC 5739.01, 5739.02; OAC 5703-9-52, 5703-9-63",
    "NY": "Tax Law §1101, §1105; 20 NYCRR Part 541",
    "PA": "72 P.S. §7201; 61 Pa. Code §31.4; SUT Bulletin 2021-05",
    "GA": "O.C.G.A. §48-8-2, §48-8-63",
    "IL": "35 ILCS 120; 86 Ill. Adm. Code 130.415",
    "AZ": "A.R.S. §42-5071",
    "LA": None,
    "OK": None,
}
D1287_JOB_TYPES = (
    ("residential", "new_construction", "residential"),
    ("residential", "renovation", "residential"),
    ("commercial", "new_construction", "nonresidential_new"),
    ("public", None, "nonresidential_new"),  # a MUD's or a city's new line: new nonresidential (§3.294(e)(1))
    ("commercial", "renovation", "nonresidential_repair"),
    ("public", "tenant_improvement", "nonresidential_repair"),  # (e)(2)
    ("commercial", "mixed", "mixed"),
    (None, None, None),
)


async def d1287() -> int:
    """D-1287 (step 3 of the 2026-11-15 night run): the rental tax state table, the extras' figures, the job type, the
    bundle's rule, the ratios. Reads eqlib and the api's code; writes nothing."""
    from sqlalchemy import text as sql

    from app.database import SessionFactory
    from app.features.equipment import service

    wrong: list[str] = []
    n = 0

    def check(rid: str, got: object, want: object) -> None:
        nonlocal n
        n += 1
        if got != want:
            wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")

    async with SessionFactory() as session:
        await qt_ref.load_async(session, "eqlib_eq_class", "eqlib_eq_rental_tax_state", "eqlib_eq_setting")
        rows = (await session.execute(sql("SELECT * FROM eqlib_eq_rental_tax_state ORDER BY state"))).mappings().all()
        by = {r["state"]: r for r in rows}
        # D-1312: OH, NY, LA and OK added; GA, IL and PA read and loaded at B.
        check("eq-tax-table-states", sorted(by), ["AZ", "GA", "IL", "LA", "NY", "OH", "OK", "PA", "TX"])
        flag_keys = ("taxes_rentals", "operated_single_charge_exempt", "waiver_taxable", "lessor_delivery_taxable", "third_party_haul_taxable", "lessor_fees_taxable")
        tx = by.get("TX") or {}
        flags = tuple(tx.get(k) for k in flag_keys)
        check("eq-tax-table-tx-rule", flags, D1287_TX)
        check("eq-tax-table-tx-grade", (tx.get("grade"), list(tx.get("exempt_job_types") or []), "§3.294" in str(tx.get("rule_cited"))), ("A", [], True))
        for st, (want, read_on, inferred) in D1312_LOADED.items():
            r = by.get(st) or {}
            check(f"d1312-eq-tax-table-{st.lower()}-rule", (r.get("grade"), tuple(r.get(k) for k in flag_keys), list(r.get("exempt_job_types") or []), str(r.get("read_on")), bool(r.get("url"))), ("B", want, [], read_on, True))
            check(f"d1319-eq-tax-table-{st.lower()}-inferred", list(r.get("inferred") or []), inferred)
        check("d1324-eq-tax-citations", {st: r.get("citation") for st, r in by.items()}, D1324_CITATIONS)
        # D-1319: a third-party haul is not part of the rental price, untaxed in every state.
        check("d1319-eq-tax-no-haul-taxed", sorted(st for st, r in by.items() if r.get("third_party_haul_taxable")), [])
        for st in D1312_NOT_READ:
            r = by.get(st) or {}
            check(f"eq-tax-table-{st.lower()}-not-read", (r.get("grade"), r.get("taxes_rentals"), r.get("waiver_taxable")), ("F", None, None))
        # The bundle's rule: Texas loaded; Arizona listed, not loaded (Georgia until D-1312); Pennsylvania loaded with an
        # operated hire taxed and Ohio loaded (D-1312); California not listed; no state at all.
        rule = await service.rental_tax(session, None, "TX")
        check("eq-tax-bundle-tx", (rule["loaded"], rule["listed"], rule["taxes_rentals"], rule["exempt_job_types"], rule["read_on"]), (True, True, True, [], "2026-11-16"))
        rule = await service.rental_tax(session, None, "LA")
        check("eq-tax-bundle-la", (rule["loaded"], rule["listed"], rule["grade"]), (False, True, "F"))
        rule = await service.rental_tax(session, None, "PA")
        check("d1312-eq-tax-bundle-pa", (rule["loaded"], rule["operated_single_charge_exempt"], rule["grade"]), (True, False, "B"))
        rule = await service.rental_tax(session, None, "OH")
        check("d1312-eq-tax-bundle-oh", (rule["loaded"], rule["waiver_taxable"], rule["read_on"]), (True, True, "2026-11-17"))
        rule = await service.rental_tax(session, None, "AZ")
        check("d1324-eq-tax-bundle-az-citation", rule.get("citation"), "A.R.S. §42-5071")
        check("d1319-eq-tax-bundle-az", (rule["loaded"], rule["grade"], rule["inferred"]), (True, "B", ["operated_single_charge_exempt", "waiver_taxable", "lessor_delivery_taxable"]))
        # D-1319: a project's own rental tax rate, a column of the bid rates; null on every row the migration met.
        nulls = (await session.execute(sql("SELECT count(*) FILTER (WHERE rental_tax_pct IS NOT NULL) FROM estimate_bid_rates"))).scalar_one()
        check("d1319-rental-tax-pct-column", nulls is not None, True)
        rule = await service.rental_tax(session, None, "CA")
        check("eq-tax-bundle-unlisted", (rule["loaded"], rule["listed"]), (False, False))
        rule = await service.rental_tax(session, None, None)
        check("eq-tax-bundle-no-state", (rule["loaded"], rule["state"]), (False, None))
        # The ratios: the settings at the medians of the classes rated for all three periods.
        ratio = (
            await session.execute(
                sql(
                    "SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY rent_week / rent_day),"
                    " percentile_cont(0.5) WITHIN GROUP (ORDER BY rent_4wk / rent_week), count(*)"
                    " FROM eqlib_eq_class WHERE rent_day > 0 AND rent_week > 0 AND rent_4wk > 0 AND retired_in IS NULL"
                )
            )
        ).one()
        check("eq-ratio-medians", (round(float(ratio[0]), 2), round(float(ratio[1]), 2), ratio[2]), (2.9, 2.73, 276))
        stored = dict((await session.execute(sql("SELECT key, value FROM eqlib_eq_setting WHERE key IN ('rent_week_per_day', 'rent_4wk_per_week')"))).all())
        check("eq-ratio-stored", (float(stored["rent_week_per_day"]), float(stored["rent_4wk_per_week"])), (2.9, 2.73))
    # The extras' figures in code (a company's stored rows untouched): waiver 12 %, fee 1.3 % capped $75, delivery by
    # ownership since the founder's D-1289 correction (3; was 2 by class, 1 the dealer); cleaning and refill off.
    v = service.APP_SETTING_VALUES
    check("eq-waiver-default-figure", (v.get("damage_waiver_pct"), v.get("env_fee_pct"), v.get("env_fee_cap"), v.get("rental_delivery_by_dealer")), (12, 1.3, 75, 3))
    check("eq-extras-off-by-default", (v.get("cleaning_fee"), v.get("fuel_refill_per_gal")), (None, None))
    check("eq-extras-settings-listed", all(k in service.APP_SETTINGS for k in ("damage_waiver_pct", "env_fee_pct", "env_fee_cap", "cleaning_fee", "fuel_refill_per_gal", "rental_delivery_by_dealer")), True)
    for kind, work, want in D1287_JOB_TYPES:
        check(f"eq-job-type-{kind}-{work}", service.job_type(kind, work), want)
    # D-1316 Q8: the api refuses a margin over 95 % on save (422), in the founder's words; a markup has no upper limit; a
    # stored row reads back as it is.
    from pydantic import ValidationError

    from app.features.estimate.schemas import MARGIN_REFUSED, BidRates, BidRatesRead

    def refused(**kw: object) -> str | None:
        try:
            BidRates(**kw)
        except ValidationError as e:
            return str(e.errors()[0]["msg"])
        return None

    check("d1319-margin-95-saved", refused(profit_mode="margin", profit_pct="95"), None)
    check("d1319-margin-100-refused", refused(profit_mode="margin", profit_pct="100"), MARGIN_REFUSED)
    check("d1319-markup-150-saved", refused(profit_mode="markup", profit_pct="150"), None)
    check("d1319-margin-read-back", BidRatesRead(profit_mode="margin", profit_pct="100").profit_pct == 100, True)
    for w in wrong:
        print(w)
    print(f"rental tax, extras and ratios (D-1287, D-1312, D-1319, D-1324): {n} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# D-1289 (night run from 2026-11-16, step 1): migration d1289e5b3c40's rows on the bench, each worked from the founder's
# answers and step2/MATERIAL-PICKS-FINAL.md §5 (key, $/LF, grade), and the api's new fields. Read only.
D1289_PIPES = (
    ("pipe:rcp_c76_wall_b:24", "45.49", "B"),
    ("pipe:rcp_c76_wall_b:30", "63.57", "B"),
    ("pipe:rcp_c76_wall_b:36", "91.49", "B"),
    ("pipe:rcp_c76_wall_b:42", "105.85", "B"),
    ("pipe:rcp_c76_wall_b:48", "145.68", "B"),
    ("pipe:rcp_c76_wall_b:54", "171.82", "C"),
    ("pipe:pvc_c900_dr18:8", "17.39", "B"),
    ("pipe:pvc_c900_dr18:6", "10.70", "B"),
    ("pipe:pvc_c900_dr18:12", "39.50", "B"),
    ("pipe:pvc_c900_dr14:12", "43.36", "C"),
    ("pipe:pvc_c900_dr14:8", "20.24", "C"),
    ("pipe:pvc_c900_dr14:6", "13.82", "C"),
    ("pipe:pvc_d3034_sdr26:8", "10.87", "B"),
    ("pipe:pvc_d3034_sdr26:10", "16.97", "B"),
    ("pipe:pvc_d3034_sdr26:12", "24.33", "B"),
    ("pipe:pvc_d3034_sdr26:15", "36.61", "B"),
    ("pipe:di_c151_pc350:8", "41.59", "B"),
    ("pipe:hdpe_f2648_dual_wall:24", "21.47", "A"),
)
# Q14: lowboy, flatbed and trailer classes a third-party hauler; rental-house delivery, the towed units' delivery and the
# assembled crane the dealer; a machine that drives itself no lessor's charge.
D1289_DELIVERY = {
    "self-propelled": "third_party",
    "pickup-towed": "dealer",
    "tilt-trailer": "third_party",
    "flatbed": "third_party",
    "lowboy-legal": "third_party",
    "lowboy-permitted": "third_party",
    "multi-axle-heavy": "third_party",
    "crane-assembled": "dealer",
    "delivered-by-supplier": "dealer",
}


async def d1289() -> int:
    """D-1289: the Texas fee grade, CSS, the 18 pipe rows, delivery by transport class (migration d1289e5b3c40), the FEMA
    edition on each class (Q26), the state's origin in the bundle's rule (Q18) and the jurisdiction setting (Q2). Reads
    the library and the api's code; writes nothing."""
    from decimal import Decimal

    from pydantic import ValidationError
    from sqlalchemy import text as sql

    from app.database import SessionFactory
    from app.features.earthwork.utility_schemas import UtilitySettings
    from app.features.equipment import national, service

    wrong: list[str] = []
    n = 0

    def check(rid: str, got: object, want: object) -> None:
        nonlocal n
        n += 1
        if got != want:
            wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")

    async with SessionFactory() as session:
        await qt_ref.load_async(session, "eqlib_eq_class", "eqlib_eq_rental_tax_state", "eqlib_eq_transport_class", "matlib_mat_default", "matlib_mat_item", "matlib_release")
        tx = (await session.execute(sql("SELECT * FROM eqlib_eq_rental_tax_state WHERE state = 'TX'"))).mappings().one()
        check("d1289-tx-fee-grade", (", B (D-1289);" in tx["note"], ", C;" in tx["note"], tx["rule_cited"].startswith("34 TAC §3.294 (b), "), tx["lessor_fees_taxable"], tx["grade"]), (True, False, True, True, "A"))
        css = (
            await session.execute(
                sql(
                    "SELECT d.unit_price, d.grade, d.sell_unit, d.source_internal, i.name FROM matlib_mat_default d"
                    " JOIN matlib_mat_item i ON i.mat_key = d.mat_key JOIN matlib_release r ON r.id = d.release_id"
                    " WHERE r.title = 'Q4 2026' AND d.mat_key = 'stone:cement_stabilized_sand'"
                )
            )
        ).one()
        check("d1289-css-row", (css[0], css[1], css[2], css[4]), (Decimal("42.1400"), "B", "TON", "Cement-stabilized sand, 1.5 sack per ton of dry sand"))
        check("d1289-css-source", (css[3].startswith("D-1290: 1.5 sack per ton of dry sand, delivered, as of 2026-10"), "pick about $40" in css[3]), (True, True))
        got = dict(
            (k, (str(p.quantize(Decimal("0.01"))), g, s.startswith("D-1290: ")))
            for k, p, g, s in (
                await session.execute(
                    sql(
                        "SELECT d.mat_key, d.unit_price, d.grade, d.source_internal FROM matlib_mat_default d"
                        " JOIN matlib_release r ON r.id = d.release_id WHERE r.title = 'Q4 2026' AND d.mat_key = ANY(:k)"
                    ),
                    {"k": [k for k, _, _ in D1289_PIPES]},
                )
            ).all()
        )
        for key, price, grade in D1289_PIPES:
            check(f"d1289-{key}", got.get(key), (price, grade, True))
        audit = (await session.execute(sql("SELECT detail FROM library_release_audit WHERE library = 'materials' AND actor = 'migration d1289e5b3c40 (D-1289)'"))).scalars().all()
        check("d1289-audit", [(len(d["moves"]), d["css_name"], d["texas_fee_grade"]) for d in audit], [(19, True, True)])
        delivery = dict((await session.execute(sql("SELECT transport_class, delivered_by FROM eqlib_eq_transport_class"))).all())
        check("d1289-delivery-by-class", delivery, D1289_DELIVERY)
        # Q26: each class's FEMA edition, from its owned rate's text.
        years = dict((await session.execute(sql("SELECT equip_key, owned_rate_year FROM eqlib_eq_class"))).all())
        editions = {k: national.fema_edition(y) for k, y in years.items()}
        check("d1289-fema-classes", (sum(1 for e in editions.values() if e == 2025), sum(1 for e in editions.values() if e is None)),(179, len(years) - 179))
        check("d1289-fema-text-forms", (national.fema_edition("FEMA 2025"), national.fema_edition("FEMA 2025 (interpolated)"), national.fema_edition("FEMA 2025 - $ per MILE"), national.fema_edition("2022"), national.fema_edition(None)), (2025, 2025, 2025, None, None))
        nat = await national.load(session)
        check("d1289-fema-bundle", (sum(1 for c in nat.classes.values() if c.get("owned_fema_edition") == 2025), any("owned_rate_year" in c for c in nat.classes.values())), (179, False))
        # Q18: the rule says where the state came from.
        rule = await service.rental_tax(session, None, "TX", "workspace")
        check("d1289-state-from-workspace", (rule["from"], rule["loaded"]), ("workspace", True))
        rule = await service.rental_tax(session, None, None, "none")
        check("d1289-state-from-none", (rule["from"], rule["loaded"]), ("none", False))
    # Q14: the figure in code is "by ownership" (3, the founder's correction; by class is 2); Q2: the jurisdiction, "other".
    check("d1289-delivery-default", service.APP_SETTING_VALUES.get("rental_delivery_by_dealer"), 3)
    check("d1289-jurisdiction-default", (UtilitySettings().jurisdiction, UtilitySettings.model_validate({}).jurisdiction), ("other", "other"))
    check("d1289-jurisdiction-county", UtilitySettings.model_validate({"jurisdiction": "harris_county"}).jurisdiction, "harris_county")
    try:
        UtilitySettings.model_validate({"jurisdiction": "houston"})
        refused = False
    except ValidationError:
        refused = True
    check("d1289-jurisdiction-refused", refused, True)
    for w in wrong:
        print(w)
    print(f"D-1289 library rows and api fields: {n} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


# D-1296 (night run from 2026-11-16 22:47, step 1): migration d1296a7c4e21's row (the fire line's test and flush, one a
# system), the counted fittings' crew-hours on the pipe crew (A22's work, the founder's 0.5 / 1.0 / 2.0), the PIV's and
# the FDC's valve crew (A64, on a fire run its crew), and the project's backfill under pavement. Read only.
async def d1296() -> int:
    """D-1296: the library row, the fittings' crew-hours and their keys, the PIV / FDC crew, the paved-backfill field."""
    from decimal import Decimal

    from pydantic import ValidationError
    from sqlalchemy import text as sql

    from app.database import SessionFactory
    from app.features.earthwork.utility_schemas import UtilitySettings
    from app.features.equipment import production
    from app.features.takeoff.models import TakeoffItem

    wrong: list[str] = []
    n = 0

    def check(rid: str, got: object, want: object) -> None:
        nonlocal n
        n += 1
        if got != want:
            wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")

    async with SessionFactory() as session:
        await qt_ref.load_async(session, "matlib_mat_default", "matlib_mat_item", "matlib_release")
        row = (
            await session.execute(
                sql(
                    "SELECT d.unit_price, d.grade, d.sell_unit, d.source_internal, i.name FROM matlib_mat_default d"
                    " JOIN matlib_mat_item i ON i.mat_key = d.mat_key JOIN matlib_release r ON r.id = d.release_id"
                    " WHERE r.title = 'Q4 2026' AND d.mat_key = 'test:fire_nfpa24'"
                )
            )
        ).one()
        check("d1296-fire-test-row", (row[0], row[1], row[2], row[4]), (Decimal("1350.0000"), "D", "EA", "Fire line hydrostatic test (NFPA 24, 200 psi for 2 h) and flush, a system"))
        check("d1296-fire-test-basis", (row[3].startswith("D-1296 (Q6 c): IntelCost's figure"), "taken as $1,350 a system" in row[3]), (True, True))
        audit = (await session.execute(sql("SELECT detail FROM library_release_audit WHERE library = 'materials' AND actor = 'migration d1296a7c4e21 (D-1296)'"))).scalars().all()
        check("d1296-audit", [d["added"] for d in audit], [["test:fire_nfpa24"]])
        unpriced = (await session.execute(sql("SELECT count(*) FROM matlib_mat_default WHERE mat_key LIKE 'piv:%' OR mat_key LIKE 'fdc:%' OR mat_key LIKE 'spool:%' OR mat_key LIKE 'backflow:%' OR mat_key LIKE 'struct:backflow:8%' OR mat_key LIKE 'struct:backflow:1%'"))).scalar()
        check("d1296-quote-needed-unpriced", unpriced, 0)
    # The counted fittings' crew-hours by nominal, and the nominal read from each key.
    check("d1296-crew-hours", [production.fitting_crew_hours(x) for x in (4, 6, 8, 10, 12, 16, 18, 24, 36)], [0.5, 0.5, 0.5, 1.0, 1.0, 1.0, 2.0, 2.0, 2.0])
    check("d1296-fitting-nominal", [production.fitting_nominal(k) for k in ("bend:pvc_c900:45:8", "tee:pvc_c900:12x12", "tee:ductile_iron:8x6", "spool:fire_riser:8", "bend:x:45:1-1/4")], [8.0, 12.0, 8.0, 8.0, None])
    check("d1296-crew-time-keys", production.CREW_TIME_KEYS, ("restraint_joint:", "bend:", "tee:", "spool:fire_riser:"))
    # A worked line: 2 x 45 at 8 in and 1 tee 12 x 12: 2 x 0.5 + 1 x 1.0 = 2.0 crew-hours.
    check("d1296-line-hours", sum(c * production.fitting_crew_hours(production.fitting_nominal(k) or 0) for k, c in (("bend:pvc_c900:45:8", 2), ("tee:pvc_c900:12x12", 1))), 2.0)

    def item(variant: str) -> TakeoffItem:
        return TakeoffItem(earthwork_role="utility_structure", earthwork_variant=variant, earthwork_region_id="util:fire_water", earthwork_crew=None)

    check("d1296-piv-off-run", production.line_role(item('piv|8" valve')), "utility_structure_valve")
    check("d1296-fdc-off-run", production.line_role(item('fdc|4" inlet')), "utility_structure_valve")
    check("d1296-piv-on-run", (production.run_assembly(item('piv_run|8" valve|pressure')), production.line_role(item('piv_run|8" valve|pressure'))), (("A64", 4.0, "valve"), "utility_pipe_pressure"))
    check("d1296-fdc-on-run", production.run_assembly(item('fdc_run|4" inlet|pressure')), ("A64", 4.0, "valve"))
    check("d1296-hydrant-kept", production.run_assembly(item('hydrant_run|6" valve, 20 LF lead|pressure')), ("A65", 2.5, "hydrant"))
    # Q2: the project's backfill under pavement; null by the jurisdiction.
    check("d1296-paved-default", (UtilitySettings().paved_backfill, UtilitySettings.model_validate({}).paved_backfill), (None, None))
    check("d1296-paved-select", UtilitySettings.model_validate({"paved_backfill": "select"}).paved_backfill, "select")
    try:
        UtilitySettings.model_validate({"paved_backfill": "gravel"})
        refused = False
    except ValidationError:
        refused = True
    check("d1296-paved-refused", refused, True)
    for w in wrong:
        print(w)
    print(f"D-1296 library row and api: {n} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


async def d1538() -> int:
    """D-1538: a site machine keeps its row across Calculates. A Calculate prices the site spreads twice (each on its
    own machines, then the job's pool, D-1115); before D-1538 both passes dropped and made every pooled spread's
    machines again, so each Calculate gave them new uuids and the delete took the estimator's usage inputs on them
    (project_equipment_usage, ON DELETE CASCADE). On the throwaway "zz MyEq project", rolled back: an excavator line
    set written twice, a usage input put on a pooled machine between the two."""
    from sqlalchemy import select

    from app.database import SessionFactory
    from app.features.drawing.models import DrawingSheet
    from app.features.earthwork import lines as earthwork_lines
    from app.features.earthwork.schemas import LineWrite
    from app.features.estimate.models import ProjectEquipmentResource, ProjectEquipmentUsage, TakeoffCostComponent
    from app.features.project.models import Project

    lines = [
        LineWrite(region_id="qt:grade", role="cut", name="Cut", quantity=1200.0, unit="BCY", builder="grading"),
        LineWrite(region_id="qt:grade", role="fill", name="Fill", quantity=800.0, unit="CCY", builder="grading"),
        LineWrite(region_id="qt:grade", role="cut_export", name="Cut to export", quantity=400.0, unit="BCY", builder="grading"),
    ]
    wrong: list[str] = []
    n = 0

    def check(rid: str, got: object, want: object) -> None:
        nonlocal n
        n += 1
        if got != want:
            wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")

    async with SessionFactory() as session:
        try:
            project = await session.scalar(select(Project).where(Project.name == "zz MyEq project"))
            sheet = await session.scalar(select(DrawingSheet).where(DrawingSheet.project_id == project.id)) if project else None
            if project is None or sheet is None:
                print("FAIL  d1538: the throwaway project zz MyEq project (or its sheet) is missing")
                return 1
            pid, wid, sid, uid = project.id, project.workspace_id, sheet.id, project.created_by_id

            async def calculate() -> None:
                await earthwork_lines.write_lines(wid, session, project=project, sheet_id=sid, layer_id=None, user_id=uid, lines=lines)
                await session.flush()
                session.expire_all()
                await session.refresh(project)

            async def site() -> dict[tuple[int | None, int | None], ProjectEquipmentResource]:
                rows = await session.scalars(
                    select(ProjectEquipmentResource).where(ProjectEquipmentResource.project_id == pid, ProjectEquipmentResource.eq_site_activity_id.is_not(None))
                )
                return {(r.eq_site_activity_id, r.eq_site_position): r for r in rows}

            async def links() -> list[str]:
                rows = await session.scalars(
                    select(TakeoffCostComponent.eq_resource_uuid).where(TakeoffCostComponent.project_id == pid, TakeoffCostComponent.eq_resource_uuid.is_not(None))
                )
                return sorted(str(u) for u in rows)

            await calculate()
            first = await site()
            pooled = next((r for r in first.values() if r.eq_period == "pool"), None)
            check("d1538-pooled-machine", pooled is not None, True)
            if pooled is not None:
                pooled_id, pooled_uuid = pooled.id, pooled.uuid
                host = await session.scalar(
                    select(TakeoffCostComponent.takeoff_item_id).where(TakeoffCostComponent.project_id == pid, TakeoffCostComponent.eq_resource_uuid == pooled_uuid)
                )
                check("d1538-pooled-has-a-line", host is not None, True)
                if host is not None:
                    session.add(ProjectEquipmentUsage(workspace_id=wid, resource_id=pooled_id, takeoff_item_id=host, last_share=0.123, usage_hours_override=7))
                    await session.flush()
                uuids = {k: r.uuid for k, r in first.items()}
                linked = await links()
                await calculate()
                second = await site()
                check("d1538-same-machines", sorted(map(str, second)), sorted(map(str, uuids)))
                check("d1538-uuids-kept", [k for k, r in second.items() if uuids.get(k) != r.uuid], [])
                now = await links()
                check("d1538-lines-still-linked", (len([u for u in linked if u not in now]), len([u for u in now if u not in linked])), (0, 0))
                usage = (await session.execute(select(ProjectEquipmentUsage).join(ProjectEquipmentResource, ProjectEquipmentResource.id == ProjectEquipmentUsage.resource_id).where(ProjectEquipmentResource.project_id == pid))).scalars().all()
                check(
                    "d1538-usage-kept",
                    [(u.resource_id, u.takeoff_item_id, float(u.last_share or 0), float(u.usage_hours_override or 0)) for u in usage if u.resource_id == pooled_id],
                    [(pooled_id, host, 0.123, 7.0)],
                )
        finally:
            await session.rollback()
    for w in wrong:
        print(w)
    print(f"D-1538 site machines kept across Calculates: {n} rows, {'all right' if not wrong else f'{len(wrong)} wrong'}")
    return 1 if wrong else 0


def main() -> None:
    if sys.argv[1:] == ["d1538"]:
        import asyncio

        sys.exit(asyncio.run(d1538()))
    if sys.argv[1:] == ["d1296"]:
        import asyncio

        sys.exit(asyncio.run(d1296()))
    if sys.argv[1:] == ["d1289"]:
        import asyncio

        sys.exit(asyncio.run(d1289()))
    if sys.argv[1:] == ["d1287"]:
        import asyncio

        sys.exit(asyncio.run(d1287()))
    if sys.argv[1:] == ["d1286"]:
        sys.exit(d1286())
    if sys.argv[1:] == ["answers"]:
        sys.exit(answers())
    if sys.argv[1:] == ["prices"]:
        sys.exit(prices())
    if sys.argv[1:] == ["orders"]:
        sys.exit(orders())
    if sys.argv[1:] == ["prepare"]:
        sys.exit(prepare())
    if sys.argv[1:] == ["parents"]:
        import asyncio

        sys.exit(asyncio.run(parents()))
    if sys.argv[1:] == ["hidden"]:
        import asyncio

        sys.exit(asyncio.run(hidden()))
    if sys.argv[1:] == ["rebuild"]:
        import asyncio

        sys.exit(asyncio.run(rebuild()))
    if sys.argv[1:] == ["roles"]:
        sys.exit(roles())
    if sys.argv[1:] == ["wages"]:
        sys.exit(wages())
    if sys.argv[1:] == ["prevailing"]:
        sys.exit(prevailing())
    if sys.argv[1:] == ["union"]:
        sys.exit(union())
    if sys.argv[1:] == ["typed"]:
        sys.exit(typed())
    if sys.argv[1:] == ["onsite"]:
        sys.exit(onsite())
    if sys.argv[1:] == ["pool"]:
        sys.exit(pooled())
    cases = json.load(sys.stdin)
    if sys.argv[1:] == ["scaleundo"]:
        import asyncio

        print(json.dumps(asyncio.run(scale_undo(cases))))
        return
    if sys.argv[1:] == ["fxsystem"]:
        print(json.dumps([{"id": c["id"], "value": fx_system(c)} for c in cases]))
        return
    if sys.argv[1:] == ["subitems"]:
        print(json.dumps([{"id": c["id"], "value": subitem(c)} for c in cases]))
        return
    if sys.argv[1:] == ["seed"]:
        print(json.dumps([{"id": c["id"], "value": seed(c)} for c in cases]))
        return
    if sys.argv[1:] == ["credits"]:
        print(json.dumps([{"id": c["id"], "value": credit(c)} for c in cases]))
        return
    if sys.argv[1:] == ["site"]:
        print(json.dumps([{"id": c["id"], "value": site_row(c)} for c in cases]))
        return
    if sys.argv[1:] == ["register"]:
        print(json.dumps([{"id": c["id"], "value": registration(c)} for c in cases]))
        return
    print(json.dumps([{"id": c["id"], "value": figure(c)} for c in cases]))


if __name__ == "__main__":
    main()
