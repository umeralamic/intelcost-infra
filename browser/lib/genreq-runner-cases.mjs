/**
 * General requirements in the runner (F59 step c3, D-1594): one synthetic bundle the quantity table posts to the
 * takeoff-runner (`POST /estimate`, the compose network), and the cents its two passes must give, the same hand-worked
 * figures the c1 rows hold (`genreq-cases.mjs`), so the grid's engine and the runner's are checked against one answer.
 * Test figures, not a starter set: every rate, price and percent here is invented.
 *
 * The estimate: a base bid with a 1,000 SF slab (0.5 MH/SF at 40.00, material 10.00/SF: labor 20,000.00, material
 * 10,000.00), an alternate with a 200 SF slab (material 5.00/SF: 1,000.00), a plain manual line filed under the flagged
 * Division 01 (the marker: priced as typed, 200.00, out of every percent basis), and the general requirement lines:
 *   staff 14 WK × 40 h × (50.00 + 0.25 × 90.00)   40,600.00   supervision hours 700, no overtime, burden once
 *   toilets 2 × 120.00 ÷ 4 × 14 WK                   840.00
 *   toilets by price key (the workspace price)       840.00
 *   permit 1.25% of the base bid's direct cost        375.00   1.25% × 30,000.00: the marker and the alternate left out
 *   mobilization 64 h × the laborer's 32.00 + 1,200 3,248.00   the rate from the wage set's crafts
 *   small tools 3% of direct labor                    600.00   3% × 20,000.00
 *   blueprints 1 sheet × 4 × 5.00                       20.00   a quantity line, the sheet count, the template's kind
 *   final cleaning 12,000 SF × 0.10                  1,200.00   the project's gross area, the template's subcontract
 *   builder's risk 1,850 off                              off   nothing priced, Qty blank
 *   field office, no rate                    needs a basis   "needs a rate"
 *   waste hauls 12 field weeks × 110.00            1,320.00   D-1618: the duration's field weeks, not its 14 priced
 *   water truck on earthwork weeks          needs a basis   no schedule, and the project is not a site job
 *   the alternate's staff 2 WK × 1,000.00            2,000.00   the alternate's weeks_added alone
 *   general liability 1% of the bid total          in the bid   D-1592: no cost on the line; the bid summary's gross-up
 * Direct cost 82,243.00; labor 64,648.00 of which staff 42,600.00; man hours 1,344; overtime at 6 days of 8 h (48 h a
 * week, 8 at time and a half): half the rate on 8/48 of the labor that is not staff: 22,048.00 ÷ 12 = 1,837.33. The bid
 * (no rates, every markup 0): (82,243.00 + 1,837.33) ÷ 0.99 = 84,929.63, of which the liability line is 849.30.
 */

import { request } from "node:http";

const U = (n) => `00000000-0000-4000-8000-${String(n).padStart(12, "0")}`;
export const L_BASE = U(1);
export const L_ALT = U(2);
export const N_01 = U(101);
export const N_03 = U(103);
export const S_1 = U(201);
const I_SLAB = U(301);
const I_ALT = U(302);
const I_MARKER = U(303);
const G = {
  staff: U(401),
  toilets: U(402),
  toiletsKey: U(403),
  permit: U(404),
  mob: U(405),
  tools: U(406),
  blueprints: U(407),
  clean: U(408),
  off: U(409),
  norate: U(410),
  altStaff: U(411),
  liability: U(412),
  hauls: U(413),
  water: U(414),
};

