// Framing members rows (F55, D-1503; docs/tasks/framing_members_tasks.md §6). Each row is one or more sections
// in feet (page x right, y down) with the members' direction in degrees (90: the members run down the page, so
// they are spaced across x), the item's framing settings as stored, and its slope factor.
//
// The browser runs them through the app's `lib/takeoff/framing` and the api's pass (drives/qt-framing-d1503.py)
// through `app/features/takeoff/framing.py`. Both must give the same groups (kind, cut length, count, pieces,
// bought, bought length, LF, BF) to 1e-9 and the same priced quantity, and both must give the hand-worked answer:
// `groups` as [kind, cut length ft, count in the drawing, bought, bought length ft], `lf` the bought LF, `money`
// the priced quantity times `price` to the cent. Row 8 (no price anywhere: "Missing price") is the api's costing,
// checked in the browser with the components (Block D), not here.

const rect = (w, h) => [[0, 0], [w, 0], [w, h], [0, h]];
const ROW1 = { ring: rect(20, 14), angleDeg: 90 };
const JOIST = { description: "2x10 #2 SYP joist", size: "2x10", spacing_in: 16, rounding: "2ft" };
const SLOPE_6_12 = Math.sqrt(1 + 0.5 * 0.5);

export const FRAMING_CASES = [
  { id: "framing-1-floor", sections: [ROW1], framing: JOIST, expect: { groups: [["member", 14, 16, 16, 14]], lf: 224 } },
  {
    id: "framing-1r-rim",
    sections: [ROW1],
    framing: { ...JOIST, rim: true },
    expect: { groups: [["member", 14, 16, 16, 14], ["rim", 20, 2, 2, 20]], lf: 264 },
  },
  {
    id: "framing-2-sloped",
    sections: [{ ring: rect(20, 12), angleDeg: 90 }],
    framing: { description: "2x8 rafter", size: "2x8", spacing_in: 24, rounding: "2ft", sloped: true, overhang_ft: 1 },
    pitch: SLOPE_6_12,
    expect: { groups: [["member", 16, 11, 11, 16]], lf: 176 },
  },
  {
    id: "framing-2n-sloped-unrounded",
    sections: [{ ring: rect(20, 12), angleDeg: 90 }],
    framing: { description: "2x8 rafter", size: "2x8", spacing_in: 24, rounding: "none", sloped: true, overhang_ft: 1 },
    pitch: SLOPE_6_12,
    expect: { groups: [["member", 13 * SLOPE_6_12, 11, 11, 13 * SLOPE_6_12]], lf: 11 * 13 * SLOPE_6_12 },
  },
  {
    id: "framing-3-truss-no-size",
    sections: [{ ring: rect(40, 30), angleDeg: 90 }],
    framing: { description: "Roof truss", spacing_in: 24, pricing: "piece" },
    price: 185,
    expect: { groups: [["member", 30, 21, 21, 30]], lf: 630, money: 3885, bf: null },
  },
  {
    id: "framing-4-steel-joist",
    sections: [{ ring: rect(48, 25), angleDeg: 90 }],
    framing: { description: "18K5 steel joist", size: "18K5", spacing_in: 48, bearing_in: 4, pricing: "lf" },
    price: 14.5,
    expect: { groups: [["member", 25 + 8 / 12, 13, 13, 25 + 8 / 12]], lf: 13 * (25 + 8 / 12), money: 4838.17, bf: null },
  },
  {
    id: "framing-5-l-shape",
    sections: [{ ring: [[0, 0], [20, 0], [20, 10], [10, 10], [10, 20], [0, 20]], angleDeg: 90 }],
    framing: JOIST,
    expect: { groups: [["member", 20, 8, 8, 20], ["member", 10, 8, 8, 10]], lf: 240 },
  },
  {
    id: "framing-6-opening",
    sections: [{ ...ROW1, openings: [[[7, 2], [10, 2], [10, 12], [7, 12]]] }],
    framing: { ...JOIST, doubling: "double" },
    expect: {
      groups: [["member", 14, 14, 14, 14], ["member", 2, 4, 4, 2], ["trimmer", 14, 4, 4, 14], ["header", 4, 4, 4, 4]],
      lf: 196 + 8 + 56 + 16,
    },
  },
  {
    id: "framing-7-piece",
    sections: [ROW1],
    framing: { ...JOIST, waste_pct: 10, pricing: "piece" },
    price: 25,
    expect: { groups: [["member", 14, 16, 18, 14]], lf: 252, bf: 420, money: 450 },
  },
  {
    id: "framing-7-mbf",
    sections: [ROW1],
    framing: { ...JOIST, waste_pct: 10, pricing: "mbf" },
    price: 900,
    expect: { groups: [["member", 14, 16, 18, 14]], lf: 252, bf: 420, money: 378 },
  },
  {
    id: "framing-9-stock",
    sections: [{ ring: rect(20, 7), angleDeg: 90 }],
    framing: { description: "2x8 joist", size: "2x8", spacing_in: 16, rounding: "ft", stock_ft: 14, pricing: "piece" },
    price: 16,
    expect: { groups: [["member", 7, 16, 8, 14]], lf: 112, money: 128 },
  },
  {
    id: "framing-9-stock-lf",
    sections: [{ ring: rect(20, 7), angleDeg: 90 }],
    framing: { description: "2x8 joist", size: "2x8", spacing_in: 16, rounding: "ft", stock_ft: 14, pricing: "lf" },
    expect: { groups: [["member", 7, 16, 8, 14]], lf: 112 },
  },
  // No direction: along the first segment (x), so the members are 20' long, spaced across 14'.
  {
    id: "framing-first-segment",
    sections: [{ ring: rect(20, 14) }],
    framing: JOIST,
    expect: { groups: [["member", 20, 12, 12, 20]], lf: 240 },
  },
];

