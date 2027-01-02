/**
 * The Bid Form in the runner (F60, D-1623): the six-item job of `bidform-cases.mjs` as one bundle through the
 * takeoff-runner's POST /estimate, its mobilization a general requirement spread over the items. The runner prices the
 * lines itself (material per unit, so 4,750.50 SF × 1.10 is 5,225.55), then the form: the same cents as the grid's rows,
 * with the app's own bond: bid 223,233.49, form 232,327.28. Posted a second time with the markups as lines under the
 * items: 232,277.86. Test figures, not a starter set: every rate, price and percent here is invented.
 */

import { postJson, RUNNER_BUNDLE } from "./genreq-runner-cases.mjs";

const U = (n) => `00000000-0000-4000-8000-${String(n).padStart(12, "0")}`;
const BASE_LAYER = U(1);
const NODE = U(103);
const SECTION = U(700);
const FORM = { uuid: U(701), markups_mode: "inside", qty_rule: "a", rounding: "cents", qty_tolerance_pct: "5.00", notes: null, revision: 1, updated_at: "2027-01-02T00:00:00Z" };
const SIX = [
  ["1", "LS", "1", 1, 8000],
  ["2A", "SF", "1", 1, 2.5],
  ["2B", "SF", "5000", 4750.5, 1.1],
  ["3", "SF", "12000", 12000, 1.1],
  ["4", "SF", "18000", 17200, 8.5],
  ["5", "SF", "4200", 4190.4, 1.1],
];
const { fields, geometry_fields, dimension_fields } = RUNNER_BUNDLE.items;
const row = (uuid, name, unit, qty, origin, position) => {
  const all = { uuid, name, type: "count", unit, color: "#888888", folder_uuid: null, class_folder_uuid: null, layer_uuid: BASE_LAYER, parent_uuid: null, effective_quantity: qty, multiplier: 1, position, created_at: "2027-01-02T00:00:00Z", classification_ref_id: NODE, is_reference: false, sheet_uuids: [], sheet_uuid: null, formula_qty: null, is_stale: false, origin, source_type: "manual", geometries: [], dimensions: [] };
  return fields.map((f) => all[f]);
};
const lineOf = (n) => U(710 + n);
const itemOf = (n) => U(720 + n);
const MOB = U(719);

export const bidFormBundle = (form = {}) => ({
  ...RUNNER_BUNDLE,
  project: { ...RUNNER_BUNDLE.project, uuid: U(1002), name: "QT bid form" },
  items: { fields, geometry_fields, dimension_fields, rows: [...SIX.map(([name, unit, , qty], i) => row(lineOf(i), `Line ${name}`, unit, qty, "manual", i + 1)), row(MOB, "Mobilization", "LS", 1, "general_requirement", 9)] },
  layers: [{ uuid: BASE_LAYER, name: "Base Bid", position: 0, is_default: true, parent_uuid: null, multiplier: 1 }],
  costs: { lines: SIX.map(([, , , , rate], i) => ({ item_uuid: lineOf(i), unit_material_cost: rate })), unit_wastage: {} },
  bid: { tax_pct: "0", overhead_pct: "20", profit_pct: "0", bond_pct: "1.5", extra: [] },
  genreq: {
    ...RUNNER_BUNDLE.genreq,
    project: {
      ...RUNNER_BUNDLE.genreq.project,
      layers: [{ layer_uuid: BASE_LAYER, name: "Base Bid", bid_role: "base", alternate_kind: null }],
      deltas: [],
      lines: [{ item_uuid: MOB, driver: { item_uuid: MOB, driver_kind: "amount", template_key: null, time_scope_layer_uuid: null, params: { amount: 6000 }, state: "on", typed_over: false, computed: {}, updated_at: null } }],
    },
  },
  bid_form: {
    form: { ...FORM, ...form },
    sections: [{ uuid: SECTION, name: "Base Bid", kind: "base", alternate_kind: null, adds_to_total: true, position: 0, layer_uuids: [BASE_LAYER] }],
    items: SIX.map(([number, unit, owner_qty], i) => ({ uuid: itemOf(i), section_uuid: SECTION, number, description: `Item ${number}`, unit, owner_qty, is_heading: false, remarks: null, fixed_amount: null, takes_spread: true, qty_rule_override: null, takeoff_qty_mode: "auto", conversion_factor: null, typed_takeoff_qty: null, typed_unit_price: null, pay_item_uuid: null, position: i, source: "typed" })),
    links: SIX.map((_, i) => ({ item_uuid: lineOf(i), bid_item_uuid: itemOf(i), disposition: "linked", counts_in_qty: null, pin_section_uuid: null, reason: null })),
    excluded_layer_uuids: [],
  },
});

const cent = (got, want) => typeof got === "number" && Math.abs(got - want) < 0.005;

/** `{skipped}` when the runner cannot be reached or refuses (the table fails on it), else `{wrong, figures, app_commit}`. */
export async function runBidFormRunnerRows(base = process.env.RUNNER_URL ?? "http://takeoff-runner:8700") {
  const wrong = [];
  let figures = 0;
  let app_commit = "unknown";
  const is = (name, got, want) => {
    figures += 1;
    if (typeof want === "number" ? !cent(got, want) : got !== want) wrong.push(`${name}: ${got}, expected ${want}`);
  };
  for (const [name, form] of [["inside", {}], ["bottom", { markups_mode: "bottom" }]]) {
    let answer;
    try {
      answer = await postJson(`${base}/estimate`, { bundle: bidFormBundle(form) });
    } catch (e) {
      return { skipped: `the runner is not reachable at ${base}: ${e.message}` };
    }
    if (answer.status !== 200 || !answer.body) return { skipped: `the runner answered ${answer.status}: ${(answer.text ?? JSON.stringify(answer.body)).slice(0, 200)}` };
    app_commit = answer.body.app_commit ?? app_commit;
    const f = answer.body.bid_form;
    if (!f) {
      wrong.push(`${name}: no bid_form in the runner's answer`);
      continue;
    }
    const [section] = f.sections;
    const unit = (i) => section.items[i]?.unit_price;
    is(`${name}.bid`, answer.body.totals.bid.total, 223233.49);
    is(`${name}.estimate_total`, f.estimate_total, 223233.49);
    is(`${name}.finished`, f.finished, true);
    if (name === "inside") {
      is("inside.total", f.total, 232327.28);
      is("inside.quantity", f.tie_out.quantity_differences, 8923.68);
      is("inside.rounding", f.tie_out.rounding, 170.11);
      is("inside.spread", section.spread.reduce((t, s) => t + s.amount, 0), 7309.65);
      for (const [i, want] of [10076.13, 3.15, 1.39, 1.39, 10.71, 1.39].entries()) is(`inside.unit.${SIX[i][0]}`, unit(i), want);
    } else {
      is("bottom.total", f.total, 232277.86);
      is("bottom.items", section.items_total, 190661.41);
      is("bottom.overhead", section.bottom_lines.find((b) => b.key === "overhead")?.at_owner, 38132.28);
      is("bottom.bond", section.bottom_lines.find((b) => b.key === "bond")?.at_owner, 3484.17);
      is("bottom.unit.1", unit(0), 8270.82);
      is("bottom.unit.4", unit(4), 8.79);
    }
  }
  return { wrong, figures, app_commit };
}