const FIELDS = ["uuid", "name", "type", "unit", "color", "folder_uuid", "class_folder_uuid", "layer_uuid", "parent_uuid", "effective_quantity", "multiplier", "position", "created_at", "classification_ref_id", "is_reference", "sheet_uuids", "sheet_uuid", "formula_qty", "is_stale", "origin", "source_type", "geometries", "dimensions"];
let position = 0;
const item = (uuid, name, type, unit, qty, node, layer, origin, sheet = null) => {
  position += 1;
  const row = { uuid, name, type, unit, color: "#888888", folder_uuid: null, class_folder_uuid: null, layer_uuid: layer, parent_uuid: null, effective_quantity: qty, multiplier: 1, position, created_at: "2027-01-01T00:00:00Z", classification_ref_id: node, is_reference: false, sheet_uuids: sheet ? [sheet] : [], sheet_uuid: sheet, formula_qty: null, is_stale: false, origin, source_type: "manual", geometries: [], dimensions: [] };
  return FIELDS.map((f) => row[f]);
};
const gr = (uuid, name, unit, qty) => item(uuid, name, "count", unit, qty, N_01, L_BASE, "general_requirement");

const driver = (item_uuid, driver_kind, params, extra = {}) => ({ item_uuid, driver: { item_uuid, driver_kind, template_key: null, time_scope_layer_uuid: null, params, state: "on", typed_over: false, computed: {}, updated_at: null, ...extra } });

