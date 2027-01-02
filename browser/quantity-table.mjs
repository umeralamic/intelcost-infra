// The shared quantity table (D-61, kept by D-68): the browser's engine against the api's
// on the same shapes, and both against the answers worked by hand. No world, no sign-in:
// it imports `lib/takeoff/quantity.ts` from the app's dev server and runs it in Chromium.
//
//   ./quantity-table.sh      (from intelcost-infra/; it runs this twice, around the api's pass)
//
// GEN=1 writes the cases for the api's pass (drives/quantity-table.py); without it, this
// reads the api's answers and compares.

import { readFile, writeFile } from "node:fs/promises";

import { APP, openBrowser } from "./lib/bench.mjs";
import { COST_CASES, ENV_ITEMS, ENV_SHEET } from "./lib/cost-cases.mjs";
import { BIDFORM_CASES, runBidForm } from "./lib/bidform-cases.mjs";
import { runBidFormRunnerRows } from "./lib/bidform-runner-cases.mjs";
import { SCHEDULE_CASES, SCHEDULE_INPUT, runSchedule } from "./lib/schedule-cases.mjs";
import { GENREQ_CASES } from "./lib/genreq-cases.mjs";
import { GENREQ_RULE_CASES, STARTER_CASES } from "./lib/genreq-starter-cases.mjs";
/** Every general requirements row the page prices: c1 and c4's, D-1607 and D-1608's, and D-1612's starter jobs. */
const GENREQ_ALL = [...GENREQ_CASES, ...GENREQ_RULE_CASES, ...STARTER_CASES];
import { RUNNER_EXPECT, runRunnerRows } from "./lib/genreq-runner-cases.mjs";
import { CREDIT_CASES } from "./lib/credit-cases.mjs";
import { EARTHWORK_CASES } from "./lib/earthwork-cases.mjs";
import { UTILITY_CASES } from "./lib/utility-cases.mjs";
import { CASES } from "./lib/quantity-cases.mjs";
import { GEOREF_CASES, REGISTER_CASES } from "./lib/register-cases.mjs";
/** F18's links and GPS Export's coordinates (D-672) go through one registration file each way. */
const REG_ROWS = [...REGISTER_CASES, ...GEOREF_CASES];
import { SITE_GROUND, SITE_HALVES, SITE_JOIN_CASES, SITE_SHAPE_CASES } from "./lib/site-cases.mjs";
import { SUBITEM_CASES } from "./lib/subitem-cases.mjs";
import { EXCEL_CASES, cellsOf } from "./lib/excel-cases.mjs";
import { EXPLAIN_CASES } from "./lib/explain-cases.mjs";
import { CLOSE_CASES, COMPONENT_SYSTEM_CASES, CONSTANT_CASES, DIMENSION_TOOL_CASES, DISPLAY_CASES, ENTRY_CASES, EXCEL_METRIC_CASES, EXPLAIN_METRIC_CASES, FORMULA_SYSTEM_CASES, MANUAL_CASES, NAME_CASES, PICK_CASES, PINNED_CASES } from "./lib/metric-cases.mjs";
import { AUTOCOUNT_CASES, AUTOCOUNT_PIPELINE_CASES } from "./lib/autocount-cases.mjs";
import { OVERLAY_CASES, OVERLAY_MASK_CASES, OVERLAY_NUMBER_CASES, OVERLAY_PAINT_CASES, checkOverlay, runOverlay } from "./lib/overlay-cases.mjs";
import { PEN_CASES } from "./lib/pen-cases.mjs";
import { TIP_CASES } from "./lib/tip-cases.mjs";
import { VOLUMES_SHOWN_CASES } from "./lib/volumes-shown-cases.mjs";
import { SCALE_UNDO_CASES } from "./lib/scale-undo-cases.mjs";
import { EQUIPMENT_CASES, checkEquipment, runEquipment } from "./lib/equipment-cases.mjs";
import { WATER_CASES, checkWater, runWater } from "./lib/water-cases.mjs";
import { DEWATER_CASES, checkDewater, runDewater } from "./lib/dewater-cases.mjs";
import { WEATHER_CASES, checkWeather, runWeather } from "./lib/weather-cases.mjs";
import { LEGEND_CASES, checkLegend, runLegend } from "./lib/legend-cases.mjs";
import { FRAMING_CASES, checkFraming, runFraming } from "./lib/framing-cases.mjs";
import { PRICELIST_CASES, checkPriceList, runPriceList } from "./lib/pricelist-cases.mjs";
import { BATCH_CASES, checkBatch, runBatch } from "./lib/batch-cases.mjs";
import { VIEWPORT_BOX_CASES, VIEWPORT_CASES, VIEWPORT_CROP_CASES, VIEWPORT_GPS_CASES, VIEWPORT_SUB_CASES, checkViewports, runViewports } from "./lib/viewport-cases.mjs";

const HERE = "/drive/scripts";
// This run's own folder (D-891), made by quantity-table.sh.
const QT = `${HERE}/.${process.env.QT_RUN}`;
if (process.env.GEN === "1") {
  await writeFile(`${QT}/cases.json`, JSON.stringify(CASES));
  await writeFile(`${QT}/register.json`, JSON.stringify(REG_ROWS));
  await writeFile(`${QT}/site.json`, JSON.stringify(SITE_JOIN_CASES));
  await writeFile(`${QT}/credits.json`, JSON.stringify(CREDIT_CASES));
  await writeFile(`${QT}/seed.json`, JSON.stringify(COST_CASES.filter((c) => c.kind === "seed")));
  await writeFile(`${QT}/subitems.json`, JSON.stringify(SUBITEM_CASES.filter((c) => !c.parse && !c.offers)));
  await writeFile(`${QT}/fxsystem.json`, JSON.stringify(FORMULA_SYSTEM_CASES));
  // D-1412: the viewport rows for the api's engine (drives/qt-viewports-d1412.py pure).
  await writeFile(`${QT}/viewports.json`, JSON.stringify({ cases: VIEWPORT_CASES, boxes: VIEWPORT_BOX_CASES, crops: VIEWPORT_CROP_CASES, gps: VIEWPORT_GPS_CASES, subs: VIEWPORT_SUB_CASES }));
  // D-1503 (F55): the framing rows for the api's engine (drives/qt-framing-d1503.py).
  await writeFile(`${QT}/framing.json`, JSON.stringify(FRAMING_CASES));
  // D-642: each row carries its base row's shapes.
  await writeFile(`${QT}/scaleundo.json`, JSON.stringify(SCALE_UNDO_CASES.map((c) => ({ ...CASES.find((r) => r.id === c.base), ...c }))));
  console.log(`GEN ${CASES.length} cases, ${REGISTER_CASES.length} registration rows`);
  process.exit(0);
}