export async function runFraming(page) {
  return page.evaluate(async (cases) => {
    const f = await import("/src/lib/takeoff/framing/index.ts");
    return cases.map((c) => {
      try {
        const s = f.settingsOf(c.framing, c.pitch ?? null);
        const pieces = f.layout(c.sections, s);
        const groups = f.groups(pieces, s);
        const totals = f.totals(groups, pieces);
        const priced = groups.map((g) => f.priced(g, c.framing.pricing ?? "piece"));
        return {
          groups: groups.map((g) => [g.kind, g.lengthFt, g.count, g.pieces, g.bought, g.boughtLengthFt, g.lf, g.bf]),
          totals: [totals.pieces, totals.lf, totals.bf, totals.members],
          priced: priced.map((p) => [p.quantity, p.unit]),
        };
      } catch (error) {
        return { error: String(error?.message ?? error) };
      }
    });
  }, FRAMING_CASES);
}

const close = (a, b) => (a === null || b === null ? a === b : typeof a === "number" && typeof b === "number" && Math.abs(a - b) < 1e-9);
const same = (a, b) =>
  Array.isArray(a) && Array.isArray(b)
    ? a.length === b.length && a.every((x, i) => same(x, b[i]))
    : typeof a === "number" || typeof b === "number"
      ? close(a, b)
      : a === b;

export function checkFraming(answers, python, wrong, disagree) {
  const api = new Map((python ?? []).map((r) => [r.id, r]));
  for (const [i, c] of FRAMING_CASES.entries()) {
    const web = answers?.[i];
    const py = api.get(c.id);
    if (!web || web.error) {
      wrong.push(`${c.id}: browser ${web?.error ?? "no answer"}`);
      continue;
    }
    if (!py || py.error) {
      wrong.push(`${c.id}: api ${py?.error ?? "no answer"}`);
      continue;
    }
    for (const field of ["groups", "totals", "priced"]) {
      if (!same(web[field], py[field])) disagree.push(`${c.id}.${field}: browser ${JSON.stringify(web[field])}, api ${JSON.stringify(py[field])}`);
    }
    const got = web.groups.map(([kind, length, count, , bought, boughtLength]) => [kind, length, count, bought, boughtLength]);
    if (!same(got, c.expect.groups)) wrong.push(`${c.id}: groups ${JSON.stringify(got)}, expected ${JSON.stringify(c.expect.groups)}`);
    if (!close(web.totals[1], c.expect.lf)) wrong.push(`${c.id}: ${web.totals[1]} LF, expected ${c.expect.lf}`);
    if (c.expect.bf !== undefined && !close(web.totals[2], c.expect.bf)) wrong.push(`${c.id}: ${web.totals[2]} BF, expected ${c.expect.bf}`);
    if (c.expect.money !== undefined) {
      const money = Math.round(web.priced.reduce((sum, [quantity]) => sum + quantity * c.price, 0) * 100) / 100;
      if (!close(money, c.expect.money)) wrong.push(`${c.id}: $${money}, expected $${c.expect.money}`);
    }
  }
}