export const RUNNER_BUNDLE = {
  project: { uuid: U(1001), name: "QT general requirements", currency: "USD", unit_system: "imperial", classification_system: "csi", gross_sf: 12000 },
  items: {
    fields: FIELDS,
    geometry_fields: ["uuid", "sheet_uuid", "geom_type", "vertices_json", "shape_meta"],
    dimension_fields: ["local_key", "name", "value", "position"],
    rows: [
      item(I_SLAB, "Slab on grade", "sf", "SF", 1000, N_03, L_BASE, "drawing", S_1),
      item(I_ALT, "Alternate slab", "sf", "SF", 200, N_03, L_ALT, "drawing", S_1),
      item(I_MARKER, "Plain line under Division 01", "count", "EA", 2, N_01, L_BASE, "manual"),
      gr(G.staff, "Superintendent and project manager", "WK", 14),
      gr(G.toilets, "Portable toilets", "WK", 14),
      gr(G.toiletsKey, "Portable toilets at the workspace price", "WK", 14),
      gr(G.permit, "Permit fee", "LS", 1),
      gr(G.mob, "Mobilization", "LS", 1),
      gr(G.tools, "Small tools and consumables", "LS", 1),
      gr(G.blueprints, "Blueprints", "EA", 0),
      gr(G.clean, "Final cleaning", "SF", 0),
      gr(G.off, "Builder's risk", "LS", 0),
      gr(G.norate, "Field office", "WK", 0),
      gr(G.liability, "General liability", "LS", 1),
      gr(G.hauls, "Waste hauls", "WK", 12),
      gr(G.water, "Water truck", "WK", 0),
      item(G.altStaff, "Alternate's superintendent", "count", "WK", 2, N_01, L_ALT, "general_requirement"),
    ],
  },
  folders: [],
  layers: [
    { uuid: L_BASE, name: "Base Bid", position: 0, is_default: true, parent_uuid: null, multiplier: 1 },
    { uuid: L_ALT, name: "Alternate 1", position: 1, is_default: false, parent_uuid: null, multiplier: 1 },
  ],
  sheets: [{ uuid: S_1, sheet_number: "A1", sheet_name: "Plan", page_number: 1, width_pt: 612, height_pt: 792, has_calibration: true, feet_per_norm: 100, viewports: [] }],
  variables: [],
  nodes: [
    { uuid: N_01, parent_uuid: null, system: "csi", code: "01", name: "General Requirements", general_requirements: true },
    { uuid: N_03, parent_uuid: null, system: "csi", code: "03", name: "Concrete" },
  ],
  scopes: [],
  subcontractors: [],
  packages: [],
  costs: {
    lines: [
      { item_uuid: I_SLAB, unit_man_hours: 0.5, hourly_wage: 40, unit_material_cost: 10 },
      { item_uuid: I_ALT, unit_material_cost: 5 },
      { item_uuid: I_MARKER, unit_material_cost: 100 },
    ],
    unit_wastage: {},
  },
  components: [],
  spreads: [],
  equipment: { resources: [], usage: [] },
  bid: null,
  wages: {
    current: { wage_set: null, crafts: [{ craft_code: "LAB", craft_name: "Laborer", rate: 32, origin: "typed", burden_pct: null }], crews: [], labor_burden_pct: null },
    overtime: { overtime: true, overtime_daily: false, days_per_week: 6, has_set: true },
  },
  library: null,
  production: null,
  earthwork_results: [],
  pay_items: [],
  latest_release: null,
  today: "2027-01-01",
  genreq: {
    project: {
      settings: { enabled: true, mode: "built_up", home_layer_uuid: null },
      duration: { field_weeks: "12.00", startup_weeks: "1.00", closeout_weeks: "1.00", float_weeks: "2.00", contract_time_weeks: "16.00", days_per_week: null, hours_per_day: null },
      layers: [
        { layer_uuid: L_BASE, name: "Base Bid", bid_role: "base", alternate_kind: null },
        { layer_uuid: L_ALT, name: "Alternate 1", bid_role: "alternate", alternate_kind: "additive" },
      ],
      deltas: [{ layer_uuid: L_ALT, weeks_added: "2.00", source: "typed" }],
      lines: [
        driver(G.staff, "time", { staff: [{ role: "Superintendent", share: 1, weekly_cost: 2000 }, { role: "Project manager", share: 0.25, weekly_cost: 3600 }] }),
        driver(G.toilets, "time", { rate: 120, rate_unit: "4_weeks", count: 2 }),
        driver(G.toiletsKey, "time", { price_key: "proof_toilets", count: 2 }),
        driver(G.permit, "percent", { basis: "direct_cost", percent: 1.25 }),
        driver(G.mob, "one_time", { labor_hours: 64, fees: 1200, visits: 1 }),
        driver(G.tools, "percent", { basis: "direct_labor", percent: 3 }),
        driver(G.blueprints, "quantity", { basis: "sheets", factor: 4, rate: 5 }, { template_key: "blueprints" }),
        driver(G.clean, "quantity", { basis: "gross_sf", rate: 0.1 }, { template_key: "final_cleaning" }),
        driver(G.off, "amount", { amount: 1850 }, { state: "off" }),
        driver(G.norate, "time", { count: 1 }),
        driver(G.hauls, "time", { rate: 110, rate_unit: "week", weeks_of: "field", cost_kind: "other" }),
        driver(G.water, "time", { rate: 500, rate_unit: "week", weeks_of: "earthwork" }),
        driver(G.liability, "percent", { basis: "bid", percent: 1 }),
        driver(G.altStaff, "time", { staff: [{ role: "Superintendent", share: 1, weekly_cost: 1000 }] }),
      ],
    },
    workspace: {
      templates: [
        { key: "blueprints", cost_kind: "material" },
        { key: "final_cleaning", cost_kind: "subcontract" },
      ],
      prices: [{ key: "proof_toilets", unit: "4_weeks", rate: "120.0000" }],
    },
  },
};