const python = new Map(JSON.parse(await readFile(`${QT}/python.json`, "utf8")).map((r) => [r.id, r.value]));
const pythonCredits = new Map(JSON.parse(await readFile(`${QT}/credits-py.json`, "utf8")).map((r) => [r.id, r.value]));
const pythonReg = new Map(JSON.parse(await readFile(`${QT}/register-py.json`, "utf8")).map((r) => [r.id, r.value]));
const pythonSite = new Map(JSON.parse(await readFile(`${QT}/site-py.json`, "utf8")).map((r) => [r.id, r.value]));
const pythonSub = new Map(JSON.parse(await readFile(`${QT}/subitems-py.json`, "utf8")).map((r) => [r.id, r.value]));
const pythonScale = new Map(JSON.parse(await readFile(`${QT}/scaleundo-py.json`, "utf8")).map((r) => [r.id, r.value]));
const pythonFx = new Map(JSON.parse(await readFile(`${QT}/fxsystem-py.json`, "utf8")).map((r) => [r.id, r.value]));
const pythonFraming = JSON.parse(await readFile(`${QT}/framing-py.json`, "utf8"));
const pythonViewports = JSON.parse(await readFile(`${QT}/viewports-py.json`, "utf8"));
const pythonSeed = Object.fromEntries(JSON.parse(await readFile(`${QT}/seed-py.json`, "utf8")).map((r) => [r.id, r.value]));
// D-1550 (F58 Phase 1): the rows stored on a throwaway and read back through the MCP endpoint (drives/qt-mcp-d1550.py).
const mcpRows = JSON.parse(await readFile(`${QT}/mcp-py.json`, "utf8"));
// D-1572, D-1573, D-1574 (F58 Phase 2): the change-set drive's counts (drives/qt-changes-d1572.py: checks, wrong, mcp_calls;
// the shell fails before this on SKIPPED).
const changeRows = JSON.parse(await readFile(`${QT}/changes-py.json`, "utf8"));
// D-1596 (F59): the sheetless-paths drive's counts (drives/qt-genreq-d1596.py: checks, wrong, mcp_calls; the shell
// fails before this on SKIPPED). D-1613: the same for general requirements over MCP (drives/qt-genreq-mcp-d1613.py).
const genreqRows = JSON.parse(await readFile(`${QT}/genreq-py.json`, "utf8"));
const genreqMcpRows = JSON.parse(await readFile(`${QT}/genreq-mcp-py.json`, "utf8"));
const browser = await openBrowser();
let web;
let costs;
let genreq;
let bidform;
let schedule;
let equipmentAnswers;
let waterAnswers;
let dewaterAnswers;
let weatherAnswers;
let legendAnswers;
let viewportAnswers;
let framingAnswers;
let priceListAnswers;
let batchAnswers;
let earth;
let reg;
let site;
let ac;
let overlay;
let util;
let subs;
let xl;
let ex;
let mt;
let scaleWeb;
try {
  const page = await browser.newPage();
  await page.goto(`${APP}/login`);
  web = await page.evaluate(async (cases) => {
    const q = await import("/src/lib/takeoff/quantity.ts");
    const pts = (v) => v.map(([x, y]) => ({ x, y }));
    const measured = (c) => {
      const page = { widthPt: c.page[0], heightPt: c.page[1] };
      if (c.type === "sf") {
        const pos = c.shapes.filter((s) => s.role !== "subtract").map((s) => ({ points: pts(s.vertices), meta: s.meta }));
        const neg = c.shapes.filter((s) => s.role === "subtract").map((s) => ({ points: pts(s.vertices), meta: s.meta }));
        return q.areaOnSheet(pos, neg, c.fpp, page);
      }
      return c.shapes.reduce((sum, s) => sum + q.quantityFor(c.type, pts(s.vertices), c.fpp, s.meta, page), 0);
    };
    // A row with `mods` (D-360): the measured figure through the item's modifiers.
    return cases.map((c) => {
      const base = measured(c);
      return c.mods && base !== null ? q.applyModifiers(base, { geomType: c.type, ...c.mods }) : base;
    });
  }, CASES);
  // D-642: the scale undo rows through the browser's engine, at the scales the api stored.
  scaleWeb = await page.evaluate(async ([cases, stored]) => {
    const q = await import("/src/lib/takeoff/quantity.ts");
    const pts = (v) => v.map(([x, y]) => ({ x, y }));
    const at = (c, fpp) => {
      const page = { widthPt: c.page[0], heightPt: c.page[1] };
      if (c.type === "sf") {
        const pos = c.shapes.filter((s) => s.role !== "subtract").map((s) => ({ points: pts(s.vertices), meta: s.meta }));
        const neg = c.shapes.filter((s) => s.role === "subtract").map((s) => ({ points: pts(s.vertices), meta: s.meta }));
        return q.areaOnSheet(pos, neg, fpp, page);
      }
      return c.shapes.reduce((sum, s) => sum + q.quantityFor(c.type, pts(s.vertices), fpp, s.meta, page), 0);
    };
    return cases.map((c) => {
      const v = stored[c.id];
      return v ? { qA: at(c, v.fppA), qB: at(c, v.fppB), qA2: at(c, v.fppA2), qB2: at(c, v.fppB2) } : null;
    });
  }, [SCALE_UNDO_CASES.map((c) => ({ ...CASES.find((r) => r.id === c.base), ...c })), Object.fromEntries(pythonScale)]);
  // The equipment library rows (F33): the engine against the catalog and the hand-worked answers.
  equipmentAnswers = await runEquipment(page, JSON.parse(await readFile(`${QT}/eqlib.json`, "utf8")));
  // Plan A-lean AL4 (D-1288): the pure water module's method, quantities, rain and pay rows.
  waterAnswers = await runWater(page);
  // Plan A-lean AL4 wired (D-1331): the dewatering line by method, the sump's clock and calendar rent, a sump line priced.
  dewaterAnswers = await runDewater(page, JSON.parse(await readFile(`${QT}/eqlib.json`, "utf8")));
  // Plan A-lean AL1–AL3 (D-1331): lost days by the founder's Q9 rules, each rented machine's time on rent priced once with them (Q4), the pay items in the bid.
  weatherAnswers = await runWeather(page, JSON.parse(await readFile(`${QT}/eqlib.json`, "utf8")));
  // D-1405: the Legend lists every item drawn on the sheet (its own rows, Site Prep strips, items from linked sheets).
  legendAnswers = await runLegend(page);
  // D-1412: which viewport each shape takes and the item measured with each shape at its own scale.
  viewportAnswers = await runViewports(page);
  // D-1503 (F55): the framing members each row's settings put in its sections, grouped and priced.
  framingAnswers = await runFraming(page);
  // D-1528 (F57): a price list item picked onto a line, converted to buy units and priced.
  priceListAnswers = await runPriceList(page);
  // D-1531 (F57 C, E): the batch grid's paste, cell checks, mapping and keys, and "Priced from <list>".
  batchAnswers = await runBatch(page);
  // The cost rows: F9's money through the app's own lib/estimate.
  costs = await page.evaluate(async ([cases, envItems, envSheet, seedCopies]) => {
    const costing = await import("/src/lib/estimate/costing.ts");
    const comps = await import("/src/lib/estimate/components.ts");
    const alloc = await import("/src/lib/estimate/equipmentAllocation.ts");
    const envs = await import("/src/lib/estimate/componentEnv.ts");
    const host = await import("/src/lib/estimate/equipment/host.ts");
    const workbook = await import("/src/lib/estimate/workbook.ts");
    const removal = await import("/src/lib/estimate/componentRemoval.ts");
    const bid = await import("/src/lib/estimate/bidSummary.ts");
    const formula = await import("/src/lib/takeoff/subItems/formula.ts");
    const sums = await import("/src/lib/estimate/summaries.ts");
    const nr = await import("/src/lib/estimate/noneReason.ts");
    const stitch = await import("/src/lib/takeoff/earthwork/stitch.ts");
    const machine = await import("/src/lib/takeoff/earthwork/export/machine.ts");
    const landxml = await import("/src/lib/takeoff/earthwork/export/landxml.ts");
    const model = await import("/src/lib/takeoff/earthwork/export/model.ts");
    const setx = await import("/src/lib/takeoff/earthwork/export/exportSet.ts");
    const surf = await import("/src/lib/takeoff/earthwork/export/surfaces.ts");
    const drw = await import("/src/lib/takeoff/earthwork/export/drawing.ts");
    const earthLines = await import("/src/lib/takeoff/earthwork/lines.ts");
    const dispo = await import("/src/lib/takeoff/earthwork/disposal.ts");
    const haulMod = await import("/src/lib/estimate/equipment/haul.ts");
    const siteMats = await import("/src/lib/takeoff/earthwork/utilities/materials.ts");
    const retiredLines = await import("/src/lib/estimate/retired.ts");
    const wageText = await import("/src/features/wage-calculator/text.ts");
    return cases.map((c) => {
      if (c.kind === "rate-cell") {
        // D-1383 (the founder's D-1380 Q8): the Update rates dialog's cells, a dash for a craft one set lacks.
        return { stored: wageText.rateCell(null), next: wageText.rateCell(c.next), change: wageText.rateChange(null, c.next), lost: wageText.rateChange(c.stored, null), moved: wageText.rateChange(c.stored, c.next), same: wageText.rateChange(c.next, c.next) };
      }
      if (c.kind === "retired") {
        // D-1338 (D-1335 Q2): a retired line counts $0 in the total; Needs attention names what it had.
        const priced = c.lines.map((l) => costing.computeLineCost({ quantity: l.quantity, unit: l.unit, input: l.input, unitWastage: new Map(), components: (l.components ?? []).map((row) => comps.evaluateComponent(row, { parent: 0, qty: l.quantity })), netQty: l.quantity }));
        const kept = priced.map((p, i) => retiredLines.countedCost(p, c.lines[i].retired));
        const total = (rows) => costing.asShown(costing.sumCosts(rows.map(costing.asShown)));
        const notes = kept.flatMap((k, i) => (Math.abs(k.excluded) >= 0.005 ? [retiredLines.retiredNote(c.lines[i].name, costing.fmtMoney(k.excluded))] : []));
        return { before: total(priced).itemCost, total: total(kept.map((k) => k.counted)).itemCost, retiredRow: kept[0].counted.itemCost, excluded: kept[0].excluded, note: notes.join(" | "), subcontract: total(kept.map((k) => k.counted)).subcontractCost };
      }
      if (c.kind === "seed") {
        // The template at the seeded quantity (its Costs preview: PARENT = QTY), then the
        // sub-item with the api's copies under its real parent.
        const qty = formula.evaluateFormula(c.formula, { parent: c.parentQty }).value;
        const line = (rows, env) => costing.computeLineCost({ quantity: qty, unit: c.unit, input: c.input, unitWastage: new Map(), components: rows.map((row) => comps.evaluateComponent(row, env)), netQty: qty }).itemCost;
        const copies = (seedCopies[c.id] ?? []).map((row, i) => ({ ...row, id: `copy-${i}`, takeoff_item_id: "sub", position: i }));
        return { quantity: qty, assembly: line(c.template, { parent: qty, qty }), seeded: line(copies, { parent: c.parentQty, qty }), copied: copies.length };
      }
      if (c.kind === "bidsheet") {
        const wb = workbook.buildWorkbook([{ name: "T", banner: null, rows: [] }], [{ key: "item_cost", label: "Item Cost", width: 60, kind: "money" }], { formulas: true, grids: false, grouping: false });
        workbook.appendBidSheet(wb, c.totals, c.rates);
        const ws = wb.Sheets["Bid Summary"];
        const last = Object.keys(ws).filter((k) => /^D\d+$/.test(k)).map((k) => Number(k.slice(1))).sort((a, b) => b - a)[0];
        return { taxOnMaterial: ws.C4?.f === "ROUND(C3*B4,2)", overheadOnSubtotal: ws.C5?.f === "ROUND(D4*B5,2)", total: ws[`D${last}`]?.v };
      }
      if (c.kind === "bid") {
        const summary = bid.computeBid(c.totals, c.rates);
        return { ...Object.fromEntries(summary.lines.map((l) => [l.key, l.amount])), total: summary.total };
      }
      if (c.kind === "summary") {
        // D-762 A5: each report's Summary over the line adds back to the line's own type total.
        const env = { parent: 0, qty: c.quantity };
        const evals = c.components.map((row) => comps.evaluateComponent(row, env));
        const cost = costing.computeLineCost({ quantity: c.quantity, unit: "SF", input: c.input, unitWastage: new Map(), multiplier: c.multiplier, components: evals, netQty: c.quantity, equipmentAllocation: c.equipmentAllocation ?? null });
        const line = {
          name: "Wall", unit: "SF", scope: "Framing", subcontractor: "Unassigned", cost, qty: c.quantity, netQty: c.quantity, share: 1,
          components: c.components.map((row, i) => ({ row, eval: evals[i] })),
          shares: c.equipmentAllocation ? [{ resourceId: "r1", name: "Shared loader", alloc: c.equipmentAllocation, hours: 4, machine: null }] : [],
        };
        const of = (r) => sums.summaryTotal(sums.summarise(r, [line]));
        const labor = sums.summarise("labor", [line]);
        return { labor: of("labor"), material: of("material"), equipment: of("equipment"), all: of("all"), laborMh: labor.filter((r) => r.depth === 0).reduce((s, r) => s + Number(r.values.mh ?? 0), 0), line: cost.itemCost };
      }
      if (c.kind === "shown") {
        // D-797: each row rounded once, alone; each row's Item Cost its types', the whole the rows added.
        const rows = c.rows.map((r) => ({ ...costing.sumCosts([]), ...r, itemCost: (r.laborCost ?? 0) + (r.totalMaterialCost ?? 0) }));
        const shown = rows.map(costing.asShown);
        const whole = costing.asShown(costing.sumCosts(shown));
        const once = Math.round(rows.reduce((t, r) => t + r.itemCost, 0) * 100) / 100;
        return { items: shown.map((r) => r.itemCost).join(","), labor: whole.laborCost, material: whole.totalMaterialCost, whole: whole.itemCost, roundedOnce: once };
      }
      if (c.kind === "equipment-once") {
        // D-775: the same equipment once at the top, whatever line, activity, mode or shared spread uses it.
        const cost = (equipmentCost) => ({ ...costing.sumCosts([]), equipmentCost, itemCost: equipmentCost });
        const machine = { mode: "rental", units: 2, workDays: 3, hours: 15, rental: null, fuel: null, mob: null };
        const lib = { kind: "equipment", name: "Place and compact: Excavator 20-25 t", eq_class_key: "EX-20T", eq_activity_key: "place", eq_mode: "rental" };
        const libEval = { kind: "equipment", mode: "lump", total: 1000, qty: 1, library: { units: 1, hours: 8, workDays: 1, breakdown: { mode: "rental", units: 1, workDays: 1, fuel: null, mob: null, rental: null } } };
        const hand = (basis, total) => ({ row: { kind: "equipment", name: "Loader", equip_basis: basis }, eval: { kind: "equipment", mode: "lump", total, duration: 1, qty: 1 } });
        const share = (alloc, hours) => ({ resourceId: "r1", name: "Shared excavator", alloc, hours, machine, cover: null, classKey: "EX-20T", label: "Excavator 20 t" });
        const line = (name, components, shares, equipment) => ({ name, unit: "CY", scope: "", subcontractor: "Unassigned", cost: cost(equipment), qty: 100, netQty: 100, share: 1, components, shares });
        const lines = [
          line("A", [{ row: lib, eval: libEval, label: "Excavator 20 t" }, hand("day", 200)], [share(300, 10)], 1500),
          line("B", [hand("hr", 50)], [share(200, 5)], 250),
        ];
        const rows = sums.summarise("equipment", lines);
        const top = rows.filter((r) => r.depth === 0);
        const ex = top.find((r) => r.label === "Excavator 20 t");
        const at = rows.indexOf(ex);
        const inner = [];
        for (let i = at + 1; i < rows.length && rows[i].depth > 0; i++) inner.push(rows[i].label);
        const n = (v) => Math.round(Number(v ?? 0) * 100) / 100;
        return { top: top.map((r) => r.label).join("|"), count: n(ex?.values.count), eh: n(ex?.values.eh), days: n(ex?.values.days), total: n(ex?.values.total), inner: inner.join("|"), loader: n(top.find((r) => r.label === "Loader")?.values.total) };
      }
      if (c.kind === "rules") {
        // D-763: the line under rules 1 and 2; its component rows (each as the grid shows it) add up to it.
        const evals = c.components.map((row) => comps.evaluateComponent(row, { parent: 0, qty: c.quantity }));
        const at = (rules) => costing.computeLineCost({ quantity: c.quantity, unit: "SF", input: c.input, unitWastage: new Map(), multiplier: c.multiplier, components: evals, netQty: c.quantity, rules });
        const r1 = at(1), r2 = at(2);
        const m = c.multiplier ?? 1;
        const rows = evals.reduce((t, e) => t + (e.kind === "material" ? costing.pricedMaterial(e, r2.wastagePct).total : e.total) * (e.mode === "unit" ? m : 1), 0);
        return { r1labor: r1.laborCost, r1material: r1.totalMaterialCost, r1equipment: r1.equipmentCost, r2labor: r2.laborCost, r2mh: r2.totalManHours, r2material: r2.totalMaterialCost, r2equipment: r2.equipmentCost, r2item: r2.itemCost, r2totalQty: r2.totalQty, varies: r2.wastageVaries ?? "", rows };
      }
      if (c.kind === "parent") {
        // D-764 B3: a parent = Σ its sub-items + its own components on its own quantity, no wastage of its own.
        const one = (p) => costing.computeLineCost({ quantity: p.quantity, unit: "SF", input: p.input, unitWastage: new Map(), netQty: p.quantity, rules: 2 });
        const children = costing.sumCosts(c.parts.map(one));
        const own = costing.computeLineCost({ quantity: c.parentQty, unit: "LF", input: { ...costing.EMPTY_COST_INPUT, wastage_pct_override: 0 }, unitWastage: new Map(), components: c.own.map((row) => comps.evaluateComponent(row, { parent: c.parentQty, qty: c.parentQty })), netQty: c.parentQty, rules: 2 });
        return { children: children.itemCost, own: own.itemCost, parent: costing.sumCosts([children, own]).itemCost };
      }
      if (c.kind === "norate") {
        // D-800: the No rate rule and the line's note, by the reason its type has no activity.
        const inc = { reason: "included", included_in: "a12" };
        const hand = { reason: "by_hand", included_in: null };
        const name = (u) => (u === "a12" ? "Pipe crew" : undefined);
        return {
          plain: nr.flaggedNoRate(0, null), included: nr.flaggedNoRate(0, inc), byHand: nr.flaggedNoRate(0.004, hand), pricedByHand: nr.flaggedNoRate(12.5, hand),
          includedNote: nr.noneNote(inc, name), byHandNote: nr.noneNote(hand, name), plainNote: nr.noneNote(null, name),
        };
      }
      if (c.kind === "site-choices") {
        // D-806: where each surplus goes, how cut reaches fill, and All suitable, on the lines engine.
        const base = (kind, assumptions) => ({
          units: "CY", regions: [{ id: null, label: "Site", cutCY: 1000, fillCY: 500 }], stripAreas: [], stripMeta: [], features: [],
          assumptions: { suitable: true, fillType: "", swell: 1, shrink: 1, ...assumptions },
          site: { layers: [{ regionId: null, layerId: "L1", name: "L1", bank: 700, shrink: 1, swell: 1, kind: "suitable" }, { regionId: null, layerId: "L2", name: "L2", bank: 300, shrink: 1, swell: 1, kind }] },
        });
        const words = (ls) => ls.filter((l) => /cut|soil_/.test(l.role) && l.role !== "rock_hard_dig").map((l) => (l.role.startsWith("soil_") ? `${l.role}:${Math.round(l.bankQuantity ?? l.quantity)}` : l.role)).join("|");
        return {
          before: words(earthLines.earthworkLines(base("rock", {}))),
          after: words(earthLines.earthworkLines(base("rock", { choices: { surplus: { soil: "stockpile", "layer:L2": "reuse" }, method: "dozer", push_ft: 100, method_by_feature: {} } }))),
          allSuitable: words(earthLines.earthworkLines(base("unsuitable", { allSuitable: true }))),
        };
      }
      if (c.kind === "gps-drawing") {
        // D-825: the drawing's own linework. A square page with its border at 0.02 and 0.98 (four lines) and a title
        // block's line at x 0.85 the full height: the suggested box is inside the border (0.004 in) and left of the
        // title block, x 0.024 to 0.846, y 0.024 to 0.976. Clipped to it: the border leaves, a line from x 0.5 to 0.9
        // at y 0.5 ends at 0.846, the title block's line leaves; text at (0.4, 0.4) stays, at (0.9, 0.9) leaves.
        const P = (x, y) => ({ x, y });
        const piece = (pts, layer = null, closed = false) => ({ pts, closed, layer });
        const sheet = {
          pieces: [
            piece([P(0.02, 0.02), P(0.98, 0.02), P(0.98, 0.98), P(0.02, 0.98)], "BORDER", true),
            piece([P(0.85, 0.02), P(0.85, 0.98)], "BORDER"),
            piece([P(0.5, 0.5), P(0.9, 0.5)], "C-ROAD"),
          ],
          texts: [{ str: "STA 1+00", at: P(0.4, 0.4), angleDeg: 0, sizePt: 8, layer: "C-ANNO" }, { str: "SHEET C-200", at: P(0.9, 0.9), angleDeg: 0, sizePt: 12, layer: null }],
          layers: ["BORDER", "C-ANNO", "C-ROAD"], scan: false, cutShort: null,
        };
        const box = drw.suggestClipBox(sheet, 1);
        const kept = drw.clipDrawing(sheet, box);
        const r3 = (v) => Math.round(v * 1000) / 1000;
        return {
          box: [box.x0, box.y0, box.x1, box.y1].map(r3).join(","),
          pieces: kept.pieces.length, road: kept.pieces.map((q) => `${q.layer}:${q.pts.map((p) => r3(p.x)).join("-")}`).join(";"),
          texts: kept.texts.map((t) => t.str).join(","),
        };
      }
      if (c.kind === "gps-trench") {
        // D-824: trench-bottom surfaces. A 100 ft page; run A along y = 50 ft from x 0 to 100, inverts 100 to 99, 2 ft
        // wide: a 4-point strip of 200 SF, its ends 1 ft apart. Bottom of bedding (wall 0.1, bedding 0.5): 0.6 lower.
        // A typed 3 ft: 300 SF. No width and none typed: named, no surface. Run B along x = 50 ft at 95 (lower),
        // crossing A: B kept whole, A cut where they overlap (2 x 2 = 4 SF): 396 SF, no face over another.
        const scale = { feetPerNorm: 100, widthPt: 1, heightPt: 1 };
        const word = () => "STM";
        const A = { name: "A", system: "Storm", points: [{ at: { x: 0, y: 0.5 }, invert: 100 }, { at: { x: 1, y: 0.5 }, invert: 99 }], widthFt: 2, wallFt: 0.1, beddingFt: 0.5 };
        const B = { name: "B", system: "Storm", points: [{ at: { x: 0.5, y: 0 }, invert: 95 }, { at: { x: 0.5, y: 1 }, invert: 95 }], widthFt: 2, wallFt: 0.1, beddingFt: 0.5 };
        const one = (runs, choices = {}) => surf.trenchBottoms(runs, choices, null, scale, word)[0];
        const r3 = (v) => Math.round(v * 1000) / 1000;
        const zEnds = (tin) => [...new Set(tin.points.map((p) => r3(p.z)))].sort((a, b) => a - b).join("/");
        const flow = one([A]);
        const bed = one([A], { STM: { widthFt: null, bedding: true } });
        const typed = one([A], { STM: { widthFt: 3, bedding: false } });
        const none = one([{ ...A, widthFt: null }]);
        const cross = one([A, B]);
        return {
          points: flow.tin.points.length, faces: flow.tin.faces.length, areaSF: r3(surf.tinIntegral(flow.tin).areaSF), ends: zEnds(flow.tin),
          bedding: zEnds(bed.tin), typedSF: r3(surf.tinIntegral(typed.tin).areaSF),
          noWidth: none.noWidth.join(","), noTin: none.tin === null,
          crossSF: r3(surf.tinIntegral(cross.tin).areaSF),
        };
      }
      if (c.kind === "gps-rover") {
        // gps_field_PLAN phase 1: the rover preset leads with finished grade only and control points only; machine
        // control takes finished grade only too; linework 2D (every elevation 0) on IC- layers; the README names the
        // limits the surfaces are cut to and how the field converts the files.
        const made = ["subgrade", "fg", "eg"];
        const rover = setx.presetFor("rover", made);
        const mc = setx.presetFor("machine-control", made);
        const tin = { points: [{ n: 0, e: 0, z: 100 }, { n: 0, e: 10, z: 101 }, { n: -10, e: 0, z: 102 }], faces: [[0, 1, 2]] };
        const surfaces = [{ key: "subgrade", name: "Proposed subgrade", detail: "", tin, why: null }, { key: "fg", name: "Proposed finished grade", detail: "", tin, why: null }];
        const run = { kind: "contour", surface: "FG", elevation: 101, points: [{ x: 0, y: 0 }, { x: 0.1, y: 0 }] };
        const build = (choices) =>
          setx.buildExportSet({
            project: "P", sheet: "S", scaleWords: "100 ft", made: new Date(0), calculatedAt: "now", surfaces,
            linework: { scale: { feetPerNorm: 100, widthPt: 1, heightPt: 1 }, runs: [run], boundary: [{ x: 0, y: 0 }, { x: 0.1, y: 0 }, { x: 0.1, y: 0.1 }], features: [], pads: new Set(), contourStep: { stepFt: 1, majorEvery: 5 }, utilities: [], trenches: [], pits: [] },
            points: [], metric: false, grid: null, choices, limits: { name: "work boundary", areaSF: 12345 },
          });
        const flat = build(rover);
        const deep = build({ ...rover, linework: { ...rover.linework, threeD: true } });
        const dxf = (set) => set.files.find((f) => f.name.endsWith(".dxf")).text;
        // The DXF as group-code and value pairs: 8 is an entity's layer, 30 a vertex's elevation.
        const pairs = (text) => {
          const l = text.split(/\r?\n/);
          const out = [];
          for (let i = 0; i + 1 < l.length; i += 2) out.push([l[i].trim(), l[i + 1].trim()]);
          return out;
        };
        const zs = (text) => pairs(text).filter(([code]) => code === "30").map(([, v]) => Number(v));
        const onLayer = (text, name) => pairs(text).some(([code, v]) => code === "8" && v === name);
        const readme = flat.files.find((f) => f.name === "README.txt").text;
        return {
          rover: rover.surfaces.join(","), machine: mc.surfaces.join(","), roverPoints: Object.values(rover.points).some(Boolean), threeD: rover.linework.threeD,
          xmls: flat.files.filter((f) => f.name.endsWith(".xml")).length,
          layer: onLayer(dxf(flat), "IC-BRK-FG"), bareLayer: onLayer(dxf(flat), "BRK-FG"),
          flatZ: zs(dxf(flat)).every((z) => z === 0), deepZ: zs(dxf(deep)).filter((z) => z !== 0).length > 0,
          limits: readme.includes("Clipped to the work boundary, 12,345 SF"), help: readme.includes(setx.FIELD_HELP),
        };
      }
      if (c.kind === "gps-ffe") {
        // D-821: GPS Export's finished grade and subgrade with a pad's FFE. A 100 ft square at 100; the pad
        // x 20–60, y 20–60 ft, FFE 102, 0.5 ft deep: finished 102 and subgrade 101.5 inside it past the 0.1 ft
        // face, 100 outside.
        const fg = [{ rings: [[[0, 0], [100, 0], [100, 100], [0, 100]]], z: () => 100 }];
        const pad = { itemId: "pad", label: "pad", depthFt: 0.5, ffeFt: 102, polygons: [[{ x: 0.2, y: 0.2 }, { x: 0.6, y: 0.2 }, { x: 0.6, y: 0.6 }, { x: 0.2, y: 0.6 }]], undercutDepthFt: null, undercutOffsetFt: 0, undercutMaterial: null, undercutDisposition: "haul_off", prepDepthFt: null, prepLifts: null };
        const at = (patches, x, y) => {
          const inRing = (r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; } return c; };
          const p = patches.find((q) => inRing(q.rings[0]) && !q.rings.slice(1).some(inRing));
          return p ? Math.round(p.z(x, y) * 1000) / 1000 : null;
        };
        const finished = surf.finishedPatches(fg, [pad], 100, 100);
        const sub = surf.subgradePatches(finished, [pad], 100, 100);
        return { fgIn: at(finished, 40, 40), fgOut: at(finished, 80, 80), subIn: at(sub, 40, 40), subOut: at(sub, 80, 80) };
      }
      if (c.kind === "gps-d808") {
        // D-808: a fitted grid with no system named; DXF R12 transliterated; LandXML in real UTF-8 and read back.
        // D-809: an old two-point match line between sheets calibrated 1 % apart is flagged; an F18 link's pairs too.
        const tin = { name: "Proposed grade – Café & “Pad”", description: "d", points: [{ n: 0, e: 0, z: 1 }, { n: 0, e: 10, z: 1 }, { n: 10, e: 0, z: 1 }], faces: [[0, 1, 2]] };
        const text = landxml.writeLandXml(tin, { units: "us-ft", coordinates: { system: setx.localSystem(4), verticalDatum: "" }, project: "Site P02 — Rebid", made: new Date(0) });
        const a = { feetPerPt: 60.59 / 72, widthPt: 100, heightPt: 100 };
        const b = { feetPerPt: 60 / 72, widthPt: 100, heightPt: 100 };
        const flags = stitch.storedFlags(
          [
            { source: "P3", target: "P4", pairs: [{ source: [0.1, 0.5], target: [0.1, 0.5] }, { source: [0.9, 0.5], target: [0.9, 0.5] }] },
            { source: "S", target: "P4", pairs: [{ source: [0.1, 0.5], target: [0.1, 0.5] }, { source: [0.9, 0.5], target: [0.9, 0.5] }] },
          ],
          (s) => (s === "P3" ? a : s === "S" ? b : b),
        );
        return {
          system: /<CoordinateSystem name="Local, fitted to 4 control points"/.test(text),
          project: text.includes('name="Site P02 — Rebid"'),
          readBack: landxml.readLandXml(text).name,
          dxf: model.ascii("C-200 – Café ±2° × 3½ m² “A”"),
          flags: flags.map((f) => `${f.source}>${f.target}:${f.sheet}:${Math.round(f.pct * 100) / 100}`).join("|"),
          // D-815: one flag per sheet; the correction is the joins' mean, or the printed-length check's where one was made.
          perSheet: stitch.sheetFlags(flags).sheets.map((s) => `${s.sheet}|${s.joins.map((j) => `${j.other}:${Math.round(j.pct * 100) / 100}`).join(",")}|${s.from}|${Math.round((s.factor - 1) * 1e4) / 100}`).join(";"),
          printed: stitch.sheetFlags(flags, new Map([["P3", 0.61]])).sheets.map((s) => `${s.sheet}|${s.from}|${Math.round((s.factor - 1) * 1e4) / 100}`).join(";"),
        };
      }
      if (c.kind === "machine") {
        // D-805: the machine check on hand-worked cases.
        const ground = { points: [{ e: -1000, n: -1000, z: 100 }, { e: 1000, n: -1000, z: 100 }, { e: 0, n: 1000, z: 100 }], faces: [[0, 1, 2]] };
        const pts = [[0, 0, 102], [100, 0, 102], [100, -100, 102], [0, -100, 102.2]].map(([x, y, z], i) => ({ label: `PC-${i + 1}`, plan: { x, y }, n: y, e: x, z, residual: 0.3 }));
        const fit = { scale: 1.002, units: "intl-ft" };
        // The +2.05 ft shift is over the 0.5 ft that asks first (D-808): asked, then ready once confirmed.
        const asked = machine.machineCheck(pts, fit, 60, ground, 1);
        const ok = machine.machineCheck(pts, fit, 60, ground, 1, undefined, 2.05);
        const small = machine.machineCheck(pts.map((p) => ({ ...p, z: p.z - 1.7 })), fit, 60, ground, 1);
        const three = machine.machineCheck(pts.slice(0, 3), fit, 60, ground, 1);
        const far = machine.machineCheck(pts.map((p, i) => (i === 1 ? { ...p, residual: 1.5 } : p)), fit, 60, ground, 1);
        const scaled = machine.machineCheck(pts, { scale: 1.006, units: "intl-ft" }, 60, ground, 1);
        const r = (v) => Math.round(v * 1e4) / 1e4;
        return {
          ready: ok.machine, shift: r(ok.shiftFt), last: r(ok.points[3].vertical),
          asks: asked.confirmShift, askedReady: asked.machine, confirmed: ok.shiftConfirmed, small: small.confirmShift, smallReady: small.machine,
          three: three.notForMachine, worst: far.stop && far.worst, scaleStop: Boolean(scaled.stop && /calibration is likely wrong/.test(scaled.stop)),
          interval: machine.contourIntervalFt([98, 99, 100, 101, 103].map((elevation) => ({ kind: "contour", surface: "EG", elevation }))),
          onTin: machine.zOn(ground, 10, 10),
        };
      }
      if (c.kind === "stitch-engine") {
        // D-804: the Stitch engine on hand-worked cases.
        const s = { feetPerPt: 1, widthPt: 100, heightPt: 100 };
        const src = [{ x: 0.1, y: 0.1 }, { x: 0.5, y: 0.2 }, { x: 0.3, y: 0.7 }];
        const tgt = src.map((p) => ({ x: p.x + 0.1, y: p.y }));
        const j = stitch.fitPoints(src, s, tgt, s);
        const chain = stitch.chainFit([{ source: "B", target: "A", missFt: 0.3 }, { source: "C", target: "B", missFt: 0.4 }], "A", ["A", "B", "C"]);
        const a = { feetPerPt: 60.59 / 72, widthPt: 100, heightPt: 100 };
        const b = { feetPerPt: 60 / 72, widthPt: 100, heightPt: 100 };
        // The same ground printed at the same 1"=60': the same places on both pages, calibrated apart.
        const pa = [{ x: 0.1, y: 0.1 }, { x: 0.6, y: 0.1 }, { x: 0.4, y: 0.6 }];
        const pb = pa.map((p) => ({ ...p }));
        const pairs = pa.map((p, i) => ({ source: p, target: pb[i] }));
        const flag = stitch.scaleFlag(stitch.impliedScalePct(pairs, a, b), { feetPerPt: a.feetPerPt }, { feetPerPt: b.feetPerPt });
        const impact = stitch.recalibrationImpact([{ name: "Curb", type: "linear", unit: "LF", quantity: 100 }, { name: "Pad", type: "area", unit: "SF", quantity: 1000 }, { name: "Posts", type: "count", unit: "EA", quantity: 5 }], 0.99);
        const printed = stitch.printedCheck([{ x: 0, y: 0 }, { x: 0.505, y: 0 }], s, 50);
        const ctrl = stitch.controlPairs([{ label: "PC-1", at: { x: 0.3, y: 0.3 }, n: 4950, e: 1020 }], s, { rotation: 0, scale: 1, e0: 1000, n0: 5000, units: "intl-ft" });
        const r = (v, n = 5) => Math.round(v * 10 ** n) / 10 ** n;
        return {
          turn: j.ok ? r(j.join.fit.rotation, 6) : null, miss: j.ok ? r(j.join.missFt, 6) : null,
          chainC: r(chain.get("C").chain, 6),
          flagPct: flag ? r(flag.pct, 3) : null, likely: flag?.likely?.sheet ?? null, factor: flag?.likely ? r(flag.likely.factor) : null,
          count: impact.count, largest: impact.largest?.name ?? null, after: impact.largest ? r(impact.largest.after, 4) : null,
          printedOff: printed ? r(printed.offPct, 4) : null,
          ctrlX: r(ctrl[0].target.x, 6), ctrlY: r(ctrl[0].target.y, 6),
        };
      }
      if (c.kind === "places") {
        // D-797: the places a read-back rate shows.
        return { bcy: costing.rateDecimals(7093.66 / 10000, 7093.66), sf: costing.rateDecimals(1000 / 400, 1000) };
      }
      if (c.kind === "cents") {
        // D-797: the Labor list, each line's dollars split in cents within the line.
        const zero = costing.sumCosts([]);
        const crew = ["Laborer", "Operator", "Foreman"].map((role) => ({ role, count: 1, hourly_wage: 40 }));
        const line = (name, laborCost, components) => ({ name, unit: "LS", scope: "", subcontractor: "Unassigned", cost: { ...zero, laborCost, itemCost: laborCost }, qty: 1, netQty: 1, share: 1, components, shares: [] });
        const lines = [
          line("Crewed", 100, [{ row: { kind: "labor", crew_name: "Crew A", crew }, eval: { kind: "labor", mode: "lump", total: 100, manHours: 2.5, qty: 1 } }]),
          line("Typed 1", 0.005, []),
          line("Typed 2", 0.005, []),
        ];
        const rows = sums.summarise("labor", lines);
        const crewAt = rows.findIndex((r) => r.depth === 0 && r.label !== "Typed rates (no crew)");
        const crafts = [];
        for (let i = crewAt + 1; i < rows.length && rows[i].depth > 0; i++) crafts.push(rows[i]);
        const r2 = (x) => Math.round(x * 100) / 100;
        return {
          crafts: r2(crafts.reduce((t, r) => t + r.values.total, 0)),
          laborer: crafts.find((r) => r.label === "Laborer")?.values.total,
          typed: rows.find((r) => r.depth === 0 && r.label === "Typed rates (no crew)")?.values.total,
          total: r2(sums.summaryTotal(rows)),
          lines: r2(lines.reduce((t, l) => t + costing.asShown(l.cost).laborCost, 0)),
        };
      }
      if (c.kind === "components") {
        // D-766: each list over several lines, the same crew, material and equipment once, tied to the lines.
        const made = c.lines.map((l) => {
          const evals = c.components.map((row) => comps.evaluateComponent(row, { parent: 0, qty: l.quantity }));
          const cost = costing.computeLineCost({ quantity: l.quantity, unit: "SF", input: undefined, unitWastage: new Map(), components: evals, netQty: l.quantity });
          return { name: l.name, unit: "SF", scope: "Framing", subcontractor: "Unassigned", cost, qty: l.quantity, netQty: l.quantity, share: 1, components: c.components.map((row, i) => ({ row, eval: evals[i] })), shares: [] };
        });
        const outer = (r) => sums.summarise(r, made).filter((x) => x.depth === 0);
        const labor = outer("labor"), material = outer("material"), equipment = outer("equipment"), all = outer("all"), qty = outer("quantities");
        return {
          laborRows: labor.length, laborMh: labor.reduce((t, x) => t + Number(x.values.mh ?? 0), 0), labor: sums.summaryTotal(labor),
          materialRows: material.length, material: sums.summaryTotal(material), materialQty: Number(material[0]?.values.qty ?? 0),
          equipmentRows: equipment.length, equipment: sums.summaryTotal(equipment), equipmentDays: Number(equipment[0]?.values.days ?? 0),
          sections: all.length, all: sums.summaryTotal(all), lines: made.reduce((t, l) => t + l.cost.itemCost, 0),
          quantityRows: qty.length, quantity: Number(qty[0]?.values.qty ?? 0),
        };
      }
      if (c.kind === "units") {
        // D-762 A1: a line's (or a parent's, over its own Qty) unit figures read back from its totals.
        const one = (q, rows, input, share) =>
          costing.computeLineCost({ quantity: q, unit: c.unit ?? "SF", input, unitWastage: new Map(), components: (rows ?? []).map((row) => comps.evaluateComponent(row, { parent: 0, qty: q })), netQty: q, equipmentAllocation: share ?? null });
        if (c.parts) {
          const sum = costing.sumCosts(c.parts.map((p) => one(p.quantity, p.components, p.input, p.equipmentAllocation)));
          return { ...costing.derivedUnits(sum, c.parentQty), itemCost: sum.itemCost };
        }
        const r = one(c.quantity, c.components, c.input, c.equipmentAllocation);
        return { ...costing.derivedUnits(r, r.totalQty), itemCost: r.itemCost };
      }
      if (c.kind === "alloc") {
        const r = alloc.allocateResource(c.res, c.hosts);
        return { total: r.total, unallocated: r.unallocated, allocations: Object.fromEntries(r.allocations) };
      }
      if (c.kind === "keep") {
        const env = { parent: 0, qty: c.quantity };
        const whole = costing.computeLineCost({ quantity: c.quantity, unit: "SF", input: costing.EMPTY_COST_INPUT, unitWastage: new Map(), components: c.components.map((row) => comps.evaluateComponent(row, env)) });
        return removal.keepRates(c.keepKind, whole);
      }
      if (c.kind === "stored") {
        // D-766 F0: the numbers the workbook stores, not only their formats.
        const KIND = { qty: "qty", total_mh: "qty", unit_mh: "rate", wage: "money", labor_cost: "money", unit_labor: "unitMoney" };
        const keys = Object.keys(KIND);
        const cols = keys.map((key) => ({ key, label: key, width: 60, kind: KIND[key] }));
        const rows = c.rows.map((values, i) => ({ kind: "item", depth: 0, itemKey: String(i), parentKey: null, parent: false, context: false, unitEquipment: false, values, color: null }));
        const ws = Object.values(workbook.buildWorkbook([{ name: "T", banner: null, rows }], cols, { formulas: false, grids: false, grouping: false }).Sheets)[0];
        const at = (key, row) => ws[String.fromCharCode(65 + keys.indexOf(key)) + row]?.v;
        return { qty: at("qty", 2), total_mh: at("total_mh", 2), unit_mh: at("unit_mh", 2), wage: at("wage", 2), labor_cost: at("labor_cost", 2), unit_labor: at("unit_labor", 2), qty2: at("qty", 3), unit_mh2: at("unit_mh", 3), labor_cost2: at("labor_cost", 3), total: at("labor_cost", 4) };
      }
      if (c.kind === "workbook") {
        const keys = ["qty", "wastage", "qty_wastage", "multiplier", "total_qty", "unit_mh", "total_mh", "wage", "labor_cost", "unit_equipment", "equipment", "unit_material", "total_material", "subcontract", "item_cost"];
        const cols = keys.map((key) => ({ key, label: key, width: 60, kind: key === "wastage" ? "pct" : "money" }));
        const rows = c.rows.map((values, i) => ({ kind: "item", depth: 0, itemKey: String(i), parentKey: null, parent: false, context: false, unitEquipment: false, values, color: null }));
        const ws = Object.values(workbook.buildWorkbook([{ name: "T", banner: null, rows }], cols, { formulas: true, grids: false, grouping: false }).Sheets)[0];
        const at = (key, row) => ws[String.fromCharCode(65 + keys.indexOf(key)) + row];
        return { typedMaterialFormula: Boolean(at("total_material", 2)?.f), typedItemCostFormula: Boolean(at("item_cost", 2)?.f), lumpMaterialFormula: Boolean(at("total_material", 3)?.f), lumpItemCostFormula: Boolean(at("item_cost", 3)?.f), lumpMaterialValue: at("total_material", 3)?.v };
      }
      if (c.kind === "disposal") {
        // D-1035: dump sites, the cheapest pick, the flag and the haul cycle, through the app's own modules.
        const [d, h, m] = [dispo, haulMod, siteMats];
        const a = c.args;
        if (c.run === "fee") {
          const per = d.feePerLcy(a.fee, a.unit, a.material, a.payload);
          return { perLcy: per, total: per == null ? null : per * a.lcy };
        }
        if (c.run === "haul") {
          const r = h.haulCycle(a.qty, a.inputs);
          return r ? { trucks: r.trucks, loads: r.loads, cycleMin: r.cycleMin, hours: r.hours, truckHours: r.trucks * r.hours, basis: r.basis } : { trucks: null };
        }
        if (c.run === "cheapest") {
          const costs = d.siteCosts(a.sites, a.material, a.lcy, a.haul, a.truckRate);
          const pick = d.chooseSite(costs, a.picked ?? null);
          return { chosen: pick.chosen?.site.id ?? null, by: pick.by, runnerUp: pick.runnerUp?.site.id ?? null, chosenTotal: pick.chosen?.total ?? null, runnerTotal: pick.runnerUp?.total ?? null, chosenTrucks: pick.chosen?.haul?.trucks ?? null, perDollar: d.perDollarLcy(a.lcy, a.taxRate ?? 0, a.taxed ?? false) };
        }
        if (c.run === "flag") return { flagged: d.checkDumpFee(a) };
        if (c.run === "fallback") {
          // D-1043: the app's fallback range by material, its midpoint the release's price.
          const [low, high] = d.FALLBACK_PER_TON[a.material];
          return { low, high, mid: (low + high) / 2 };
        }
        if (c.run === "role") {
          const [fee] = m.siteMaterials({ role: a.role, unit: a.unit, variant: a.variant, name: a.name, matFactor: a.matFactor }) ?? [];
          if (!fee) return { matKey: null };
          const e = comps.evaluateComponent({ ...c.row, qty_formula: fee.qty, unit_price: a.price }, { parent: 0, qty: a.lcy });
          return { matKey: fee.matKey, kind: fee.kind ?? "material", unit: fee.unit, tons: e.qty, total: e.total };
        }
        return {};
      }
      if (c.kind === "section") {
        // F54 (D-1494): Properties' Cost Components section and the Estimating tab's leaf line, each as its screen calls
        // the engine (ProjectTakeoff's propertiesCostSection, EstimatingView's leafCost), and the section's rows added.
        const ctx = { items: envItems, scales: envs.sheetScales([envSheet]), vars: new Map(c.vars) };
        const item = envItems.find((i) => i.uuid === c.host);
        const unitWastage = new Map();
        const env = envs.componentEnv(item.uuid, item.effective_quantity, ctx);
        const evals = host.evaluateHost(c.components, env, { lib: null, spread: null, qtyUnit: item.unit });
        const section = costing.asShown(costing.computeLineCost({ quantity: item.effective_quantity, unit: item.unit, input: undefined, unitWastage, multiplier: 1, components: evals, netQty: item.effective_quantity, rules: 1 })).itemCost;
        const lineEnv = envs.componentEnv(item.uuid, item.effective_quantity, ctx);
        const lineEvals = host.evaluateHost(c.components, lineEnv, { lib: null, spread: null, qtyUnit: item.unit, burden: undefined });
        const estimating = costing.asShown(costing.computeLineCost({ quantity: item.effective_quantity, unit: item.unit, input: undefined, unitWastage, multiplier: 1, components: lineEvals, netQty: item.effective_quantity, equipmentAllocation: null, equipmentAllocationParts: undefined, burdenFallback: undefined, rules: 1 })).itemCost;
        const rows = Math.round(evals.reduce((t, e) => t + e.total, 0) * 100) / 100;
        return { section, estimating, rows };
      }
      if (c.kind === "env") {
        const ctx = { items: envItems, scales: envs.sheetScales([envSheet]), vars: new Map(c.vars) };
        const host = envItems.find((i) => i.uuid === c.host);
        const env = envs.componentEnv(c.host, host.effective_quantity, ctx);
        return costing.computeLineCost({ quantity: host.effective_quantity, unit: "SF", input: undefined, unitWastage: new Map(), components: c.components.map((row) => comps.evaluateComponent(row, env)), netQty: host.effective_quantity });
      }
      const env = { parent: 0, qty: c.quantity };
      return costing.computeLineCost({
        quantity: c.quantity,
        unit: c.unit,
        input: c.input,
        unitWastage: new Map(c.unitWastage ?? []),
        share: c.share,
        multiplier: c.multiplier,
        components: (c.components ?? []).map((row) => comps.evaluateComponent(row, env)),
        netQty: c.quantity,
        equipmentAllocation: c.equipmentAllocation ?? null,
      });
    });
  }, [COST_CASES, ENV_ITEMS, ENV_SHEET, pythonSeed]);
  // General requirements rows (F59 step c1, D-1594; c4, D-1592): the driver module's figures through the app's own engine,
  // the way the grid and the runner price a general requirement line (rules 2, no wastage, multiplier 1); the table check
  // (§3.2) and the bid's gross-up through the same modules.
  // Bid Form rows (F60, D-1623): the owner's items priced from the lines by the grid's own module, the app's bond in them.
  bidform = await page.evaluate(runBidForm, BIDFORM_CASES);
  schedule = await page.evaluate(runSchedule, SCHEDULE_INPUT);
  genreq = await page.evaluate(async (cases) => {
    const gr = await import("/src/lib/estimate/generalRequirements.ts");
    const comps = await import("/src/lib/estimate/components.ts");
    const costing = await import("/src/lib/estimate/costing.ts");
    const ot = await import("/src/lib/estimate/overtime.ts");
    const bs = await import("/src/lib/estimate/bidSummary.ts");
    const st = await import("/src/features/genreq/starters.ts");
    const money = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const price = (c, weeks) => {
      const x = c.ctx ?? {};
      // D-1608: `wages` is the project's wage set by craft name (an empty object: a project with none); the old rows' `laborerRate` stays.
      const ctx = { scope: { weeks, fieldWeeks: x.fieldWeeks ?? null, earthworkWeeks: x.earthworkWeeks ?? null, directCost: x.directCost ?? 0, directLabor: x.directLabor ?? 0 }, jobType: x.jobType ?? null, weekHours: x.weekHours ?? 40, prices: new Map(Object.entries(x.prices ?? {})), wages: x.wages ? new Map(Object.entries(x.wages)) : null, laborerRate: x.laborerRate ?? null, grossSf: x.grossSf ?? null, hardscapeSf: x.hardscapeSf ?? null, sheetCount: x.sheetCount ?? null, laborHours: x.laborHours ?? null, typedQuantity: x.typedQuantity ?? null, costKind: x.costKind ?? null };
      const driver = { driver_kind: c.driver.kind, params: c.driver.params ?? {}, state: c.driver.state ?? "on", typed_over: c.driver.typed_over ?? false };
      const r = gr.grLine(driver, { itemUuid: c.id, name: c.name ?? null, unit: c.unit ?? null }, ctx);
      const burden = x.burden == null ? undefined : { byCraft: {}, fallback: x.burden };
      const evals = r.components.map((row) => comps.evaluateComponent(row, { parent: r.quantity, qty: r.quantity }, burden));
      const cost = costing.computeLineCost({ quantity: r.quantity, unit: r.unit, input: gr.grCostInput(), unitWastage: new Map(), components: evals, netQty: r.quantity, burdenFallback: burden?.fallback, rules: 2 });
      const labor = evals.find((e) => e.kind === "labor");
      const rule = { overtime: true, daily: false, daysPerWeek: 5 };
      return {
        state: r.state, staff: r.staff, note: r.note, quantity: r.quantity, unit: r.unit, components: r.components.length, bidPct: r.bidPct ?? null,
        // D-1608: which rate a craft line used, and the Priced-by words as the grid shows them.
        wageSource: r.wage?.source ?? null, wageCraft: r.wage?.craft ?? null, wageRate: r.wage?.rate ?? null, words: gr.grDriverWords(driver, r, { prices: ctx.prices, fmt: (n) => money.format(n) }),
        itemCost: cost.itemCost, laborCost: cost.laborCost, equipmentCost: cost.equipmentCost, materialCost: cost.totalMaterialCost, otherCost: cost.otherCost, subcontractCost: cost.subcontractCost, manHours: cost.totalManHours, laborBurden: cost.laborBurden ?? 0,
        burdenFraction: labor ? (labor.burdenFraction ?? null) : null,
        // §3.6: staff labor never enters the overtime base; beside it, what the premium would be on a production crew of the same dollars.
        overtime: x.hoursPerDay ? ot.overtimePremium(rule, x.hoursPerDay, r.staff ? 0 : cost.laborCost) : null,
        overtimeIfProduction: x.hoursPerDay ? ot.overtimePremium(rule, x.hoursPerDay, cost.laborCost) : null,
      };
    };
    return cases.map((c) => {
      if (c.kind === "weeks") return { priced: gr.pricedWeeks(c.duration), withFloat: gr.weeksWithFloat(c.duration), over: gr.contractTimeCheck(c.duration).over, weekHours: gr.weekHours(c.duration) };
      if (c.kind === "scope") return gr.scopeTime({ duration: c.duration ?? null, alternate: c.alternate ?? null });
      if (c.kind === "marker") return { gr: gr.isGeneralRequirement(c.item, new Map(Object.entries(c.nodes))) };
      if (c.kind === "check") {
        const k = gr.tableCheck({ rates: c.rates, jobType: c.jobType, directCost: c.directCost, bandCost: c.bandCost ?? null, built: c.built ?? [], tolerancePct: c.tolerancePct ?? null });
        const out = { band: k.band ? `${k.band.band_low}-${k.band.band_high}` : null, sevenBuilt: k.sevenBuilt, sevenTable: k.sevenTable, sevenRatio: k.sevenRatioText, sevenFlagged: k.sevenFlagged, notInTable: k.notInTable, grandTotal: k.grandTotal };
        for (const r of k.rows) Object.assign(out, { [`${r.line}Table`]: r.table, [`${r.line}Built`]: r.built, [`${r.line}Ratio`]: r.ratioText, [`${r.line}Flagged`]: r.flagged });
        return out;
      }
      if (c.kind === "bid") {
        const s = bs.computeBid(c.totals, { ...bs.NO_BID_RATES, ...c.rates });
        return { total: s.total, ...Object.fromEntries(s.lines.map((l) => [l.key, l.amount])) };
      }
      if (c.kind === "starters") {
        // D-1612: the lines a job gets (`starterLinesFor`, the grid's and the dialog's function) and what the engine prices
        // them at; counts, the states and the totals by kind to the cent.
        const made = st.starterLinesFor(c.templates, c.rates, c.jobType, c.bandCost);
        const counts = st.starterCounts(made);
        const sums = { itemCost: 0, laborCost: 0, equipmentCost: 0, materialCost: 0, subcontractCost: 0, otherCost: 0 };
        const states = {};
        for (const l of made) {
          if (l.state !== "on") continue;
          const r = price({ id: l.template.key, driver: { kind: l.template.driver_kind, params: l.params }, ctx: { ...c.ctx, costKind: l.template.cost_kind } }, c.ctx.weeks);
          states[r.state] = (states[r.state] ?? 0) + 1;
          for (const k of Object.keys(sums)) sums[k] += r[k];
        }
        const toCents = (v) => Math.round(v * 100) / 100;
        return { made: counts.made, on: counts.on, off: counts.off, calculated: states.calculated ?? 0, waiting: states.needs_basis ?? 0, inBid: states.in_bid ?? 0, ...Object.fromEntries(Object.entries(sums).map(([k, v]) => [k, toCents(v)])) };
      }
      const out = price(c, c.ctx?.weeks ?? null);
      if (c.alternateWeeks !== undefined) out.alternate = price(c, c.alternateWeeks).itemCost;
      return out;
    });
  }, GENREQ_ALL);
  // Sub-item formula rows (D-244, D-245): lib/takeoff/subItems, before and after drawing.
  subs = await page.evaluate(async (cases) => {
    const envs = await import("/src/lib/takeoff/subItems/env.ts");
    const f = await import("/src/lib/takeoff/subItems/formula.ts");
    const bd = await import("/src/lib/takeoff/subItems/beforeDrawing.ts");
    const pd = await import("/src/lib/takeoff/dimensions/parseDimension.ts");
    const dv = await import("/src/lib/takeoff/subItems/derived.ts");
    return cases.map((c) => {
      if (c.offers) {
        const dims = c.offers.dims.map(([local_key, name, kind]) => ({ local_key, name, kind }));
        const unit = (o) => (o.dimension === "volume" ? "CY" : o.dimension === "area" ? "SF" : "LF");
        return { labels: dv.derivedOffers(c.offers.bases, dims, { countShape: c.offers.countShape ?? null }).map((o) => `${o.label} ${dv.offerToken(o, unit(o))}`) };
      }
      if (c.parse) {
        const r = pd.parseDimension(c.parse, "FT");
        return { feet: "feet" in r ? r.feet : r.error };
      }
      const dims = new Map(Object.entries(c.dims));
      const out = {};
      if (c.before) {
        const [r] = bd.evaluateBeforeDrawing([{ name: "row", formula: c.formula }], { parent: 0, baseUnavailableMessage: "Not until the measurement is drawn", dims }, c.type);
        out.before = !r.ok ? "error" : r.pending ? "pending" : "value";
      }
      const shapes = (c.shapes ?? []).map((s) => ({ sheet: "s", geomType: c.type, vertices: s.map(([x, y]) => ({ x, y })), closed: c.type === "sf", meta: null }));
      const scaleOf = () => ({ feetPerPt: c.fpp, page: { widthPt: c.page[0], heightPt: c.page[1] } });
      const prims = envs.parentPrimitives(c.type, shapes, scaleOf);
      const parent = c.type === "count" ? c.count : c.type === "sf" ? prims.areaSF : prims.linearFT;
      const r = f.evaluateFormula(c.formula, envs.buildFormulaEnv({ parentType: c.type, parentQuantity: parent, shapes, scaleOf, dims, siblings: new Map() }));
      out.value = r.ok ? r.value : null;
      if (!r.ok) out.error = r.error;
      return out;
    });
  }, SUBITEM_CASES);
  // Exported-formula rows (D-249): lib/estimate/exportFormulas, read as Excel reads them.
  xl = await page.evaluate(async ([cases, cells]) => {
    const x = await import("/src/lib/estimate/exportFormulas.ts");
    const f = await import("/src/lib/takeoff/subItems/formula.ts");
    const envOf = (e) => ({ ...e, dims: new Map(Object.entries(e.dims ?? {})) });
    const cellsFn = new Function("env", "links", `return (${cells})(env, links)`);
    return cases.map((c) => {
      if ("verified" in c) return { verified: x.verifiedQtyExpression(c.formula, envOf(c.env), f.evaluateFormula(c.formula, envOf(c.env)).value) };
      const expr = x.toExcelExpression(c.formula, envOf(c.env));
      if (!expr) return { text: null };
      const text = x.resolveLinks(expr, (kind, key) => (kind === "P" ? c.links.P : c.links[key]) ?? null);
      const read = (values) => x.evaluateCellFormula(text, (ref, sheet) => values[sheet ? `${sheet}!${ref}` : ref] ?? null);
      const out = { text, value: read(cellsFn(c.env, c.links)), app: f.evaluateFormula(c.formula, envOf(c.env)).value };
      if (c.change) Object.assign(out, { changed: read(cellsFn(c.change, c.links)), appChanged: f.evaluateFormula(c.formula, envOf(c.change)).value });
      return out;
    });
  }, [EXCEL_CASES, cellsOf.toString()]);
  // "How this quantity is derived" rows (D-250).
  ex = await page.evaluate(async (cases) => {
    const q = await import("/src/lib/estimate/quantityExplain.ts");
    const f = await import("/src/lib/takeoff/subItems/formula.ts");
    const names = { dimension: (k) => k, variable: () => null, rough: () => null, derived: () => null };
    return cases.map((c) => {
      if (c.parent) {
        const p = q.explainParent(c.parent, c.sheets);
        return { multiplied: p.multiplied, shares: p.sheets.map((s) => s.share) };
      }
      const env = { ...c.env, dims: new Map(Object.entries(c.env.dims)) };
      const e = q.explainSubItem(c.formula, env, names);
      return { substituted: e.substituted, steps: e.steps, value: e.value, app: f.evaluateFormula(c.formula, env).value };
    });
  }, EXPLAIN_CASES);
  // Metric rows (D-375, D-376): lib/measure and the dimension parser.
  mt = await page.evaluate(async ([entry, display, manual, names, dims, pinned, picks]) => {
    const u = await import("/src/lib/takeoff/subItems/units.ts");
    const m = await import("/src/lib/measure.ts");
    const n = await import("/src/lib/takeoff/displayName.ts");
    const dt = await import("/src/lib/takeoff/engine/dimension.ts");
    const d = await import("/src/lib/takeoff/dimensions/parseDimension.ts");
    const z = await import("/src/lib/takeoff/dimensions/itemDimensions.ts");
    return {
      entry: entry.map((c) => {
        const feet = d.parseHeightFeet(c.raw, true);
        return { feet, readback: feet === null ? null : m.formatMetricLength(feet, c.raw), zero: feet === null ? null : z.isEmptyOrZeroDimensionValue(feet) };
      }),
      display: display.map((c) => m.displayQuantity(c.value, c.unit, "metric")),
      manual: manual.map((c) => {
        const stored = c.typed / m.metricFactor(c.tool);
        return { stored, shownText: m.formatDisplayQuantity(stored, c.tool, "metric") };
      }),
      names: names.map((c) => n.displayName(c.item, c.system)),
      dims: dims.map((c) => dt.formatMeters(c.feet)),
      pinned: pinned.map((c) => ({ ...m.displayQuantity(c.value, c.ref, c.system), factor: c.system === "metric" ? m.metricFactor(c.ref) : null })),
      picks: picks.map((c) => {
        const g = u.unitChoices(c.system);
        const hit = g[c.group].find((x) => x.label === c.label);
        return hit ? { code: hit.code, pinned: hit.pinned } : null;
      }),
    };
  }, [ENTRY_CASES, DISPLAY_CASES, MANUAL_CASES, NAME_CASES, DIMENSION_TOOL_CASES, PINNED_CASES, PICK_CASES]);
  // Phase E: sub-item formulas in a metric project, and the template warning's constants.
  mt.fx = await page.evaluate(async ([cases, constants]) => {
    const e = await import("/src/lib/takeoff/subItems/inSystem.ts");
    return {
      fx: cases.map((c) => {
        const m = (o) => new Map(Object.entries(o ?? {}));
        const env = { parent: c.parent, dims: m(c.dims), subs: m(c.subs), refs: m(c.refs) };
        const r = e.evaluateInSystem(c.formula, env, { system: c.system, parentUnit: c.parentUnit, resultUnit: c.resultUnit, subUnits: m(c.subUnits), refUnits: m(c.refUnits) });
        return r.ok ? r.value : { error: r.error };
      }),
      constants: constants.map((c) => e.formulasWithAddedConstants(c.rows).map((r) => r.name)),
    };
  }, [FORMULA_SYSTEM_CASES, CONSTANT_CASES]);
  // D-397: cost-component formulas, the Quantity popover and the export in a metric project.
  mt.b2 = await page.evaluate(async ([comps, explainCases, excelCases]) => {
    const cm = await import("/src/lib/estimate/components.ts");
    const qe = await import("/src/lib/estimate/quantityExplain.ts");
    const sy = await import("/src/lib/takeoff/subItems/inSystem.ts");
    const xf = await import("/src/lib/estimate/exportFormulas.ts");
    const map = (o) => new Map(Object.entries(o ?? {}));
    const names = { lengthUnit: "m", dimension: () => "Depth", variable: () => null, rough: () => null, derived: () => null };
    const components = comps.map((c) => {
      const env = { parent: c.qty, qty: c.qty, units: { qty: c.hostUnit, parent: c.hostUnit } };
      const e = cm.evaluateComponent({ ...c.c, id: c.id, takeoff_item_id: "host", position: 0, name: c.id }, env);
      return e.error ? { error: e.error } : e.total;
    });
    const explains = explainsIn(explainCases);
    function explainsIn(list) {
      return list.map((c) => {
        if (c.sheets) {
          const e = qe.parentInMetric(qe.explainParent(c.parent, c.sheets), c.parent.unit);
          return { measured: e.measured, unit: e.unit, deductArea: e.sheets[0]?.deductArea ?? null, areaUnit: e.areaUnit, lengthUnit: e.lengthUnit, multiplied: e.multiplied, depth: e.volume?.depthFt ?? null, volumeIn: e.volumeIn };
        }
        const env = sy.metricEnv({ parent: c.parent, dims: map(c.dims) }, c.parentUnit, {});
        const e = qe.explainSubItem(c.formula, env, names);
        return { substituted: e.substituted, value: e.value, dimUnit: e.inputs.find((i) => i.kind === "dimension")?.unit ?? null };
      });
    }
    const excels = excelCases.map((c) => {
      const env = sy.metricEnv({ parent: c.parent, dims: map(c.dims) }, c.parentUnit, {});
      const expr = xf.verifiedQtyExpression(c.formula, env, c.cell);
      if (!expr) return { live: false };
      const read = xf.evaluateCellFormula(xf.literalExpression(expr), () => null);
      return { live: true, read, expr };
    });
    return { components, explains, excels };
  }, [COMPONENT_SYSTEM_CASES, EXPLAIN_METRIC_CASES, EXCEL_METRIC_CASES]);
  // D-399…D-404: the six spots closed, each through the code its screen calls.
  mt.close = await page.evaluate(async (cases) => {
    const lo = await import("/src/features/project/locale.ts");
    const ms = await import("/src/lib/measure.ts");
    const dm = await import("/src/lib/takeoff/dimensions/itemDimensions.ts");
    const os = await import("/src/features/takeoff/earthwork/registration/offset.ts");
    const jt = await import("/src/features/takeoff/earthwork/site/joinText.ts");
    const se = await import("/src/lib/estimate/sharedEquipment.ts");
    const ce = await import("/src/lib/estimate/componentEnv.ts");
    const cm = await import("/src/lib/estimate/components.ts");
    const metric = lo.measureFormat("metric");
    return cases.map((c) => {
      if (c.kind === "offset-shown") return os.offsetShown(c.feet, c.metric);
      if (c.kind === "join-length") return jt.joinLength(c.feet, c.places, c.metric);
      if (c.kind === "template-preview") {
        const env = ce.templatePreviewEnv(c.typed, c.unit, c.system);
        const e = cm.evaluateComponent({ ...c.c, formula_unit_system: c.system, id: c.id, takeoff_item_id: "t", position: 0, name: c.id }, env);
        return e.error ? { error: e.error } : Math.round(e.total * 100) / 100;
      }
      if (c.kind === "usage") {
        const host = { id: "h", name: "h", effNode: null, qty: c.qty, unit: c.unit, laborCrewHours: null, hasSubcontract: false, env: { parent: c.qty, qty: c.qty, units: { qty: c.unit, parent: c.unit } } };
        const r = se.resolveUsage(host, { resource_id: "r", takeoff_item_id: "h", usage_formula: c.formula, formula_unit_system: c.system, usage_hours_override: null, manual_pct: null, excluded: false, last_share: null });
        return r.error ? { error: r.error } : r.hours;
      }
      if (c.kind === "rate-shown") return ms.perUnitShown(c.stored, c.f);
      if (c.kind === "rate-stored") return ms.perUnitStored(c.typed, c.f);
      if (c.kind === "offset-feet") return os.offsetFeet(c.typed, c.metric);
      if (c.kind === "dim-length") return ms.formatMetricLength(dm.dimensionFeetMap([{ ...c.dim, id: "x", item_id: "i" }]).get(c.dim.local_key) ?? NaN);
      if (c.kind === "guest-format") return metric.format(c.value, c.unit);
      if (c.kind === "guest-quantity") return metric.quantity(c.value, c.unit).value;
      return { error: "unknown kind " + c.kind };
    });
  }, CLOSE_CASES);
  // D-620, D-632: the clicks through the app's own pen (Ortho on or off), then the shape, then its figure.
  mt.pen = await page.evaluate(async (cases) => {
    const sn = await import("/src/lib/takeoff/engine/snap.ts");
    const dr = await import("/src/lib/takeoff/engine/draw.ts");
    const q = await import("/src/lib/takeoff/quantity.ts");
    return cases.map((c) => {
      const page = { widthPt: c.page[0], heightPt: c.page[1] };
      const view = { pxPerNormX: c.page[0] / 2, pxPerNormY: c.page[1] / 2 };
      // Each click from the run's last vertex, as the canvas's pen: an A-arc's through point is
      // not a vertex, so its end is taken from the arc's start too.
      const landed = [];
      const vertices = [];
      for (const [k, p] of (c.clicks ?? [c.a, c.b]).entries()) {
        const at = sn.orthoPen(vertices[vertices.length - 1], { x: p[0], y: p[1] }, view, { ortho: c.ortho, tool: c.tool, mode: c.mode, arcArmed: (c.armed ?? []).includes(k), toleranceDeg: 15 });
        landed.push(at);
        if (k !== c.through) vertices.push(at);
      }
      const drawn = c.mode === "arc" || c.mode === "rectangle" || c.mode === "ellipse" ? landed : vertices;
      const shape = dr.shapeFrom(c.tool, c.mode, drawn, page);
      let meta = shape.meta;
      if (c.through !== undefined) {
        // The canvas's inline arc (F7-S9): the edge from the vertex before the through point bends through it.
        const i = c.through - 1;
        meta = { ...(meta ?? {}), arcs: [{ i, ...dr.arcFrom3(landed[c.through - 1], landed[c.through], landed[c.through + 1], page) }] };
      }
      const value =
        c.tool === "sf"
          ? q.areaOnSheet([{ points: shape.points, meta }], [], c.fpp, page)
          : q.quantityFor("lf", shape.points, c.fpp, meta, page);
      return { value, end: [landed[landed.length - 1].x, landed[landed.length - 1].y], landed: landed.map((p) => [p.x, p.y]) };
    });
  }, PEN_CASES);
  // D-1293: the cursor tip's words and figures for a run in hand and a pen.
  mt.tip = await page.evaluate(async (cases) => {
    const t = await import("/src/lib/takeoff/engine/cursorTip.ts");
    return cases.map((c) => t.cursorTipText(c.input));
  }, TIP_CASES);
  // D-1534: what the Earthwork Volumes panel's figures are while a Calculate runs.
  mt.volumesShown = await page.evaluate(async (cases) => {
    const v = await import("/src/lib/takeoff/earthwork/volumesShown.ts");
    return cases.map((c) => v.volumesShown(c.has, c.calculating));
  }, VOLUMES_SHOWN_CASES);
  // F13's rows: lib/takeoff/autoCount on synthetic sheets (D-189).
  ac = await page.evaluate(async ([cases, pipe]) => {
    const vm = await import("/src/lib/takeoff/autoCount/vectorMatch.ts");
    const rp = await import("/src/lib/takeoff/autoCount/resultPipeline.ts");
    const vc = await import("/src/lib/takeoff/autoCount/valleyCut.ts");
    const st = await import("/src/lib/takeoff/autoCount/settings.ts");
    const vector = cases.map((c) => {
      const polylines = c.page.map((s) => ({ closed: s.closed, pts: s.pts.map(([x, y]) => ({ x, y })) }));
      const template = vm.buildVectorTemplate(polylines, c.box, []);
      if (!template) return { error: "no template" };
      const raw = vm.matchVectorSymbols(polylines, template, 0.15, undefined, [], { ...c.opts, dropUniqueAnchors: true, aspect: c.aspect });
      const { candidates } = rp.finalizeAutoCountCandidates(raw, { floor: 0.15, iouThreshold: 0.6 });
      const out = {};
      let instancesAboveBar = 0;
      const aboveNames = [];
      let decoyAboveBar = false;
      for (const pr of c.probes) {
        const hit = candidates.find((k) => pr.x >= k.bbox.x && pr.x <= k.bbox.x + k.bbox.w && pr.y >= k.bbox.y && pr.y <= k.bbox.y + k.bbox.h);
        if (!hit) continue;
        const above = rp.isAutoCountChecked(hit.score, 78);
        if (pr.name.startsWith("decoy")) { if (above) decoyAboveBar = true; continue; }
        if (above) {
          instancesAboveBar++;
          aboveNames.push(pr.name);
          out[pr.name] = `${hit.mirrored ? "m" : ""}${hit.turn ?? 0}`;
        }
        if (pr.name === "asDrawn") out.selfScore = Math.round(hit.score * 1e6) / 1e6;
      }
      return { ...out, instancesAboveBar, decoyAboveBar, above: aboveNames.join(",") };
    });
    const pipeline = pipe.map((c) => {
      if (c.kind === "nms") return { survivors: rp.finalizeAutoCountCandidates(c.candidates, { floor: 0 }).candidates.map((k) => k.id).join(",") };
      if (c.kind === "check") return { at78: rp.isAutoCountChecked(0.78, 78), under78: rp.isAutoCountChecked(0.7799, 78), nearOneAt100: rp.isAutoCountChecked(0.9995, 100) };
      if (c.kind === "saturation") {
        return {
          flat: rp.detectSaturation(Array(60).fill(0.9)).saturated,
          separated: rp.detectSaturation([...Array(60).fill(0.95), ...Array(10).fill(0.3)]).saturated,
        };
      }
      if (c.kind === "valley") {
        const r = vc.computeValleyCut(c.scores.map(([score, checked]) => ({ score, checked })), 78);
        return { mode: r.mode, visible: r.visibleUnchecked.map((k) => k.score).join(","), drawer: r.drawer.map((k) => k.score).join(",") };
      }
      if (c.kind === "settings") {
        const n = st.normalizeAutoCountSettings(c.raw);
        return { overlapAllowed: n.overlapAllowed, rotations: n.rotations, vectorRotations: n.vectorRotations, includeMirror: n.includeMirror, sensitivity: n.sensitivity, angles: st.anglesForRotations(n.rotations).length };
      }
      return { error: c.kind };
    });
    return { vector, pipeline };
  }, [AUTOCOUNT_CASES, AUTOCOUNT_PIPELINE_CASES]);
  // Overlay's Highlight changes (overlay plan §3.1): lib/takeoff/overlay/difference.ts on hand-drawn rasters.
  overlay = await page.evaluate(runOverlay, [OVERLAY_MASK_CASES, OVERLAY_PAINT_CASES, OVERLAY_NUMBER_CASES]);
  // F18's registration rows: lib/takeoff/earthwork/register.ts (D-188).
  reg = await page.evaluate(async (cases) => {
    const r = await import("/src/lib/takeoff/earthwork/register.ts");
    const geo = await import("/src/lib/takeoff/earthwork/export/georef.ts");
    const sc = ([feetPerPt, widthPt, heightPt]) => ({ feetPerPt, widthPt, heightPt });
    return cases.map((c) => {
      if (c.kind === "georef") {
        const points = c.points.map(([x, y, n, e, check], i) => ({ label: "CP-" + (i + 1), at: { x, y }, n, e, ...(check ? { check: true } : {}) }));
        const f = geo.fitGeoref(points, sc(c.scale), c.units, { fitScale: c.fitScale !== false });
        if (!f.ok) return { ok: false, reason: f.reason };
        const out = { ok: true, rotationDeg: r.rotationDegrees(f.fit.rotation), scale: f.fit.scale, maxResidual: Math.max(...f.fit.residuals), rms: f.fit.rms };
        // The fourth-monument check (D-674): the largest check point's miss.
        if (points.some((p) => p.check)) out.checkMiss = Math.max(...f.fit.residuals.filter((_, i) => points[i].check));
        if (c.probe) {
          const g = geo.gridOf(f.fit, { x: c.probe[0], y: c.probe[1] }, sc(c.scale));
          out.probe = `${+g.n.toFixed(9)},${+g.e.toFixed(9)}`;
        }
        return out;
      }
      const pairs = c.pairs.map(([[sx, sy], [tx, ty]]) => ({ source: { x: sx, y: sy }, target: { x: tx, y: ty } }));
      const f = r.fitRigid(pairs, sc(c.src), sc(c.tgt), { fitScale: Boolean(c.fitScale) });
      if (!f.ok) return { ok: false, reason: f.reason };
      const out = { ok: true, rotationDeg: r.rotationDegrees(f.fit.rotation), scale: f.fit.scale, maxResidualFt: Math.max(...f.fit.residualsFt) };
      if (f.fit.distance) Object.assign(out, { diffPct: f.fit.distance.diffPct, level: f.fit.distance.level });
      if (c.probe) {
        const m = r.mapPoint({ x: c.probe[0], y: c.probe[1] }, f.fit, sc(c.src), sc(c.tgt));
        out.probe = `${+m.x.toFixed(9)},${+m.y.toFixed(9)}`;
      }
      return out;
    });
  }, REG_ROWS);
  // F19's site rows: lib/takeoff/earthwork/site.ts (D-231).
  site = await page.evaluate(async ([joins, shapes, g, h]) => {
    const st = await import("/src/lib/takeoff/earthwork/site.ts");
    const r = await import("/src/lib/takeoff/earthwork/register.ts");
    const tin = await import("/src/lib/takeoff/earthwork/tin/index.ts");
    const vol = await import("/src/lib/takeoff/earthwork/volume/index.ts");
    const bal = await import("/src/lib/takeoff/earthwork/balance.ts");
    const sf = await import("/src/lib/takeoff/earthwork/surfaces.ts");
    const fe = await import("/src/lib/takeoff/earthwork/siteFeatures.ts");
    const md = await import("/src/lib/takeoff/earthwork/model.ts");
    const sc = ([feetPerPt, widthPt, heightPt]) => ({ feetPerPt, widthPt, heightPt });
    const pt = ([x, y]) => ({ x, y });
    const fmt = (p) => `${+p.x.toFixed(9)},${+p.y.toFixed(9)}`;
    const rad = (d) => (d * Math.PI) / 180;
    const join = joins.map((c) => {
      if (c.kind === "place") {
        const p = st.placeMember({ rotation: rad(c.base.rotationDeg), scale: c.base.scale, tx: c.base.tx, ty: c.base.ty }, { rotation: rad(c.fit.rotationDeg), scale: c.fit.scale, tx: c.fit.tx, ty: c.fit.ty });
        return { rotationDeg: r.rotationDegrees(p.rotation), scale: p.scale, tx: p.tx, ty: p.ty };
      }
      const res = st.fitJoin(c.source.map(pt), sc(c.src), c.target.map(pt), sc(c.tgt), { fitScale: Boolean(c.fitScale), sourceCentre: c.sourceCentre && pt(c.sourceCentre), targetCentre: c.targetCentre && pt(c.targetCentre) });
      if (!res.ok) return { ok: false, reason: res.reason };
      const f = res.join.fit;
      const out = { ok: true, reversed: res.join.reversed, rotationDeg: r.rotationDegrees(f.rotation), scale: f.scale, missFt: res.join.missFt };
      if (f.distance) Object.assign(out, { diffPct: f.distance.diffPct, level: f.distance.level });
      if (c.probe) out.probe = fmt(r.mapPoint(pt(c.probe), f, sc(c.src), sc(c.tgt)));
      return out;
    });
    const A = { sheet: "A", scale: sc(g.S20), placement: st.ANCHOR, region: st.visibleRegion([g.A_LINE.map(pt)], pt(g.A_CENTRE)), sortOrder: 0 };
    const fitB = st.fitJoin(g.B_LINE.map(pt), sc(g.S30), g.A_LINE.map(pt), sc(g.S20), { sourceCentre: pt(g.B_CENTRE), targetCentre: pt(g.A_CENTRE) });
    const B = { sheet: "B", scale: sc(g.S30), placement: st.placeMember(st.ANCHOR, fitB.join.fit), region: st.visibleRegion([g.B_LINE.map(pt)], pt(g.B_CENTRE)), sortOrder: 1 };
    const members = [A, B];
    const lenFt = (pts, m) => pts.slice(1).reduce((t, p, i) => { const a = r.toFeet(pts[i], m.scale); const b = r.toFeet(p, m.scale); return t + Math.hypot(b.x - a.x, b.y - a.y); }, 0);
    const areaFt = (rings, m) => rings.reduce((t, ring, k) => { const a = Math.abs(st.area(ring.map((p) => r.toFeet(p, m.scale)))); return t + (k === 0 ? a : -a); }, 0);
    const six = (v) => +v.toFixed(6);
    const shape = shapes.map((c) => {
      if (c.kind === "region") return { aArea: Math.abs(st.area(A.region)), bArea: Math.abs(st.area(B.region)) };
      // D-1161: a "within boundary" strip on one member strips the site's whole boundary (both members' united).
      if (c.kind === "strip-site-boundary") {
        const scale = { feetPerPt: 1, widthPt: 100, heightPt: 100 };
        const half = [pt([0, 0]), pt([0.5, 0]), pt([0.5, 1]), pt([0, 1])];
        const members = [
          { sheet: "A", scale, placement: { rotation: 0, scale: 1, tx: 0, ty: 0 }, region: half, sortOrder: 0 },
          { sheet: "B", scale, placement: { rotation: 0, scale: 1, tx: 50, ty: 0 }, region: half, sortOrder: 1 },
        ];
        const geo = (uuid, sheet, v) => ({ uuid, sheet_uuid: sheet, vertices_json: v, shape_meta: { kind: "boundary", closed: true }, role: "add", geometry_version: 1 });
        const items = [
          { uuid: "bA", type: "boundary", name: "Work Boundary", created_at: "", is_site_feature: false, geometries: [geo("gA", "A", c.boundaryA)] },
          { uuid: "bB", type: "boundary", name: "Work Boundary", created_at: "", is_site_feature: false, geometries: [geo("gB", "B", c.boundaryB)] },
        ];
        const surface = st.siteRuns(members, new Map(members.map((m) => [m.sheet, sf.sheetRuns(items, m.sheet)])));
        const strip = { uuid: "s1", sheet_uuid: "A", name: "Site Prep", depth_ft: 0.5, source: "boundary", feature_uuids: [], vertices_json: null, disposition: "haul_off", reuse_kind: null, created_at: "2026-01-01" };
        const sfOf = (r) => (Math.abs(r.reduce((t, p, k) => t + p.x * r[(k + 1) % r.length].y - r[(k + 1) % r.length].x * p.y, 0)) / 2) * surface.page.widthPt * surface.page.heightPt;
        const ex = st.siteExtras(members, items, [strip], surface);
        return { boundarySF: Math.round(sfOf(surface.runs.find((r) => r.kind === "boundary").points)), stripSF: Math.round(ex.strips[0].polygons.reduce((t, r) => t + sfOf(r), 0)) };
      }
      if (c.kind === "split") {
        const ps = st.splitAtJoins(c.run.map(pt), members);
        const ls = ps.map((p) => lenFt(p.points, members[p.member]));
        return { pieces: ps.length, members: ps.map((p) => p.member).join(","), lengthsFt: ls.map(six).join(","), totalFt: ls.reduce((a, b) => a + b, 0) };
      }
      if (c.kind === "clip") {
        const as = st.clipAreaToMembers(c.polygon.map(pt), members).map((p) => areaFt(p.rings, members[p.member]));
        const ds = st.clipAreaToMembers(c.deduct.map(pt), members).map((p) => areaFt(p.rings, members[p.member]));
        return { areasSf: as.map(six).join(","), totalSf: as.reduce((a, b) => a + b, 0), deductSf: ds.map(six).join(",") };
      }
      if (c.kind === "rejoin") {
        const ps = st.splitAtJoins(c.run.map(pt), members).map((p) => p.points.map((q) => st.toSite(q, members[p.member])));
        const chains = st.rejoinRuns([[...ps[1]].reverse(), ps[0]]);
        const ch = chains[0];
        const total = ch.slice(1).reduce((t, p, i) => t + Math.hypot(p.x - ch[i].x, p.y - ch[i].y), 0);
        return { chains: chains.length, totalFt: total, ends: [ch[0], ch[ch.length - 1]].sort((p, q) => p.x - q.x).map(fmt).join(" ") };
      }
      if (c.kind === "slide") return { point: fmt(st.slideOnMatchLine(pt(c.point), c.line.map(pt))) };
      if (c.kind === "clipstitch") {
        // Ground to each sheet's points: A 3.6 pt a foot; B 2.4 pt a foot of ground − (50, −20).
        const onA = ([x, y]) => ({ x: x * 3.6, y: y * 3.6 });
        const onB = ([x, y]) => ({ x: (x - 50) * 2.4, y: (y + 20) * 2.4 });
        const traced = (list, on) => list.map((l) => ({ id: l.id, surface: "EG", elevation: l.z, closed: Boolean(l.closed), pts: l.pts.map(on) }));
        const pa = st.clipTrace(traced(c.lines.a, onA), A);
        const pb = st.clipTrace(traced(c.lines.b, onB), B);
        const res = st.stitchTrace([pa, pb], [{ ...A, matchLines: [g.A_LINE.map(pt)] }, { ...B, matchLines: [g.B_LINE.map(pt)] }], 3);
        return { aPieces: pa.length, bPieces: pb.length, joined: res.joined.length, flags: res.flags.map((f) => f.code + ":" + f.message).join("|") };
      }
      if (c.kind === "site-accept") {
        // C-200 as one sheet: page 3's EG through its link, C-200's FG and boundary (as regaccept).
        const d = c.data;
        const src = { feetPerPt: 60 / 72, widthPt: 2448, heightPt: 1584 };
        const tgt = { feetPerPt: 30 / 72, widthPt: 2448, heightPt: 1584 };
        const fit = r.fitRigid(d.pairs.map((pr) => ({ source: pt(pr.source), target: pt(pr.target) })), src, tgt);
        if (!fit.ok) return { ok: false, reason: fit.reason };
        const eg = d.eg.map((x, i) => ({ item: "eg", geometry: "eg" + i, version: 1, kind: "contour", surface: "EG", elevation: x.z, points: x.p.map(pt) }));
        const fg = d.fg.map((x, i) => ({ item: x.kind === "contour" ? "fg" : "fgspots", geometry: "fg" + i, version: 1, kind: x.kind === "contour" ? "contour" : "spot_elevation", surface: "FG", elevation: x.z, points: x.p.map(pt) }));
        const whole = [...fg, { item: "b", geometry: "b", version: 1, kind: "boundary", surface: null, elevation: null, points: d.boundary.map(pt) }, ...r.mapRuns(eg, fit.fit, src, tgt, 0, "p3")];
        const labels = new Map(whole.map((x) => [x.item, x.item]));
        const calc = (rs, calibration) => {
          const b = rs.find((x) => x.kind === "boundary");
          return vol.computeVolumes({ eg: tin.runTinForSurface(rs, "EG", labels, calibration), fg: tin.runTinForSurface(rs, "FG", labels, calibration), boundary: b ? b.points : null, calibration, units: "CY" }, rs, labels);
        };
        // A crop: the runs clipped to x in [x0, x1] of C-200's page, normalised to the crop's own page.
        const crop = ([x0, x1]) => {
          const w = x1 - x0;
          const local = (q) => ({ x: (q.x - x0) / w, y: q.y });
          // Liang–Barsky against the crop's page, [x0, x1] × [0, 1]: the piece of a segment
          // inside it, and whether it entered or left there.
          const clipSeg = (a, b) => {
            let t0 = 0;
            let t1 = 1;
            const dx = b.x - a.x;
            const dy = b.y - a.y;
            for (const [pp, qq] of [[-dx, a.x - x0], [dx, x1 - a.x], [-dy, a.y], [dy, 1 - a.y]]) {
              if (pp === 0) {
                if (qq < 0) return null;
                continue;
              }
              const t = qq / pp;
              if (pp < 0) {
                if (t > t1) return null;
                if (t > t0) t0 = t;
              } else {
                if (t < t0) return null;
                if (t < t1) t1 = t;
              }
            }
            return { a: { x: a.x + t0 * dx, y: a.y + t0 * dy }, b: { x: a.x + t1 * dx, y: a.y + t1 * dy }, entered: t0 > 0, left: t1 < 1 };
          };
          const lines = (pts) => {
            const out = [];
            let cur = null;
            for (let k = 1; k < pts.length; k++) {
              const piece = clipSeg(pts[k - 1], pts[k]);
              if (!piece) {
                if (cur) out.push(cur), (cur = null);
                continue;
              }
              if (cur && piece.entered) out.push(cur), (cur = null);
              if (!cur) cur = [piece.a];
              cur.push(piece.b);
              if (piece.left) out.push(cur), (cur = null);
            }
            if (cur) out.push(cur);
            return out.filter((q) => q.length >= 2);
          };
          // Sutherland–Hodgman, one page edge at a time.
          const clipPoly = (poly, keep, cross) => {
            const out = [];
            for (let k = 0; k < poly.length; k++) {
              const a = poly[k];
              const b = poly[(k + 1) % poly.length];
              if (keep(a)) out.push(a);
              if (keep(a) !== keep(b)) out.push(cross(a, b));
            }
            return out;
          };
          const atX = (x) => (a, b) => ({ x, y: a.y + ((b.y - a.y) * (x - a.x)) / (b.x - a.x) });
          const atY = (y) => (a, b) => ({ x: a.x + ((b.x - a.x) * (y - a.y)) / (b.y - a.y), y });
          const inPage = (q) => q.x >= x0 && q.x <= x1 && q.y >= 0 && q.y <= 1;
          const runs = [];
          for (const run of whole) {
            if (run.kind === "boundary") {
              let ring = clipPoly(run.points, (q) => q.x >= x0, atX(x0));
              ring = clipPoly(ring, (q) => q.x <= x1, atX(x1));
              ring = clipPoly(ring, (q) => q.y >= 0, atY(0));
              ring = clipPoly(ring, (q) => q.y <= 1, atY(1));
              if (ring.length >= 3) runs.push({ ...run, points: ring.map(local) });
            } else if (run.kind === "spot_elevation") {
              if (inPage(run.points[0])) runs.push({ ...run, points: run.points.map(local) });
            } else lines(run.points).forEach((piece, k) => runs.push({ ...run, geometry: run.geometry + "#" + k, points: piece.map(local) }));
          }
          return { scale: { feetPerPt: tgt.feetPerPt, widthPt: tgt.widthPt * w, heightPt: tgt.heightPt }, runs, line: [pt([(c.line - x0) / w, 0]), pt([(c.line - x0) / w, 1])] };
        };
        // C-200 as one sheet: its own page's linework (page 3's EG runs past it; a trace of C-200
        // sees its page only), triangulated in true geometry, as the site is (a square frame,
        // D-271 20). The sheet engine triangulates in true feet too since D-272; the row keeps
        // its own square frame, unchanged.
        const fw = tgt.widthPt * tgt.feetPerPt;
        const fh = tgt.heightPt * tgt.feetPerPt;
        const L = Math.max(fw, fh);
        const one = calc(
          crop([0, 1]).runs.map((x) => ({ ...x, points: x.points.map((q) => ({ x: (q.x * fw) / L, y: (q.y * fh) / L })) })),
          { feetPerNorm: 1, widthPt: L, heightPt: L },
        );
        if (one.ok !== true) return { ok: false, message: "one sheet: " + (one.error?.message ?? one.ok) };
        const W = crop(c.west);
        const E = crop(c.east);
        const joined = st.fitJoin(E.line, E.scale, W.line, W.scale, { sourceCentre: pt([0.9, 0.5]), targetCentre: pt([0.1, 0.5]) });
        if (!joined.ok) return { ok: false, reason: joined.reason };
        const MW = { sheet: "W", scale: W.scale, placement: st.ANCHOR, region: st.visibleRegion([W.line], pt([0.1, 0.5])), sortOrder: 0 };
        const ME = { sheet: "E", scale: E.scale, placement: st.placeMember(st.ANCHOR, joined.join.fit), region: st.visibleRegion([E.line], pt([0.9, 0.5])), sortOrder: 1 };
        const surface = st.siteRuns([MW, ME], new Map([["W", W.runs], ["E", E.runs]]));
        const two = calc(surface.runs, { feetPerNorm: 1, widthPt: surface.page.widthPt, heightPt: surface.page.heightPt });
        if (two.ok !== true) return { ok: false, message: "site: " + (two.error?.message ?? two.ok) };
        const b = (x) => bal.soilBalance({ cut: x.cutCY, fill: x.fillCY, reuseBank: 0, suitable: true, swell: 1.15, shrink: 1.1 });
        const cents = (a, z) => Math.abs(a - z) < 0.005;
        return {
          ok: true,
          cutEqual: cents(one.cutCY, two.cutCY),
          fillEqual: cents(one.fillCY, two.fillCY),
          exportEqual: cents(b(one).exportLoose ?? 0, b(two).exportLoose ?? 0),
          detail: `one ${one.cutCY.toFixed(4)}/${one.fillCY.toFixed(4)} site ${two.cutCY.toFixed(4)}/${two.fillCY.toFixed(4)}`,
        };
      }
      if (c.kind === "site-volume" || c.kind === "site-balance" || c.kind === "site-extras" || c.kind === "site-kept" || c.kind === "stitch") {
        const SA = { sheet: "A", scale: sc(h.P01), placement: st.ANCHOR, region: st.visibleRegion([h.aLine.map(pt)], pt(h.aCentre)), sortOrder: 0 };
        const SB = { sheet: "B", scale: sc(h.P02), placement: h.bPlacement, region: st.visibleRegion([h.bLine.map(pt)], pt(h.bCentre)), sortOrder: 1 };
        if (c.kind === "stitch") {
          const ms = [{ ...A, matchLines: [g.A_LINE.map(pt)] }, { ...B, matchLines: [g.B_LINE.map(pt)] }];
          const lines = (list) => list.map((l) => ({ ...l, pts: l.pts.map(pt) }));
          const res = st.stitchTrace([lines(c.pieces.a), lines(c.pieces.b)], ms, 3);
          return { joined: res.joined.length, flags: res.flags.map((f) => f.code + ":" + f.message).join("|") };
        }
        const runs = (list, tag) => list.map((x, i) => ({ item: x.item, geometry: tag + i, version: 1, kind: x.kind, surface: x.surface, elevation: x.elevation, points: x.points.map(pt) }));
        const labels = (rs) => new Map(rs.map((x) => [x.item, x.item]));
        const calc = (rs, calibration) => {
          const b = rs.find((x) => x.kind === "boundary");
          const out = vol.computeVolumes({ eg: tin.runTinForSurface(rs, "EG", labels(rs), calibration), fg: tin.runTinForSurface(rs, "FG", labels(rs), calibration), boundary: b ? b.points : null, calibration, units: "CY" }, rs, labels(rs));
          return out.ok === true ? out : { ok: out.ok, cutCY: NaN, fillCY: NaN, error: out.error ? out.error.message : String(out.ok) };
        };
        const ra = runs(c.halves.a, "a");
        const rb = runs(c.halves.b, "b");
        const surface = st.siteRuns([SA, SB], new Map([["A", ra], ["B", rb]]));
        if (c.kind === "site-extras" || c.kind === "site-kept") {
          // The members' drawings as items (sheetRuns and sheetFeatures read them), on sheets A and B.
          const geom = (sheet, points, meta, k) => ({ uuid: sheet + k, sheet_uuid: sheet, vertices_json: points, shape_meta: meta, geometry_version: 1, role: "add" });
          const on = { A: ([gx, gy]) => [gx / 100, gy / 100], B: ([gx, gy]) => [gx / 200, (gy + 50) / 200] };
          const items = [
            ...[["A", c.halves.a], ["B", c.halves.b]].flatMap(([sheet, list]) => list.map((x, k) => ({ uuid: sheet + x.item + k, type: x.kind, name: x.item, created_at: "", geometries: [geom(sheet, x.points, { surface: x.surface, elevation: x.elevation }, k)] }))),
            ...c.features.map((f) => ({
              uuid: f.uuid, type: "sf", name: f.uuid, created_at: "2026-10-06T00:00:00Z", is_site_feature: true, role_depth_ft: 0,
              undercut_depth_ft: f.undercut_depth_ft, undercut_offset_ft: f.undercut_offset_ft, undercut_fill_material: null, undercut_disposition: "haul_off", prep_depth_ft: f.prep_depth_ft, prep_lifts: f.prep_lifts,
              geometries: Object.entries(f.pieces).map(([sheet, pts], k) => geom(sheet, pts.map(on[sheet]), null, k)),
            })),
          ];
          const rows = c.strips.map((x) => ({ name: x.uuid, feature_uuids: [], vertices_json: null, color: "", disposition: "haul_off", reuse_kind: null, is_hidden: false, ...x }));
          const own = st.siteRuns([SA, SB], new Map(["A", "B"].map((s) => [s, sf.sheetRuns(items, s)])));
          const ex = st.siteExtras([SA, SB], items, rows, own);
          const frame = { feetPerNorm: 1, widthPt: own.page.widthPt, heightPt: own.page.heightPt };
          const bnd = own.runs.find((x) => x.kind === "boundary");
          const labels = new Map(items.map((x) => [x.uuid, x.name]));
          if (c.kind === "site-kept") {
            // D-554: the site view's Calculate inputs, kept, sent as JSON, read back, built again.
            const inputs = { runs: own.runs, labels, frame, boundary: bnd ? bnd.points : null, roleAreas: fe.roleAreasOf(ex.features), stripAreas: ex.strips };
            const first = md.buildSiteModel(inputs);
            const back = md.fromKeptSite(JSON.parse(JSON.stringify(md.keptSiteInputs(inputs, own.page, ex.features))));
            if (first.volumes.ok !== true || !back) return { error: first.volumes.ok !== true ? String(first.volumes.ok) : "not read back" };
            const again = md.buildSiteModel(back.inputs);
            return { same: md.sameNumbers(again.volumes, first.volumes), cutCY: again.volumes.cutCY, fillCY: again.volumes.fillCY, keptStrips: (back.inputs.stripAreas ?? []).length, keptRead: back.page.widthPt === own.page.widthPt && back.features.length === ex.features.length };
          }
          const out = vol.computeVolumes({ eg: tin.runTinForSurface(own.runs, "EG", labels, frame), fg: tin.runTinForSurface(own.runs, "FG", labels, frame), boundary: bnd ? bnd.points : null, calibration: frame, units: "CY", roleAreas: fe.roleAreasOf(ex.features), stripAreas: ex.strips }, own.runs, labels);
          if (out.ok !== true) return { error: out.error ? out.error.message : String(out.ok) };
          const fx = fe.computeFeatureExtras(ex.features, bnd ? bnd.points : null, frame);
          const u = fx.find((x) => x.undercut);
          const p = fx.find((x) => x.prep);
          const res = { strips: (out.stripAreas ?? []).filter((x) => x.volumeCY > 0).length, stripCY: (out.stripAreas ?? []).reduce((t, x) => t + x.volumeCY, 0), features: ex.features.length, cutCY: out.cutCY, fillCY: out.fillCY };
          if (u) Object.assign(res, { undercutSF: u.undercut.areaSF, undercutCF: u.undercut.volumeCF });
          if (p) res.prepSF = p.prep.areaSF;
          return res;
        }
        const siteCalc = calc(surface.runs, { feetPerNorm: 1, widthPt: surface.page.widthPt, heightPt: surface.page.heightPt });
        const bnd = surface.runs.find((x) => x.kind === "boundary");
        const boundarySF = bnd ? Math.abs(st.area(bnd.points)) * surface.page.widthPt * surface.page.heightPt : 0;
        if (c.kind === "site-volume") return { ok: siteCalc.ok, cutCY: siteCalc.cutCY, fillCY: siteCalc.fillCY, boundarySF, error: siteCalc.error };
        const west = calc(ra, { feetPerNorm: h.P01[0], widthPt: h.P01[1], heightPt: h.P01[2] });
        const east = calc(rb, { feetPerNorm: h.P02[0], widthPt: h.P02[1], heightPt: h.P02[2] });
        const b = (cut, fill) => bal.soilBalance({ cut, fill, reuseBank: 0, suitable: true, swell: 1, shrink: 1 });
        const w = b(west.cutCY, west.fillCY);
        const e = b(east.cutCY, east.fillCY);
        const s = b(siteCalc.cutCY, siteCalc.fillCY);
        const round = (v) => (v === null || v === undefined ? null : Math.round(v * 1e6) / 1e6);
        return { siteCutCY: siteCalc.cutCY, siteFillCY: siteCalc.fillCY, westExport: round(w.exportLoose), eastImport: round(e.importLoose), siteExport: round(s.exportLoose), siteImport: round(s.importLoose) };
      }
      return { error: c.kind };
    });
    return { join, shape };
  }, [SITE_JOIN_CASES, SITE_SHAPE_CASES, SITE_GROUND, SITE_HALVES]);
  // F12's rows: lib/takeoff/earthwork on legacy's hand-worked fixtures (D-136).
  earth = await page.evaluate(async (cases) => {
    const tin = await import("/src/lib/takeoff/earthwork/tin/index.ts");
    const vol = await import("/src/lib/takeoff/earthwork/volume/index.ts");
    const bal = await import("/src/lib/takeoff/earthwork/balance.ts");
    const sf = await import("/src/lib/takeoff/earthwork/siteFeatures.ts");
    const ln = await import("/src/lib/takeoff/earthwork/lines.ts");
    const job = await import("/src/lib/takeoff/earthwork/job.ts");
    const linesFor = await import("/src/features/takeoff/earthwork/linesFor.ts");
    const boundaryFrom = await import("/src/lib/takeoff/earthwork/boundaryFrom.ts");
    const tieIn = await import("/src/lib/takeoff/earthwork/volume/tieIn.ts");
    const slope = await import("/src/lib/takeoff/earthwork/slope.ts");
    const oc = await import("/src/lib/takeoff/earthwork/offsetContour.ts");
    const imf = await import("/src/lib/takeoff/earthwork/importFill.ts");
    const jobBalance = await import("/src/features/takeoff/earthwork/jobBalance.ts");
    const mats = await import("/src/lib/takeoff/earthwork/utilities/materials.ts");
    const match = await import("/src/lib/estimate/materialMatch.ts");
    const { siteFigures } = await import("/src/lib/takeoff/earthwork/volume/pockets.ts");
    const suggest = await import("/src/lib/takeoff/earthwork/suggest.ts");
    const assemblyGroups = await import("/src/lib/estimate/assemblyGroups.ts");
    const noneReason = await import("/src/lib/estimate/noneReason.ts");
        const { earthworkVersionKey, behindEngine, ENGINE_VERSION } = await import("/src/lib/takeoff/earthwork/versionKey.ts");
    const parts = await import("/src/lib/takeoff/earthwork/utilities/structureParts.ts");
    const fit = await import("/src/lib/takeoff/earthwork/utilities/fittings.ts");
    const st = await import("/src/lib/takeoff/earthwork/strips.ts");
    const hitm = await import("/src/lib/takeoff/engine/hit.ts");
    const tr = await import("/src/lib/takeoff/earthwork/trace/index.ts");
    const inf = await import("/src/lib/takeoff/earthwork/trace/infer.ts");
    const ps = await import("/src/lib/takeoff/engine/pdfSnap.ts");
    const sc = await import("/src/lib/takeoff/earthwork/scene3d.ts");
    const bd = await import("/src/lib/takeoff/earthwork/volume/bands.ts");
    const ed = await import("/src/lib/takeoff/earthwork/edit.ts");
    const rg = await import("/src/lib/takeoff/earthwork/register.ts");
    const ec = await import("/src/lib/takeoff/earthwork/elevationCheck.ts");
    const sx = await import("/src/lib/takeoff/earthwork/surfaces.ts");
    const lab = await import("/src/lib/takeoff/earthwork/trace/labels.ts");
    const gw = await import("/src/lib/takeoff/earthwork/geotech/water.ts");
    const gf = await import("/src/lib/takeoff/earthwork/geotech/field.ts");
    const gm = await import("/src/lib/takeoff/earthwork/geotech/model.ts");
    const gc = await import("/src/lib/takeoff/earthwork/geotech/materials.ts");
    const gs = await import("/src/lib/takeoff/earthwork/geotech/slopeRule.ts");
    const gp = await import("/src/features/takeoff/earthwork/geotech/placed.ts");
    const sk = await import("/src/features/takeoff/earthwork/site/siteKey.ts");
    const ss = await import("/src/lib/takeoff/earthwork/siteSection.ts");
    const secf = await import("/src/lib/takeoff/earthwork/sectionFeatures.ts");
    const defs = await import("/src/features/takeoff/earthwork/siteSectionDefaults.ts");
    const sitems = await import("/src/lib/takeoff/earthwork/siteItems.ts");
    const xy = (poly) => poly.map(([x, y]) => ({ x, y }));
    const ptsText = (pts) => pts.map((p) => `${+p.x.toFixed(6)},${+p.y.toFixed(6)}`).join(" ");
    const runsOf = (runs) => runs.map((r, i) => ({ item: r.item, geometry: `${r.item}-${i}`, version: 1, kind: r.kind, surface: r.surface, elevation: r.elevation, points: r.points.map(([x, y]) => ({ x, y })) }));
    const labelsOf = (runs) => new Map(runs.map((r) => [r.item, r.label]));
    return cases.map((c) => {
      // D-1297: pits (vertical cuts) on the look-alike: the walls, the method and its words, the lines, the
      // undercut in a pit and the over-excavation for its walls. Feet on a 200 ft page; existing z = 628 + 0.1 y,
      // proposed the same outside the features.
      if (c.kind === "pit") {
        const P = (x, y) => ({ x: x / 200, y: y / 200 });
        const rect = ([x0, y0, x1, y1]) => [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)];
        const runs = [];
        for (let k = 0; k <= 14; k++) for (const surface of ["EG", "FG"]) runs.push({ item: `${surface}${k}`, geometry: `${surface}${k}-g`, version: 1, kind: "contour", surface, elevation: 628 + k, points: [P(0, 10 * k), P(180, 10 * k)] });
        const labels = new Map(runs.map((r) => [r.item, r.item]));
        const boundary = rect([0, 0, 180, 140]);
        const cal = { feetPerNorm: 200, widthPt: 1, heightPt: 1 };
        const roleAreas = [
          { itemId: "pad", label: "Building pad", depthFt: c.pad.depth, polygon: rect(c.pad.rect), fgFt: c.pad.ffe },
          { itemId: "terrace", label: "Terrace", depthFt: 0, polygon: rect(c.fill.rect), fgFt: c.fill.ffe },
        ];
        const r = vol.computeVolumes({ eg: tin.runTinForSurface(runs, "EG", labels), fg: tin.runTinForSurface(runs, "FG", labels), boundary, calibration: cal, units: "CY", roleAreas }, runs, labels);
        if (r.ok !== true) return { ok: r.ok };
        const { figures } = siteFigures(r.prisms, cal);
        const feat = { itemId: "pad", label: "Building pad", depthFt: c.pad.depth, ffeFt: c.pad.ffe, polygons: [rect(c.pad.rect)], undercutDepthFt: c.undercut ? 4 : null, undercutOffsetFt: c.undercut ? 5 : 0, undercutMaterial: "Select Fill", undercutDisposition: "haul_off", prepDepthFt: null, prepLifts: null };
        const extras = sf.computeFeatureExtras([feat], boundary, cal, r.prisms);
        const regions = r.regions.map((g) => ({ id: g.id, label: g.id ?? "Remaining site", cutCY: g.cutCY, fillCY: g.fillCY }));
        const cut1 = figures.pockets.find((p) => p.kind === "cut");
        const choices = { surplus: {}, method: "excavator", push_ft: 0, method_by_feature: {}, ...(c.dozer ? { pocket_methods: { [cut1.id]: { method: "dozer", cy: cut1.cy, cells: cut1.cells } } } : {}), ...(c.overex ? { pits: { pad: { overex: true, work_ft: 2, protection: c.overex } } } : {}) };
        const lines = ln.earthworkLines({ figures, units: "CY", regions, features: extras, assumptions: { suitable: true, fillType: "Common fill", swell: 1.25, shrink: 1, choices } });
        const pit = (figures.pits ?? []).find((p) => p.regionId === "pad");
        const row = suggest.suggestMethods(figures).rows[0];
        const out = { pit: pit ? pit.kind : "none", ramp: Boolean(pit?.ramp), method: row?.method, why: row?.why, padCutCY: r.regions.find((g) => g.id === "pad")?.cutCY };
        if (pit) Object.assign(out, { wallMaxFt: pit.wallMaxFt, wallMinFt: pit.wallMinFt, wallLf: pit.wallLf, faceSF: pit.faceSF });
        const x = extras.find((e) => e.itemId === "pad");
        if (x?.pit) for (const k of ["A", "B", "C", "shoring"]) out[`overex:${k}:CY`] = x.pit.overex[k].digCF / 27;
        if (x?.pit) Object.assign(out, { "dig:minFt": x.pit.digMinFt, "dig:maxFt": x.pit.digMaxFt, "dig:faceSF": x.pit.faceSF });
        if (x?.undercut) out["undercut:CY"] = x.undercut.volumeCF / 27;
        for (const l of lines) out[`${l.role}${l.variant ? `[${l.variant}]` : ""}:${l.regionId}`] = l.quantity;
        return out;
      }
      if (c.kind === "clearing-suggest") {
        // D-1039: the class the trees per acre suggest, over the one chosen.
        const section = { mode: "area", kind: "clearing", mix: { small: 60, medium: 30, large: 10 }, treesCounted: false, grubDepthIn: 12, disposal: "chip", ...c.section };
        const s = ss.suggestedClearing(section, c.areaSf);
        return { density: s?.density ?? null, treesPerAcre: s?.treesPerAcre ?? null };
      }
      if (c.kind === "tin") {
        const runs = runsOf(c.runs);
        const labels = labelsOf(c.runs);
        const r = tin.runTinForSurface(runs, c.surface, labels);
        const out = { ok: r.ok, crossingRuns: tin.crossingRuns(runs, labels).runIds.size };
        if (r.ok === false) return { ...out, code: r.error.code, message: r.error.message };
        if (r.ok !== true) return out;
        const edges = new Set();
        const key = (a, b) => (a < b ? `${a}-${b}` : `${b}-${a}`);
        for (let t = 0; t < r.mesh.triangles.length; t += 3) {
          const [a, b2, d] = [r.mesh.triangles[t], r.mesh.triangles[t + 1], r.mesh.triangles[t + 2]];
          edges.add(key(a, b2)).add(key(b2, d)).add(key(d, a));
        }
        return {
          ...out,
          points: r.mesh.points.length / 2,
          triangles: r.mesh.triangles.length / 3,
          constraints: r.mesh.constraints.length,
          constraintsKept: r.mesh.constraints.every((e) => edges.has(key(e.a, e.b))),
          warnings: r.warnings.map((w) => w.code),
          outside: r.warnings.find((w) => w.code === "points_outside_boundary")?.count ?? 0,
        };
      }
      if (c.kind === "regvolume") {
        // F18: each source's EG mapped onto the target through its pairs, merged, then the
        // target's Calculate (D-188, D-190).
        const unit = (side) => ({ feetPerPt: side, widthPt: 1, heightPt: 1 });
        const labels = labelsOf(c.runs);
        const mapped = c.sources.map((src, i) => {
          const pairs = src.pairs.map(([[sx, sy], [tx, ty]]) => ({ source: { x: sx, y: sy }, target: { x: tx, y: ty } }));
          const f = rg.fitRigid(pairs, unit(src.side), unit(c.side));
          if (!f.ok) return [];
          for (const run of src.runs) labels.set(`${run.item}@src${i}`, `src${i} · ${run.label}`);
          return rg.mapRuns(runsOf(src.runs), f.fit, unit(src.side), unit(c.side), src.offsetFt ?? 0, `src${i}`);
        });
        const volumeOf = (runs) => {
          const boundary = runs.find((r) => r.kind === "boundary");
          return vol.computeVolumes(
            { eg: tin.runTinForSurface(runs, "EG", labels), fg: tin.runTinForSurface(runs, "FG", labels), boundary: boundary ? boundary.points : null, calibration: { feetPerNorm: c.side, widthPt: 1, heightPt: 1 }, units: "CY" },
            runs,
            labels,
          );
        };
        const r = volumeOf(rg.mergeEg(runsOf(c.runs), mapped));
        if (r.ok !== true) return { ok: r.ok, message: r.error?.message };
        const out = { ok: true, cutCY: r.cutCY, fillCY: r.fillCY };
        if (c.oneSheet) {
          for (const run of c.oneSheet) labels.set(run.item, run.label);
          const one = volumeOf(runsOf([...c.runs, ...c.oneSheet]));
          out.equalsOneSheet = one.ok === true && Math.abs(one.cutCY - r.cutCY) < 0.005 && Math.abs(one.fillCY - r.fillCY) < 0.005;
        }
        return out;
      }
      if (c.kind === "regaccept") {
        // Real sheets: page 3's EG through the link onto C-200, with C-200's FG and boundary.
        const d = c.data;
        const src = { feetPerPt: 60 / 72, widthPt: 2448, heightPt: 1584 };
        const tgt = { feetPerPt: 30 / 72, widthPt: 2448, heightPt: 1584 };
        const pairs = d.pairs.map((pr) => ({ source: { x: pr.source[0], y: pr.source[1] }, target: { x: pr.target[0], y: pr.target[1] } }));
        const f = rg.fitRigid(pairs, src, tgt);
        if (!f.ok) return { ok: false, reason: f.reason };
        const eg = d.eg.map((r, i) => ({ item: "eg", geometry: "eg" + i, version: 1, kind: "contour", surface: "EG", elevation: r.z, points: r.p.map(([x, y]) => ({ x, y })) }));
        const fg = d.fg.map((r, i) => ({ item: r.kind === "contour" ? "fg" : "fgspots", geometry: "fg" + i, version: 1, kind: r.kind === "contour" ? "contour" : "spot_elevation", surface: "FG", elevation: r.z, points: r.p.map(([x, y]) => ({ x, y })) }));
        const boundary = d.boundary.map(([x, y]) => ({ x, y }));
        const runs = [...fg, { item: "b", geometry: "b", version: 1, kind: "boundary", surface: null, elevation: null, points: boundary }, ...rg.mapRuns(eg, f.fit, src, tgt, 0, "p3")];
        const labels = new Map([["eg@p3", "Page 3 · Existing Ground"], ["fg", "Proposed Grade"], ["fgspots", "FG Spots"], ["b", "Work Boundary"]]);
        // The sheet's Calculate: its TINs and the difference on C-200's page, in true feet (D-272).
        const cal = { feetPerNorm: tgt.feetPerPt, widthPt: tgt.widthPt, heightPt: tgt.heightPt };
        const r = vol.computeVolumes({ eg: tin.runTinForSurface(runs, "EG", labels, cal), fg: tin.runTinForSurface(runs, "FG", labels, cal), boundary, calibration: cal, units: "CY" }, runs, labels);
        if (r.ok !== true) return { ok: r.ok, message: r.error?.message };
        return { ok: true, cutCY: Math.round(r.cutCY), fillCY: Math.round(r.fillCY), cutVsEngineerPct: Math.round(((r.cutCY - 14263) / 14263) * 1000) / 10, fillVsEngineerPct: Math.round(((r.fillCY - 8727) / 8727) * 1000) / 10 };
      }
      if (c.kind === "tiein") {
        const p = rg.tieInOffset(runsOf(c.eg), runsOf(c.fg), { widthPt: 1000, heightPt: 1000 });
        return p ?? { none: true };
      }
      if (c.kind === "regmatch") {
        const idx = ps.buildPdfSnapIndex(c.segments.map(([ax, ay, bx, by]) => ({ ax, ay, bx, by })), 1000, 1000);
        return { score: rg.matchScore(runsOf(c.runs), idx, { widthPt: 1000, heightPt: 1000 }) };
      }
      if (c.kind === "balance") return bal.soilBalance(c.input);
      // F29 Block 1 (D-533): a layer's surface, the clamps, a bore's design water.
      if (c.kind === "geo-field") {
        const pieces = gf.fieldPieces(c.points.map(([x, y, v]) => ({ x, y, v })), c.box);
        const out = {};
        for (const [x, y] of c.at) out[`D(${x},${y})`] = gf.valueAt(pieces, x, y);
        return out;
      }
      if (c.kind === "geo-slope") {
        const out = {};
        gs.SLOPE_TEMPLATE.rows.forEach((r, i) => (out[`row${i}:steeper`] = gs.steeperThanOsha(r, c.layers)));
        return out;
      }
      if (c.kind === "geo-topsoil") {
        const s = gc.topsoilSuggestion(c.bores, new Set(c.topsoil));
        return { depthFt: s?.depthFt ?? null, bores: s?.bores.join(",") ?? "" };
      }
      if (c.kind === "geo-water") {
        const out = {};
        for (const b of c.bores) out[b.id] = gw.designWater(b.readings, b.total, c.buffer ?? 1).depthFt;
        return out;
      }
      if (c.kind === "geo-link" || c.kind === "geo-site") {
        // Row 1.5's layers and bores as the api returns them (D-540).
        const row = (id, top, bottom) => ({ soil_layer_uuid: id, depth_top_ft: top, depth_bottom_ft: bottom, open_bottom: false });
        const full = [row("fill", 0, 1), row("clay", 1, 5), row("sand", 5, 10)];
        const bore = (code, sheet, point, total, layers) => ({ uuid: code, code, sheet_uuid: sheet, point, ground_elev_ft: null, total_depth_ft: total, termination: "planned", refusal_reason: null, cave_in_depth_ft: null, perched_water: false, water: [], layers });
        const geo = (bores) => ({ layers: [["fill", "Fill"], ["clay", "Clay"], ["sand", "Sand"]].map(([uuid, name]) => ({ uuid, name, interpolate: "depth", soil_group: "fill", unsuitable: false, color: "x" })), bores, water_buffer_ft: 1 });
        const out = {};
        let placed, frame;
        if (c.kind === "geo-link") {
          const scales = { tgt: { feetPerPt: 0.1, widthPt: 1200, heightPt: 1200 }, src: { feetPerPt: 0.2, widthPt: 600, heightPt: 600 } };
          const pair = (s, t) => ({ source: { x: s[0], y: s[1] }, target: { x: t[0], y: t[1] } });
          const link = { source: "src", target: "tgt", pairs: [pair([0, 0], [1, 0]), pair([1, 0], [1, 1]), pair([0, 1], [0, 0])], scaleFitted: false, offsetFt: 2, egSource: true };
          const linked = rg.linkedEg("tgt", [link], () => [], (s) => scales[s], () => "EG", (s) => s);
          const m = linked.maps[0];
          const at = m.map({ x: 1, y: 0 });
          Object.assign(out, { mappedX: at.x, mappedY: at.y });
          const own = [bore("B-1", "tgt", [0, 0], 10, full), bore("B-2", "tgt", [1, 1 / 6], 10, full), bore("B-3", "tgt", [1 / 6, 1], 10, full)];
          placed = [...own.map((b) => ({ bore: b, at: b.point, ground: null, from: null })), { bore: bore("TP-4", "src", [1, 0], 7, [row("fill", 0, 7)]), at: [at.x, at.y], ground: null, from: "src" }];
          frame = { feetPerNorm: 0.1, widthPt: 1200, heightPt: 1200 };
        } else {
          const scale = { feetPerPt: 0.1, widthPt: 1400, heightPt: 1400 };
          const page = [{ x: 0, y: 0 }, { x: 1, y: 0 }, { x: 1, y: 1 }, { x: 0, y: 1 }];
          const members = [
            { sheet: "A", scale, placement: { rotation: 0, scale: 1, tx: -10, ty: -10 }, region: [{ x: 0, y: 0 }, { x: 0.5, y: 0 }, { x: 0.5, y: 1 }, { x: 0, y: 1 }], sortOrder: 0 },
            { sheet: "B", scale, placement: { rotation: Math.PI / 2, scale: 1, tx: 130, ty: -10 }, region: page, sortOrder: 1 },
          ];
          const data = geo([bore("B-1", "A", [1 / 14, 1 / 14], 10, full), bore("B-3", "A", [3 / 14, 13 / 14], 10, full), bore("B-2", "B", [3 / 14, 1 / 14], 10, full), bore("TP-4", "B", [13 / 14, 1 / 14], 7, [row("fill", 0, 7)]), bore("X-9", "B", [2 / 14, 12 / 14], 10, full)]);
          placed = sk.sitePlaced(members, { runs: [], page: { widthPt: 120, heightPt: 120 }, origin: { x: 0, y: 0 } }, data);
          const tp4 = placed.find((p) => p.bore.code === "TP-4");
          Object.assign(out, { tp4X: tp4?.at[0], tp4Y: tp4?.at[1] });
          frame = { feetPerNorm: 1, widthPt: 120, heightPt: 120 };
        }
        out.placed = placed.map((p) => p.bore.code).join(",");
        const m = gp.placedModel(geo(placed.map((p) => p.bore)), placed, frame);
        out.clamps = m.clamps.length;
        m.clamps.forEach((k, i) => Object.assign(out, { [`clamp${i}:areaSF`]: k.areaSF, [`clamp${i}:maxFt`]: k.maxFt, [`clamp${i}:near`]: k.nearBore }));
        return out;
      }
      if (c.kind === "geo-clamp") {
        const m = gm.buildLayerModel({ layers: c.layers.map(([id, name]) => ({ id, name, interpolate: "depth" })), bores: c.bores.map((b) => ({ ...b, ground: null, termination: "planned", refusalReason: null })), box: c.box });
        const out = { clamps: m.clamps.length };
        m.clamps.forEach((k, i) => Object.assign(out, { [`clamp${i}:layer`]: k.layer, [`clamp${i}:under`]: k.under, [`clamp${i}:areaSF`]: k.areaSF, [`clamp${i}:maxFt`]: k.maxFt, [`clamp${i}:near`]: k.nearBore, [`clamp${i}:text`]: k.text }));
        // At every piece corner each bottom is at or below the one above.
        let worst = Infinity;
        for (let L = 1; L < m.bottoms.length; L++) {
          for (const p of m.bottoms[L] ?? []) for (const [x, y] of p.poly) {
            const above = gm.depthAt(m.bottoms[L - 1], x, y);
            if (above != null) worst = Math.min(worst, gf.linearAt(p, x, y) - above);
          }
        }
        out.ordered = worst >= -1e-7;
        out.atLeastPoints = m.points.flat().filter((p) => p.atLeast).map((p) => p.bore).join(",");
        return out;
      }
      if (c.kind === "offset") return { areaSF: sf.mpAreaSqFt(sf.offsetNormRingFt(xy(c.ring), c.offsetFt, c.scale), c.scale) };
      if (c.kind === "remaining") {
        // D-1298: the features as final shapes (each excluded outline a feature with no hole).
        const rings = sf.remainingSiteRings(xy(c.boundary), c.excluded.map((r) => ({ polygons: [xy(r)] })));
        return { areaSF: sf.mpAreaSqFt([rings.map((r) => r.map((p) => [p.x, p.y]))], c.scale) };
      }
      if (c.kind === "features") {
        const items = c.items.map((it) => ({ ...it, type: it.type ?? "sf", geometries: it.polygons.map((p) => ({ sheet_uuid: "s", vertices_json: p, role: "add" })) }));
        const feats = sf.sheetFeatures(items, "s");
        const out = { order: feats.map((x) => x.itemId).join(","), roleAreas: sf.roleAreasOf(feats).map((a) => a.itemId).join(",") };
        if (c.scale) {
          for (const x of sf.computeFeatureExtras(feats, c.boundary ? xy(c.boundary) : null, c.scale)) {
            if (x.undercut) Object.assign(out, { [`${x.itemId}:undercutSF`]: x.undercut.areaSF, [`${x.itemId}:undercutCF`]: x.undercut.volumeCF });
            if (x.prep) out[`${x.itemId}:prepSF`] = x.prep.areaSF;
          }
        }
        return out;
      }
      if (c.kind === "curbline") {
        // D-1216: a curb line's lines through the app's own lineLines; a material's quantity is the line's × its factor.
        const out = {};
        for (const l of ss.lineLines(c.section, c.lengthLf)) {
          out[`${l.role}:qty`] = l.quantity;
          if (l.matFactor) Object.assign(out, { [`${l.role}:matQty`]: l.quantity * l.matFactor, [`${l.role}:matUnit`]: l.matUnit ?? l.unit });
        }
        return out;
      }
      if (c.kind === "spotpick") {
        // D-1206 B: Spot Elev.'s Pick, the label read under a click, through the app's own reader.
        const got = lab.spotLabelAt(c.at, c.labels.map((l) => ({ angle: 0, ...l })));
        return got ? { value: got.value, label: got.label ?? "none", anchorX: got.anchor ? got.anchor.x : -1, anchorY: got.anchor ? got.anchor.y : -1 } : { value: -1 };
      }
      if (c.kind === "labelcheck") {
        // D-1213: a typed contour against the printed label beside it, through the app's own check.
        const found = lab.contourLabelMismatches(c.contours, c.labels.map((l) => ({ angle: 0, w: 12, h: 8, ...l })));
        const out = { flagged: found.length };
        for (const f of found) Object.assign(out, { [`${f.geometry}:label`]: f.label, [`${f.geometry}:elevation`]: f.elevation });
        return out;
      }
      if (c.kind === "pick") {
        // D-1298: the canvas's picking and Order through the app's own engine (`lib/takeoff/engine/hit.ts`).
        const ordered = hitm.drawOrder(c.items);
        const shapes = ordered.map(({ item, geometry }) => ({ itemUuid: item.uuid, geometryUuid: geometry.uuid, kind: geometry.kind, role: geometry.role ?? "add", points: xy(geometry.points) }));
        const view = { pxPerNormX: 1000, pxPerNormY: 1000, countRadiusPx: { rx: 10, ry: 10 } };
        const out = { order: ordered.map((d) => d.geometry.uuid).join(",") };
        for (const [name, [x, y], selected] of c.clicks ?? []) {
          const at = { x, y };
          const got = hitm.cycleHit(shapes, hitm.hitTest(shapes, at, view), at, selected ?? null);
          out[name] = got ? got.geometryUuid : "none";
        }
        const z = hitm.sheetZ(c.items);
        const placed = ordered.filter((d) => d.geometry.role !== "subtract").map(({ geometry }) => ({ uuid: geometry.uuid, z: z?.get(geometry.uuid) ?? 0, box: hitm.boxOf(xy(geometry.points)) }));
        for (const [name, uuid, step] of c.steps ?? []) out[name] = hitm.orderStep(uuid, placed, step);
        return out;
      }
      if (c.kind === "realshape") {
        // D-470: shapes as stored, through the app's own readers and Calculate.
        const items = c.items.map((it) => ({ created_at: "", is_site_feature: false, ...it, geometries: it.geometries.map((g, k) => ({ uuid: `${it.uuid}-${k}`, geometry_version: 1, ...g })) }));
        // The page's scale to sheetRuns as Calculate passes it: a TC spot's curb found on the sheet (D-1214).
        const runs = sx.sheetRuns(items, "s", { feetPerNorm: c.side, widthPt: 1, heightPt: 1 });
        const labels = new Map(items.map((i) => [i.uuid, i.name]));
        const r1 = (v) => Math.round(v * 10) / 10;
        // The page's scale goes to every triangulation as it goes to the volumes (D-1206 C: the TC/G pair rule measures
        // with it), as Calculate passes it.
        const scale = { feetPerNorm: c.side, widthPt: 1, heightPt: 1 };
        if (c.tinOnly) {
          const t = tin.runTinForSurface(runs, c.tinOnly.surface, labels, scale);
          if (t.ok !== true) return { ok: t.ok, message: t.error?.message };
          const m = t.mesh;
          let z = null;
          for (let k = 0; k < m.points.length / 2; k++) if (Math.hypot(m.points[2 * k] - c.tinOnly.at[0], m.points[2 * k + 1] - c.tinOnly.at[1]) < 1e-9) z = m.elevations[k];
          return { egPoints: m.points.length / 2, egConstraints: m.constraints.length, egZAt: z };
        }
        const feats = sf.sheetFeatures(items, "s");
        const bnd = runs.find((r) => r.kind === "boundary");
        const boundary = bnd ? bnd.points : null;
        // D-1298: the strip rows as Calculate reads them, and the key's mark on those read by their features' final shapes.
        if (c.keysOnly) return { marks: st.stripKeys(c.stripRows, feats).flatMap((k, i) => (k.endsWith(`:${st.FILLED_MARK}`) ? [c.stripRows[i].uuid] : [])).join(",") };
        const stripAreas = c.stripRows ? st.stripInputs(c.stripRows, "s", boundary, feats) : null;
        const r = vol.computeVolumes(
          { eg: tin.runTinForSurface(runs, "EG", labels, scale), fg: tin.runTinForSurface(runs, "FG", labels, scale), boundary, calibration: scale, units: "CY", roleAreas: sf.roleAreasOf(feats), ...(stripAreas ? { stripAreas } : {}) },
          runs,
          labels,
        );
        if (r.ok !== true) return { ok: r.ok, message: r.error?.message };
        const out = { cutCF: r1(r.cutCY * 27), fillCF: r1(r.fillCY * 27), boundarySF: r1(sf.mpAreaSqFt([[boundary.map((p) => [p.x, p.y])]], scale)) };
        for (const [id, a] of sf.featureOwnAreas(feats, boundary, scale)) out[`feature:${id}:areaSF`] = r1(a);
        // Net area of rings in polygon-clipping's order (outer rings one way, holes the other), SF.
        const ringsSF = (rings) => r1(Math.abs(rings.reduce((t, g) => t + g.reduce((s, p, k) => s + p.x * g[(k + 1) % g.length].y - g[(k + 1) % g.length].x * p.y, 0) / 2, 0)) * c.side * c.side);
        if (c.regions) {
          for (const g of r.regions ?? []) {
            const id = g.id ?? "rem";
            Object.assign(out, { [`region:${id}:areaSF`]: r1(g.areaSF), [`region:${id}:cutCF`]: r1(g.cutCY * 27), [`region:${id}:fillCF`]: r1(g.fillCY * 27) });
          }
          // The remaining site as the report draws it (its key map): the boundary less every feature's final shape.
          out.remainingDrawnSF = ringsSF(sf.remainingSiteRings(boundary, feats));
          for (const x of sf.computeFeatureExtras(feats, boundary, scale)) if (x.prep) out[`prep:${x.itemId}`] = r1(x.prep.areaSF);
        }
        if (stripAreas) {
          for (const s of r.stripAreas ?? []) Object.assign(out, { [`strip:${s.id}:areaSF`]: r1(s.areaSF), [`strip:${s.id}:volumeCF`]: r1(s.volumeCY * 27) });
          for (const [id, rings] of st.stripPieces(stripAreas, boundary)) out[`stripDrawn:${id}`] = ringsSF(rings);
        }
        return out;
      }
      if (c.kind === "strips") {
        const feature = (f) => ({ itemId: f.id, label: f.id, depthFt: 0, polygons: f.polygons.map(xy), undercutDepthFt: null, undercutOffsetFt: 0, undercutMaterial: null, undercutDisposition: "haul_off", prepDepthFt: null, prepLifts: null });
        const row = (r) => ({ sheet_uuid: "s", feature_uuids: [], vertices_json: null, color: "#000000", disposition: "haul_off", reuse_kind: null, is_hidden: false, ...r });
        const boundary = xy(c.boundary);
        const feats = (c.features ?? []).map(feature);
        const inputs = st.stripInputs(c.rows.map(row), "s", boundary, feats);
        const pieces = st.stripPieces(inputs, boundary);
        const ringArea = (r) => Math.abs(r.reduce((t, p, i) => t + p.x * r[(i + 1) % r.length].y - r[(i + 1) % r.length].x * p.y, 0)) / 2;
        const out = { order: inputs.map((i) => i.id).join(","), pieces: [...pieces.keys()].join(",") };
        for (const [id, rings] of pieces) out[`piece:${id}`] = rings.reduce((t, r) => t + ringArea(r), 0) * c.side * c.side;
        if (c.runs) {
          const runs = runsOf(c.runs);
          const labels = labelsOf(c.runs);
          const r = vol.computeVolumes(
            { eg: tin.runTinForSurface(runs, "EG", labels), fg: tin.runTinForSurface(runs, "FG", labels), boundary, calibration: { feetPerNorm: c.side, widthPt: 1, heightPt: 1 }, units: "CY", stripAreas: inputs },
            runs,
            labels,
          );
          if (r.ok === true) {
            out.fillCY = r.fillCY;
            for (const a of r.stripAreas ?? []) Object.assign(out, { [`strip:${a.id}:areaSF`]: a.areaSF, [`strip:${a.id}:volumeCY`]: a.volumeCY });
          } else out.ok = r.ok;
        }
        return out;
      }
      if (c.kind === "ewedit") {
        // Editing a drawn run (D-181): points in, points (or a refusal) out.
        const pts = xy(c.points);
        if (c.op === "insert") return { points: ptsText(ed.insertPoint(pts, c.i, { x: c.at[0], y: c.at[1] })) };
        if (c.op === "remove") {
          const r = ed.removePoint(pts, c.index, c.runKind);
          return "drop" in r ? { drop: true } : { points: ptsText(r.points) };
        }
        if (c.op === "split") {
          const r = ed.splitRun(pts, c.vertex !== undefined ? { vertex: c.vertex } : { edge: c.edge, point: { x: c.at[0], y: c.at[1] } });
          return r ? { a: ptsText(r.a), b: ptsText(r.b) } : { refused: true };
        }
        if (c.op === "guard") {
          const r = ed.editRefusal(pts, xy(c.after), Boolean(c.closed), (c.others ?? []).map(xy));
          return { refusal: r === null ? "none" : r.why === "self" ? "self" : `other:${r.with}` };
        }
        return { error: `unknown op ${c.op}` };
      }
      if (c.kind === "pdfsnap") {
        const idx = ps.buildPdfSnapIndex(c.segments.map(([ax, ay, bx, by]) => ({ ax, ay, bx, by })), 1000, 1000);
        return { count: idx.count, isEmpty: idx.isEmpty, aroundSegments: c.around.map(([[x, y], r]) => idx.around({ x, y }, r).segments.length).join(" ") };
      }
      if (c.kind === "trace") {
        // Auto Trace (D-143): pieces, labels and label boxes in, lines out.
        const r = tr.traceSheet({
          widthPt: 1000,
          heightPt: 1000,
          pieces: c.pieces.map((p) => ({ pts: xy(p.pts), closed: Boolean(p.closed), width: p.width ?? 1, color: p.color ?? "#000000", dash: p.dash ?? [] })),
          labels: (c.labels ?? []).map((l) => ({ str: l.str, c: { x: l.at[0], y: l.at[1] }, angle: l.angle ?? 0, w: l.w ?? 18, h: l.h ?? 10 })),
          masks: (c.masks ?? []).map(([x0, y0, x1, y1]) => ({ x0, y0, x1, y1 })),
        });
        const count = (f) => r.lines.filter(f).length;
        const out = {
          lines: r.lines.length,
          EG: count((l) => l.surface === "EG"),
          FG: count((l) => l.surface === "FG"),
          closed: count((l) => l.closed),
          bridges: r.lines.reduce((s, l) => s + l.bridges, 0),
          elevations: r.lines.map((l) => l.elevation).filter((e) => e !== null).sort((a, b) => a - b).join(" "),
          flags: r.lines.flatMap((l) => l.flags).sort().join(" "),
          repeated: r.stats.repeatedPoints,
          backtracks: r.stats.backtracks,
          selfCrossings: r.stats.selfCrossings,
          spots: r.spots.map((s) => s.elevation).join(" "),
        };
        if (c.suggest) {
          out.suggested = [...inf.suggestElevations(r.lines, c.suggest, 1).values()].map((v) => `${v.value}:${v.source}`).sort().join(" ");
        }
        if (c.pick) {
          const idx = new tr.TraceHitIndex(r.lines);
          out.pick = c.pick.map(([x, y, rad]) => (idx.pick({ x, y }, rad) ? "hit" : "miss")).join(" ");
        }
        return out;
      }
      if (c.kind === "pipe-order") {
        const out = {};
        for (const l of mats.orderByBid(c.input)) Object.assign(out, { [`${l.id}:sold`]: l.soldLF, [`${l.id}:order`]: l.orderLF, [`${l.id}:joints`]: l.orderJoints });
        return out;
      }
      if (c.kind === "line-materials") {
        const out = {};
        const list = mats.lineMaterials(c.input, () => c.pcf ?? null, c.restraint) ?? [];
        out.keys = list.map((m) => m.key).join(" ");
        for (const m of list) Object.assign(out, { [`${m.key}:name`]: m.name, [`${m.key}:qty`]: m.qty, [`${m.key}:unit`]: m.unit, [`${m.key}:waste`]: m.wastePct, ...(m.pct != null ? { [`${m.key}:pct`]: m.pct } : {}) });
        return out;
      }
      if (c.kind === "bends") {
        return { bends: fit.pathBends(c.path, c.marks ?? []).map((b) => `${b.angle}x${b.count}`).join(" "), tees: [...fit.pressureTees(c.runs ?? [], c.marks ?? [])].map(([id, n]) => `${id}x${n}`).join(" ") };
      }
      if (c.kind === "structure-parts") {
        const out = {};
        const list = parts.structureParts(c.input);
        out.keys = list.map((m) => m.key).join(" ");
        for (const m of list) Object.assign(out, { [`${m.key}`]: m.qty, [`${m.key}:unit`]: m.unit });
        return out;
      }
      if (c.kind === "site-materials") {
        const out = {};
        const list = mats.siteMaterials(c.input) ?? [];
        out.keys = list.map((m) => m.key).join(" ");
        for (const m of list) Object.assign(out, { [`${m.key}:qty`]: m.qty, [`${m.key}:unit`]: m.unit, [`${m.key}:waste`]: m.wastePct });
        return out;
      }
      if (c.kind === "site-figures") {
        const square = (x0, y0, size, eg, dz) => {
          const n = (x, y) => ({ x: x / 1000, y: y / 1000 });
          const tri = (p, q, r) => ({ a: n(...p), b: n(...q), c: n(...r), dzA: dz, dzB: dz, dzC: dz, egA: eg(...p), egB: eg(...q), egC: eg(...r), fgA: eg(...p) + dz, fgB: eg(...q) + dz, fgC: eg(...r) + dz, areaSF: (size * size) / 2, volumeCF: ((size * size) / 2) * dz, regionId: null });
          return [tri([x0, y0], [x0 + size, y0], [x0, y0 + size]), tri([x0 + size, y0], [x0 + size, y0 + size], [x0, y0 + size])];
        };
        const prisms = [...square(0, 0, 100, () => 110, -10), ...square(300, 0, 100, () => 90, 10), ...square(0, 500, 100, (x) => 100 + 0.4 * x, -5), ...square(800, 800, 10, () => 100, -1)];
        const { figures: f } = siteFigures(prisms, { widthPt: 1000, heightPt: 1000, feetPerNorm: 1 });
        const [a, b] = f.pockets.filter((p) => p.kind === "cut");
        return { pockets: f.pockets.length, cy: Math.round(a.cy * 10) / 10, avg: a.avgFt, deepest: a.deepestFt, dist: Math.round(f.hauls[0].distanceFt * 10) / 10, grade: Math.round(f.hauls[0].gradePct * 100) / 100, slope: Math.round(b.slopeMedianPct * 10) / 10, steep: Math.round(b.steepSharePct) };
      }
      if (c.kind === "suggest-dig") return { dig: suggest.suggestDig(c.input).dig };
      if (c.kind === "crew-none") {
        const none = noneReason.crewNone({ reason: "included", included_in: "gravity" }, c.line, c.items, [{ uuid: "gravity", national_key: "A12" }, { uuid: "pressure", national_key: "A18" }, { uuid: "fused", national_key: "A19" }]);
        return { included: none?.included_in ?? "none" };
      }
      if (c.kind === "assembly-group") {
        const of = (uuid) => c.items.find((i) => i.uuid === uuid);
        const line = (i) => ({ key: i.uuid, itemUuid: i.uuid, name: i.name, qty: i.effective_quantity, unit: i.unit, parentUuid: null, hasSubItems: false });
        const rows = assemblyGroups.expandToOwners(c.items.map(line), c.owners ?? [], of);
        const groups = new Map();
        for (const r of rows) { const g = assemblyGroups.assemblyOf(r, of); groups.set(g.name, [...(groups.get(g.name) ?? []), r]); }
        return Object.fromEntries([...groups].map(([name, ls]) => { const d = assemblyGroups.groupDriver(ls, of); return [name, d ? `${Number(d.qty.toFixed(4))} ${d.unit}${d.vf ? ` ${d.vf} VF` : ""}` : "total only"]; }));
      }
      if (c.kind === "suggest") {
        const pockets = c.pockets.map((p, i) => ({ id: `cut-${i + 1}`, kind: "cut", cy: p.cy, areaSF: 1000, avgFt: 5, deepestFt: 9, at: { x: 0, y: 0, z: 0 }, slopeMedianPct: 5, slopeTop10Pct: 9, steepSharePct: p.steep ?? 0, layers: p.rock ? [{ name: "Soil", rock: false, bcy: p.cy - p.rock }, { name: "Layer 3", rock: true, bcy: p.rock }] : undefined, cells: [`${i}`] }));
        const figures = { pockets, hauls: c.pockets.map((p, i) => ({ cut: `cut-${i + 1}`, fill: "fill-1", distanceFt: p.ft, gradePct: -2 })), steepPct: 33 };
        const s = suggest.suggestMethods(figures);
        return { methods: s.rows.map((r) => `${r.pocket}:${r.band}:${r.method}`).join(" "), notes: s.notes.length, shares: JSON.stringify(suggest.pocketShares(figures, { a: { method: "scraper", cy: 100, cells: ["1"] } })) };
      }
      if (c.kind === "held-key") {
        const a = { native_suitable: true, fill_type: "Select Borrow", swell_factor: 1.3, shrink_factor: 1.1 };
        const key = (x) => earthworkVersionKey([], { ...a, ...x });
        return { method: key({ site_choices: { method: "dozer" } }) === key({ site_choices: { method: "scraper" } }), held: key({ keyed_choices: { method: "scraper" } }) === key({ site_choices: { method: "dozer" }, keyed_choices: { method: "scraper" } }), differs: key({ keyed_choices: { method: "scraper" } }) !== key({}) };
      }
      if (c.kind === "fusion-joints") {
        const bands = [[8, 24, 48], [12, 12, 24], [24, 10, 16]];
        const per = c.keys.map((k) => mats.fusionJointsPerDay(k));
        return { ...Object.fromEntries(c.keys.map((k, i) => [k, Math.round(per[i] * 10) / 10])), inside: per.every((p, i) => p >= bands[i][1] && p <= bands[i][2]) };
      }
      if (c.kind === "material-match") {
        const known = match.knownMaterials();
        return Object.fromEntries(c.names.map((n) => [n, match.suggestMaterial(n, known)?.matKey ?? null]));
      }
      if (c.kind === "tons") {
        return { tons: mats.tonsOf(c.input.ccy, c.input.pcf) };
      }
      // F39 (D-1126, D-1131): the job's balance over its members, its membership and the distance between areas.
      if (c.kind === "job") {
        if (c.places) {
          const r = job.jobMembership(c.places, new Set(c.included ?? []));
          return { members: r.members.join(" "), anchor: r.anchor, leftOut: r.leftOut.map((o) => job.overlapText(o)).join(" | "), unchecked: r.unchecked.join(" "), separate: r.separate.join(" ") };
        }
        if (c.between) return { distanceFt: Math.round(job.areaDistanceFt(c.between[0], c.between[1]) * 1e6) / 1e6 };
        // D-1136: a row with the project's assumptions takes them as Calculate does: native Yes or No, the choices, the factors.
        const members = c.assume ? c.members.map((m) => ({ ...m, inputs: { ...m.inputs, assumptions: { ...m.inputs.assumptions, suitable: linesFor.nativeFills(c.assume), choices: c.assume.site_choices, fillType: c.assume.fill_type, swell: c.assume.swell_factor, shrink: c.assume.shrink_factor } } })) : c.members;
        const r = job.jobLines(members);
        const out = {};
        for (const [k, ls] of r.byMember) for (const l of ls) out[`${k}:${l.role}:${l.regionId}`] = Math.round(l.quantity * 1e6) / 1e6;
        for (const l of r.job) out[`job:${l.role}:${l.variant ?? ""}`] = Math.round(l.quantity * 1e6) / 1e6;
        if (c.same) {
          const key = (l) => JSON.stringify(l);
          const today = ln.earthworkLines(c.members[0].inputs).map(key).sort();
          out.same = JSON.stringify(today) === JSON.stringify([...r.byMember.get(c.members[0].key), ...r.job].map(key).sort());
        }
        return out;
      }
      // 6e (D-1133): Calculate of one sheet strikes the job from the others' stored results, a stale one named; Calculate
      // job calculates it and settles the bid; a second changes nothing. The app's own planJob, on stored results.
      if (c.kind === "jobstale") {
        const stored = (key, cut, fill) => ({ ok: true, units: "CY", cutCY: cut, fillCY: fill, netCY: cut - fill, regions: [{ id: `pad${key}`, label: `Pad ${key}`, cutCY: cut, fillCY: fill }], coverage: 1, warnings: [], strip: null });
        const row = (key, result, stale) => ({ key, kind: "sheet", label: key, result, choice: null, stale });
        const A = stored("A", c.a.cut, c.a.fill);
        const steps = [
          [row("A", A, false), row("B", stored("B", 0, c.b.before), true)],
          [row("A", A, false), row("B", stored("B", 0, c.b.after), false)],
          [row("A", A, false), row("B", stored("B", 0, c.b.after), false)],
        ];
        const plans = steps.map((rows) => jobBalance.planJob(rows, c.assume));
        const out = {};
        plans.slice(0, 2).forEach((p, i) => {
          out[`${i + 1}:stale`] = p.stale.map((r) => r.label).join(" ");
          for (const [k, ls] of p.lines) for (const l of ls) out[`${i + 1}:${k}:${l.role}:${l.region_id}`] = Math.round(l.quantity * 1e6) / 1e6;
        });
        out["3:same"] = JSON.stringify([...plans[1].lines]) === JSON.stringify([...plans[2].lines]);
        return out;
      }
      // D-1137: a stitched site's sheets are one member and, marked separate, balance together.
      // D-1150: a boundary from the picked features, gaps of 2 ft closed; offset in or out; what lies outside the grade.
      if (c.kind === "boundary-from") {
        const sq = ([x, y, w, h]) => [{ x, y }, { x: x + w, y }, { x: x + w, y: y + h }, { x, y: y + h }];
        const sf = (ring) => Math.round(Math.abs(ring.reduce((t, p, k) => t + p.x * ring[(k + 1) % ring.length].y - ring[(k + 1) % ring.length].x * p.y, 0) / 2) * c.scale.widthPt * c.scale.heightPt * c.scale.feetPerNorm ** 2 * 100) / 100;
        const r = boundaryFrom.boundaryFromFeatures(c.features.map(sq), c.scale);
        const out = { pieces: r.pieces.length, areaSF: r.pieces.map(sf).join(" "), joinedSF: sf(r.joined) };
        if (c.offsetFt !== undefined) {
          const o = boundaryFrom.offsetBoundary(sq(c.features[0]), c.offsetFt, c.scale);
          out.offsetSF = sf(o);
          out.outsideSF = Math.round(boundaryFrom.outsideProposedSF(o, sq(c.features[0]), c.scale) * 100) / 100;
        }
        return out;
      }
      // D-1155: a contour offset (trimmed at the boundary) and the volumes with and without it; what the boundary holds
      // outside the proposed grade ("not in cut/fill").
      if (c.kind === "offset-contour") {
        const scale = { feetPerNorm: c.side, widthPt: 1, heightPt: 1 };
        const pts = (poly) => poly.map(([x, y]) => ({ x, y }));
        const boundary = pts(c.boundary);
        const base = c.runs[c.offset.run];
        const pieces = oc.offsetContour(pts(base.points), c.offset.ft, scale, boundary);
        const added = pieces.map((p, i) => ({ item: `offset${i}`, kind: "contour", surface: base.surface, elevation: c.offset.elevation ?? base.elevation, points: p.map((q) => [q.x, q.y]) }));
        const volumeOf = (list) => {
          const runs = runsOf(list);
          const labels = labelsOf(list);
          const r = vol.computeVolumes({ eg: tin.runTinForSurface(runs, "EG", labels), fg: tin.runTinForSurface(runs, "FG", labels), boundary, calibration: scale, units: "CY" }, runs, labels);
          return r.ok === true ? { cutCY: Math.round(r.cutCY * 100) / 100, fillCY: Math.round(r.fillCY * 100) / 100 } : { ok: r.ok };
        };
        const fgPoints = (list) => list.filter((r) => r.surface === "FG").flatMap((r) => pts(r.points));
        const outside = (list) => Math.round(boundaryFrom.outsideProposedSF(boundary, boundaryFrom.proposedExtent(fgPoints(list)), scale) * 100) / 100;
        const without = volumeOf(c.runs);
        const withIt = volumeOf([...c.runs, ...added]);
        return {
          pieces: pieces.length,
          closed: pieces.every((p) => p[0] === p[p.length - 1]),
          withoutCutCY: without.cutCY,
          withCutCY: withIt.cutCY,
          bermCutCY: Math.round((withIt.cutCY - without.cutCY) * 100) / 100,
          outsideWithoutSF: outside(c.runs),
          outsideWithSF: outside([...c.runs, ...added]),
        };
      }
      // D-1160: a job member an older engine worked out is stale, so Calculate job calculates it before striking.
      // D-1163 (AB): an Area's area after its line features, as Calculate's section lines take it.
      if (c.kind === "line-deduct") {
        const scale = { widthPt: 1000, heightPt: 1000, feetPerNorm: 0.2 };
        const y = c.at === "edge" ? 0.75 : 0.5;
        const paving = { uuid: "P", type: "sf", is_site_feature: true, site_section: { ...defs.defaultArea("asphalt_light"), layers: [], deductLines: c.deduct }, geometries: [{ sheet_uuid: "s", vertices_json: [[0.25, 0.25], [0.75, 0.25], [0.75, 0.75], [0.25, 0.75]], shape_meta: null }] };
        const curb = defs.defaultLine("curb_gutter");
        const line = { uuid: "L", type: "lf", is_site_feature: true, site_section: c.line === "curb" ? curb : sitems.defaultLineItem("striping"), geometries: [{ sheet_uuid: "s", vertices_json: [[0.25, y], [0.75, y]], shape_meta: null }] };
        const f = secf.sheetSectionFeatures([paving, line], "s", scale).find((x) => x.itemId === "P");
        return { footprintFt: ss.curbFootprintFt(curb), areaSf: Math.round(f.areaSf * 100) / 100 };
      }
      if (c.kind === "behind-engine") {
        return { engine: `${ENGINE_VERSION.sheet}/${ENGINE_VERSION.site}`, ...Object.fromEntries(c.cases.map(([key, basis]) => [`${basis}:${key}`, behindEngine(key, basis)])) };
      }
      // D-1159: what an import line buys for 100 LCY of each soil, and the soil an older name reads as.
      if (c.kind === "import-fill") {
        const out = {};
        for (const [label, fillType, custom] of c.cases) {
          const r = imf.importFillOf(fillType, custom ? imf.customFill(custom) : null);
          const lines = ln.earthworkLines({ units: "CY", regions: [{ id: "pad", label: "Pad", cutCY: 0, fillCY: 100 / 1.25 }], assumptions: { suitable: true, fillType, swell: 1.25, shrink: 1, importCustom: custom ? imf.customFill(custom) : null } });
          const imp = lines.find((l) => l.role === "soil_import");
          const m = imp ? mats.siteMaterials({ role: imp.role, unit: imp.unit, variant: imp.variant, name: imp.name, matKey: imp.matKey, matFactor: imp.matFactor, matUnit: imp.matUnit })?.[0] : null;
          const qty = m ? imp.quantity * (Number(m.qty.split("*")[1]) || 1) : null;
          out[label] = `${r.custom ? r.custom.name : r.fill?.name}${r.specTerm ? " (spec term)" : ""} | ${m?.matKey.replace(/^custom:.*/, "custom") ?? "none"} | ${qty == null ? "" : Math.round(qty * 100) / 100} ${m?.unit ?? ""}`;
        }
        return out;
      }
      // D-1159: graded only inside the features, the ground outside them counts as covered.
      if (c.kind === "coverage-inside") {
        const runs = runsOf(c.runs);
        const labels = labelsOf(c.runs);
        const pts = (poly) => poly.map(([x, y]) => ({ x, y }));
        const out = {};
        for (const inside of [true, false]) {
          const r = vol.computeVolumes(
            { eg: tin.runTinForSurface(runs, "EG", labels), fg: tin.runTinForSurface(runs, "FG", labels), boundary: pts(c.boundary), calibration: { feetPerNorm: c.side, widthPt: 1, heightPt: 1 }, units: "CY", roleAreas: c.roleAreas.map((a) => ({ ...a, polygon: pts(a.polygon) })), ...(inside ? { gradeOnlyInsideFeatures: true } : {}) },
            runs,
            labels,
          );
          const w = r.ok === true ? r.warnings.find((x) => x.code === "partial_coverage") : null;
          out[inside ? "inside" : "everywhere"] = w ? `${Math.round(w.ratio * 100)}% warned` : "covered";
        }
        return out;
      }
      // D-1152: the edge slope from each feature's edge to flat existing ground at 100.00 (feet on a 1,000 ft page).
      if (c.kind === "edge-slope") {
        const n = ([x, y]) => ({ x: x / 1000, y: y / 1000 });
        const mesh = (pts, z, tris) => ({ points: Float64Array.from(pts.flatMap(([x, y]) => [x, y])), elevations: Float64Array.from(z), triangles: Uint32Array.from(tris), hull: Uint32Array.from([0]) });
        const eg = mesh([[-1, -1], [2, -1], [2, 2], [-1, 2]], [100, 100, 100, 100], [0, 1, 2, 0, 2, 3]);
        const pts = [], z = [], tris = [];
        for (const f of c.features) {
          const b = pts.length;
          f.ring.forEach((p, i) => { pts.push([p[0] / 1000, p[1] / 1000]); z.push(f.z[i]); });
          for (let i = 1; i < f.ring.length - 1; i++) tris.push(b, b + i, b + i + 1);
        }
        // D-1154: a slope as typed, [text, "hv" | "pct"], read by the dialog's own conversion.
        const features = c.features.map((f, i) => ({
          itemId: `F${i}`,
          label: `F${i}`,
          rings: [f.ring.map(n)],
          slopeH: f.slope ? slope.slopeHFrom(...f.slope) : 3,
          cutSlopeH: f.cutSlope ? slope.slopeHFrom(...f.cutSlope) : null,
        }));
        const r = tieIn.tieInVolumes({ features, fg: mesh(pts, z, tris), eg, boundary: c.boundary.map(n), featuresMP: c.features.map((f) => [f.ring.map(([x, y]) => [x / 1000, y / 1000])]), cal: { feetPerNorm: 1, widthPt: 1000, heightPt: 1000 }, fgHasContours: false });
        let fillCF = 0, cutCF = 0;
        for (const v of r.byFeature.values()) { fillCF += v.fillCF; cutCF += v.cutCF; }
        return { fillCF: Math.round(fillCF * 100) / 100, cutCF: Math.round(cutCF * 100) / 100, pastFt: r.past.map((p) => Math.round(p.feet * 100) / 100).join(" ") };
      }
      if (c.kind === "jobsite") {
        const stored = (key, cut, fill) => ({ ok: true, units: "CY", cutCY: cut, fillCY: fill, netCY: cut - fill, regions: [{ id: `pad${key}`, label: `Pad ${key}`, cutCY: cut, fillCY: fill }], coverage: 1, warnings: [], strip: null });
        const site = { key: "S", label: `Site ${c.rows.filter((r) => r.site).map((r) => r.key).join("–")}` };
        const rows = c.rows.map((r) => ({ key: r.key, kind: "sheet", label: r.key, result: stored(r.key, r.cut, r.fill), choice: r.site ? "separate" : null, stale: false, ...(r.site ? { site } : {}) }));
        const plan = jobBalance.planJob(rows, c.assume);
        const out = { views: jobBalance.memberViews(rows).map((v) => v.label).join("|") };
        for (const [k, ls] of plan.lines) for (const l of ls) out[`${k}:${l.role}:${l.region_id}`] = Math.round(l.quantity * 1e6) / 1e6;
        return out;
      }
      if (c.kind === "lines") {
        const lines = ln.earthworkLines(c.input);
        const out = { roles: lines.map((l) => `${l.role}:${l.regionId}`).join(" ") };
        for (const l of lines) Object.assign(out, { [`${l.role}:${l.regionId}`]: l.quantity, [`${l.role}:${l.regionId}:unit`]: l.unit, [`${l.role}:${l.regionId}:name`]: l.name });
        // The report's balance steps (F26, D-445 4): each row, and the net after shrink.
        const input = ln.balanceInputOf(c.input);
        if (c.steps && input) {
          const r = bal.balanceSteps(input);
          out.steps = r.steps.map((s) => s.key).join(" ");
          for (const s of r.steps) out[`step:${s.key}`] = s.value;
          out.net = r.net;
        }
        return out;
      }
      if (c.kind === "volume") {
        const runs = runsOf(c.runs);
        const labels = labelsOf(c.runs);
        const pts = (poly) => poly.map(([x, y]) => ({ x, y }));
        const [egT, fgT] = [tin.runTinForSurface(runs, "EG", labels), tin.runTinForSurface(runs, "FG", labels)];
        const r = vol.computeVolumes(
          {
            eg: egT,
            fg: fgT,
            boundary: c.boundary ? pts(c.boundary) : null,
            calibration: { feetPerNorm: c.side, widthPt: 1, heightPt: 1 },
            units: c.units ?? "CY",
            stripFt: c.stripFt,
            roleAreas: c.roleAreas?.map((a) => ({ ...a, polygon: pts(a.polygon) })),
            stripAreas: c.stripAreas?.map((a) => ({ ...a, polygons: a.polygons.map(pts), excludedPolygons: a.excludedPolygons?.map(pts) })),
          },
          runs,
          labels,
        );
        if (r.ok === false) return { ok: false, code: r.error.code, message: r.error.message };
        if (r.ok !== true) return { ok: r.ok };
        const out = { ok: true, units: r.units, cutCY: r.cutCY, fillCY: r.fillCY, netCY: r.netCY, stripCY: r.strip ? r.strip.volumeCY : null, regions: r.regions.length };
        // F29 step 1c (D-534): the cut split by layer, from bores, exactly.
        if (c.geo) {
          const g = c.geo;
          // B5 (D-545): a layer by elevation (a third field) read against the existing ground the
          // volumes used, its TIN as pieces in feet; a bore's typed ground where it has one.
          const byElevation = g.layers.some(([, , how]) => how === "elevation");
          const m = gm.buildLayerModel({
            layers: g.layers.map(([id, name, how]) => ({ id, name, interpolate: how ?? "depth" })),
            bores: g.bores.map((b) => ({ ...b, ground: b.ground ?? null, termination: "planned", refusalReason: null })),
            box: g.box,
            eg: byElevation && egT.ok === true ? gf.tinPieces(egT.mesh, c.side, c.side) : null,
          });
          out["geo:clamps"] = m.clamps.map((k) => k.text).join(" | ");
          // D-559: the notes, word for word.
          out["geo:notes"] = m.notes.join(" | ");
          const split = gc.cutByLayer(r.prisms, { feetPerNorm: c.side, widthPt: 1, heightPt: 1 }, g.layers.map(([id]) => id), m.bottoms, new Map([[null, 0]]));
          let sum = 0;
          for (const [id, name] of g.layers) {
            const cf = split.reduce((t, reg) => t + (reg.layers.find((l) => l.layerId === id)?.bankCF ?? 0), 0);
            out[`geo:${name}:CY`] = cf / 27;
            sum += cf / 27;
          }
          out["geo:sum-equals-cut"] = Math.abs(sum - r.cutCY) < 1e-6;
        }
        // Q13 (D-528): a feature's undercut against the graded prisms, and flat as before.
        if (c.undercut) {
          const u = c.undercut;
          // D-1160: measured from the section's bottom, a liner; treated in place when `native` is given.
          const feat = { itemId: u.id, label: u.id, depthFt: u.depthFt ?? 0, polygons: [pts(u.polygon)], undercutDepthFt: u.undercutFt, undercutBottom: u.liner ? "subgrade" : (u.from ?? null), ...(u.liner ? { undercutLiner: true, linerFt: u.undercutFt } : {}), ...(u.native ? { undercutNative: u.native, undercutLiftFt: u.undercutFt } : {}), undercutOffsetFt: 0, undercutMaterial: u.material ?? "Select Fill", undercutDisposition: "haul_off", prepDepthFt: null, prepLifts: null };
          const scale = { feetPerNorm: c.side, widthPt: 1, heightPt: 1 };
          const [onSurfaces] = sf.computeFeatureExtras([feat], c.boundary ? pts(c.boundary) : null, scale, r.prisms);
          const [flat] = sf.computeFeatureExtras([feat], c.boundary ? pts(c.boundary) : null, scale);
          out["undercut:CY"] = onSurfaces.undercut.volumeCF / 27;
          out["undercutFlat:CY"] = flat.undercut.volumeCF / 27;
          if (u.liner) {
            // What the liner takes of its region's fill, and the fill the lines (and so the import) are left with.
            out["undercut:displacedCY"] = (onSurfaces.undercut.displacedCF ?? 0) / 27;
            out["lineFill:CY"] = ln.lineRegions({ units: "CY", regions: r.regions, features: [onSurfaces], assumptions: null }).find((g) => g.id === u.id)?.fillCY ?? null;
          }
        }
        for (const g of r.regions) {
          out[`region:${g.id ?? "remainder"}:cutCY`] = g.cutCY;
          out[`region:${g.id ?? "remainder"}:fillCY`] = g.fillCY;
        }
        (r.stripAreas ?? []).forEach((a, i) => {
          out[`strip:${i}:areaSF`] = a.areaSF;
          out[`strip:${i}:volumeCY`] = a.volumeCY;
        });
        const sum = (k) => r.regions.reduce((t, g) => t + g[k], 0);
        out.regionsSumToTotals = Math.abs(sum("cutCY") - r.cutCY) < 1e-9 && Math.abs(sum("fillCY") - r.fillCY) < 1e-9;
        // The readout under the cursor (F26 3D-4, D-426): EG, FG and the depth used at each point.
        (c.readout ?? []).forEach(([x, y], k) => {
          const rd = sc.readoutAt({ eg: egT, fg: fgT, boundary: c.boundary ? pts(c.boundary) : null, volumes: r }, { x, y });
          Object.assign(out, { [`readout:${k}:eg`]: rd.eg, [`readout:${k}:fg`]: rd.fg, [`readout:${k}:depth`]: rd.depth });
        });
        // The grading report's statistics (F26 R-1, D-430).
        for (const g of r.regions) {
          if (!g.stats) continue;
          const k = `stats:${g.id ?? "remainder"}`;
          for (const side of ["cut", "fill"]) {
            const s = g.stats[side];
            Object.assign(out, { [`${k}:${side}:areaSF`]: s.areaSF, [`${k}:${side}:avgFt`]: s.avgFt, [`${k}:${side}:maxFt`]: s.maxFt, [`${k}:${side}:egMin`]: s.eg?.min ?? null, [`${k}:${side}:egMax`]: s.eg?.max ?? null, [`${k}:${side}:fgMin`]: s.fg?.min ?? null, [`${k}:${side}:fgMax`]: s.fg?.max ?? null });
          }
          out[`${k}:area3d:fg`] = g.stats.area3dSF.fg;
          out[`${k}:area3d:eg`] = g.stats.area3dSF.eg;
        }
        if (r.stats) {
          out["stats:areaSF"] = r.stats.areaSF;
          for (const s of ["eg", "fg"]) if (r.stats[s]) Object.assign(out, { [`stats:${s}:min`]: r.stats[s].min, [`stats:${s}:max`]: r.stats[s].max, [`stats:${s}:avg`]: r.stats[s].avg, [`stats:${s}:area3d`]: r.stats[s].area3dSF });
        }
        const cov = r.warnings.find((w) => w.code === "partial_coverage");
        if (cov) Object.assign(out, { coverage: cov.ratio, coverageSurfaces: cov.surfaces, coverageMessage: cov.message });
        const ov = r.warnings.find((w) => w.code === "role_overlap");
        if (ov) out.overlap = ov.overlappingLabels;
        if (c.vertices) out.vertices = c.vertices.map(([x, y]) => r.prisms.some((pr) => [pr.a, pr.b, pr.c].some((q) => Math.abs(q.x - x) < 1e-4 && Math.abs(q.y - y) < 1e-4)));
        if (c.fillWithin) out.fillWithin = r.fillCY > c.fillWithin[0] && r.fillCY < c.fillWithin[1];
        // Depth bands (F26, D-445 5): each band's cut and fill area and volume, and their sums.
        if (c.bands) {
          const bands = bd.depthBands(r.prisms, c.bands);
          bands.forEach((b, k) => Object.assign(out, { [`band:${k}:cut:areaSF`]: b.cut.areaSF, [`band:${k}:cut:volumeCF`]: b.cut.volumeCF, [`band:${k}:fill:areaSF`]: b.fill.areaSF, [`band:${k}:fill:volumeCF`]: b.fill.volumeCF }));
          out.bandsSumToTotals = Math.abs(bands.reduce((t, b) => t + b.cut.volumeCF, 0) / 27 - r.cutCY) < 1e-9 && Math.abs(bands.reduce((t, b) => t + b.fill.volumeCF, 0) / 27 - r.fillCY) < 1e-9;
        }
        return out;
      }
      if (c.kind === "synthsite") return synthSite(c.site);
      if (c.kind === "elevcheck") {
        // Parallel contours 30 ft apart on a 1" = 30' page, one elevation each.
        const runs = c.contours.map((z, i) => ({ item: "c", geometry: `c${i}`, version: 1, kind: "contour", surface: "EG", elevation: z, points: [{ x: (100 + i * 72) / 2448, y: 0.1 }, { x: (100 + i * 72) / 2448, y: 0.9 }] }));
        const r = ec.checkElevations(runs, { page: { widthPt: 2448, heightPt: 1584 }, feetPerPt: 30 / 72 });
        return { flags: r.flags.map((f) => `${f.geometry}:${f.reason}`).join("|"), interval: r.interval.EG };
      }
      return { error: `unknown kind ${c.kind}` };
    });

    /** The synthetic site's Calculate, as useVolumes runs it (D-292 to D-296). */
    function synthSite(o) {
      const W = 2448;
      const H = 1584;
      const fT = 30 / 72;
      const fS = 60 / 72;
      const onC = ([gx, gy], shift = [0, 0]) => [(gx + 125 + shift[0]) / (W * fT), (gy + 125 + shift[1]) / (H * fT)];
      const onV = ([gx, gy]) => [(-gy + 400) / (W * fS), (gx + 100) / (H * fS)];
      const rect = (x0, y0, x1, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
      const geo = (sheet, uuid, pts, meta) => ({ uuid, sheet_uuid: sheet, vertices_json: pts, shape_meta: meta, geometry_version: 1, role: "add" });
      const egZ = ([gx]) => 100 + (o.egSlope ?? 0) * gx;
      const east = o.fgEastX ?? 420;
      const fgSpots = [[-20, -20], [east, -20], [east, 220], [-20, 220], [Math.min(200, east - 20), 100]].map((g, i) => [`fg${i}`, g, i === 4 && o.fgTypo !== undefined ? o.fgTypo : o.fgZ]);
      if (o.fgTypo !== undefined) for (const [k, g] of [[160, 100], [240, 100], [200, 60], [200, 140]].entries()) fgSpots.push([`fgn${k}`, g, o.fgZ]);
      const eg = o.egContours
        ? Array.from({ length: 11 }, (_, k) => {
            const x = -50 + 50 * k;
            const typo = [o.egTypo, o.egTypo2].find((t) => t && t.at === x);
            return geo("V", `egc${k}`, [onV([x, -60]), onV([x, 100]), onV([x, 260])], { kind: "polyline", surface: "EG", elevation: typo ? typo.z : 100 + 0.02 * x });
          })
        : [[-60, -60], [460, -60], [460, 260], [-60, 260], [200, 100]].map((g, i) => geo("V", `eg${i}`, [onV(g)], { kind: "spot", surface: "EG", elevation: egZ(g) }));
      const items = [
        { uuid: "eg", type: o.egContours ? "contour" : "spot_elevation", name: "Existing Ground", geometries: eg },
        { uuid: "fg", type: "spot_elevation", name: "FG Spots", geometries: fgSpots.map(([id, g, z]) => geo("C", id, [onC(g)], { kind: "spot", surface: "FG", elevation: z })) },
        { uuid: "b", type: "boundary", name: "Work Boundary", geometries: [geo("C", "b0", rect(0, 0, 400, 200).map((g) => onC(g)), { kind: "boundary" })] },
        { uuid: "pave", type: "sf", name: "Pavement", created_at: "2026-01-01T00:00:01", is_site_feature: true, role_depth_ft: o.pave ?? 1, geometries: [geo("C", "pave0", rect(20, 20, 120, 80).map((g) => onC(g)), null)] },
        { uuid: "pad", type: "sf", name: "Building Pad", created_at: "2026-01-01T00:00:02", is_site_feature: true, role_depth_ft: o.pad ?? 0.5, geometries: [geo("C", "pad0", rect(200, 50, 350, 150).map((g) => onC(g)), null)] },
        { uuid: "walk", type: "sf", name: "Sidewalk", created_at: "2026-01-01T00:00:03", is_site_feature: true, role_depth_ft: o.walk ?? 4 / 12, geometries: [geo("C", "walk0", rect(340, 50, 380, 150).map((g) => onC(g)), null)] },
      ];
      const strips = [{ uuid: "s1", sheet_uuid: "C", name: "Strip", depth_ft: o.strip ?? 0.5, source: o.stripWhole ? "boundary" : "drawn", feature_uuids: [], vertices_json: o.stripWhole ? null : rect(0, 0, 300, 200).map((g) => onC(g)), created_at: "2026-01-01T00:00:04" }];
      const a = ((o.linkTurnDeg ?? 0) * Math.PI) / 180;
      const turn = ([x, y]) => [Math.cos(a) * x - Math.sin(a) * y, Math.sin(a) * x + Math.cos(a) * y];
      const pairs = [[0, 0], [400, 0], [400, 200]].map((g) => {
        const [sx, sy] = onV(g);
        const [tx, ty] = onC(turn(g), o.linkShift ?? [0, 0]);
        return { source: { x: sx, y: sy }, target: { x: tx, y: ty } };
      });
      const scales = { C: { feetPerPt: fT, widthPt: W, heightPt: H }, V: { feetPerPt: fS, widthPt: W, heightPt: H } };
      const link = rg.linkedEg("C", [{ source: "V", target: "C", pairs, scaleFitted: false, offsetFt: 0, egSource: true }], (u) => sx.sheetRuns(items, u), (u) => scales[u] ?? null, (i) => i, (u) => u);
      const runs = [...sx.sheetRuns(items, "C"), ...link.runs];
      const labels = new Map(items.map((i) => [i.uuid, i.name]));
      for (const [k, v] of link.labels) labels.set(k, v);
      const features = sf.sheetFeatures(items, "C");
      const cal = { feetPerNorm: fT, widthPt: W, heightPt: H };
      const boundary = sx.findBoundaryRun(runs);
      const r = vol.computeVolumes(
        { eg: tin.runTinForSurface(runs, "EG", labels, cal), fg: tin.runTinForSurface(runs, "FG", labels, cal), boundary: boundary.points, calibration: cal, units: "CY", withoutStrip: true, roleAreas: sf.roleAreasOf(features), stripAreas: st.stripInputs(strips, "C", boundary.points, features) },
        runs,
        labels,
      );
      // The elevation check, each sheet on its own (the survey's runs on the survey).
      const checks = ["V", "C"].map((sheet) => [sheet, ec.checkElevations(sx.sheetRuns(items, sheet), { page: { widthPt: W, heightPt: H }, feetPerPt: scales[sheet].feetPerPt, spotThresholdFt: o.threshold })]);
      const flags = checks.flatMap(([sheet, k]) => k.flags.map((f) => `${sheet}:${f.surface}:${f.kind}:${f.reason}:${f.neighbors.join(",")}:${f.elevation}`)).join("|");
      if (r.ok !== true) return { ok: r.ok, message: r.error?.message, flags };
      const out = { ok: true, cutCY: r.cutCY, fillCY: r.fillCY, stripCY: (r.stripAreas ?? []).reduce((t, s) => t + s.volumeCY, 0), coverage: r.coveredSF / r.boundarySF, flags, intervalEG: checks[0][1].interval.EG };
      const u = r.uncovered.areaSF;
      Object.assign(out, { uncoveredSF: u.eg + u.fg + u.both + u.edge, "uncovered:eg": u.eg, "uncovered:fg": u.fg, "uncovered:both": u.both });
      for (const g of r.regions) for (const k of ["cutCY", "fillCY", "areaSF", "avgEgFt", "avgFgFt", "depthFt", "stripFt"]) out[`region:${g.id ?? "remainder"}:${k}`] = g[k];
      Object.assign(out, { cut0CY: r.withoutStrip.cutCY, fill0CY: r.withoutStrip.fillCY });
      for (const g of r.withoutStrip.regions) out[`region0:${g.id ?? "remainder"}:cutCY`] = g.cutCY;
      return out;
    }
  }, EARTHWORK_CASES);
  // F29 Block 2's rows (plan §6): the utilities engine and the pipe catalog.
  util = await page.evaluate(async (cases) => {
    const cat = await import("/src/lib/takeoff/earthwork/utilities/catalog.ts");
    const tr = await import("/src/lib/takeoff/earthwork/utilities/trench.ts");
    const q = await import("/src/lib/takeoff/earthwork/utilities/quantities.ts");
    const bp = await import("/src/lib/takeoff/earthwork/utilities/breakpoints.ts");
    const ln = await import("/src/lib/takeoff/earthwork/utilities/lines.ts");
    const sx = await import("/src/lib/takeoff/earthwork/utilities/structures.ts");
    const sc = await import("/src/lib/takeoff/earthwork/utilities/scene.ts");
    const tp = await import("/src/lib/takeoff/earthwork/utilities/trenchPlan.ts");
    const sec = await import("/src/lib/takeoff/earthwork/utilities/section.ts");
    const ox = await import("/src/lib/takeoff/earthwork/overex.ts");
    const bal = await import("/src/lib/takeoff/earthwork/balance.ts");
    const sf = await import("/src/lib/takeoff/earthwork/siteFeatures.ts");
    const stab = await import("/src/lib/takeoff/earthwork/stabilization.ts");
    const lines = await import("/src/lib/takeoff/earthwork/lines.ts");
    const cr = await import("/src/lib/takeoff/earthwork/utilities/continueRun.ts");
    const gw = await import("/src/lib/takeoff/earthwork/water/groundwater.ts");
    const ov = await import("/src/lib/takeoff/earthwork/utilities/overlaps.ts");
    const rd = await import("/src/features/takeoff/earthwork/utilities/runDefaults.ts");
    const um = await import("/src/lib/takeoff/earthwork/utilities/materials.ts");
    const utr = await import("/src/lib/takeoff/earthwork/utilities/trench.ts");
    const ty = await import("/src/lib/takeoff/earthwork/utilities/types.ts");
    const fitg = await import("/src/lib/takeoff/earthwork/utilities/fittings.ts");
    // D-1267: the estimate line's sold quantities, as Estimating prices a material (its formula on the line's QTY, its
    // waste, its purchase unit; pipe in whole joints within its bid).
    const ecm = await import("/src/lib/estimate/components.ts");
    const ecost = await import("/src/lib/estimate/costing.ts");
    // D-1269: encasement, casing and trenchless crossings, and their pits.
    const xr = await import("/src/lib/takeoff/earthwork/utilities/crossings.ts");
    // D-1275: the cover over the crown against the type's minimum.
    const cv = await import("/src/lib/takeoff/earthwork/utilities/cover.ts");
    // D-1280: the layered pipe section and its presets.
    const lyr = await import("/src/lib/takeoff/earthwork/utilities/layers.ts");
    const spr = await import("/src/lib/takeoff/earthwork/utilities/sectionPresets.ts");
    // D-1282: the layered section wired into Calculate (its stack, lines and kept sections) and new runs' layers.
    const calc = await import("/src/features/takeoff/earthwork/utilities/calculate.ts");
    // D-1296: the PIV, FDC and backflow parts.
    const stt = await import("/src/lib/takeoff/earthwork/utilities/structureTypes.ts");
    const ssm = await import("/src/lib/takeoff/earthwork/utilities/sectionSummary.ts");
    // D-1276: tracer and tape in whole rolls once over the project (Estimating's withBidOrder).
    const bo = await import("/src/lib/estimate/bidOrder.ts");
    // D-1279 (Q10): a share's quantity column.
    const cdisp = await import("/src/lib/estimate/componentDisplay.ts");
    // D-1301: the plan's pipe width as a share of the page.
    const msz = await import("/src/lib/takeoff/engine/markupSize.ts");
    const r2 = (v) => Math.round(v * 100) / 100;
    // D-615 rows: 8 in SDR-35 in Type B clay, in a 6 ft box (as lib/utility-cases.mjs).
    const SDR35 = "pvc_d3034_sdr35:8";
    const CLAY = { name: "Clay", group: "clay", uscs: "CH", osha: "B", unsuitable: false, reuseBackfill: true, alwaysExported: false, shrink: 1.1 };
    const BOX = { id: "b6", name: "Box 6x8", insideFt: 5, outsideFt: 6, heightFt: 8 };
    return cases.map((c) => {
      // D-615: structures counted in a row, numbered on, each with the box's settings; then Count
      // more like this from one of them.
      if (c.kind === "count") {
        const draft = rd.newStructureFrom({ ...rd.defaultStructure(c.type), ...c.settings, rim_ft: 712, floor_ft: 700 });
        const names = [...c.existing];
        const placed = [];
        for (let i = 0; i < c.clicks; i += 1) {
          const name = rd.nextNumbered(rd.STRUCTURE_PREFIX[draft.structure_type], names);
          names.push(name);
          placed.push({ name, ...draft });
        }
        const like = placed[c.likeIndex];
        const more = rd.nextNumbered(rd.STRUCTURE_PREFIX[like.structure_type], names);
        return {
          names: placed.map((p) => p.name),
          more,
          sameSettings: placed.every((p) => JSON.stringify({ ...p, name: 0 }) === JSON.stringify({ ...placed[0], name: 0 })),
          settings: [draft.structure_type, draft.inside_dia_in, draft.wall_in, draft.base_slab_in, draft.protection],
          rimFloor: [draft.rim_ft, draft.floor_ft],
        };
      }
      // D-615: a straight 100 ft run continued 50 ft from one end, in its depth mode, then worked
      // out by the same engine as any run: length, inverts and volume.
      // D-616: trenches that cross or join, each a straight run on flat ground (G 100) at its own
      // trench depth; the shared ground is dug once, by the deeper.
      if (c.kind === "overlap") {
        const p = cat.resolvePipe(SDR35);
        const drop = (p.od - p.id) / 2 / 12;
        const G = 100;
        const worked = c.runs.map((run) => {
          const L = Math.hypot(run.path[1][0] - run.path[0][0], run.path[1][1] - run.path[0][1]);
          const knot = (sAt) => ({ s: sAt, G, invert: G - run.depth + drop + 0.5, bottoms: [-1e6], water: null, caving: false, caveInFt: null });
          const P = tr.pipeWidthFt(p.od, 1, 0, 12, 24);
          const qq = q.runQuantities({
            knots: [knot(0), knot(L)],
            layers: [{ layerId: null, ...CLAY }],
            noBores: false,
            pipe: { odIn: p.od, idIn: p.id, pipes: 1, gapIn: 0 },
            section: { sideClearanceIn: 12, minWidthIn: 24, beddingIn: 6, zoneAboveCrownIn: 12 },
            bucket: "auto",
            box: run.protection === "box" ? tr.boxFor(P, [BOX], { boxRef: "b6", boxOutsideFt: null }) : null,
            specMaxIn: null,
            protection: run.protection,
            limitedWidth: false,
            rule: null,
            depthRangesFt: [0, 6, 8, 10, 12, 14, 16],
            materials: { bedding: "imported", zone: "imported", backfill: "native" },
            materialNames: { bedding: "#57 stone", zone: "Sand", backfill: "Native" },
            segments: [],
            restoration: null,
          });
          // D-1311 (Q15): the run's crossing as it stores it (`section.crossing`), resolved as Calculate resolves it.
          const cross = run.crossing ? xr.resolveCrossing("sanitary", { crossing: run.crossing }, L, { catalogKey: SDR35, odIn: p.od, idIn: p.id, pipes: 1 }) : null;
          return { run, q: qq, cross };
        });
        // D-1311 (Q15): a bored stretch never enters the overlap step (`crossings.ts:boredStretches`,
        // `overlaps.ts:outsideStretches`); `c.before` works the step as it was, every piece in.
        const found = ov.trenchOverlaps(
          worked.flatMap(({ run, q: qq, cross }) => (c.before ? ov.placePieces(run.name, qq.shape, run.path) : ov.outsideStretches(ov.placePieces(run.name, qq.shape, run.path), xr.boredStretches(cross)))),
          new Map(worked.map(({ run }) => [run.name, { odFt: p.od / 12, count: 1 }])),
          c.pits ?? [],
          c.runs.map((r) => r.name),
        );
        // A bored run's trench figures blended by its open share (D-1269), its loss taken after the blend (D-1311; before:
        // taken first, then scaled with the run).
        const after = worked.map(({ run, q: qq, cross }) => {
          const lost = found.filter((o) => o.loser === run.name);
          const soil = [{ layerId: null, ...CLAY }];
          if (!cross || cross.dug) return r2(ov.afterOverlaps(qq, soil, lost).excavationCF / 27);
          if (c.before) { const cut = ov.afterOverlaps(qq, soil, lost); return r2(xr.blendQuantities(cut, xr.noTrench(cut), cross.f).excavationCF / 27); }
          return r2(ov.afterOverlaps(xr.blendQuantities(qq, xr.noTrench(qq), cross.f), soil, lost).excavationCF / 27);
        });
        return {
          overlaps: found.map((o) => [o.loser, o.keeper, r2(o.excavationCF / 27), r2(o.beddingCF), r2(o.zoneCF), r2(o.backfillCF)]),
          afterCY: after,
          widths: worked.map(({ q: qq }) => r2(qq.widthFt)),
        };
      }
      // D-1100, D-1101: a run's default bedding and zone by its type and pipe, the project's and the company's over it.
      // D-1280 (D-1278 plan §5): the layered section on a 100 ft run at a constant depth, G = 100. The stack resolved
      // from `section.layers` as a run stores it (absent: legacy), its geometry, and the engine; "sect-legacy" rows run
      // today's code path and the layered engine on the legacy stack, which must agree to 1e-9.
      if (c.kind === "section-layers") {
        const p = cat.resolvePipe(c.pipe);
        const od = p.od;
        const id = c.idIn ?? p.id;
        const G = 100;
        const settings = utr.utilitySettings(null);
        const ctx = { type: c.type, catalogKey: c.pipe, projectState: c.state ?? null, settings };
        const paved = Boolean(c.paved);
        const geoOf = (stored) => lyr.sectionGeometry(lyr.resolveStack(lyr.readLayers({ layers: stored }), ctx), { odIn: od, idIn: id, pipes: 1, gapIn: 0, catalogKey: c.pipe }, ctx, { paved, materials: { bedding: { name: "#57 stone", source: "imported", densityPcf: 108 }, zone: { name: "Sand", source: "imported", densityPcf: 110 }, backfill: { name: "Native", source: "native", densityPcf: null } } });
        const geo = geoOf(c.preset ? { v: 1, preset: c.preset, ...(c.edits ? { edits: c.edits } : {}) } : undefined);
        const wall = (od - id) / 24;
        const depths = Array.isArray(c.depth) ? c.depth : [c.depth, c.depth];
        const invertAt = (i, zb) => (c.cover != null ? G - c.cover - (od + id) / 24 : c.invertDepth != null ? G - c.invertDepth : G - depths[i] + wall + zb);
        const knotsFor = (zb) => [0, 1].map((i) => ({ s: i * 100, G, invert: invertAt(i, zb), bottoms: [-1e6], water: null, caving: false, caveInFt: null }));
        // The plan's "vertical typed" at any depth (OSHA slopes soil from 5 ft): a cemented layer the rule cuts vertical
        // (stable rock) that is not exported, so the walls never change the arithmetic and no rock bedding applies. A
        // "rock" row's bottom is exported bedrock (the rock rule). The legacy rows keep case (a)'s clay and walls.
        const soil = c.rock
          ? { layerId: null, name: "Bedrock", group: "bedrock", uscs: null, osha: "rock", unsuitable: false, reuseBackfill: false, alwaysExported: true, shrink: 1 }
          : c.protection
            ? { layerId: null, ...CLAY }
            : { layerId: null, name: "Cemented, cut vertical", group: "cemented", uscs: null, osha: "rock", unsuitable: false, reuseBackfill: true, alwaysExported: false, shrink: 1 };
        const sec = utr.sectionFor(c.type, settings);
        const base = (zb) => ({
          knots: knotsFor(zb),
          layers: [soil],
          noBores: false,
          pipe: { odIn: od, idIn: id, pipes: 1, gapIn: 0 },
          section: { sideClearanceIn: sec.sideClearanceIn, minWidthIn: sec.minWidthIn, beddingIn: settings.beddingIn, zoneAboveCrownIn: settings.zoneAboveCrownIn },
          bucket: "auto",
          box: null,
          specMaxIn: null,
          protection: c.protection ?? "vertical",
          limitedWidth: false,
          rule: null,
          depthRangesFt: [0, 6, 8, 10, 12, 14, 16],
          materials: { bedding: "imported", zone: "imported", backfill: "native" },
          materialNames: { bedding: "#57 stone", zone: "Sand", backfill: "Native" },
          restoration: null,
          ...(paved ? { pavedCapIn: 12 } : {}),
        });
        const r4 = (v) => Math.round(v * 1e4) / 1e4;
        const closeTo = (a, b) => Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));
        if (!c.preset) {
          // Legacy: today's path (no `layered`) and the layered engine on the legacy stack.
          const today = q.runQuantities(base(settings.beddingIn / 12));
          const layered = q.runQuantities({ ...base(geo.normal.zb), layered: geo });
          const legacyEqual =
            geo.stack.preset === "legacy" &&
            ["excavationCF", "beddingCF", "zoneCF", "backfillCF", "widthFt", "maxTopWidthFt", "nativePlacedCF", "importedPlacedCF"].every((k) => closeTo(today[k], layered[k])) &&
            today.byMaterial.length === layered.byMaterial.length &&
            today.byMaterial.every((m, i) => m.zone === layered.byMaterial[i].zone && m.name === layered.byMaterial[i].name && m.source === layered.byMaterial[i].source && closeTo(m.cf, layered.byMaterial[i].cf)) &&
            Math.abs(layered.sectionCheck.gapCF) < 1e-6;
          return {
            widthText: today.widthText,
            excavationCY: r2(today.excavationCF / 27),
            beddingCY: r2(today.beddingCF / 27),
            zoneCY: r2(today.zoneCF / 27),
            backfillCY: r2(today.backfillCF / 27),
            pipeLF: today.pipeLF.map((x) => ({ range: x.range, lf: r2(x.lf) })),
            protectionLF: today.protectionLF.map((x) => ({ method: x.method, slope: x.slope, range: x.range, lf: r2(x.lf) })),
            maxTopWidthFt: r2(today.maxTopWidthFt),
            invertStart: r4(base(settings.beddingIn / 12).knots[0].invert),
            legacyEqual,
          };
        }
        const input = { ...base(geo.normal.zb), layered: geo };
        const r = q.runQuantities(input);
        const L = r.lengthFt;
        const order = ["foundation", "bedding", "haunch", "embedment", "initial", "final"];
        const by = new Map();
        for (const l of r.layers) by.set(l.key, (by.get(l.key) ?? 0) + l.cf);
        const keys = order.filter((k) => by.has(k));
        const sc = r.sectionCheck;
        const rows = [...keys.map((k) => [k, by.get(k)]), ...(paved ? [["surface", sc.surfaceCF]] : [])];
        const out = {
          widthIn: r2(r.widthFt * 12),
          hFt: r4(q.trenchAt(r.shape[0], 50).h),
          layersCYLF: rows.map(([k, cf]) => [k, r4(cf / 27 / L)]),
          layersCY: rows.map(([k, cf]) => [k, r2(cf / 27)]),
          excavationCY: r2(r.excavationCF / 27),
          excavationCYLF: r4(r.excavationCF / 27 / L),
          gapCY: r2(sc.gapCF / 27),
          bellCY: r2(sc.bellCF / 27),
          bellBelowSF: r4(sc.bellBelowCF / L),
          bellBelowCY: r2(sc.bellBelowCF / 27),
          middleLooseCY: r2(sc.middleLooseCF / 27),
          rockLF: r2(r.rockLF),
          materials: r.layers.map((l) => [l.key, l.name, l.source]),
          compaction: r.layers.map((l) => [l.key, l.compaction]),
          cradleCYLF: r4(((by.get("bedding") ?? 0) + (by.get("haunch") ?? 0)) / 27 / L),
          cradleCY: r2(((by.get("bedding") ?? 0) + (by.get("haunch") ?? 0)) / 27),
          concreteCYLF: r4(r.layers.filter((l) => l.name === "Concrete").reduce((a, l) => a + l.cf, 0) / 27 / L),
          coverBelowMin: cv.coverFlags(c.type, input.knots, od, id, null, null).some((f) => f.includes("under the")),
          flags: r.flags,
        };
        if (c.legacyToo) {
          // Today's section on the same pipe and cover: the project's 6 in bedding and zone to 12 in over the crown.
          const geoL = geoOf(undefined);
          const rl = q.runQuantities({ ...base(geoL.normal.zb), layered: geoL });
          out.legacySandCYLF = r4((rl.beddingCF + rl.zoneCF) / 27 / rl.lengthFt);
          out.legacyExcavationCY = r2(rl.excavationCF / 27);
          out.legacyHFt = r4(q.trenchAt(rl.shape[0], 50).h);
        }
        return out;
      }
      // D-1282 (D-1278 tasks 5 and 6): a run as Calculate works it, 100 LF at a constant depth, G = 100: its stack from its
      // stored `section` and the project's settings (`calculate.ts:runLayered`, its own type, `section_presets`, the
      // state), its materials (`runMaterials`), the engine, the lines (`utilityLines`, as `lineWrites` sends them, the
      // note included) and the sections it keeps (`sectionSummary`). A run stored before (no `section.layers`) is worked
      // again on today's path alone and its lines compared field for field. `newRuns`: what a new run stores.
      // D-1296 (Q2): the backfill under pavement, a run's own pick or the project's default by its jurisdiction, through
      // `calculate.ts:runMaterials` (a run drawn before the layers) and `runLayered` (a layered run's final backfill under
      // pavement), "Limited width / in street" only boxing the walls. (Q5, Q6) the allowance by kind and the counted
      // fittings' crew-hours; a fire run's free ends (`fittings.ts:freeEnds`); PIV, FDC and backflow parts.
      if (c.kind === "d1296-paved") {
        const p = cat.resolvePipe(c.pipe);
        const settings = { ...utr.utilitySettings(c.settings ?? null), ...(c.jurisdiction ? { jurisdiction: c.jurisdiction } : {}), ...(c.projectPaved ? { pavedBackfill: c.projectPaved } : {}) };
        const def = rd.defaultRun(c.type);
        const section = c.legacy ? { ...(c.pick ? { paved_backfill: c.pick } : {}) } : { ...def.section, layers: { v: 1, preset: c.preset ?? "auto" }, ...(c.pick !== undefined ? { paved_backfill: c.pick } : {}) };
        if (!c.legacy && c.pick === null) delete section.paved_backfill;
        const run = { ...def, catalog_key: c.pipe, section, limited_width: Boolean(c.limitedWidth), restoration: c.restoration ?? null };
        const mats = calc.runMaterials(run, settings);
        const { layered } = calc.runLayered(run, c.type, { od: p.od, id: p.id }, settings, mats);
        return { pick: mats.pavedPick, capIn: mats.pavedCapIn, backfill: (layered ? layered.normal.final.material.name : mats.backfill.name) + "|" + (layered ? layered.normal.final.material.source : mats.backfill.source), newRun: rd.defaultRun(c.type).section.paved_backfill ?? null, fromLast: rd.newRunFrom({ ...def, section: { addons: [], layers: { v: 1, preset: "auto" } } }).section.paved_backfill ?? null };
      }
      if (c.kind === "d1296-fittings") {
        const allowance = Object.fromEntries((c.lines ?? []).map(([kind, key]) => [`${kind}:${key}`, um.allowancePct(kind, key)]));
        const hours = Object.fromEntries((c.sizes ?? []).map((n) => [String(n), um.fittingCrewHours(n)]));
        const fe = c.runs ? [...fitg.freeEnds(c.runs.filter((r) => r.fire), c.runs, c.marks ?? [])].map(([id, n]) => `${id}x${n}`).join(" ") : null;
        const out = { allowance, hours, ...(fe !== null ? { freeEnds: fe } : {}), firePipe: ty.TYPES.fire_water.pipe };
        if (c.structure) {
          const parts = stt.assemblyParts(c.structure, c.spec ?? null);
          const inst = stt.installedPart(c.structure, c.spec ?? null, []);
          out.parts = [...parts, ...(inst ? [inst.part, ...inst.extra] : [])].map((x) => `${x.key}|${x.name}`);
          out.noPrice = stt.NO_PRICE_TYPES.has(c.structure);
        }
        return out;
      }
      if (c.kind === "section-lines") {
        if (c.newRuns) {
          const legacyLast = { ...rd.defaultRun("sanitary"), section: { addons: ["cctv"] } };
          const chosenLast = { ...rd.defaultRun("water"), section: { addons: [], layers: { v: 1, preset: "c605_t4" } } };
          const L = (f) => JSON.stringify(f.section?.layers ?? null);
          return {
            afterLegacy: L(rd.newRunFrom(legacyLast)),
            afterLegacyKeeps: JSON.stringify(rd.newRunFrom(legacyLast).section.addons),
            afterChosen: L(rd.newRunFrom(chosenLast)),
            fresh: L(rd.newRunFrom(null)),
            byType: ["water", "sanitary", "storm", "electric", "casing"].map((t) => L(rd.defaultRun(t))).join(" "),
          };
        }
        const p = cat.resolvePipe(c.pipe);
        const od = p.od;
        const id = c.idIn ?? p.id;
        const G = 100;
        const settings = { ...utr.utilitySettings(c.settings ?? null), ...(c.state ? { projectState: c.state } : {}) };
        const def = rd.defaultRun(c.type);
        const run = { ...def, catalog_key: c.pipe, pipes: 1, pipe_gap_in: 0, section: c.section !== undefined ? c.section : def.section, restoration: null, limited_width: Boolean(c.limitedWidth), segments: c.segments ?? [] };
        const mats = calc.runMaterials(run, settings);
        const { layered: carrierL, flag } = calc.runLayered(run, c.type, { od, id }, settings, mats);
        // D-1283: a cased open cut's casing (`casing`: its OD and ID, from the bell + 4 in rule) laid centred on the
        // carrier (its invert the carrier's centre less the casing's ID / 2), its stack the carrier's preset with no bell
        // (`calculate.ts:casingLayered`, as Calculate's crossing stretch takes it).
        const casingL = c.casing ? calc.casingLayered(run, c.type, c.casing, settings, mats) : null;
        const layered = c.casing ? casingL : carrierL;
        const invert = (c.cover != null ? G - c.cover - (od + id) / 24 : G - c.invertDepth) + (c.casing ? (id - c.casing.idIn) / 24 : 0);
        const knots = [0, 100].map((s) => ({ s, G, invert, bottoms: [-1e6], water: null, caving: false, caveInFt: null }));
        const r4c = (v) => Math.round(v * 1e4) / 1e4;
        const soil = c.protection ? { layerId: null, ...CLAY } : { layerId: null, name: "Cemented, cut vertical", group: "cemented", uscs: null, osha: "rock", unsuitable: false, reuseBackfill: true, alwaysExported: false, shrink: 1 };
        const sec = utr.sectionFor(c.type, settings);
        const base = {
          knots,
          layers: [soil],
          noBores: false,
          pipe: c.casing ? { odIn: c.casing.odIn, idIn: c.casing.idIn, pipes: 1, gapIn: 0 } : { odIn: od, idIn: id, pipes: 1, gapIn: 0 },
          section: { sideClearanceIn: sec.sideClearanceIn, minWidthIn: sec.minWidthIn, beddingIn: settings.beddingIn, zoneAboveCrownIn: settings.zoneAboveCrownIn },
          bucket: "auto",
          box: null,
          specMaxIn: null,
          protection: c.protection ?? "vertical",
          limitedWidth: Boolean(c.limitedWidth),
          rule: null,
          depthRangesFt: utr.DEFAULT_UTILITY_SETTINGS.depthRangesFt,
          materials: { bedding: mats.bedding.source, zone: mats.zone.source, backfill: mats.backfill.source },
          materialNames: { bedding: mats.bedding.name, zone: mats.zone.name, backfill: mats.backfill.name },
          pavedCapIn: mats.pavedCapIn,
          // D-1283: a segment's overrides as Calculate reads them (`calculate.ts:runSegments`: per layer on a layered
          // run, `segmentsOf` on a run drawn before); on a casing a segment keeps its protection only.
          segments: c.casing ? [] : calc.runSegments(run, c.type, { od, id }, settings, mats, carrierL),
          restoration: null,
        };
        const linesOf = (qq) =>
          ln.utilityLines([{ type: ty.baseOf(c.type), kind: c.type, pipeLabel: "Pipe", pipeKey: c.pipe, pipes: 1, q: qq, swell: [1], materials: { bedding: mats.bedding, zone: mats.zone, backfill: mats.backfill }, restoration: null }]);
        const fill = new Set(["utility_bedding_pipe_zone", "utility_backfill", "utility_trench_excavation"]);
        const r = q.runQuantities({ ...base, ...(layered ? { layered } : {}) });
        const made = linesOf(r).filter((l) => fill.has(l.role));
        const writes = calc.lineWrites(made);
        const out = {
          carrierPreset: carrierL ? carrierL.stack.preset : "legacy",
          // The founder's rerun decisions (2026-11-15): the section's own flags (30 TAC below the rule), and how many of
          // them Needs attention names.
          geoFlags: layered ? layered.flags : [],
          attention: (layered ? layered.flags : []).filter(cv.attentionRunFlag).length,
          linesSorted: made.map((l) => `${l.role}|${l.variant}|${l.name}|${r2(l.quantity)}`).sort(),
          // D-1289: the bedding, zone and backfill lines' materials only (role|variant), the excavation left out.
          fills: made.filter((l) => l.role !== "utility_trench_excavation").map((l) => `${l.role}|${l.variant}`).sort(),
          // D-1285 Q7: the walls the run was cut with (each piece's method, and its slope where sloped), the excavation and
          // Auto's note.
          walls: [...new Set(r.pieces.map((p) => (p.method === "sloped" || p.method === "benched" ? `${p.method} ${p.slope}` : p.method)))].join(" "),
          excavationCY: r2(r.excavationCF / 27),
          autoNote: r.notes.find((n) => n.startsWith("Protection:")) ?? null,
          bellCY: r.sectionCheck ? r2(r.sectionCheck.bellCF / 27) : 0,
          preset: layered ? layered.stack.preset : "legacy",
          title: layered ? layered.stack.title : "",
          why: layered ? layered.stack.why : "",
          flag,
          lines: made.map((l) => `${l.role}|${l.variant}|${l.name}|${r2(l.quantity)}`),
          noteLayers: made.filter((l) => l.note).map((l) => `${l.variant}=${l.note.split("; ").map((w) => w.split(": ")[0]).join("+")}`),
          notes: made.filter((l) => l.note).map((l) => `${l.variant}=${l.note}`),
          notesSent: writes.filter((w) => w.note).length,
          keys: made
            .filter((l) => l.role !== "utility_trench_excavation")
            .map((l) => `${l.variant}=${(um.lineMaterials(l, () => null) ?? []).map((m) => `${m.key}>${m.matKey}:${m.unit}`).join(",")}`),
        };
        // D-1283: "Switch from legacy" (the run panel): the same run with `switchTo` as its layers, the CY change by the line
        // each layer goes to (`sectionSummary.ts:switchChange`), and the lines after.
        if (c.switchTo) {
          // D-1283 item 4 (the founder, 2026-11-15): `switchCarry` stores what the run panel's Switch stores, the preset with
          // the run's own bedding and zone picks carried as material edits (`layers.ts:carryPicks`); else `switchTo` as given.
          const ctxS = { type: c.type, catalogKey: c.pipe, projectState: settings.projectState ?? null, settings };
          const toLayers = c.switchCarry ? lyr.carryPicks(lyr.presetLayers(c.switchTo.preset, null), run.section ?? {}, ctxS) : c.switchTo;
          out.switchLayers = JSON.stringify(toLayers);
          const toRun = { ...run, section: { ...(run.section ?? {}), layers: toLayers } };
          const toL = calc.runLayered(toRun, c.type, { od, id }, settings, mats).layered;
          const r2q = q.runQuantities({ ...base, segments: calc.runSegments(toRun, c.type, { od, id }, settings, mats, toL), ...(toL ? { layered: toL } : {}) });
          out.switchPreset = toL ? toL.stack.preset : "legacy";
          out.switchRows = ssm.switchChange(r, r2q).map((w) => `${w.key}|${w.before}|${w.after}|${r2(w.beforeCY)}|${r2(w.afterCY)}|${r2(w.deltaCY)}`);
          out.switchLines = linesOf(r2q).filter((l) => fill.has(l.role)).map((l) => `${l.role}|${l.variant}|${l.name}|${r2(l.quantity)}`).sort();
        }
        if (layered) {
          const ss = ssm.sectionSummary(r.shape, layered, { idIn: c.casing ? c.casing.idIn : id, capFt: mats.pavedCapIn / 12 });
          out.sections = ss.sections.map((s) => s.which).join(" ");
          out.avgH = ss.sections[0].h;
          out.avgW = ss.sections[0].W;
          out.sectionLayers = ss.sections[0].layers.map((l) => [l.key, l.cyPerLf]);
          // The kept figures (4 places each) add to the excavation within their rounding.
          out.sectionCheck = Math.abs(r4c(ss.sections[0].layers.reduce((a, l) => a + l.cyPerLf, 0) + ss.sections[0].surfaceCyPerLf + ss.sections[0].pipeCyPerLf + ss.sections[0].bellCyPerLf - ss.sections[0].excavationCyPerLf)) <= 5e-4;
        } else {
          // Today's path: no layered input went to the engine, and no line carries a note.
          out.todayPath = !("layered" in base) && made.every((l) => l.note === undefined);
        }
        return out;
      }
      // D-1280 (D-1278 plan §3.2): the default preset by type, pipe and state, with the founder's answers 1 and 2; the
      // presets' count, each with a source and a grade; an absent stack is legacy; an edited auto stack's title.
      if (c.kind === "section-defaults") {
        const settings = utr.utilitySettings(null);
        const ids = c.picks.map(([type, key, state, s]) => {
          const d = spr.defaultPreset(type, key, state, { ...settings, ...s });
          return `${d.id}${d.tac217 ? "+tac" : ""}`;
        });
        const all = Object.values(spr.PRESETS);
        const absent = lyr.resolveStack(lyr.readLayers({}), { type: "sanitary", catalogKey: SDR35, projectState: null, settings });
        const edited = lyr.resolveStack(lyr.readLayers({ layers: { v: 1, preset: "auto", edits: { bedding: { thickness: { kind: "fixed", in: 6 } } } } }), { type: "water", catalogKey: "pvc_c900_dr18:8", projectState: null, settings });
        return {
          ids: ids.join(" "),
          presets: all.length,
          sourced: all.filter((p) => p.source && p.grade).length,
          legacyAbsent: `${absent.preset} ${absent.legacy}`,
          autoTitle: edited.title,
        };
      }
      if (c.kind === "embedment") {
        const d = um.embedmentDefault(c.type, c.catalogKey, c.settings ?? {});
        return { bedding: d?.bedding ? um.ZONE_CHOICES[d.bedding].name : "project's", zone: d?.zone ? um.ZONE_CHOICES[d.zone].name : "project's" };
      }
      // D-1275: the depth rule and the cover over the crown, a 100 ft run at a flat G = 100 through the profile builder
      // and the engine; the trench at mid-run read from the piece the quantities worked.
      if (c.kind === "depth-rule") {
        const p = cat.resolvePipe(c.pipe);
        const G = 100;
        const bed = c.beddingIn ?? 6;
        const vertical = c.cover != null ? { mode: "cover", coverFt: c.cover } : { mode: "inverts", start: c.invertDepth != null ? G - c.invertDepth : G - c.trench + (p.od - p.id) / 24 + bed / 12, end: c.invertDepth != null ? G - c.invertDepth : G - c.trench + (p.od - p.id) / 24 + bed / 12 };
        const prof = bp.runProfile({ path: [[0, 0], [100, 0]], eg: null, fg: null, features: [], startSurface: "proposed", ends: [G, G], vertical, odIn: p.od, idIn: p.id, bottoms: [], water: null, bores: [] });
        const r = q.runQuantities({
          knots: prof.knots,
          layers: [{ layerId: null, name: "Clay", group: "clay", uscs: "CH", osha: "B", unsuitable: false, reuseBackfill: true, alwaysExported: false, shrink: 1.1 }],
          noBores: false,
          pipe: { odIn: p.od, idIn: p.id, pipes: 1, gapIn: 0 },
          section: { sideClearanceIn: c.pressure ? 6 : 12, minWidthIn: c.pressure ? 18 : 24, beddingIn: bed, zoneAboveCrownIn: 12 },
          bucket: "auto",
          box: null,
          specMaxIn: null,
          protection: "auto",
          limitedWidth: false,
          rule: null,
          depthRangesFt: utr.DEFAULT_UTILITY_SETTINGS.depthRangesFt,
          materials: { bedding: "imported", zone: "imported", backfill: "native" },
          restoration: null,
        });
        const r4 = (v) => Math.round(v * 1e4) / 1e4;
        const least = cv.leastCover(prof.knots, p.od, p.id);
        return { trenchFt: r4(q.trenchAt(r.shape[0], 50).h), widthFt: r4(r.widthFt), coverFt: least ? r4(least.ft) : null, flags: cv.coverFlags(c.type, prof.knots, p.od, p.id, c.company ?? null, c.mins ?? null) };
      }
      // D-1106: a pressure main's own section and its default cover when no depth is typed.
      if (c.kind === "pressure-section") {
        const sec = utr.sectionFor(c.type, { sideClearanceIn: 12, minWidthIn: 24, ...(c.settings ?? {}) });
        return { section: [sec.sideClearanceIn, sec.minWidthIn], cover: utr.defaultCoverFt(c.type, c.settings ?? {}), vertical: rd.defaultRun(c.type).vertical };
      }
      // D-1260 follow-up (night run part 4): a run's tees and bends read by its base, as Calculate's two tests
      // (`buysFittings`): tees among the fitted runs; a bend between structures flagged on any other run.
      if (c.kind === "fitted") {
        const fitted = fitg.buysFittings(c.type);
        const bends = fitg.pathBends(c.path ?? [], c.marks ?? []);
        const tees = fitg.pressureTees((c.runs ?? []).filter((r) => fitg.buysFittings(r.type)), c.marks ?? []);
        return {
          base: ty.baseOf(c.type),
          fitted,
          bends: bends.map((b) => `${b.angle}x${b.count}`).join(" "),
          flagged: bends.length > 0 && !fitted,
          tees: [...tees].map(([id, n]) => `${id}x${n}`).join(" "),
        };
      }
      // D-1260 (F44): a type's defaults, then its run through the lines and their materials as Calculate hands them on
      // (base for the region, the run's own add-ons, connection, production, install and encasement).
      // D-1267: Schedule 80 on every pressure type, PP sanitary on the sanitary service; the restraint's MH a set.
      if (c.kind === "offers") {
        const entry = cat.CATALOG.find((e) => e.key === c.entry);
        return { offered: Boolean(entry && ty.typeOffersEntry(c.type, entry)) };
      }
      // D-1269: the spacer rule on its own.
      if (c.kind === "spacers") return { counts: c.lfs.map((lf) => `${lf}:${xr.spacerCount(lf)}`).join(" ") };
      // D-1269: a run with a crossing, worked as Calculate works it: a level 100 ft-ground profile at the run's cover in
      // Type B clay with no bores, its trench through the real engine, the crossing's stretch blended in, its lines and
      // their materials as the estimate prices them (each material's sold quantity on its line's QTY).
      if (c.kind === "trenchless") {
        const def = rd.defaultRun(c.type);
        const run = { ...def, ...(c.run ?? {}), section: { ...(def.section ?? {}), ...(c.section ?? {}) } };
        const pipe = cat.resolvePipe(run.catalog_key);
        const n = Math.max(1, Math.round(run.pipes));
        const o = ty.runOptions(c.type, run.section, pipe.od);
        const L = c.lf;
        const invert = 100 - (c.coverFt ?? 4) - pipe.od / 12 + (pipe.od - pipe.id) / 24;
        const knot = (s) => ({ s, G: 100, invert, bottoms: [-1e6], water: null, caving: false, caveInFt: null });
        const layers = [{ layerId: null, ...CLAY }];
        const zoneSource = c.zoneNative ? "native" : "imported";
        const input = (odIn, idIn) => ({
          knots: [knot(0), knot(L)],
          layers,
          noBores: false,
          pipe: { odIn, idIn, pipes: n, gapIn: run.pipe_gap_in ?? 0 },
          section: { sideClearanceIn: 12, minWidthIn: 24, beddingIn: 6, zoneAboveCrownIn: 12 },
          bucket: "auto",
          box: tr.boxFor(tr.pipeWidthFt(odIn, n, run.pipe_gap_in ?? 0, 12, 24), [BOX], { boxRef: "b6", boxOutsideFt: null }),
          specMaxIn: null,
          protection: "box",
          limitedWidth: false,
          rule: null,
          depthRangesFt: [0, 6, 8, 10, 12, 14, 16],
          materials: { bedding: "imported", zone: zoneSource, backfill: "native" },
          materialNames: { bedding: "#57 stone", zone: c.zoneNative ? "Native" : "Sand", backfill: "Native" },
          segments: [],
          restoration: null,
        });
        const plain = q.runQuantities(input(pipe.od, pipe.id));
        const cross = xr.resolveCrossing(c.type, run.section, L, { catalogKey: run.catalog_key, odIn: pipe.od, idIn: pipe.id, pipes: n });
        let qq = plain;
        // D-1319 (Q7): a bored or drilled length is worked at its own stations (its open parts on their own knots).
        const at = cross && !cross.dug && !cross.whole ? xr.boredStretches(cross)[0] : null;
        if (at) qq = xr.withOpenParts(plain, sx.openParts(input(pipe.od, pipe.id), at[0], at[1], null, null));
        else if (cross) {
          let v;
          if (!cross.dug) v = xr.noTrench(plain);
          else if (cross.kind === "cased_open") {
            // The carrier centred in its casing: the casing's invert its ID / 2 below the carrier's centre.
            const lower = (pipe.id - cross.casing.idIn) / 24;
            const vi = input(cross.casing.odIn, cross.casing.idIn);
            v = q.runQuantities({ ...vi, knots: vi.knots.map((k) => ({ ...k, invert: k.invert + lower })) });
          }
          else if (cross.kind === "concrete") v = xr.displaceZones(plain, layers, { zoneCF: (Math.max(0, cross.enc.widthIn * cross.enc.heightIn - n * ((Math.PI * pipe.od ** 2) / 4)) / 144 / 27) * 27 * L });
          else v = xr.displaceZones(plain, layers, { all: true });
          qq = xr.blendQuantities(plain, v, cross.f);
        }
        const jointFt = um.restraintJointFt(run.catalog_key);
        const inCasing = cross ? (cross.restrain ? cross.lf : 0) : 0;
        const made = ln.utilityLines([
          {
            type: ty.baseOf(c.type),
            kind: c.type,
            id: "run-0001-crossing",
            pipeLabel: c.label,
            pipeKey: run.catalog_key,
            pipes: n,
            q: qq,
            swell: [1.2],
            materials: { bedding: { name: "#57 stone", source: "imported" }, zone: { name: c.zoneNative ? "Native" : "Sand", source: zoneSource }, backfill: { name: "Native", source: "native" } },
            restoration: null,
            install: o.install,
            short: o.production === "short",
            pipeOptions: { addons: o.addons, buyPipe: o.install !== "none", encasementCy: null, crossing: ty.typeDef(c.type).group === "crossing" },
            connection: null,
            restrained: um.restrainedJoints(run.catalog_key, 100, Math.max(0, (L * o.restrainedPct) / 100 - inCasing), n),
            ...(cross
              ? {
                  crossing: {
                    kind: cross.kind,
                    f: cross.f,
                    tag: cross.tag,
                    words: cross.words,
                    materials: xr.crossingMaterials(cross, { odIn: pipe.od, nominalIn: run.nominal_in, pipes: n, zoneCyPerLf: (plain.beddingCF + plain.zoneCF) / n / L / 27 }),
                    restrainedSets: xr.casedRestraintSets(inCasing, jointFt, n),
                    crew: cross.kind !== "hdd" && cross.kind !== "sleeve",
                    casingBy: cross.casingBy,
                  },
                }
              : {}),
          },
        ]);
        const pipeLines = made.filter((l) => l.role === "utility_pipe");
        const cased = pipeLines.find((l) => l.crossing);
        const open = pipeLines.filter((l) => !l.crossing);
        const sold = (line) => {
          const out = {};
          for (const m of um.lineMaterials(line, () => null) ?? []) {
            const v = ecm.evalQtyFormula(m.qty, { parent: 0, qty: line.quantity }).value;
            const s = m.roundScope === "bid" && m.roundTo ? um.orderByBid([{ id: "x", bid: "Base Bid", matKey: m.matKey, lf: v, wastePct: m.wastePct, jointFt: m.roundTo }])[0].soldLF : ecost.pricedMaterial({ kind: "material", mode: "unit", qty: v, total: v, unitPrice: 1, wastagePct: m.wastePct, roundTo: m.roundTo }, 0).qty;
            out[m.key] = Math.round(s * 10000) / 10000;
            if (m.kind) out[`${m.key}:kind`] = m.kind;
          }
          return out;
        };
        const casedSold = cased ? sold(cased) : {};
        const out = {
          kind: cross?.kind ?? "none",
          lf: cross ? r2(cross.lf) : 0,
          casing: cross?.casing?.text ?? null,
          casingKey: cross?.casing?.catalogKey ?? null,
          bellIn: cross?.casing?.bellIn != null ? r2(cross.casing.bellIn) : null,
          casingIdIn: cross?.casing ? r2(cross.casing.idIn) : null,
          flags: (cross?.flags ?? []).join(" | "),
          casedLf: cased ? r2(cased.quantity) : 0,
          casedCrew: cased ? (cased.crew ?? "none") : null,
          openLf: r2(open.reduce((t, l) => t + l.quantity, 0)),
          casedKeys: Object.keys(casedSold).filter((k) => !k.endsWith(":kind")).join(" "),
          trenchLfBefore: r2(plain.protectionLF.reduce((t, p) => t + p.lf, 0)),
          trenchLf: r2(qq.protectionLF.reduce((t, p) => t + p.lf, 0)),
          excavationRatio: Math.round((qq.excavationCF / plain.excavationCF) * 1e6) / 1e6,
          beddingCY: r2(qq.beddingCF / 27),
          zoneCY: r2(qq.zoneCF / 27),
          spoilsBeforeCY: r2(plain.spoils.suitableCF / 27),
          spoilsCY: r2(qq.spoils.suitableCF / 27),
          restraintCased: cased?.restrainedJoints ?? 0,
          restraintOpen: open.reduce((t, l) => t + (l.restrainedJoints ?? 0), 0),
          // The spoils to the balance against the run with no crossing; a stretch's own change over the zone it took.
          spoilsRatio: plain.spoils.suitableCF > 0 ? Math.round((qq.spoils.suitableCF / plain.spoils.suitableCF) * 1e6) / 1e6 : null,
          spoilsDeltaOverZone: plain.zoneCF > 0 ? Math.round(((qq.spoils.suitableCF - plain.spoils.suitableCF) / plain.zoneCF) * 1e6) / 1e6 : null,
          wider: qq.excavationCF > plain.excavationCF + 1e-9,
          // CLSM bought over its stretch: the bedding and zone it fills (CY), 5 % waste.
          clsmCheck: casedSold["clsm:encasement"] != null ? Math.round((casedSold["clsm:encasement"] / (((plain.beddingCF + plain.zoneCF) / 27) * cross.f * 1.05)) * 1e4) / 1e4 : null,
        };
        for (const [k, v] of Object.entries(casedSold)) out[`cased:${k}`] = v;
        if (c.pit) {
          // Its pit at the run's own invert (level): dug to the casing's outside bottom + 1.5 ft below it.
          const bottom = xr.casingBottom(invert, pipe.id, cross.casing, cross.kind === "sleeve") - xr.PIT_BELOW_CASING_FT;
          const size = xr.PIT_SIZE[c.pit.type];
          const dig = xr.pitDig(size.lengthFt, size.widthFt, 100 - bottom, [{ z0: -1e6, z1: 1e6 }]);
          // D-1319 (Q6): its crossing's one PE-design line goes with it when it is the crossing's first self-performed pit
          // past 20 ft (`pePitsOf`, as Calculate marks it).
          const peDesign = xr.pePitsOf([{ key: "run", depthFt: dig.h, bySub: Boolean(c.pit.bySub) }]).has(0);
          const parts = xr.pitLineParts({ pit: c.pit.type, casingIn: cross.casing.sizeIn, dig, layers: [{ name: "Clay", rock: false, unsuitable: false, swell: 1.2 }], pumpDays: c.pit.pumpDays ?? xr.pumpDaysFor(cross.lf), backfill: c.pit.backfill ?? "native", bySub: Boolean(c.pit.bySub), swell: 1.2, peDesign });
          Object.assign(out, {
            pitDepthFt: Math.round(dig.h * 1e4) / 1e4,
            pitShoring: dig.shoring,
            pitExcavationBCY: r2(dig.excavationCF / 27),
            pitPadCCY: r2(dig.padCF / 27),
            pitBackfillCCY: r2(dig.backfillCF / 27),
            pitLines: parts.map((l) => `${l.variant}=${r2(l.quantity)}`).join(" "),
            pitBuys: parts.flatMap((l) => l.materials.map((m) => m.key)).join(" "),
            pitBySubNames: parts.every((l) => l.name.endsWith("(by the bore sub)")),
          });
        }
        return out;
      }
      // D-1276 (D-1272 10): tracer and tape rounded once over the project, each line its share of the whole rolls.
      if (c.kind === "project-rolls") {
        const rows = c.lines.flatMap((l, i) => l.materials.map((m) => ({ uuid: `${m.key}-${i}`, takeoff_item_id: `line-${i}`, kind: "material", mat_key: m.key, auto_key: m.key, qty_formula: m.qty, unit: "ROLL", wastage_pct: 0, round_to: 1, round_scope: "project", pct_of: null, unit_price: 1 })));
        const done = bo.withBidOrder(rows, (id) => c.lines[Number(id.split("-")[1])].qty, () => "Base Bid");
        const out = {};
        for (const key of new Set(rows.map((r) => r.mat_key))) {
          const mine = done.filter((r) => r.mat_key === key);
          const shares = mine.map((r) => Math.round(Number(r.qty_formula) * 1e4) / 1e4);
          out[key] = `${shares.join(" + ")} = ${Math.round(shares.reduce((t, v) => t + v, 0) * 1e4) / 1e4}`;
          out[`${key}:note`] = mine[0]?.bid_order ? bo.orderNote(mine[0].bid_order) : null;
        }
        return out;
      }
      // D-1279 (the late pass): geotextile in whole rolls once per project, shared across lines, as tracer and tape: the
      // engine's own fabric lines (waterMaterials' trench-bottom geotextile, siteMaterials' site fabric) with their own
      // round scope, through Estimating's withBidOrder. Geogrid keeps its rolls a line.
      if (c.kind === "geotextile-rolls") {
        const own = c.lines.map((l) =>
          l.site
            ? um.siteMaterials({ role: "geosynthetics", unit: "SY", variant: l.site, name: l.site, matKey: `${l.site}:site` })[0]
            : um.waterMaterials({ foundationCCY: 0, geotextileSY: l.sy }, null).find((m) => m.key === "geotextile:trench"),
        );
        const rows = own.map((m, i) => ({ uuid: `row${i}`, takeoff_item_id: `line${i}`, kind: "material", mat_key: m.matKey, auto_key: m.key, qty_formula: m.qty, unit: m.unit, wastage_pct: m.wastePct, round_to: m.roundTo, round_scope: m.roundScope, pct_of: null, unit_price: 1 }));
        const done = bo.withBidOrder(rows, (id) => c.lines[Number(id.slice(4))].qty ?? 0, () => "Base Bid");
        const out = {};
        for (const key of new Set(rows.map((r) => r.mat_key))) {
          const mine = done.filter((r) => r.mat_key === key);
          out[`${key}:scope`] = mine[0].round_scope;
          // A project roll's share as Estimating holds it; a line's rolls as pricedMaterial rounds them.
          const shares = mine.map((r) => (r.bid_order ? Math.round(Number(r.qty_formula) * 1e4) / 1e4 : ecost.pricedMaterial({ kind: "material", mode: "unit", qty: ecm.evalQtyFormula(r.qty_formula, { parent: 0, qty: c.lines[Number(r.takeoff_item_id.slice(4))].qty ?? 0 }).value, total: 0, unitPrice: 1, wastagePct: 0, roundTo: r.round_to }, 0).qty));
          out[key] = `${shares.join(" + ")} = ${Math.round(shares.reduce((t, v) => t + v, 0) * 1e4) / 1e4}`;
        }
        return out;
      }
      // D-1276 (D-1272 4, D-1277 5): what a new crossing stores, and a run stored before keeping its own.
      if (c.kind === "crossing-defaults") {
        const pit = rd.defaultStructure("bore_pit", "water");
        const sleeve = rd.defaultRun("casing");
        const oldRun = xr.resolveCrossing("water", { crossing: { kind: "jack_bore" } }, 80, { catalogKey: "pvc_c900_dr18:8", odIn: 9.05, idIn: 8.15, pipes: 1 });
        return {
          pitBySub: pit.spec.bySub,
          newJackBore: xr.withNewDefaults({}, { kind: "jack_bore" }).casing_by,
          keptOwner: xr.withNewDefaults({ casing_by: "owner" }, { kind: "jack_bore" }).casing_by,
          storedBefore: oldRun.casingBy,
          sleeveCasingBy: sleeve.section.crossing?.casing_by ?? null,
          pitsText: xr.PITS_BY_SUB_TEXT,
          bellGrade: xr.BELL_GRADE,
        };
      }
      // D-1279 (Q4, Q8, Q10, Q11): the bore line's words, who a new pit is by, the stiffeners a service, a share's decimals.
      if (c.kind === "answers-1279") {
        const run = xr.resolveCrossing("water", { crossing: { kind: "jack_bore", casing_by: "sub" } }, 80, { catalogKey: "pvc_c900_dr18:8", odIn: 9.05, idIn: 8.15, pipes: 1 });
        const bore = xr.crossingMaterials(run, { odIn: 9.05, nominalIn: 8, pipes: 1 }).find((m) => m.key.startsWith("bore:"));
        return {
          boreName: bore?.name ?? null,
          pitStandalone: rd.defaultStructure("bore_pit", "water").spec.bySub,
          pitMadeWithBore: xr.NEW_PITS_BY_SUB,
          bored: ["jack_bore", "hdd", "cased_open", "concrete", "none"].map((k) => `${k}:${xr.boredRun("water", { crossing: { kind: k } })}`).concat(`casing:${xr.boredRun("casing", null)}`, `legacy:${xr.boredRun("water", { install: "bore" })}`).join(" "),
          stiffeners: um.CTS_STIFFENERS,
          shares: [0.3245, 2, 1.9999, 12.5].map((v) => cdisp.shareQtyText(v)).join(" "),
        };
      }
      if (c.kind === "restraint-mh") return { mh: c.sizes.map((n) => `${n}:${um.restraintMh(n)}`).join(" "), jointFt: c.keys.map((k) => `${k}:${um.restraintJointFt(k)}`).join(" ") };
      if (c.kind === "type-lines") {
        const def = rd.defaultRun(c.type);
        // `legacy`: a run stored before F44, its section without D-1260's add-ons.
        const run = { ...def, ...(c.run ?? {}), section: c.legacy ? { ...(c.section ?? {}) } : { ...(def.section ?? {}), ...(c.section ?? {}) } };
        const pipe = cat.resolvePipe(run.catalog_key);
        const o = ty.runOptions(c.type, run.section, pipe.od);
        const n = Math.max(1, Math.round(run.pipes));
        const encCy = o.encasement ? ty.encasementCyPerLf(o.encasement.widthIn, o.encasement.heightIn, n, pipe.od) : 0;
        const qq = { pipeLF: [{ range: "0–6 ft", lf: c.lf * n, depthFt: 4, maxDepthFt: 4 }], byLayer: [{ name: "Clay", cf: 100, rock: false, unsuitable: false }], byMaterial: [], beddingCF: 10, zoneCF: 20, backfillCF: 70, protectionLF: [], dewateringLF: 0, rockLF: 0, restorationSF: 0, widthFt: 2 };
        const made = ln.utilityLines([
          {
            type: ty.baseOf(c.type),
            // D-1267: the run's own type, its pipe line's scope.
            kind: c.type,
            pipeLabel: c.label,
            pipeKey: run.catalog_key,
            pipes: n,
            q: qq,
            swell: [1.2],
            materials: { bedding: { name: "#57 stone", source: "imported" }, zone: { name: "Sand", source: "imported" }, backfill: { name: "Native", source: "native" } },
            restoration: null,
            services: c.services ?? [],
            bends: c.bends ?? [],
            tees: c.tees ?? 0,
            // D-1296 (Q6 d): a fire run's free (building) ends.
            freeEnds: c.freeEnds ?? 0,
            short: o.production === "short",
            install: o.install,
            encasement: o.encasement,
            pipeOptions: { addons: o.addons, buyPipe: o.install !== "none", encasementCy: encCy > 0 ? encCy / n : null, crossing: ty.typeDef(c.type).group === "crossing" },
            connection: o.connection ? { kind: o.connection, sizeIn: run.nominal_in } : null,
            // D-1261: restrained joints, as Calculate hands them on (the run's LF a pipe).
            restrained: um.restrainedJoints(run.catalog_key, o.restrainedPct, c.lf, n),
          },
        ]);
        const pl = made.find((l) => l.role === "utility_pipe");
        const list = (pl && um.lineMaterials(pl, () => null)) ?? [];
        const out = {
          group: ty.typeDef(c.type).group,
          base: ty.baseOf(c.type),
          pipe: run.catalog_key,
          vertical: run.vertical,
          cover: run.cover_ft,
          addons: (o.addons ?? []).join(" "),
          connection: o.connection,
          production: o.production,
          install: o.install,
          roles: made.map((l) => l.role).join(" "),
          variant: pl?.variant ?? null,
          name: pl?.name ?? null,
          lf: pl?.quantity ?? null,
          keys: list.map((m) => m.key).join(" "),
          encCyPerLf: encCy,
          restrainedPct: o.restrainedPct,
          restrainedJoints: pl?.restrainedJoints ?? 0,
          workScope: pl?.workScope ?? null,
          utility: pl?.utility ?? null,
        };
        for (const m of list) Object.assign(out, { [`${m.key}:qty`]: m.qty, [`${m.key}:unit`]: m.unit, [`${m.key}:name`]: m.name });
        // D-1267: the estimate line, each material's sold quantity as Estimating prices it, on the line's QTY.
        const QTY = pl?.quantity ?? 0;
        for (const m of list) {
          const v = ecm.evalQtyFormula(m.qty, { parent: 0, qty: QTY }).value;
          const sold =
            m.roundScope === "bid" && m.roundTo
              ? um.orderByBid([{ id: "x", bid: "Base Bid", matKey: m.matKey, lf: v, wastePct: m.wastePct, jointFt: m.roundTo }])[0].soldLF
              : ecost.pricedMaterial({ kind: "material", mode: "unit", qty: v, total: v, unitPrice: 1, wastagePct: m.wastePct, roundTo: m.roundTo }, 0).qty;
          out[`${m.key}:sold`] = Math.round(sold * 10000) / 10000;
          if (m.pct != null) out[`${m.key}:pct`] = m.pct;
        }
        return out;
      }
      if (c.kind === "newrun") {
        // D-628: a run drawn from existing grade, then a new run from the box: its "Trench from"
        // is the project's, proposed subgrade; type, pipe and size come from the last run.
        const last = { ...rd.defaultRun(c.type), catalog_key: c.catalogKey, nominal_in: c.nominalIn, cover_ft: c.coverFt, start_surface: "existing" };
        const next = rd.newRunFrom(last);
        const ground = { existing: c.groundFt.existing, proposed: c.groundFt.proposed };
        return {
          lastFrom: last.start_surface,
          newFrom: next.start_surface,
          newGroundFt: ground[next.start_surface],
          newTrenchBottomFt: r2(ground[next.start_surface] - next.cover_ft - cat.resolvePipe(next.catalog_key).od / 12 - c.beddingIn / 12),
          carried: [next.utility_type, next.catalog_key, next.nominal_in].join(" "),
        };
      }
      if (c.kind === "continue") {
        const p = cat.resolvePipe(SDR35);
        const drop = (p.od - p.id) / 2 / 12;
        const G = 100;
        const inv = (depth) => G - depth + drop + 0.5;
        const halfSum = (p.od + p.id) / 24;
        const fields = {
          vertical: c.mode,
          start_invert_ft: c.mode === "cover" ? null : inv(c.depth[0]),
          end_invert_ft: c.mode === "inverts" ? inv(c.depth[1]) : null,
          slope_pct: c.mode === "slope" ? ((inv(c.depth[0]) - inv(c.depth[1])) / 100) * 100 : null,
          start_structure_uuid: null,
          end_structure_uuid: null,
          notes: [],
        };
        const frame = { fx: 1000, fy: 1000 };
        const vertices = [[0.1, 0.5], [0.2, 0.5]];
        const drawn = c.end === "end" ? [{ x: 0.2, y: 0.5 }, { x: 0.25, y: 0.5 }] : [{ x: 0.1, y: 0.5 }, { x: 0.05, y: 0.5 }];
        const done = cr.continueRun({ fields, vertices, arcs: [], drawn, drawnArcs: [], end: c.end, frame, lengthFt: 100, endOn: c.endOn ?? null });
        let L = 0;
        for (let i = 1; i < done.vertices.length; i += 1) L += Math.hypot((done.vertices[i][0] - done.vertices[i - 1][0]) * frame.fx, (done.vertices[i][1] - done.vertices[i - 1][1]) * frame.fy);
        const f = done.fields;
        const ends = c.mode === "inverts" ? [f.start_invert_ft, f.end_invert_ft] : c.mode === "slope" ? [f.start_invert_ft, f.start_invert_ft - (f.slope_pct / 100) * L] : [G - c.cover - halfSum, G - c.cover - halfSum];
        const knot = (i) => ({ s: i === 0 ? 0 : L, G, invert: ends[i], bottoms: [-1e6], water: null, caving: false, caveInFt: null });
        const P = tr.pipeWidthFt(p.od, 1, 0, 12, 24);
        const r = q.runQuantities({
          knots: [knot(0), knot(1)],
          layers: [{ layerId: null, ...CLAY }],
          noBores: false,
          pipe: { odIn: p.od, idIn: p.id, pipes: 1, gapIn: 0 },
          section: { sideClearanceIn: 12, minWidthIn: 24, beddingIn: 6, zoneAboveCrownIn: 12 },
          bucket: "auto",
          box: tr.boxFor(P, [BOX], { boxRef: "b6", boxOutsideFt: null }),
          specMaxIn: null,
          protection: "box",
          limitedWidth: false,
          rule: null,
          depthRangesFt: [0, 6, 8, 10, 12, 14, 16],
          materials: { bedding: "imported", zone: "imported", backfill: "native" },
          materialNames: { bedding: "#57 stone", zone: "Sand", backfill: "Native" },
          segments: [],
          restoration: null,
        });
        return {
          lengthFt: r2(L),
          addedFt: r2(done.addedFt),
          depthsFt: ends.map((e) => r2(G - (e - drop - 0.5))),
          excavationCY: r2(r.excavationCF / 27),
          notes: done.fields.notes.map((n) => n.kind),
          corners: done.vertices.map(([x]) => r2(x * 1000)),
        };
      }
      if (c.kind === "catalog") {
        const p = cat.resolvePipe(c.pick, c.typed ?? {});
        if (!p) return { resolved: false };
        const pick = c.pick ? cat.catalogPick(c.pick) : null;
        const out = { resolved: true, od: p.od, id: p.id, wall: p.wall, flags: p.flags };
        if (pick) {
          Object.assign(out, { odMark: pick.size.odMark, wallMark: pick.size.wallMark, pickable: cat.pickable(pick.size), unverified: cat.unverified(pick.size) });
          if (pick.size.bellOd !== undefined) out.bellOd = pick.size.bellOd;
          out.pipeWidthIn = tr.pipeWidthFt(p.od, 1, 0, 12, 24) * 12;
          if (pick.entry.key === "rcp_c76_wall_c") {
            const printed = pick.entry.sizes.filter((z) => z.nominalIn >= 24);
            out.rulePrintedWallC = printed.every((z) => Math.abs(cat.acpaWall(z.nominalIn, "C") - z.wall) < 1e-9) && printed.length === 15 ? "all agree" : "disagree";
          }
        }
        if (c.alternate) {
          const a = cat.catalogPick(c.alternate);
          Object.assign(out, { alternateOd: a.size.od, alternateWall: a.size.wall, alternateOf: a.entry.alternateOf });
        }
        return out;
      }
      if (c.kind === "pit") {
        const Eb = c.floor - c.slab - c.stone;
        const p = sx.pitQuantities({
          shape: c.shape, G: c.G, rim: c.rim, floor: c.floor, baseSlabFt: c.slab, baseStoneFt: c.stone, overdigFt: c.overdig, lowestInvert: c.lowestInvert,
          soil: { bands: c.layers.map((l) => ({ layerId: null, name: l.name, group: l.group, uscs: l.uscs, osha: l.osha, z0: -1e6, z1: c.G - Eb })), waterZ: c.waterElev != null ? c.waterElev - Eb : null, caving: false, caveInFt: null, noBores: false },
          rule: null, protection: "auto", depthRangesFt: [0, 6, 8, 10, 12, 14, 16],
        });
        return { excavationCY: r2(p.excavationCF / 27), stoneCY: r2(p.stoneCF / 27), structureCF: r2(p.structureCF), backfillCY: r2(p.backfillCF / 27), vf: p.vf, vfRange: p.vfRange, method: p.method, dewatering: p.dewatering };
      }
      if (c.kind === "crossing") return { crossings: bp.crossings(c.path, c.a, c.b).map((x) => [r2(x.along), r2(x.atRun)]) };
      // Block 4 (D-585): over-excavation on prisms given in feet (a scale of 1 ft per page unit).
      if (c.kind === "overex") {
        const scale = { feetPerNorm: 1, widthPt: 1, heightPt: 1 };
        const prisms = c.prisms.map((p) => ({ a: { x: p.pts[0][0], y: p.pts[0][1] }, b: { x: p.pts[1][0], y: p.pts[1][1] }, c: { x: p.pts[2][0], y: p.pts[2][1] }, egA: p.eg[0], egB: p.eg[1], egC: p.eg[2], fgA: p.fg[0], fgB: p.fg[1], fgC: p.fg[2], dzA: p.dz[0], dzB: p.dz[1], dzC: p.dz[2], regionId: p.region ?? null, areaSF: 0, volumeCF: 0, parentTriangleIndex: 0, origin: "tin" }));
        const s = ox.overexSurfaces(prisms, scale, new Map(Object.entries(c.depths ?? {})), c.bottoms ?? [], c.layers ?? 1);
        const dMax = ox.overexDMax(s, c.outline, c.bottom);
        const extendFt = (c.extendFt ?? 0) + (c.slopeH ?? 0) * (dMax ?? 0);
        // The extent: the outline offset as the feature's is (mitre, true feet), or as given.
        const extent = c.extent ?? sf.offsetNormRingFt(c.outline[0].map(([x, y]) => ({ x, y })), extendFt, scale);
        const v = ox.overexVolume(s, extent, c.bottom, c.stack ?? [null]);
        return { totalCY: r2(v.totalCF / 27), byLayerCY: v.byLayerCF.map((x) => r2(x / 27)), stackCY: v.stackCF.map((x) => r2(x / 27)), dMax: dMax == null ? null : r2(dMax), extendFt: r2(extendFt), uncoveredSF: r2(v.uncoveredSF) };
      }
      // Block 5A (D-588): the site balance with layers and utilities, against today's.
      if (c.kind === "balance") {
        const before = bal.soilBalance(c.before);
        const after = bal.siteBalance(c.after);
        return { beforeBank: before.exportBank == null ? null : r2(before.exportBank), beforeLoose: before.exportLoose == null ? null : r2(before.exportLoose), afterBank: after.exportBank == null ? null : r2(after.exportBank), afterLoose: after.exportLoose == null ? null : r2(after.exportLoose), importBank: after.importBank == null ? null : r2(after.importBank), always: after.always.map((a) => [a.name, r2(a.bank), r2(a.loose)]) };
      }
      // D-595, D-596: native backfill against the dig, by layer.
      if (c.kind === "native") {
        const layers = c.layers.map((l) => ({ layerId: l.name, name: l.name, group: "clay", uscs: null, osha: "C", unsuitable: false, reuseBackfill: l.reuseBackfill, alwaysExported: Boolean(l.alwaysExported), shrink: l.shrink, swell: l.swell }));
        const n = q.nativeSplit(layers, c.byLayerCY.map((x) => x * 27), c.nativeCCY * 27);
        return { needBCY: r2(n.needBankCF / 27), reusedBCY: r2(n.reusedBankCF / 27), shortCCY: r2(n.shortCF / 27), spoils: n.spoilsByLayer.map((l) => [l.name, r2(l.cf / 27), l.shrink, l.swell]), rockBCY: r2(n.rockCF / 27) };
      }
      if (c.kind === "oxspoil") {
        const o = lines.overexSpoil({ volumeCF: c.volumeCY * 27, overex: { byLayer: c.byLayer, stack: c.stack } }, c.shrink);
        return { reusedBCY: r2(o.nativeCF / 27), spoilBCY: r2(o.spoilCF / 27), badBCY: r2(o.badCF / 27), shortBCY: r2(o.shortBankCF / 27) };
      }
      // D-594: the one balance the report's Summary, Balance and Truckloads read, against the lines.
      if (c.kind === "final") {
        const i = { units: "CY", regions: c.regions, assumptions: c.assumptions, site: { layers: c.layers, spoilsByLayer: c.spoilsByLayer, nativeShort: c.nativeShort } };
        const f = lines.finalBalance(i);
        const all = lines.earthworkLines(i);
        const imp = all.find((l) => l.role === "soil_import");
        const rock = all.filter((l) => l.role === "soil_export" && /^Rock Export/.test(l.name)).reduce((t, l) => t + l.quantity, 0);
        const rockLoose = f.always.filter((a) => a.kind === "rock").reduce((t, a) => t + a.loose, 0);
        const finals = f.steps.filter((x) => x.final).map((x) => r2(x.value));
        const loads = [f.importLoose ?? 0, rockLoose].map((v) => Math.ceil(v / c.truck - 1e-9));
        const agree = Math.abs((imp?.quantity ?? 0) - (f.importLoose ?? 0)) < 1e-9 && Math.abs(rock - rockLoose) < 1e-9 && Math.abs((f.importBank ?? 0) + f.net) < 1e-9;
        return { net: r2(f.net), importBank: f.importBank == null ? null : r2(f.importBank), importLoose: f.importLoose == null ? null : r2(f.importLoose), exportBank: f.exportBank == null ? null : r2(f.exportBank), rockLoose: r2(rockLoose), lastSteps: finals, lineImport: imp ? r2(imp.quantity) : null, lineRock: r2(rock), loads, agree };
      }
      if (c.kind === "treatment") return { tons: c.agents.map((a) => r2(stab.stabilizerTons(c.areaSF, c.depthFt, c.dryPcf, a))), sy: r2(c.areaSF / 9), geoSY: (c.overlaps ?? []).map((o) => r2(ox.geosyntheticSY(c.areaSF, o))) };
      // Block 3D: a pipe and a manhole placed in the 3D view's frame.
      // D-1301: the pipe's share of the page (and D-826's formula before, the cause), and the depth guard on a run and on a
      // stored band.
      if (c.kind === "d1301-share") {
        const r6 = (v) => Math.round(v * 1e6) / 1e6;
        const share = msz.pipeShare(c.odIn / 12, c.widthPt, c.feetPerPt);
        const before = c.feetPerPt > 0 ? c.odIn / 12 / Math.max(1e-9, (c.widthPt || 1) * c.feetPerPt) : null;
        return { share: share === null ? "none" : r6(share), before: before === null ? "none" : r6(before) };
      }
      if (c.kind === "d1301-depth") {
        // D-1303 (1): a profile of [s, G, invert] knots (two at one station: a step), else two ends.
        const knotOf = (s, G, invert) => ({ s, G, invert, bottoms: c.layers.map(() => -1e6), water: null, caving: false, caveInFt: null });
        const knots = c.profile ? c.profile.map(([s, G, invert]) => knotOf(s, G, invert)) : [0, 1].map((i) => knotOf(i === 0 ? 0 : c.length, c.ground[i], c.inverts[i]));
        const r = q.runQuantities({
          knots,
          layers: c.layers.map((l) => ({ layerId: null, ...l })),
          noBores: true,
          pipe: { odIn: c.odIn, idIn: c.idIn, pipes: 1, gapIn: 0 },
          section: { sideClearanceIn: 12, minWidthIn: 24, beddingIn: 6, zoneAboveCrownIn: 12 },
          bucket: "auto",
          box: null,
          specMaxIn: null,
          protection: c.protection ?? "auto",
          limitedWidth: false,
          rule: null,
          depthRangesFt: [0, 6, 8, 10, 12, 14, 16],
          materials: { bedding: "imported", zone: "imported", backfill: "native" },
          restoration: null,
        });
        const length = c.profile ? c.profile[c.profile.length - 1][0] : c.length;
        const path = [[0, 0], [length, 0]];
        // D-1303 (1): per stretch. `trenchless`: bored over the whole run; `bored`: bored station ranges; D-1311 (Q17):
        // `crossing`, the run's `section.crossing`, bored at its own stations (`crossings.ts:boredStretches`).
        const cross = c.crossing ? xr.resolveCrossing("sanitary", { crossing: c.crossing }, c.profile ? c.profile[c.profile.length - 1][0] : c.length, { catalogKey: null, odIn: c.odIn, idIn: c.idIn, pipes: 1 }) : null;
        const bored = c.trenchless ? [[-Infinity, Infinity]] : cross ? xr.boredStretches(cross) : (c.bored ?? []);
        const found = tp.stretchCheck(r.shape, bored);
        const at = tp.trenchStretches(r.shape, c.trenchless ? [[-Infinity, Infinity]] : []).reduce((m, s) => ({ depth: Math.max(m.depth, s.depthFt), top: Math.max(m.top, s.topFt) }), { depth: 0, top: 0 });
        const r2s = (v) => Math.round(v * 100) / 100;
        return {
          flag: found === null ? "none" : found.why.split(":")[0],
          bands: tp.bandPolygons(path, tp.openStations(r.shape, path)).length,
          over150: at.top > 150,
          over100: at.depth > 100,
          stretch: found === null ? "none" : `${found.stretch.kind} ${r2s(found.stretch.s0)}-${r2s(found.stretch.s1)}`,
          boredAt: bored.length && Number.isFinite(bored[0][0]) ? bored.map(([a, b]) => `${r2s(a)}-${r2s(b)}`).join(",") : "none",
          crossingFlags: cross ? cross.flags.join(" | ") || "none" : "none",
        };
      }
      // D-1323 (D-1321 8): a jack and bore's pits at its bored stretch's stations, the bore pit at From and the receiving
      // pit at To (`crossings.ts:pitStation`), each dug to the casing's bottom + 1.5 ft from the ground and the invert there.
      // A run of 8 in C900 DR 18 on ground at 100, its invert straight from `inverts[0]` to `inverts[1]` over `length`.
      if (c.kind === "d1323-pit-station") {
        const pipe = cat.resolvePipe("pvc_c900_dr18:8");
        const cross = xr.resolveCrossing("water", { crossing: c.crossing }, c.length, { catalogKey: "pvc_c900_dr18:8", odIn: pipe.od, idIn: pipe.id, pipes: 1 });
        const depth = (pit) => {
          const at = xr.pitStation(cross, pit);
          const invert = c.inverts[0] + ((c.inverts[1] - c.inverts[0]) * at) / c.length;
          const bottom = xr.casingBottom(invert, pipe.id, cross.casing, false) - xr.PIT_BELOW_CASING_FT;
          return { at: r2(at), h: r2(100 - bottom) };
        };
        const b = depth("bore_pit");
        const rv = depth("receiving_pit");
        return { boreAt: b.at, boreFt: b.h, receivingAt: rv.at, receivingFt: rv.h };
      }
      // D-1323 (D-1321 5): one PE-designed protective system a run covers its trench and its structures. Each run's trench
      // (its protection bands: a box past 20 ft has the line, D-1144), each structure or crossing's pits with their runs;
      // the structures that get a line of their own.
      if (c.kind === "d1323-pe-plan") {
        const withPe = new Set(c.runs.filter((r) => ln.trenchNeedsPe({ protectionLF: r.bands })).map((r) => r.id));
        return { runsWithPe: [...withPe].sort().join(",") || "none", ownLines: [...xr.structurePeOf(c.items, withPe)].join(",") || "none" };
      }
      // D-1332 (D-1328.1): the PE-design line by the run's protection and depth. Level runs of 8 in SDR-35 in Type B clay
      // (ground 100, the invert `invertFt` down at each end), the protection as chosen (a box: the 6 ft box), through the
      // engine and the lines: the PE lines' quantity (one a run), each box line's note ("cleared": sent as "", none: no
      // note), the walls, the deepest trench h and the run's "Over 20 ft" flag.
      if (c.kind === "d1332-pe-lines") {
        const pipe = cat.resolvePipe(SDR35);
        const runs = c.runs.map((rr) => {
          const L = rr.lf ?? 100;
          const knot = (s, d) => ({ s, G: 100, invert: 100 - d, bottoms: [-1e6], water: null, caving: false, caveInFt: null });
          return q.runQuantities({
            knots: [knot(0, rr.invertFt[0]), knot(L, rr.invertFt[1])],
            layers: [{ layerId: null, ...CLAY }],
            noBores: false,
            pipe: { odIn: pipe.od, idIn: pipe.id, pipes: 1, gapIn: 0 },
            section: { sideClearanceIn: 12, minWidthIn: 24, beddingIn: 6, zoneAboveCrownIn: 12 },
            bucket: "auto",
            box: rr.protection === "box" ? tr.boxFor(tr.pipeWidthFt(pipe.od, 1, 0, 12, 24), [BOX], { boxRef: "b6", boxOutsideFt: null }) : null,
            specMaxIn: null,
            protection: rr.protection,
            limitedWidth: false,
            rule: null,
            depthRangesFt: [0, 6, 8, 10, 12, 14, 16],
            materials: { bedding: "imported", zone: "imported", backfill: "native" },
            materialNames: { bedding: "#57 stone", zone: "Sand", backfill: "Native" },
            segments: [],
            restoration: null,
          });
        });
        const made = ln.utilityLines(runs.map((qq) => ({ type: "sanitary", kind: "sanitary", pipeLabel: "Pipe", pipeKey: SDR35, pipes: 1, q: qq, swell: [1], materials: { bedding: { name: "#57 stone", source: "imported" }, zone: { name: "Sand", source: "imported" }, backfill: { name: "Native", source: "native" } }, restoration: null })));
        return {
          pe: r2(made.filter((l) => l.role === "trench_pe_design").reduce((a, l) => a + l.quantity, 0)),
          peName: made.find((l) => l.role === "trench_pe_design")?.name ?? "none",
          protection: made.filter((l) => l.role === "trench_protection").map((l) => `${l.variant}=${l.note === undefined ? "none" : l.note === "" ? "cleared" : l.note}`).join(" | ") || "none",
          walls: runs.map((r) => [...new Set(r.protectionLF.map((p) => p.method))].join("+")).join(" "),
          deepest: runs.map((r) => r2(Math.max(0, ...r.protectionLF.map((p) => p.maxDepthFt)))).join(" "),
          over20: runs.map((r) => r.flags.some((f) => f.startsWith("Over 20 ft"))).join(" "),
        };
      }
      // D-1319 (Q6, the founder's correction): one PE-design line a crossing. Each pit as worked (its crossing, depth, by
      // the sub or not); the lines its crossings get, and the pits that carry them.
      if (c.kind === "d1319-pe-crossing") {
        const marked = xr.pePitsOf(c.pits);
        const lines = c.pits.flatMap((p, i) => {
          const size = xr.PIT_SIZE[p.type ?? "bore_pit"];
          const dig = xr.pitDig(size.lengthFt, size.widthFt, p.depthFt, [{ z0: -1e6, z1: 1e6 }]);
          return xr.pitLineParts({ pit: p.type ?? "bore_pit", casingIn: 16, dig, layers: [{ name: "Clay", rock: false, unsuitable: false, swell: 1.2 }], pumpDays: 3, backfill: "native", bySub: p.bySub, swell: 1.2, peDesign: marked.has(i) }).filter((l) => l.role === "trench_pe_design");
        });
        return { peLines: lines.length, carriedBy: [...marked].join(","), variants: [...new Set(lines.map((l) => l.variant))].join(" ") || "none" };
      }
      // D-1319 (Q7): a run on level ground (G 100), 8 in SDR-35 in a 6 ft box, its trench depth straight between the
      // profile's [station, depth] points; its crossing's length worked at its own stations (the open parts on their own
      // knots) against D-1269's average section (the whole run's trench x the open share).
      if (c.kind === "d1319-stations") {
        const p = cat.resolvePipe(SDR35);
        const drop = (p.od - p.id) / 2 / 12;
        const knot = ([sAt, depth]) => ({ s: sAt, G: 100, invert: 100 - depth + drop + 0.5, bottoms: [-1e6], water: null, caving: false, caveInFt: null });
        const P = tr.pipeWidthFt(p.od, 1, 0, 12, 24);
        const input = {
          knots: c.profile.map(knot),
          layers: [{ layerId: null, ...CLAY }],
          noBores: false,
          pipe: { odIn: p.od, idIn: p.id, pipes: 1, gapIn: 0 },
          section: { sideClearanceIn: 12, minWidthIn: 24, beddingIn: 6, zoneAboveCrownIn: 12 },
          bucket: "auto",
          box: tr.boxFor(P, [BOX], { boxRef: "b6", boxOutsideFt: null }),
          specMaxIn: null,
          protection: c.protection ?? "box",
          limitedWidth: false,
          rule: null,
          depthRangesFt: [0, 6, 8, 10, 12, 14, 16],
          materials: { bedding: "imported", zone: "imported", backfill: "native" },
          materialNames: { bedding: "#57 stone", zone: "Sand", backfill: "Native" },
          segments: [],
          restoration: null,
        };
        const whole = q.runQuantities(input);
        const L = c.profile[c.profile.length - 1][0];
        const cross = xr.resolveCrossing("sanitary", { crossing: c.crossing }, L, { catalogKey: SDR35, odIn: p.od, idIn: p.id, pipes: 1 });
        const average = xr.blendQuantities(whole, xr.noTrench(whole), cross.f);
        const [b0, b1] = xr.boredStretches(cross)[0];
        const at = xr.withOpenParts(whole, sx.openParts(input, b0, b1, null, null));
        const lf = (qq) => r2(qq.protectionLF.reduce((t, x) => t + x.lf, 0));
        return {
          wholeCY: r2(whole.excavationCF / 27),
          averageCY: r2(average.excavationCF / 27),
          stationsCY: r2(at.excavationCF / 27),
          trenchLf: lf(at),
          pipeLf: r2(at.pipeLF.reduce((t, x) => t + x.lf, 0)),
          stations: `${r2(b0)}-${r2(b1)}`,
          // The open trench as spans (its pieces, cut at each depth range, joined where they meet).
          // D-1323 (D-1321 6): the open pieces' protection methods (Auto: one for the run, by the deepest open point).
          methods: [...new Set(at.pieces.map((x) => x.method))].join(","),
          openPieces: at.shape.reduce((acc, x) => { const last = acc[acc.length - 1]; if (last && Math.abs(last[1] - x.s0) < 1e-6) last[1] = x.s1; else acc.push([x.s0, x.s1]); return acc; }, []).map(([a, b]) => `${r2(a)}-${r2(b)}`).join(","),
        };
      }
      // D-1311 (Q16): a bore or receiving pit at a depth: "Check depth" past 40 ft (not dug, drawn or priced), the PE note
      // past 20 ft (OSHA 1926.652), its shoring by depth (D-1269).
      if (c.kind === "d1311-pit") {
        const k = xr.pitCheck(c.depthFt, c.pit);
        return { flag: k.why === null ? "none" : k.why.split(":")[0], note: k.note === null ? "none" : k.note.split(":")[0], shoring: xr.pitShoring(c.depthFt) };
      }
      // D-1311 (Q17): "Bore pits not placed" by the pit types linked to a run with its crossing, whatever its stations.
      if (c.kind === "d1311-pits-flag") {
        const cross = xr.resolveCrossing(c.type ?? "sanitary", { crossing: c.crossing }, 100, { catalogKey: c.catalogKey ?? null, odIn: 9.1, idIn: 8.4, pipes: 1 });
        return { flag: xr.borePitsFlag(cross, c.linked) ?? "none", attention: cv.attentionRunFlag(xr.borePitsFlag(cross, c.linked) ?? "") };
      }
      if (c.kind === "d1301-bands") return { bands: tp.bandPolygons(c.path, c.stations).length };
      if (c.kind === "scene") {
        const s = sc.utilityScene(c.origin, { pipes: c.pipes, structures: c.structures });
        return { pipePoints: s.pipes.map((p) => p.points.map((pt) => pt.map(r2))), structureSpans: s.structures.map((t) => [r2(t.x), r2(t.z), r2(t.y0), r2(t.y1), t.r == null ? null : r2(t.r)]) };
      }
      // D-1416 (the founder's D-1409): Needs attention's groundwater line, and the bores-override rule.
      if (c.kind === "groundwater") return { attention: gw.groundwaterAttention(c.input), depth: gw.projectGroundwaterDepth(Boolean(c.input.boreReadings), c.input.depthFt) };
      // A run read through the profile builder: planes as single pieces, features, typed grades.
      if (c.kind === "profile") {
        const p = cat.resolvePipe(c.pipe);
        const plane = (f) => (f ? [{ poly: [[f.box[0], f.box[1]], [f.box[2], f.box[1]], [f.box[2], f.box[3]], [f.box[0], f.box[3]]], a: f.plane[0], b: f.plane[1], c: f.plane[2] }] : null);
        const below = (p.od - p.id) / 24 + 0.5;
        const inv = c.inverts ?? [c.trenchBottom + below, c.trenchBottom + below];
        const prof = bp.runProfile({
          path: c.path,
          eg: plane(c.eg),
          fg: plane(c.fg),
          features: c.features ?? [],
          startSurface: c.startSurface ?? "proposed",
          ends: c.ends ?? null,
          vertical: { mode: "inverts", start: inv[0], end: inv[1] },
          odIn: p.od,
          idIn: p.id,
          bottoms: [],
          water: plane(c.water),
          // D-1416: the project's depth below grade, only while no bore has a reading (bores override).
          groundwaterDepthFt: gw.projectGroundwaterDepth(Boolean(c.boreReadings), c.groundwaterDepthFt ?? null),
          bores: [],
        });
        const r = q.runQuantities({
          knots: prof.knots,
          layers: c.layers.map((l) => ({ layerId: null, ...l })),
          noBores: Boolean(c.noBores),
          pipe: { odIn: p.od, idIn: p.id, pipes: 1, gapIn: 0 },
          section: { sideClearanceIn: 12, minWidthIn: 24, beddingIn: 6, zoneAboveCrownIn: 12 },
          bucket: "auto",
          box: null,
          specMaxIn: null,
          protection: "auto",
          limitedWidth: false,
          rule: null,
          depthRangesFt: [0, 6, 8, 10, 12, 14, 16],
          materials: { bedding: "imported", zone: "imported", backfill: "native" },
          restoration: null,
        });
        return { excavationCY: r2(r.excavationCF / 27), notes: prof.notes, knots: prof.knots.length, dewateringLF: r2(r.dewateringLF), dewaterLine: r.dewateringLF > 1e-9 ? ln.dewaterLine(r).name : null };
      }
      // A run on a profile: ends at s = 0 and s = length; layers and water by depth below the start surface.
      const p = cat.resolvePipe(c.pipe);
      const drop = (p.od - p.id) / 2 / 12;
      const bedding = 6 / 12;
      const at = (i) => {
        const G = c.ground[i];
        const invert = c.inverts ? c.inverts[i] : c.invertDepth ? G - c.invertDepth[i] : G - c.depth[i] + drop + bedding;
        const bottoms = c.layers.map((l) => (l.depth === null ? -1e6 : G - l.depth));
        return { s: i === 0 ? 0 : c.length, G, invert, bottoms, water: c.water ? G - c.water[i] : null, caving: false, caveInFt: c.caveInFt ?? null };
      };
      const boxes = c.boxes ?? [];
      const P = tr.pipeWidthFt(p.od, 1, 0, c.sideClearanceIn ?? 12, 24);
      const input = {
        knots: [at(0), at(1)],
        layers: c.layers.map((l) => ({ layerId: null, ...l })),
        noBores: Boolean(c.noBores),
        pipe: { odIn: p.od, idIn: p.id, pipes: 1, gapIn: 0 },
        section: { sideClearanceIn: c.sideClearanceIn ?? 12, minWidthIn: 24, beddingIn: 6, zoneAboveCrownIn: 12 },
        bucket: c.bucket ?? "auto",
        box: tr.boxFor(P, boxes, { boxRef: c.boxRef ?? null, boxOutsideFt: c.boxOutsideFt ?? null }),
        specMaxIn: c.specMaxIn ?? null,
        protection: c.protection,
        limitedWidth: false,
        rule: c.rule ?? null,
        depthRangesFt: c.metricRanges ? tr.METRIC_RANGES_FT : [0, 6, 8, 10, 12, 14, 16],
        rangeUnit: c.metricRanges ? "m" : "ft",
        materials: { bedding: "imported", zone: "imported", backfill: "native" },
        materialNames: { bedding: "#57 stone", zone: "Sand", backfill: "Native" },
        segments: c.segments ?? [],
        restoration: null,
        ...(c.pavedCapIn ? { pavedCapIn: c.pavedCapIn } : {}),
      };
      if (c.kind === "pits-run") {
        const pitOf = (pt) => {
          if (!pt) return null;
          const Eb = pt.floor - pt.slab - pt.stone;
          return sx.pitQuantities({
            shape: pt.shape, G: pt.rim, rim: pt.rim, floor: pt.floor, baseSlabFt: pt.slab, baseStoneFt: pt.stone, overdigFt: pt.overdig, lowestInvert: pt.floor,
            soil: { bands: c.layers.map((l) => ({ layerId: null, name: l.name, group: l.group, uscs: l.uscs, osha: l.osha, z0: -1e6, z1: pt.rim - Eb })), waterZ: null, caving: false, caveInFt: null, noBores: Boolean(c.noBores) },
            rule: null, protection: "auto", depthRangesFt: [0, 6, 8, 10, 12, 14, 16],
          });
        };
        const a = pitOf(c.pits.start);
        const b = pitOf(c.pits.end);
        const end = (p) => (p ? { R0: p.R0, kPit: p.k, pitBottom: p.bottomElev } : null);
        const t = sx.runBetweenPits(input, end(a), end(b));
        const pitsCF = (a?.excavationCF ?? 0) + (b?.excavationCF ?? 0);
        return {
          overlapCY: t.overlapCF.map((v) => r2(v / 27)),
          trenchCY: r2(t.excavationCF / 27),
          pitCY: [a, b].filter(Boolean).map((p) => r2(p.excavationCF / 27)),
          pitVF: [a, b].filter(Boolean).map((p) => p.vf),
          pitsAndTrenchCY: r2((pitsCF + t.excavationCF) / 27),
          // The backfill lines are written by material: after the overlap they still add up to the run's.
          backfillGapCY: r2((t.byMaterial.filter((m) => m.zone === "backfill").reduce((s, m) => s + m.cf, 0) - t.backfillCF) / 27),
        };
      }
      const r = q.runQuantities(input);
      const cy = (cf) => r2(cf / 27);
      const out = {
        widthText: r.widthText,
        excavationCY: cy(r.excavationCF),
        areaSF: r2(r.excavationCF / r.lengthFt),
        beddingCY: cy(r.beddingCF),
        zoneCY: cy(r.zoneCF),
        backfillCY: cy(r.backfillCF),
        pipeLF: r.pipeLF.map((x) => ({ range: x.range, lf: r2(x.lf) })),
        protectionLF: r.protectionLF.map((x) => ({ method: x.method, slope: x.slope, range: x.range, lf: r2(x.lf) })),
        methods: [...new Set(r.protectionLF.map((x) => x.method))],
        boxLF: r2(r.protectionLF.filter((x) => x.method === "box").reduce((a, x) => a + x.lf, 0)),
        maxTopWidthFt: r2(r.maxTopWidthFt),
        dewateringLF: r2(r.dewateringLF),
        benchableLF: r2(r.benchableLF ?? 0),
        dewatering: r.dewatering.map(([a, b]) => [r2(a), r2(b)]),
        // D-1331: the governing dewatering station, as the run's method reads it.
        dewaterBottomFt: r.dewaterSite ? r2(r.dewaterSite.bottomDepthFt) : null,
        dewaterWaterFt: r.dewaterSite ? r2(r.dewaterSite.waterDepthFt) : null,
        dewaterHeightFt: r.dewaterSite ? r2(r.dewaterSite.heightFt) : null,
        dewaterUscs: r.dewaterSite ? r.dewaterSite.uscs : null,
        layerCY: r.byLayer.map((l) => cy(l.cf)),
        rockCY: cy(r.rockCF),
        rockLF: r2(r.rockLF),
        nativeBankCY: cy(r.nativeBankCF),
        materialsCY: r.byMaterial.map((m) => [m.zone, m.name, m.source, cy(m.cf)]).sort((a, b) => `${a[0]}|${a[1]}`.localeCompare(`${b[0]}|${b[1]}`)),
        spoilsSuitableCY: cy(r.spoils.suitableCF),
        specExcavationCY: r.spec ? cy(r.spec.excavationCF) : null,
        invertStart: Math.round(input.knots[0].invert * 1e4) / 1e4,
        hasFlag: r.flags.find((f) => f === c.expect.hasFlag) ?? r.flags,
        hasNote: r.notes.find((n) => n === c.expect.hasNote) ?? r.notes,
      };
      if (c.aea) out.aeaOverCF = c.aea.map((step) => r2(q.averageEndArea(input, step) - r.excavationCF));
      // D-610: the open trench as drawn (trenchAt) at given stations, [top, bottom, depth], and its
      // widest top against the quantities' own (0: the drawing is the section the volumes integrate).
      if (c.trenchAt) {
        const pieceAt = (s) => r.shape.find((p) => s >= p.s0 - 1e-9 && s <= p.s1 + 1e-9);
        out.trench = c.trenchAt.map((s) => {
          const t = q.trenchAt(pieceAt(s), s);
          return [r2(t.top), r2(t.W), r2(t.h)];
        });
        out.trenchTopGap = r2(Math.max(...r.shape.flatMap((p) => [q.trenchAt(p, p.s0).top, q.trenchAt(p, p.s1).top])) - r.maxTopWidthFt);
      }
      // D-613: the cross-section pane's trench (trenchCut) at given stations: [top, bottom, depth] from
      // its drawn walls; the bedding, the pipe zone (with the pipe) and the backfill, SF, from their
      // polygons; the pipe's centre above the trench bottom and its radius. cutZoneGap: the drawn zones
      // against the volumes' own (`zones`) at every piece's ends and middle (0: the section integrated).
      if (c.trenchCut) {
        const pipe = { odFt: p.od / 12, idFt: p.id / 12, pipes: 1, gapFt: 0 };
        const area = (poly) => Math.abs(poly.reduce((a, [x1, y1], i) => a + x1 * poly[(i + 1) % poly.length][1] - poly[(i + 1) % poly.length][0] * y1, 0)) / 2;
        const zoneSF = (cut, kind) => area(cut.zones.find((z) => z.kind === kind)?.poly ?? []);
        out.cut = c.trenchCut.map((s) => {
          const cut = tp.trenchCut(r.shape, s, pipe);
          const w = cut.wall;
          return [r2(2 * w[w.length - 1][0]), r2(2 * w[0][0]), r2(w[w.length - 1][1] - w[0][1]), r2(zoneSF(cut, "bedding")), r2(zoneSF(cut, "zone")), r2(zoneSF(cut, "backfill")), r2(cut.pipes[0].y - cut.TB), r2(cut.pipes[0].ro)];
        });
        let gap = 0;
        for (const piece of r.shape) {
          for (const s of [piece.s0, (piece.s0 + piece.s1) / 2, piece.s1]) {
            const cut = tp.trenchCut([piece], s, pipe);
            const t = q.trenchAt(piece, s);
            const z = sec.zones(t.walls, t.W, t.h, t.tb, pipe.odFt, t.tz, 1);
            gap = Math.max(gap, Math.abs(zoneSF(cut, "bedding") - z.bedding), Math.abs(zoneSF(cut, "zone") - z.zone - z.zonePipe), Math.abs(zoneSF(cut, "backfill") - z.backfill));
          }
        }
        out.cutZoneGap = r2(gap);
      }
      if (c.lines) {
        const made = ln.utilityLines([
          {
            type: c.lineType ?? "sanitary",
            pipeLabel: '8" PVC SDR-35',
            pipeKey: c.lineKey ?? c.pipe,
            pipes: 1,
            q: r,
            swell: c.layers.map(() => 1.3),
            materials: { bedding: { name: "#57 stone", source: "imported" }, zone: { name: "Sand", source: "imported" }, backfill: { name: "Native", source: "native" } },
            restoration: null,
          },
        ]);
        out.lines = made.map((l) => [l.name, l.unit, r2(l.quantity), l.role, l.workScope]);
        out.crew = made.find((l) => l.role === "utility_pipe")?.crew ?? null;
      }
      return out;
    });
  }, UTILITY_CASES);
} finally {
  await browser.close();
}

