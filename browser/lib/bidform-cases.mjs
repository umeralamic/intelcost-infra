/**
 * Bid Form rows (F60, D-1623; the plan §4.4, §17): the owner's items priced from the estimate's lines by the app's own
 * `computeBidForm` over its own `computeBid`, so the bond is the app's (grossed up, D-933). Test figures, not a starter set: every line,
 * quantity and price here is invented. Hand-worked:
 *
 * Six items linked to six lines and a 6,000.00 mobilization; overhead 20 %, bond 1.5 %. Direct cost 183,237.49, overhead
 * 36,647.50, subtotal 219,884.99, ÷ 0.985 = 223,233.49 (bond 3,348.50). Mobilization with its markups: 7,309.65.
 *   spread, per-unit rule   the owner's quantities 5,000 on 4,750.50; 18,000 on 17,200; 4,200 on 4,190.40: 232,327.28
 *   spread, keep my total   the same prices over the owner's quantities: 223,295.28, all of it rounding (61.79)
 *   mobilization an item    an item of its own at 7,309.65: 231,946.89
 *   mobilization left out   215,923.84 on the form at takeoff quantities, 224,637.24 at the owner's
 *   lines under the items   items 190,661.41, overhead 38,132.28, bond 3,484.17: 232,277.86
 * The others are their own small jobs, with the working beside each.
 */

const SIX = [
  ["1", "LS", 1, 1, 8000],
  ["2A", "SF", 1, 1, 2.5],
  ["2B", "SF", 5000, 4750.5, 5225.55],
  ["3", "SF", 12000, 12000, 13200],
  ["4", "SF", 18000, 17200, 146200],
  ["5", "SF", 4200, 4190.4, 4609.44],
];
const linked = (item, counts = null) => ({ bidItem: item, disposition: "linked", counts });
const line = (key, unit, qty, cost, more = {}) => ({ key, parent: null, name: key, unit, qty, cost, home: "base", general: false, link: null, ...more });
const item = (key, unit, ownerQty, more = {}) => ({ key, section: "base", number: key, description: key, unit, ownerQty, takesSpread: true, qtyMode: "auto", ...more });
const BASE = { key: "base", name: "Base Bid", kind: "base", addsToTotal: true };
const six = (settings, mob) => ({
  rates: { overheadPct: 20, bondPct: 1.5 },
  settings,
  sections: [BASE],
  items: [...SIX.map(([n, u, owner]) => item(n, u, owner)), ...(mob === "item" ? [item("M", "LS", 1)] : [])],
  lines: [...SIX.map(([n, u, , q, cost]) => line(`l${n}`, u, q, cost, { link: linked(n) })), line("mob", "LS", 1, 6000, { general: true, link: mob === "item" ? linked("M") : mob === "out" ? { bidItem: null, disposition: "left_out", counts: null, reason: "by others" } : null })],
});

