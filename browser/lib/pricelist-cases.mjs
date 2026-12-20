// Price list pick rows (F57 Phase 1, D-1528; docs/tasks/material_lists_tasks.md §4). Each row is a price list item,
// its node's defaults, the pick's options and the line's quantity. The browser makes the components with the app's own
// `lib/estimate/listComponent` (the pick's conversion: QTY / coverage, the unit-mismatch factor, waste % from the item
// or its node, round up to whole buy units, the price at cost, the fittings allowance), then prices them with
// `lib/estimate/components` and `costing.pricedMaterial` (line wastage 0: a pick carries its own). The answers are
// worked by hand in the comment beside each row: the formulas, the names, the buy units bought and the money, to the cent.
// The pricing order and the manufacturer lock are the api's (drives/qt-pricelists-d1528.py).

const base = { sell_unit: "EA", unit_price: 0, manufacturer: null, product: null, size_spec: null, coverage: null, takeoff_unit: null, round_whole: true, waste_pct: null, fittings_pct: null };
const item = (fields) => ({ mat_key: fields.mat_key ?? "k", name: fields.name ?? "Item", ...base, ...fields });

export const PRICELIST_CASES = [
  // 1,000 SF of sheathing; a 4x8 sheet covers 32 SF at $42, waste 10 %: 1,000 / 32 = 31.25, + 10 % = 34.375, up to 35
  // sheets: 35 x $42 = $1,470.
  {
    id: "pl-1-sheet-sf",
    item: item({ name: "Plywood", size_spec: "4x8x3/4", sell_unit: "SHEET", unit_price: 42, coverage: 32, takeoff_unit: "SF", waste_pct: 10 }),
    qty: 1000,
    hostUnit: "SF",
    expect: { formulas: ["QTY / 32"], names: ["Plywood 4x8x3/4"], bought: [35], money: 1470, mismatch: null },
  },
  // 410 LF of pipe; a 20 ft stick at $30, no waste of its own, the node's 5 % and fittings 10 %: 410 / 20 = 20.5,
  // + 5 % = 21.525, up to 22 sticks = $660; the allowance on the 22 bought sticks (D-1529 7) x $3.00 = $66. $726.00.
  {
    id: "pl-2-stick-node-waste-fittings",
    item: item({ name: "PVC pipe 2 in", sell_unit: "STICK", unit_price: 30, coverage: 20, takeoff_unit: "LF" }),
    node: { waste_pct: 5, fittings_pct: 10 },
    opts: { fittings: true },
    qty: 410,
    hostUnit: "LF",
    expect: { formulas: ["QTY / 20", "QTY / 20"], names: ["PVC pipe 2 in", "Fittings allowance (10 % of PVC pipe 2 in)"], bought: [22, 22], money: 726, prices: [30, 3], mismatch: null },
  },
  // The founder's smoke line (D-1529 7): 521.33 LF / 20 = 26.0665, + 5 % = 27.37, up to 28 sticks = $840; the allowance
  // 10 % of the 28 bought, 28 x $3.00 = $84.00 (it was 27.37 x $3 = $82.11). $924.00.
  {
    id: "pl-2b-fittings-on-bought",
    item: item({ name: "PVC pipe 2 in", sell_unit: "STICK", unit_price: 30, coverage: 20, takeoff_unit: "LF", waste_pct: 5, fittings_pct: 10 }),
    node: null,
    opts: { fittings: true },
    qty: 521.33,
    hostUnit: "LF",
    expect: { formulas: ["QTY / 20", "QTY / 20"], names: ["PVC pipe 2 in", "Fittings allowance (10 % of PVC pipe 2 in)"], bought: [28, 28], money: 924, prices: [30, 3], mismatch: null },
  },
  // The same pipe with the allowance unticked: one component, $660.
  {
    id: "pl-2n-no-fittings",
    item: item({ name: "PVC pipe 2 in", sell_unit: "STICK", unit_price: 30, coverage: 20, takeoff_unit: "LF" }),
    node: { waste_pct: 5, fittings_pct: 10 },
    opts: { fittings: false },
    qty: 410,
    hostUnit: "LF",
    expect: { formulas: ["QTY / 20"], names: ["PVC pipe 2 in"], bought: [22], money: 660, mismatch: null },
  },
  // The item's own 12 % fittings wins over the node's 10 %; its own waste 0 % over the node's 5 %: 400 / 20 = 20 sticks
  // = $600; the allowance 20 x $3.60 = $72. $672.
  {
    id: "pl-3-item-over-node",
    item: item({ name: "Copper L 3/4", sell_unit: "STICK", unit_price: 30, coverage: 20, takeoff_unit: "LF", waste_pct: 0, fittings_pct: 12 }),
    node: { waste_pct: 5, fittings_pct: 10 },
    opts: { fittings: true },
    qty: 400,
    hostUnit: "LF",
    expect: { formulas: ["QTY / 20", "QTY / 20"], names: ["Copper L 3/4", "Fittings allowance (12 % of Copper L 3/4)"], bought: [20, 20], money: 672, prices: [30, 3.6], mismatch: null },
  },
  // Round up off: 500 SF of thinset at 90 SF a bag, $18, waste 0: 5.5556 bags, not rounded: 500 / 90 x 18 = $100.00.
  {
    id: "pl-4-no-round",
    item: item({ name: "Thinset", sell_unit: "BAG", unit_price: 18, coverage: 90, takeoff_unit: "SF", round_whole: false, waste_pct: 0 }),
    qty: 500,
    hostUnit: "SF",
    expect: { formulas: ["QTY / 90"], names: ["Thinset"], bought: [500 / 90], money: 100, mismatch: null },
  },
  // The unit-mismatch question: board in SF on a wall run in LF, 9 SF to the LF (a 9 ft wall). 120 LF x 9 = 1,080 SF /
  // 32 = 33.75, up to 34 sheets x $14 = $476.
  {
    id: "pl-5-mismatch-factor",
    item: item({ name: "Gypsum board", sell_unit: "SHEET", unit_price: 14, coverage: 32, takeoff_unit: "SF", waste_pct: 0 }),
    opts: { factor: 9 },
    qty: 120,
    hostUnit: "LF",
    expect: { formulas: ["QTY * 9 / 32"], names: ["Gypsum board"], bought: [34], money: 476, mismatch: { item: "SF", line: "LF" } },
  },
  // Coverage left blank (1): 7 EA at $12.50, whole units: 7 x 12.5 = $87.50. No takeoff unit: no question.
  {
    id: "pl-6-each",
    item: item({ name: "Hose bibb", unit_price: 12.5 }),
    qty: 7,
    hostUnit: "EA",
    expect: { formulas: ["QTY"], names: ["Hose bibb"], bought: [7], money: 87.5, mismatch: null },
  },
  // Stone by the ton on a CY takeoff, 1 TON = 0.7 CY: 35 / 0.7 = 50 tons exactly (float 50.000000000000007 must not buy
  // 51), x $28 = $1,400.
  {
    id: "pl-7-ton-per-cy",
    item: item({ name: "#57 stone", sell_unit: "TON", unit_price: 28, coverage: 0.7, takeoff_unit: "CY", waste_pct: 0 }),
    qty: 35,
    hostUnit: "CY",
    expect: { formulas: ["QTY / 0.7"], names: ["#57 stone"], bought: [50], money: 1400, mismatch: null },
  },
  // Units compared without case: "sf" item on an "SF" line asks nothing.
  {
    id: "pl-8-unit-case",
    item: item({ name: "Batt insulation", sell_unit: "BAG", unit_price: 40, coverage: 100, takeoff_unit: "sf", waste_pct: 0 }),
    qty: 250,
    hostUnit: "SF",
    expect: { formulas: ["QTY / 100"], names: ["Batt insulation"], bought: [3], money: 120, mismatch: null },
  },
];