const close = (a, b) => Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));
const disagree = [];
const wrong = [];
for (const [i, c] of CASES.entries()) {
  const api = python.get(c.id);
  if (c.crossing) {
    if (web[i] !== null) disagree.push(`${c.id}: the browser clipped (${web[i]})`);
  } else if (web[i] === null || api === undefined || !close(api, web[i])) disagree.push(`${c.id}: api ${api}, browser ${web[i]}`);
  if (c.expect !== undefined && (api === undefined || !close(api, c.expect))) wrong.push(`${c.id}: ${api}, expected ${c.expect}`);
}
if (python.size !== CASES.length) disagree.push(`${python.size} api answers for ${CASES.length} rows`);
// Cost rows: every named figure to the cent against the hand-worked answer.
const cent = (a, b) => typeof a === "number" && Math.abs(a - b) < 0.005;
for (const [i, c] of COST_CASES.entries()) {
  for (const [field, want] of Object.entries(c.expect)) {
    const got = costs[i][field];
    if (want !== null && typeof want === "object") {
      for (const [k, v] of Object.entries(want)) if (!cent(got?.[k], v)) wrong.push(`${c.id}.${field}.${k}: ${got?.[k]}, expected ${v}`);
    } else if (want === null) {
      if (got !== null) wrong.push(`${c.id}.${field}: ${got}, expected null`);
    } else if (typeof want === "boolean" || typeof want === "string") {
      // A text figure (D-763's "varies" tip) is compared exactly, as a flag is.
      if (got !== want) wrong.push(`${c.id}.${field}: ${got}, expected ${want}`);
    } else if (!cent(got, want)) wrong.push(`${c.id}.${field}: ${got}, expected ${want}`);
  }
}
// General requirements rows (D-1594; D-1607, D-1608, D-1612): every figure to the cent, every word and flag exact.
for (const [i, c] of GENREQ_ALL.entries()) {
  for (const [field, want] of Object.entries(c.expect)) {
    const got = genreq[i]?.[field];
    if (want === null) {
      if (got !== null) wrong.push(`${c.id}.${field}: ${got}, expected null`);
    } else if (typeof want === "boolean" || typeof want === "string") {
      if (got !== want) wrong.push(`${c.id}.${field}: ${got}, expected ${want}`);
    } else if (!cent(got, want)) wrong.push(`${c.id}.${field}: ${got}, expected ${want}`);
  }
}
// The Schedule's rows (F61): days, crews, the order, the critical path and the three cases, by the app's own module.
let scheduleFigures = 0;
for (const [i, c] of SCHEDULE_CASES.entries()) {
  for (const [field, want] of Object.entries(c.expect)) {
    scheduleFigures += 1;
    const got = schedule?.[i]?.[field];
    const same = typeof want === "number" ? typeof got === "number" && Math.abs(got - want) < 1e-6 : got === want;
    if (!same) wrong.push(`${c.id}.${field}: ${got}, by hand ${want}`);
  }
}
if (!(scheduleFigures > 0)) wrong.push("schedule rows: none ran");
// Bid Form rows (F60, D-1623): every figure to the cent, every flag exact; and the same job through the runner.
let bidformFigures = 0;
for (const [i, c] of BIDFORM_CASES.entries()) {
  for (const [field, want] of Object.entries(c.expect)) {
    bidformFigures += 1;
    const got = bidform[i]?.[field];
    if (typeof want === "number" ? !cent(got, want) : got !== want) wrong.push(`${c.id}.${field}: ${got}, expected ${want}`);
  }
}
const bidformRunner = await runBidFormRunnerRows();
if (bidformRunner.skipped) wrong.push(`runner bid form rows: SKIPPED (${bidformRunner.skipped})`);
else for (const line of bidformRunner.wrong) wrong.push(`runner.bidform.${line}`);
// General requirements in the runner (F59 step c3, D-1594): one bundle through the takeoff-runner's POST /estimate on
// the compose network, its two passes against the same hand-worked cents. A runner that cannot be reached fails the
// table: it is part of the bench, and the api's AI apps price with it.
const runnerRows = await runRunnerRows();
if (runnerRows.skipped) wrong.push(`runner general requirements rows: SKIPPED (${runnerRows.skipped})`);
else for (const line of runnerRows.wrong) wrong.push(`runner.${line}`);