/** What the runner must answer, line by line (`lines[].item_uuid`), and in its totals. */
export const RUNNER_EXPECT = {
  lines: [
    { item: I_SLAB, name: "slab", qty: 1000, unit: "SF", item_cost: 30000, labor_cost: 20000, man_hours: 500, gr: null },
    { item: I_ALT, name: "alternate slab", qty: 200, unit: "SF", item_cost: 1000, gr: null },
    { item: I_MARKER, name: "marker line", qty: 2, unit: "EA", item_cost: 200, gr: null },
    { item: G.staff, name: "staff", qty: 14, unit: "WK", item_cost: 40600, labor_cost: 40600, man_hours: 700, gr: { state: "calculated", note: null, staff: true } },
    { item: G.toilets, name: "toilets", qty: 14, unit: "WK", item_cost: 840, equipment_cost: 840, gr: { state: "calculated", note: null, staff: false } },
    { item: G.toiletsKey, name: "toilets by price key", qty: 14, unit: "WK", item_cost: 840, equipment_cost: 840, gr: { state: "calculated", note: null, staff: false } },
    { item: G.permit, name: "permit", qty: 1, unit: "LS", item_cost: 375, other_cost: 375, gr: { state: "calculated", note: "1.25% of direct cost", staff: false } },
    { item: G.mob, name: "mobilization", qty: 1, unit: "LS", item_cost: 3248, labor_cost: 2048, other_cost: 1200, man_hours: 64, gr: { state: "calculated", note: null, staff: false } },
    { item: G.tools, name: "small tools", qty: 1, unit: "LS", item_cost: 600, other_cost: 600, gr: { state: "calculated", note: "3% of direct labor", staff: false } },
    { item: G.blueprints, name: "blueprints", qty: 4, unit: "EA", item_cost: 20, material_cost: 20, gr: { state: "calculated", note: null, staff: false } },
    { item: G.clean, name: "final cleaning", qty: 12000, unit: "SF", item_cost: 1200, subcontract_cost: 1200, gr: { state: "calculated", note: null, staff: false } },
    { item: G.off, name: "builder's risk", qty: null, unit: "LS", item_cost: 0, gr: { state: "off", note: "off", staff: false } },
    { item: G.norate, name: "field office", qty: null, unit: "WK", item_cost: 0, gr: { state: "needs_basis", note: "needs a rate", staff: false } },
    { item: G.liability, name: "general liability", qty: 1, unit: "LS", item_cost: 0, gr: { state: "in_bid", note: "1% of the bid total, in the bid summary", staff: false, bid_pct: 1 } },
    { item: G.hauls, name: "waste hauls on field weeks", qty: 12, unit: "WK", item_cost: 1320, other_cost: 1320, gr: { state: "calculated", note: null, staff: false } },
    { item: G.water, name: "water truck on earthwork weeks", qty: null, unit: "WK", item_cost: 0, gr: { state: "needs_basis", note: "needs the earthwork weeks", staff: false } },
    { item: G.altStaff, name: "alternate's staff", qty: 2, unit: "WK", item_cost: 2000, labor_cost: 2000, man_hours: 80, gr: { state: "calculated", note: null, staff: true } },
  ],
  totals: { item_cost: 82243, labor_cost: 64648, total_man_hours: 1344, overtime_premium: 22048 / 12, bid: { total: 84929.63, liability: 849.3 } },
};

const cent = (got, want) => typeof got === "number" && Math.abs(got - want) < 0.005;