export async function runPriceList(page) {
  return page.evaluate(async (cases) => {
    const pick = await import("/src/lib/estimate/listComponent.ts");
    const comps = await import("/src/lib/estimate/components.ts");
    const costing = await import("/src/lib/estimate/costing.ts");
    return cases.map((c) => {
      try {
        const made = pick.pickedComponents(c.item, c.node ?? null, c.opts ?? {});
        const priced = made.map((m, i) => {
          const r = { id: `pl-${i}`, takeoff_item_id: "host", kind: "material", position: i, crew: null, production_rate: null, production_basis: null, crew_day_hours: null, equip_rate: null, equip_basis: null, duration_formula: null, mob_demob: null, sub_calc: null, quote_amount: null, unit_rate: null, pricing_mode: "unit", ...m };
          return costing.pricedMaterial(comps.evaluateComponent(r, { parent: 0, qty: c.qty }), 0);
        });
        return {
          formulas: made.map((m) => m.qty_formula),
          names: made.map((m) => m.name),
          prices: made.map((m) => m.unit_price),
          bought: priced.map((p) => p.qty),
          money: priced.reduce((t, p) => t + p.total, 0),
          mismatch: pick.unitMismatch(c.item, c.hostUnit),
        };
      } catch (error) {
        return { error: String(error?.message ?? error) };
      }
    });
  }, PRICELIST_CASES);
}

export function checkPriceList(answers, wrong) {
  for (const [i, c] of PRICELIST_CASES.entries()) {
    const a = answers?.[i];
    if (!a || a.error) {
      wrong.push(`${c.id}: ${a?.error ?? "no answer"}`);
      continue;
    }
    const e = c.expect;
    if (JSON.stringify(a.formulas) !== JSON.stringify(e.formulas)) wrong.push(`${c.id}: formulas ${JSON.stringify(a.formulas)}, expected ${JSON.stringify(e.formulas)}`);
    if (JSON.stringify(a.names) !== JSON.stringify(e.names)) wrong.push(`${c.id}: names ${JSON.stringify(a.names)}, expected ${JSON.stringify(e.names)}`);
    if (e.prices && a.prices.some((p, k) => Math.abs(p - e.prices[k]) > 1e-9)) wrong.push(`${c.id}: prices ${a.prices}, expected ${e.prices}`);
    if (a.bought.length !== e.bought.length || a.bought.some((q, k) => Math.abs(q - e.bought[k]) > 1e-9)) wrong.push(`${c.id}: bought ${a.bought}, expected ${e.bought}`);
    if (Math.abs(a.money - e.money) > 0.005) wrong.push(`${c.id}: $${a.money}, expected $${e.money}`);
    if (JSON.stringify(a.mismatch) !== JSON.stringify(e.mismatch)) wrong.push(`${c.id}: unit question ${JSON.stringify(a.mismatch)}, expected ${JSON.stringify(e.mismatch)}`);
  }
}