// Registration rows: the browser's fit against the api's, field by field, and both against
// the hand-worked answer (numbers to 1e-9).
for (const [i, c] of REG_ROWS.entries()) {
  const api = pythonReg.get(c.id);
  const web = reg[i];
  if (!api) disagree.push(`${c.id}: no api answer`);
  else
    for (const key of new Set([...Object.keys(api), ...Object.keys(web)])) {
      const [a, w] = [api[key], web[key]];
      const equal = typeof a === "number" && typeof w === "number" ? close(a, w) : a === w;
      if (!equal) disagree.push(`${c.id}.${key}: api ${JSON.stringify(a)}, browser ${JSON.stringify(w)}`);
    }
  for (const [field, want] of Object.entries(c.expect)) {
    const got = web[field];
    if (typeof want === "number" ? !(typeof got === "number" && close(got, want)) : got !== want) wrong.push(`${c.id}.${field}: ${JSON.stringify(got)}, expected ${JSON.stringify(want)}`);
  }
}

// Site rows (F19): the join and placement against the api's twin, field by field; every
// row against the hand-worked answer.
for (const [i, c] of SITE_JOIN_CASES.entries()) {
  const api = pythonSite.get(c.id);
  const got = site.join[i];
  if (!api) disagree.push(`${c.id}: no api answer`);
  else
    for (const key of new Set([...Object.keys(api), ...Object.keys(got)])) {
      const [a, w] = [api[key], got[key]];
      const equal = typeof a === "number" && typeof w === "number" ? close(a, w) : a === w;
      if (!equal) disagree.push(`${c.id}.${key}: api ${JSON.stringify(a)}, browser ${JSON.stringify(w)}`);
    }
}
for (const [list, results] of [[SITE_JOIN_CASES, site.join], [SITE_SHAPE_CASES, site.shape]]) {
  for (const [i, c] of list.entries()) {
    for (const [field, want] of Object.entries(c.expect)) {
      const got = results[i]?.[field];
      const ok = typeof want === "number" ? typeof got === "number" && close(got, want) : got === want;
      if (!ok) wrong.push(`${c.id}.${field}: ${JSON.stringify(got)}, expected ${JSON.stringify(want)}`);
    }
  }
}