/** The runner's answer against the expectation: the wrong figures, in words; none when it is right. */
export function runnerCheck(out) {
  const wrong = [];
  if (!out || !Array.isArray(out.lines)) return [`no lines in the runner's answer (${JSON.stringify(out).slice(0, 200)})`];
  const byItem = new Map(out.lines.map((l) => [l.item_uuid, l]));
  const money = { item_cost: "item_cost", labor_cost: "labor_cost", equipment_cost: "equipment_cost", other_cost: "other_cost", material_cost: "total_material_cost", subcontract_cost: "subcontract_cost", man_hours: "total_man_hours" };
  for (const e of RUNNER_EXPECT.lines) {
    const l = byItem.get(e.item);
    if (!l) {
      wrong.push(`${e.name}: no line in the runner's answer`);
      continue;
    }
    if (e.qty === null ? l.qty !== null : !cent(l.qty, e.qty)) wrong.push(`${e.name}.qty: ${l.qty}, expected ${e.qty}`);
    if (l.unit !== e.unit) wrong.push(`${e.name}.unit: ${l.unit}, expected ${e.unit}`);
    for (const [key, field] of Object.entries(money)) if (e[key] !== undefined && !cent(l.cost?.[field], e[key])) wrong.push(`${e.name}.${key}: ${l.cost?.[field]}, expected ${e[key]}`);
    const g = l.general_requirement ?? null;
    if (e.gr === null) {
      if (g !== null) wrong.push(`${e.name}.general_requirement: ${JSON.stringify(g)}, expected null`);
    } else if (!g || g.state !== e.gr.state || (g.note ?? null) !== e.gr.note || Boolean(g.staff) !== e.gr.staff || (g.bid_pct ?? null) !== (e.gr.bid_pct ?? null)) wrong.push(`${e.name}.general_requirement: ${JSON.stringify(g)}, expected ${JSON.stringify(e.gr)}`);
  }
  const t = out.totals ?? {};
  for (const key of ["item_cost", "labor_cost", "total_man_hours"]) if (!cent(t.direct?.[key], RUNNER_EXPECT.totals[key])) wrong.push(`totals.direct.${key}: ${t.direct?.[key]}, expected ${RUNNER_EXPECT.totals[key]}`);
  if (!cent(t.overtime_premium, RUNNER_EXPECT.totals.overtime_premium)) wrong.push(`totals.overtime_premium: ${t.overtime_premium}, expected ${RUNNER_EXPECT.totals.overtime_premium} (the staff lines' labor out of the base)`);
  // D-1592: the percent-of-bid line in the runner's bid, grossed up with the (zero) bond in one step.
  const bidOut = t.bid ?? {};
  if (!cent(bidOut.total, RUNNER_EXPECT.totals.bid.total)) wrong.push(`totals.bid.total: ${bidOut.total}, expected ${RUNNER_EXPECT.totals.bid.total} (direct cost and overtime premium ÷ 0.99)`);
  const liability = (bidOut.lines ?? []).find((l) => l.key === `pob:${G.liability}`);
  if (!cent(liability?.amount, RUNNER_EXPECT.totals.bid.liability) || liability?.pct !== 1 || liability?.label !== "General liability") wrong.push(`totals.bid.liability: ${JSON.stringify(liability ?? null)}, expected 1% = ${RUNNER_EXPECT.totals.bid.liability} labelled General liability`);
  return wrong;
}

/** One JSON POST over plain HTTP (the compose network, no TLS): the status and the parsed body, or the text. */
export const postJson = (url, body) =>
  new Promise((resolve, reject) => {
    const data = JSON.stringify(body);
    const req = request(url, { method: "POST", headers: { "content-type": "application/json", "content-length": Buffer.byteLength(data) }, timeout: 120_000 }, (res) => {
      let text = "";
      res.setEncoding("utf8");
      res.on("data", (chunk) => (text += chunk));
      res.on("end", () => {
        try {
          resolve({ status: res.statusCode, body: JSON.parse(text) });
        } catch {
          resolve({ status: res.statusCode, body: null, text });
        }
      });
    });
    req.on("timeout", () => req.destroy(new Error("no answer in 120 s")));
    req.on("error", reject);
    req.end(data);
  });

/** The runner rows: the bundle through the runner, its answer checked. `{skipped}` when the runner cannot be reached or
 *  refuses (the table fails on it: the runner is part of the bench), else `{wrong, app_commit}`. */
export async function runRunnerRows(base = process.env.RUNNER_URL ?? "http://takeoff-runner:8700") {
  const url = `${base}/estimate`;
  let answer;
  try {
    answer = await postJson(url, { bundle: RUNNER_BUNDLE });
  } catch (e) {
    return { skipped: `the runner is not reachable at ${url}: ${e.message}` };
  }
  if (answer.status !== 200 || !answer.body) return { skipped: `the runner answered ${answer.status} at ${url}: ${(answer.text ?? JSON.stringify(answer.body)).slice(0, 200)}` };
  return { wrong: runnerCheck(answer.body), app_commit: answer.body.app_commit ?? "unknown" };
}