export const BIDFORM_CASES = [
  { id: "bf-inside-spread-a", ...six({}), expect: { bid: 223233.49, total: 232327.28, "tie.onForm": 223233.49, "tie.quantity": 8923.68, "tie.rounding": 170.11, "unit.1": 10076.13, "unit.2A": 3.15, "unit.2B": 1.39, "unit.3": 1.39, "unit.4": 10.71, "unit.5": 1.39, "total.4": 192780, finished: true, walk: true } },
  { id: "bf-inside-spread-b", ...six({ rule: "b" }), expect: { total: 223295.28, "tie.quantity": 0, "tie.rounding": 61.79, "unit.2B": 1.32, "unit.4": 10.23, "unit.5": 1.38, walk: true } },
  { id: "bf-inside-mobitem-a", ...six({}, "item"), expect: { total: 231946.89, "tie.quantity": 8631.48, "tie.rounding": 81.92, "total.M": 7309.65, walk: true } },
  { id: "bf-inside-leftout-a", ...six({}, "out"), expect: { total: 224637.24, "tie.onForm": 215923.84, "tie.leftOut": 7309.65, finished: true, walk: true } },
  { id: "bf-bottom-spread-a", ...six({ markups: "bottom" }), expect: { items: 190661.41, "bottom.overhead": 38132.28, "bottom.bond": 3484.17, total: 232277.86, "unit.1": 8270.82, "unit.4": 8.79, walk: true } },
  // A 1,200 SF sidewalk with its prep and cure as sub-items in SF: 1,200 measured, never 3,600. 7,200.00 over 1,200.
  {
    id: "bf-measuring-sub-items",
    items: [item("7", "SF", 1200)],
    lines: [line("walk", "SF", 1200, 6000, { link: linked("7") }), line("prep", "SF", 1200, 720, { parent: "walk" }), line("cure", "SF", 1200, 480, { parent: "walk" })],
    expect: { "qty.7": 1200, "unit.7": 6, total: 7200, "flags.7": "", finished: true, walk: true },
  },
  // Three lines of its own in SF: nobody has said which measures it, so there is no quantity and no price.
  { id: "bf-measuring-three-lines", items: [item("7", "SF", 1200)], lines: ["walk", "prep", "cure"].map((k) => line(k, "SF", 1200, 2400, { link: linked("7") })), expect: { "qty.7": null, "unit.7": null, "flags.7": "choose_lines", "tie.waiting": 7200, total: 0, finished: false, walk: true } },
  { id: "bf-measuring-one-chosen", items: [item("7", "SF", 1200)], lines: ["walk", "prep", "cure"].map((k) => line(k, "SF", 1200, 2400, { link: linked("7", k === "walk") })), expect: { "qty.7": 1200, "unit.7": 6, total: 7200, finished: true, walk: true } },
  // 120 CY of concrete for an item in SF at 4 in. thick: 81 SF a CY. 24,300.00 ÷ 9,720 = 2.50.
  { id: "bf-measuring-factor", items: [item("8", "SF", 9720, { qtyMode: "factor", factor: 81 })], lines: [line("conc", "CY", 120, 24300, { link: linked("8") })], expect: { "qty.8": 9720, "unit.8": 2.5, total: 24300, walk: true } },
  { id: "bf-measuring-unit", items: [item("8", "SF", 9720)], lines: [line("conc", "CY", 120, 24300, { link: linked("8") })], expect: { "qty.8": null, "flags.8": "unit_mismatch", finished: false, walk: true } },
  // One general requirement over two base sections by what their items cost: 9,000 × 300 / 450 and 150 / 450.
  {
    id: "bf-spread-two-base",
    sections: [BASE, { ...BASE, key: "two", name: "Base Bid 2" }],
    items: [item("1", "LS", 1), item("2", "LS", 1, { section: "two" })],
    lines: [line("a", "LS", 1, 300000, { link: linked("1") }), line("b", "LS", 1, 150000, { home: "two", link: linked("2") }), line("gr", "LS", 1, 9000, { general: true })],
    expect: { "spread.1": 6000, "spread.2": 3000, "section.base": 306000, "section.two": 153000, total: 459000, walk: true },
  },
  {
    id: "bf-spread-pinned",
    sections: [BASE, { ...BASE, key: "two", name: "Base Bid 2" }],
    items: [item("1", "LS", 1), item("2", "LS", 1, { section: "two" })],
    lines: [line("a", "LS", 1, 300000, { link: linked("1") }), line("b", "LS", 1, 150000, { home: "two", link: linked("2") }), line("gr", "LS", 1, 9000, { general: true, link: { bidItem: null, disposition: "spread", counts: null, pin: "base" } })],
    expect: { "spread.1": 9000, "spread.2": 0, "section.base": 309000, "section.two": 150000, total: 459000, walk: true },
  },
  // Pay item 10 × 1,000.00 after profit: 1,000 + 10 % = 1,100; + 10,000 = 11,100; ÷ 0.985 = 11,269.04 (bond 169.04). The
  // owner's price stands, so the bond on it is in the other item: 1,269.04.
  {
    id: "bf-pay-item",
    rates: { profitPct: 10, bondPct: 1.5 },
    payItems: 10000,
    items: [item("1", "LS", 1), item("P", "LF", 10, { payItem: true, typedUnitPrice: 1000 })],
    lines: [line("a", "LS", 1, 1000, { link: linked("1") })],
    expect: { bid: 11269.04, "total.P": 10000, "total.1": 1269.04, "tie.payItems": 10000, total: 11269.04, finished: true, walk: true },
  },
  // A deductive alternate holding 20,000.00 of the base bid's work at 10 % profit: its section reads −22,000.00 and adds
  // nothing to the form's total, the base bid's 110,000.00.
  {
    id: "bf-deduct",
    rates: { profitPct: 10 },
    sections: [BASE, { key: "alt", name: "Deduct 1", kind: "alternate", alternateKind: "deductive", addsToTotal: false }],
    items: [item("1", "LS", 1), item("D1", "LS", 1, { section: "alt" })],
    lines: [line("a", "LS", 1, 100000, { link: linked("1") }), line("d", "LS", 1, 20000, { home: "alt", link: linked("D1") })],
    expect: { "unit.D1": 22000, "section.alt": -22000, "section.base": 110000, total: 110000, walk: true },
  },
  // The same alternate taken: it adds, so the form reads 110,000.00 less 22,000.00, and its tie-out ends there too.
  {
    id: "bf-deduct-taken",
    rates: { profitPct: 10 },
    sections: [BASE, { key: "alt", name: "Deduct 1", kind: "alternate", alternateKind: "deductive", addsToTotal: true }],
    items: [item("1", "LS", 1), item("D1", "LS", 1, { section: "alt" })],
    lines: [line("a", "LS", 1, 100000, { link: linked("1") }), line("d", "LS", 1, 20000, { home: "alt", link: linked("D1") })],
    expect: { "section.alt": -22000, total: 88000, "tie.estimate": 88000, "tie.total": 88000, walk: true },
  },
  // An allowance of 5,000.00 stands as it is; a line nobody has placed waits: 800.00 at cost, 880.00 with its profit.
  {
    id: "bf-allowance-and-waiting",
    rates: { profitPct: 10 },
    items: [item("1", "LS", 1), item("A", "LS", 1, { fixedAmount: 5000 })],
    lines: [line("a", "LS", 1, 10000, { link: linked("1") }), line("x", "EA", 4, 800)],
    expect: { "total.A": 5000, "total.1": 11000, total: 16000, "tie.waiting": 880, waitingCost: 800, waitingLines: 1, finished: false, walk: true },
  },
  // A typed unit price of 9.00 for 100 SF that came to 8.00: 100.00 of the total is the typed price's.
  { id: "bf-typed-price", items: [item("1", "SF", 100, { typedUnitPrice: 9 })], lines: [line("a", "SF", 100, 800, { link: linked("1") })], expect: { "unit.1": 9, total: 900, "tie.typed": 100, walk: true } },
];