// Auto Count rows: each named field against the hand-worked answer.
for (const [list, results] of [[AUTOCOUNT_CASES, ac.vector], [AUTOCOUNT_PIPELINE_CASES, ac.pipeline]]) {
  for (const [i, c] of list.entries()) {
    for (const [field, want] of Object.entries(c.expect)) {
      const got = results[i]?.[field];
      const ok = typeof want === "number" ? typeof got === "number" && close(got, want) : got === want;
      if (!ok) wrong.push(`${c.id}.${field}: ${JSON.stringify(got)}, expected ${JSON.stringify(want)}`);
    }
  }
}

// Overlay rows (overlay plan §3.1): the masks, the paint and the tolerance against the hand-worked answer.
checkOverlay(overlay, close, wrong);

// Earthwork rows: each named field against the hand-worked answer (numbers to 1e-9).
const same = (got, want) =>
  typeof want === "number" ? typeof got === "number" && close(got, want) : JSON.stringify(got) === JSON.stringify(want);
for (const [i, c] of EARTHWORK_CASES.entries()) {
  for (const [field, want] of Object.entries(c.expect)) {
    if (!same(earth[i]?.[field], want)) wrong.push(`${c.id}.${field}: ${JSON.stringify(earth[i]?.[field])}, expected ${JSON.stringify(want)}`);
  }
}
// Utility rows (F29 Block 2): the same comparison.
for (const [i, c] of UTILITY_CASES.entries()) {
  for (const [field, want] of Object.entries(c.expect)) {
    if (!same(util[i]?.[field], want)) wrong.push(`${c.id}.${field}: ${JSON.stringify(util[i]?.[field])}, expected ${JSON.stringify(want)}`);
  }
}

// Sub-item rows (D-244, D-245): the browser against the api (1e-9), both against the hand
// answer, and what the draft editor shows before drawing.
for (const [i, c] of SUBITEM_CASES.entries()) {
  const web = subs[i];
  if (c.offers) {
    if (JSON.stringify(web.labels) !== JSON.stringify(c.expect)) wrong.push(`${c.id}: ${JSON.stringify(web.labels)}`);
    continue;
  }
  if (c.parse) {
    if (!(typeof web.feet === "number" && close(web.feet, c.expect))) wrong.push(`${c.id}: ${web.feet} ft, expected ${c.expect}`);
    continue;
  }
  const api = pythonSub.get(c.id);
  if (c.before && web.before !== c.before) wrong.push(`${c.id}: before drawing ${web.before}, expected ${c.before}`);
  if (c.expect === undefined) {
    // A refusal: both engines refuse, in the same words, and in the row's when it names them.
    if (web.value !== null || typeof api !== "object" || api === null) wrong.push(`${c.id}: read ${web.value} / ${JSON.stringify(api)}, expected a refusal`);
    else if (api.error !== web.error) disagree.push(`${c.id}: api "${api.error}", browser "${web.error}"`);
    else if (c.error && web.error !== c.error) wrong.push(`${c.id}: "${web.error}", expected "${c.error}"`);
    continue;
  }
  if (typeof api !== "number" || typeof web.value !== "number" || !close(api, web.value)) disagree.push(`${c.id}: api ${api}, browser ${web.value}`);
  if (typeof web.value !== "number" || !close(web.value, c.expect)) wrong.push(`${c.id}: ${web.value}, expected ${c.expect}`);
}