// Every form is also written as its two workbooks (D-1625): each formula, read as Excel reads it from the cells it names,
// gives the figure stored beside it; the form's total is the app's; the owner's copy has one sheet and no word of ours.
for (const c of BIDFORM_CASES) c.expect.workbook = "";

/** Run in the page: each case through the app's modules, flattened to the keys `expect` names. */
export const runBidForm = async (cases) => {
  const bf = await import("/src/lib/estimate/bidForm.ts");
  const bs = await import("/src/lib/estimate/bidSummary.ts");
  const wbm = await import("/src/lib/estimate/bidFormWorkbook.ts");
  const xf = await import("/src/lib/estimate/exportFormulas.ts");
  /** What is wrong in a form's workbooks, or "". */
  const bookFaults = (form, sections, items, lines) => {
    const bad = [];
    for (const copy of ["owner", "working"]) {
      const wb = wbm.buildBidFormWorkbook({ copy, project: "P", currency: "USD", sections, items, form, kindOf: (s) => s.kind, flagsOf: (p) => p.flags.join(","), lines: lines.map((l) => ({ key: l.key, name: l.name, package: "", unit: l.unit, qty: l.qty, place: "", reason: null })), logoRow: false });
      if (wb.SheetNames.join() !== (copy === "owner" ? "Bid form" : "Bid form,Lines,Tie-out")) bad.push(`${copy}: sheets ${wb.SheetNames}`);
      for (const name of wb.SheetNames) {
        const ws = wb.Sheets[name];
        // A range as its cells, so the reader sees what Excel adds; a cell with a formula is worked out, never read.
        const wide = (f) => f.replace(/([A-Z]+)(\d+):([A-Z]+)(\d+)/g, (_, a, r1, z, r2) => {
          const col = (x) => [...x].reduce((t, ch) => t * 26 + ch.charCodeAt(0) - 64, 0);
          const out = [];
          for (let c = col(a); c <= col(z); c++) for (let r = +r1; r <= +r2; r++) out.push(`${String.fromCharCode(64 + c)}${r}`);
          return out.join(",");
        });
        const read = (ref) => (ws[ref] === undefined ? 0 : ws[ref].f ? value(ws[ref].f) : ws[ref].t === "n" ? ws[ref].v : 0);
        const value = (f) => xf.evaluateCellFormula(wide(f), (ref) => read(ref));
        let formulas = 0;
        for (const [ref, cell] of Object.entries(ws)) {
          if (ref.startsWith("!") || !cell.f) continue;
          formulas += 1;
          const got = value(cell.f);
          if (got === null || Math.abs(got - cell.v) >= 0.005) bad.push(`${copy} ${name} ${ref} =${cell.f}: ${got}, stored ${cell.v}`);
        }
        const cells = Object.entries(ws).filter(([ref]) => !ref.startsWith("!"));
        if (formulas === 0) bad.push(`${copy} ${name}: no formula`);
        if (name === "Bid form") {
          const at = cells.find(([, c]) => c.v === "Bid form total")?.[0].slice(1);
          const last = ws[`${copy === "owner" ? "F" : "H"}${at}`];
          if (!last || Math.abs(last.v - form.total) >= 0.005) bad.push(`${copy}: total ${last?.v}, the form's ${form.total}`);
        }
        if (copy === "owner" && cells.some(([, c]) => typeof c.v === "string" && /takeoff|cost|spread|line/i.test(c.v))) bad.push("owner: a word of the takeoff");
      }
    }
    return bad.join(" | ");
  };
  const cost = (x) => ({ labor: x, material: 0, equipment: 0, subcontract: 0, disposal: 0, item: x });
  return cases.map((c) => {
    const lines = c.lines.map((l) => ({ ...l, cost: cost(l.cost) }));
    const direct = bs.toCents(lines.reduce((t, l) => t + l.cost.item, 0));
    const rates = { ...bs.NO_BID_RATES, ...(c.rates ?? {}) };
    const totals = { directCost: direct, materialCost: 0, laborCost: direct, payItems: c.payItems ?? 0 };
    const bid = bs.computeBid(totals, rates);
    const sections = c.sections ?? [{ key: "base", name: "Base Bid", kind: "base", addsToTotal: true }];
    const form = bf.computeBidForm({ settings: { markups: "inside", rule: "a", rounding: "cents", tolerancePct: 5, ...(c.settings ?? {}) }, sections, items: c.items, lines, bid, totals, rates });
    const t = form.tieOut;
    const out = { bid: bid.total, total: form.total, finished: form.finished, waitingCost: form.waitingCost, waitingLines: form.waitingLines.length, items: form.sections[0].itemsTotal };
    // The tie-out walks from the estimate to the form's total, to the cent, in every section that has one, and the
    // sections that add end on the form's own total.
    out.walk = Math.abs(t.total - form.total) < 0.005 && form.sections.every((s) => { const w = s.tieOut; return Math.abs(w.estimate - w.leftOut - w.waiting - w.onForm) < 0.005 && Math.abs(w.onForm + w.quantity + w.rounding + w.typed + w.markups - w.total) < 0.005; });
    out.workbook = bookFaults(form, sections, c.items, lines);
    for (const [k, v] of Object.entries(t)) out[`tie.${k}`] = v;
    for (const s of form.sections) {
      out[`section.${s.key}`] = s.total;
      for (const b of s.bottom) out[`bottom.${b.key}`] = b.owner;
      for (const i of s.items) Object.assign(out, { [`unit.${i.key}`]: i.unitPrice, [`total.${i.key}`]: i.total, [`qty.${i.key}`]: i.takeoffQty, [`spread.${i.key}`]: i.spread, [`flags.${i.key}`]: i.flags.join(",") });
    }
    return out;
  });
};