// Exported-formula rows (D-249): the text, Excel's reading equal to the app's and to the
// hand answer, before and after the linked cells change.
for (const [i, c] of EXCEL_CASES.entries()) {
  const got = xl[i];
  if ("verified" in c) {
    if (got.verified !== c.verified) wrong.push(`${c.id}: ${JSON.stringify(got.verified)}, expected ${JSON.stringify(c.verified)}`);
    continue;
  }
  if (got.text !== c.text) wrong.push(`${c.id}: wrote ${got.text}, expected ${c.text}`);
  if (!(typeof got.value === "number" && Math.abs(got.value - got.app) <= 1e-9 * Math.max(1, Math.abs(got.app)))) disagree.push(`${c.id}: Excel ${got.value}, app ${got.app}`);
  if (!(typeof got.value === "number" && Math.abs(got.value - c.value) <= 1e-6 * Math.max(1, Math.abs(c.value)))) wrong.push(`${c.id}: ${got.value}, expected ${c.value}`);
  if (c.change) {
    if (!(typeof got.changed === "number" && Math.abs(got.changed - got.appChanged) <= 1e-9 * Math.max(1, Math.abs(got.appChanged)))) disagree.push(`${c.id} changed: Excel ${got.changed}, app ${got.appChanged}`);
    if (!(typeof got.changed === "number" && Math.abs(got.changed - c.changed) <= 1e-6 * Math.max(1, Math.abs(c.changed)))) wrong.push(`${c.id} changed: ${got.changed}, expected ${c.changed}`);
  }
}

// Explanation rows (D-250): the words exactly, the figure formula.ts's and the hand answer's.
for (const [i, c] of EXPLAIN_CASES.entries()) {
  const got = ex[i];
  if (c.parent) {
    if (got.multiplied !== c.multiplied) wrong.push(`${c.id}: ${got.multiplied}`);
    if (JSON.stringify(got.shares) !== JSON.stringify(c.shares)) wrong.push(`${c.id} shares: ${JSON.stringify(got.shares)}`);
    continue;
  }
  if (got.substituted !== c.substituted) wrong.push(`${c.id}: "${got.substituted}"`);
  if (JSON.stringify(got.steps) !== JSON.stringify(c.steps)) wrong.push(`${c.id} steps: ${JSON.stringify(got.steps)}`);
  if (got.value !== got.app) disagree.push(`${c.id}: popover ${got.value}, formula.ts ${got.app}`);
  if (!(typeof got.value === "number" && Math.abs(got.value - c.value) <= 1e-6 * Math.max(1, Math.abs(c.value)))) wrong.push(`${c.id}: ${got.value}, expected ${c.value}`);
}

// Metric rows (D-375, D-376): exact feet, the read-back text exactly, the zero rule.
const near = (a, b) => typeof a === "number" && Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(b));
for (const [i, c] of ENTRY_CASES.entries()) {
  const got = mt.entry[i];
  if (!near(got.feet, c.feet)) wrong.push(`${c.id}: ${got.feet} ft, expected ${c.feet}`);
  if (got.readback !== c.readback) wrong.push(`${c.id}: read back "${got.readback}", expected "${c.readback}"`);
  if (Boolean(c.zero) !== Boolean(got.zero)) wrong.push(`${c.id}: zero rule ${got.zero}`);
}
for (const [i, c] of DISPLAY_CASES.entries()) {
  const got = mt.display[i];
  if (!near(got.value, c.shown) || got.unit !== c.label) wrong.push(`${c.id}: ${got.value} ${got.unit}, expected ${c.shown} ${c.label}`);
}
for (const [i, c] of MANUAL_CASES.entries()) {
  const got = mt.manual[i];
  if (!near(got.stored, c.stored) || got.shownText !== c.shownText) wrong.push(`${c.id}: stored ${got.stored} shown "${got.shownText}"`);
}

for (const [i, c] of NAME_CASES.entries()) if (mt.names[i] !== c.expect) wrong.push(`${c.id}: "${mt.names[i]}", expected "${c.expect}"`);
for (const [i, c] of PINNED_CASES.entries()) {
  const got = mt.pinned[i];
  if (!near(got.value, c.shown) || got.unit !== c.label || (c.factor === null ? got.factor !== null : !near(got.factor, c.factor))) wrong.push(`${c.id}: ${got.value} ${got.unit} factor ${got.factor}`);
}
for (const [i, c] of PICK_CASES.entries()) {
  const got = mt.picks[i];
  if (!got || got.code !== c.code || got.pinned !== c.pinned) wrong.push(`${c.id}: ${JSON.stringify(got)}`);
}
for (const [i, c] of DIMENSION_TOOL_CASES.entries()) if (mt.dims[i] !== c.expect) wrong.push(`${c.id}: "${mt.dims[i]}", expected "${c.expect}"`);

// Phase E rows: both engines equal, each the hand-worked stored figure; the warning's list exactly.
for (const [i, c] of FORMULA_SYSTEM_CASES.entries()) {
  const web = mt.fx.fx[i];
  const api = pythonFx.get(c.id);
  if (!(typeof web === "number" && typeof api === "number" && Math.abs(web - api) <= 1e-9 * Math.max(1, Math.abs(api)))) disagree.push(`${c.id}: app ${JSON.stringify(web)}, api ${JSON.stringify(api)}`);
  if (!near(web, c.expect)) wrong.push(`${c.id}: ${JSON.stringify(web)}, expected ${c.expect}`);
}
for (const [i, c] of CONSTANT_CASES.entries()) {
  if (JSON.stringify(mt.fx.constants[i]) !== JSON.stringify(c.expect)) wrong.push(`${c.id}: ${JSON.stringify(mt.fx.constants[i])}`);
}

// D-397 rows: component totals to the cent; the popover's metric figures and words; the export's
// metric expression live (and read as Excel reads it) or kept as its number.
const cents = (v) => Math.round(v * 100) / 100;
for (const [i, c] of COMPONENT_SYSTEM_CASES.entries()) {
  const got = mt.b2.components[i];
  if (typeof got !== "number" || cents(got) !== c.expect) wrong.push(`${c.id}: ${JSON.stringify(got)}, expected ${c.expect}`);
}
for (const [i, c] of EXPLAIN_METRIC_CASES.entries()) {
  const got = mt.b2.explains[i];
  for (const [field, want] of Object.entries(c.expect)) {
    const ok = typeof want === "number" ? near(got[field], want) : got[field] === want;
    if (!ok) wrong.push(`${c.id}.${field}: ${JSON.stringify(got[field])}, expected ${JSON.stringify(want)}`);
  }
}
for (const [i, c] of EXCEL_METRIC_CASES.entries()) {
  const got = mt.b2.excels[i];
  if (got.live !== c.live || (c.live && !near(got.read, c.cell))) wrong.push(`${c.id}: ${JSON.stringify(got)}`);
}

for (const [i, c] of CLOSE_CASES.entries()) {
  const got = mt.close[i];
  const ok = typeof c.expect === "number" ? near(got, c.expect) : got === c.expect;
  if (!ok) wrong.push(`${c.id}: ${JSON.stringify(got)}, expected ${JSON.stringify(c.expect)}`);
}

for (const [i, c] of PEN_CASES.entries()) {
  const got = mt.pen[i];
  if (!near(got.value, c.expect)) wrong.push(`${c.id}: ${got.value}, expected ${c.expect}`);
  if (c.clicks) {
    // Every click of a shape lands exactly as picked (D-632).
    for (const [k, p] of c.clicks.entries()) if (Math.abs(got.landed[k][0] - p[0]) > 1e-12 || Math.abs(got.landed[k][1] - p[1]) > 1e-12) wrong.push(`${c.id}: click ${k + 1} landed at ${got.landed[k]}, picked ${p}`);
  } else {
    const end = c.end ?? c.b;
    if (Math.abs(got.end[0] - end[0]) > 1e-12 || Math.abs(got.end[1] - end[1]) > 1e-12) wrong.push(`${c.id}: the pen landed at ${got.end}, expected ${end}`);
  }
}

for (const [i, c] of TIP_CASES.entries()) {
  const got = mt.tip[i];
  if (JSON.stringify(got) !== JSON.stringify(c.expect)) wrong.push(`${c.id}: ${JSON.stringify(got)}, expected ${JSON.stringify(c.expect)}`);
}
for (const [i, c] of VOLUMES_SHOWN_CASES.entries()) {
  const got = mt.volumesShown?.[i];
  if (JSON.stringify(got) !== JSON.stringify(c.expect)) wrong.push(`${c.id}: ${JSON.stringify(got)}, expected ${JSON.stringify(c.expect)}`);
}

// Scale undo rows (D-642): undo gives the first figures bit for bit and redo the second, on both
// engines; the engines agree; each against its hand-worked figure.
for (const [i, c] of SCALE_UNDO_CASES.entries()) {
  const api = pythonScale.get(c.id);
  const web = scaleWeb[i];
  if (!api || !web) {
    wrong.push(`${c.id}: no answer (api ${JSON.stringify(api)}, browser ${JSON.stringify(web)})`);
    continue;
  }
  if (api.fppA2 !== api.fppA || api.fppB2 !== api.fppB) wrong.push(`${c.id}: the scale came back as ${api.fppA2} (was ${api.fppA}), ${api.fppB2} (was ${api.fppB})`);
  for (const [name, got] of [["api", api], ["browser", web]]) {
    if (got.qA2 !== got.qA) wrong.push(`${c.id}: undo on the ${name} engine gives ${got.qA2}, was ${got.qA}`);
    if (got.qB2 !== got.qB) wrong.push(`${c.id}: redo on the ${name} engine gives ${got.qB2}, was ${got.qB}`);
  }
  if (close(api.qA, api.qB)) wrong.push(`${c.id}: the second scale did not move the figure (${api.qA})`);
  if (!close(api.qA, web.qA) || !close(api.qB, web.qB)) disagree.push(`${c.id}: api ${api.qA} / ${api.qB}, browser ${web.qA} / ${web.qB}`);
  if (c.expectA !== undefined && !close(api.qA, c.expectA)) wrong.push(`${c.id}: ${api.qA}, expected ${c.expectA}`);
  if (c.expectB !== undefined && !close(api.qB, c.expectB)) wrong.push(`${c.id}: ${api.qB} after the second scale, expected ${c.expectB}`);
}

// Credit rows (F14, D-236): the api's meter against the hand-worked answer, field by field.
for (const c of CREDIT_CASES) {
  const got = pythonCredits.get(c.id);
  for (const [field, want] of Object.entries(c.expect)) {
    if (JSON.stringify(got?.[field]) !== JSON.stringify(want)) wrong.push(`${c.id}.${field}: ${JSON.stringify(got?.[field])}, expected ${JSON.stringify(want)}`);
  }
}

checkEquipment(equipmentAnswers, wrong);
checkWater(waterAnswers, wrong);
checkDewater(dewaterAnswers, wrong);
checkWeather(weatherAnswers, wrong);
checkLegend(legendAnswers, wrong);
checkViewports(viewportAnswers, pythonViewports, wrong);
checkFraming(framingAnswers, pythonFraming, wrong, disagree);
checkPriceList(priceListAnswers, wrong);
checkBatch(batchAnswers, wrong);

// MCP rows (D-1550, F58 Phase 1): each stored row's quantity as list_takeoff_items gives it equals the browser's engine
// (not on a crossing row, which only the api clips), the api's and the hand answer to the 4 places the tools give (a
// stored 6-place figure rounded once more), and its unit is what its modifiers make. get_takeoff_item's own figures,
// the marks' points and measures, the sign-in and Disconnect are checked on the api's side.
const places4 = (got, want) => typeof got === "number" && typeof want === "number" && Math.abs(got - want) <= 5.1e-5 + 1e-9 * Math.max(1, Math.abs(want));
const AREA_UNITS = ["SF", "SY", "M2"];
const VOLUME_UNITS = ["CF", "CY", "M3", "GAL"];
const mcpUnit = (c) => {
  const m = c.mods ?? {};
  // A height set after a volume clears it (the api holds one of the two): the height's area stands.
  if (c.type === "lf" && m.heightFt) return AREA_UNITS.includes(m.resultUnit) ? m.resultUnit : "SF";
  if (m.volumeDepthFt) return VOLUME_UNITS.includes(m.resultUnit) ? m.resultUnit : "CY";
  return { lf: "LF", sf: "SF", count: "EA" }[c.type];
};
if (!mcpRows.skipped) {
  if (mcpRows.rows.length !== mcpRows.chosen) wrong.push(`mcp: ${mcpRows.rows.length} rows read back of ${mcpRows.chosen} stored`);
  for (const r of mcpRows.rows) {
    const i = CASES.findIndex((c) => c.id === r.id);
    if (i < 0) {
      wrong.push(`mcp ${r.id}: no such row`);
      continue;
    }
    const c = CASES[i];
    const api = python.get(c.id);
    if (!places4(r.qty, api)) wrong.push(`mcp ${c.id}: list_takeoff_items ${r.qty}, the api's engine ${api}`);
    if (!c.crossing && !places4(r.qty, web[i])) wrong.push(`mcp ${c.id}: list_takeoff_items ${r.qty}, the browser's engine ${web[i]}`);
    if (c.expect !== undefined && !places4(r.qty, c.expect)) wrong.push(`mcp ${c.id}: list_takeoff_items ${r.qty}, expected ${c.expect}`);
    if (r.unit !== mcpUnit(c)) wrong.push(`mcp ${c.id}: unit ${r.unit}, expected ${mcpUnit(c)}`);
  }
}

// Change-set rows (D-1572, D-1573, D-1574): the drive checks its rows in the api's process and exits 1 on a wrong one; the
// table reads its counts, so the summary prints them, and a skipped or empty run is a failure (the founder, 2026-12-31).
if (changeRows.skipped) wrong.push(`change-set rows: SKIPPED (${changeRows.skipped})`);
else if (!(changeRows.checks > 0) || changeRows.wrong) wrong.push(`change-set rows: ${changeRows.checks} checks, ${changeRows.wrong} wrong`);
// The six sheetless paths (D-1596) and general requirements over MCP (D-1613): each drive checks its rows in the api's
// process; a skipped or empty run is a failure.
if (genreqRows.skipped) wrong.push(`sheetless-path rows: SKIPPED (${genreqRows.skipped})`);
else if (!(genreqRows.checks > 0) || genreqRows.wrong) wrong.push(`sheetless-path rows: ${genreqRows.checks} checks, ${genreqRows.wrong} wrong`);
if (genreqMcpRows.skipped) wrong.push(`general requirements MCP rows: SKIPPED (${genreqMcpRows.skipped})`);
else if (!(genreqMcpRows.checks > 0) || genreqMcpRows.wrong) wrong.push(`general requirements MCP rows: ${genreqMcpRows.checks} checks, ${genreqMcpRows.wrong} wrong`);

const worked = CASES.filter((c) => c.expect !== undefined).length;
if (disagree.length || wrong.length) {
  for (const line of [...disagree, ...wrong]) console.log(`FAIL  ${line}`);
  console.log(`quantity table: ${disagree.length} disagree, ${wrong.length} wrong, of ${CASES.length} rows`);
  process.exit(1);
}
console.log(
  `quantity table: ${CASES.length} rows, both engines equal to 1e-9 on ${CASES.filter((c) => !c.crossing).length}; ${worked} worked answers right; ${COST_CASES.length} cost rows right to the cent; ${EARTHWORK_CASES.length} earthwork rows right; ${UTILITY_CASES.length} utility rows right; ${REGISTER_CASES.length} registration and ${GEOREF_CASES.length} coordinates rows equal on both engines and right; ${SITE_JOIN_CASES.length + SITE_SHAPE_CASES.length} site rows right (${SITE_JOIN_CASES.length} on both engines); ${AUTOCOUNT_CASES.length + AUTOCOUNT_PIPELINE_CASES.length} Auto Count rows right; ${OVERLAY_CASES.length} overlay difference rows right; ${CREDIT_CASES.length} credit rows right; ${SUBITEM_CASES.length} sub-item rows right on both engines; ${EXCEL_CASES.length} exported-formula rows equal to the app in Excel's reading; ${EXPLAIN_CASES.length} explanation rows right; ${ENTRY_CASES.length + DISPLAY_CASES.length + MANUAL_CASES.length + NAME_CASES.length + DIMENSION_TOOL_CASES.length + PINNED_CASES.length + PICK_CASES.length} metric rows right; ${FORMULA_SYSTEM_CASES.length + CONSTANT_CASES.length} metric formula rows right (${FORMULA_SYSTEM_CASES.length} on both engines); ${COMPONENT_SYSTEM_CASES.length} component-formula, ${EXPLAIN_METRIC_CASES.length} metric popover and ${EXCEL_METRIC_CASES.length} metric export rows right; ${CLOSE_CASES.length} closed-spot rows right; ${PEN_CASES.length} pen rows right (Ortho on and off); ${TIP_CASES.length} cursor tip rows right, ${SCALE_UNDO_CASES.length} scale undo rows exact (undo and redo bit for bit, both engines); ${EQUIPMENT_CASES.length} equipment rows right (628 classes' mob and demob and 965 production formula cells equal to the workbook's); passed`,
);
console.log(`water and rain (D-1288): ${WATER_CASES.length} rows, all right`);
console.log(`dewatering wired (D-1331): ${DEWATER_CASES.length} rows, all right`);
console.log(`weather and pay items (D-1331): ${WEATHER_CASES.length} rows, all right`);
console.log(`legend rows (D-1405): ${LEGEND_CASES.length} sheets, every kind drawn has its row, all right`);
console.log(`viewport rows (D-1412): ${VIEWPORT_CASES.length} shapes and items and ${VIEWPORT_BOX_CASES.length} boxes, both engines equal and right`);
console.log(`viewport rows (D-1417): ${VIEWPORT_CROP_CASES.length} crop scales and ${VIEWPORT_GPS_CASES.length} GPS Export left-out shapes, both engines equal and right`);
console.log(`volumes panel rows (D-1534): ${VOLUMES_SHOWN_CASES.length} rows, a running Calculate never shows earlier figures as its own, all right`);
console.log(`framing rows (D-1503): ${FRAMING_CASES.length} rows, both engines equal and right`);
console.log(`price list pick rows (D-1528): ${PRICELIST_CASES.length} rows, conversions and money right`);
console.log(`batch grid rows (D-1531): ${BATCH_CASES.length} rows, paste, cell checks, mapping, keys and "Priced from" right`);
console.log(`viewport rows (D-1427): ${VIEWPORT_SUB_CASES.length} sub-item previews at each shape's own scale, equal to the stored engine and right`);
console.log(
  mcpRows.skipped
    ? `SKIPPED  MCP rows (D-1550): ${mcpRows.skipped}`
    : `MCP rows (D-1550): ${mcpRows.rows.length} items stored through the takeoff routes and read back through list_takeoff_items (${mcpRows.read_one} through get_takeoff_item) equal the browser's engine, the api's and the hand answers to the 4 places the tools give, units right`,
);
console.log(`change-set rows (D-1572, D-1573, D-1574): ${changeRows.checks} checks, ${changeRows.mcp_calls} MCP calls in the api's process (a set proposed, accepted, undone; proposed assemblies; the computed figures), all right`);
console.log(`general requirements, the six sheetless paths (D-1596): ${genreqRows.checks} checks, ${genreqRows.mcp_calls} MCP calls in the api's process (typed SF and LF lines never stale, a change set on one, a share bundle, package and folder undo, out of Unfiled, an assembly applied), all right`);
console.log(`general requirements over MCP (D-1613): ${genreqMcpRows.checks} checks, ${genreqMcpRows.mcp_calls} MCP calls in the api's process (the read, the change proposed, previewed, accepted and undone, the refusals), all right`);
console.log(`general requirements rows (F59 c1 and c4, D-1594, D-1592): ${GENREQ_CASES.length} rows, the five drivers, the weeks, the marker, burden once, the table check and the bid's gross-up, right to the cent`);
console.log(`general requirements rows (D-1607, D-1608, D-1612): ${GENREQ_RULE_CASES.length} rows of each kind in its column and of craft hours at the wage set, the laborer standing in and the workspace week, with the words that say which; ${STARTER_CASES.length} starter jobs (the lines made, on, off and waiting, the total and the totals by kind), right to the cent`);
console.log(`schedule rows (F61, D-1626): ${SCHEDULE_CASES.length} jobs, ${scheduleFigures} figures through the app's module (days from hours and production, overlaps, cures, lead times, crews and their cap, phases, part of the job, the three cases, typed days and links, a circle named), right to the day`);
console.log(`bid form rows (F60, D-1623): ${BIDFORM_CASES.length} forms, ${bidformFigures} figures through the grid's module (markups inside and under the items, both quantity rules, measuring lines, spread and pins, pay items, a deduct, an allowance, a typed price; the app's bond), and ${bidformRunner.figures} through the takeoff-runner (app ${bidformRunner.app_commit}), right to the cent`);
console.log(`general requirements in the runner (F59 c3 and c4, D-1594, D-1592): ${RUNNER_EXPECT.lines.length} lines of one bundle through the takeoff-runner (app ${runnerRows.app_commit}), Qty, Unit, state, the percent-of-bid line in its bid and every cent equal to the grid's engine and the hand answers`);
