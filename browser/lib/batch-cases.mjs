// The batch grid's rows (F57 C, D-1531; docs/tasks/material_lists_tasks.md §3.2, §3.3) and "Priced from <list>" (E),
// through the app's own `lib/estimate/batchRows` and `lib/estimate/componentDisplay` in the page. Each row is data: an
// operation, its input and the answer worked by hand. The batch's saving, undo and the project's order are the api's
// (drives/qt-pricelists-d1531.py).

const NODES = [
  { uuid: "n22", code: "22", name: "Plumbing" },
  { uuid: "n2202", code: "22.02", name: "Domestic Water" },
  { uuid: "n220203", code: "22.02.03", name: "PVC Pipe" },
  { uuid: "n0601", code: "06.01", name: "Rough Carpentry" },
];

const ROW = { name: "", size_spec: "", manufacturer: "", product: "", sku: "", node: "", unit_price: "", sell_unit: "", takeoff_unit: "", coverage: "", round_whole: "", waste_pct: "", fittings_pct: "", supplier: "", quote_ref: "", quote_date: "", valid_until: "", note: "", url: "" };
const row = (fields) => ({ ...ROW, ...fields });

export const BATCH_CASES = [
  // Excel's clipboard: tabs between cells, CRLF between rows, a quoted cell holding a tab, a line break and "" quotes;
  // the trailing line break and a blank line are dropped.
  { id: "batch-1-paste-cells", op: "pasteCells", input: 'a\tb\r\n"x\ty\nz ""q"""\t2\r\n\r\n', expect: [["a", "b"], ['x\ty\nz "q"', "2"]] },
  // Two rows of three cells pasted into row 1 (0-based), column 6 (cost): row 1 and a new row 2 get cost, buy unit
  // and takeoff unit; the grid grows from 2 rows to 3.
  {
    id: "batch-2-paste-into",
    op: "pasteInto",
    input: { rows: 2, at: { row: 1, col: 6 }, cells: [["12.50", "stick", "LF"], ["8", "EA", ""]] },
    expect: { rows: 3, cells: [["unit_price", 1, "12.50"], ["sell_unit", 1, "stick"], ["takeoff_unit", 1, "LF"], ["unit_price", 2, "8"], ["sell_unit", 2, "EA"]] },
  },
  // A clean row: no problems. Classification by code with dots, units in lower case, a coverage for SF in a SHEET.
  { id: "batch-3-clean", op: "problems", input: row({ name: "Plywood", node: "22.02.03", unit_price: "$1,042.00", sell_unit: "sheet", takeoff_unit: "sf", coverage: "32" }), expect: [] },
  // Each cell check: no description, a cost that is not one, an unknown buy unit, coverage needed (LF in a BLOB, no
  // coverage typed), a code not found, round up not yes or no, a bad waste, a date that does not exist, a link that
  // is not http.
  {
    id: "batch-4-every-check",
    op: "problems",
    input: row({ unit_price: "abc", sell_unit: "BLOB", takeoff_unit: "LF", node: "99.99", round_whole: "maybe", waste_pct: "-1", quote_date: "2026-02-30", url: "ftp://x" }),
    expect: ["name", "unit_price", "sell_unit", "coverage", "node", "round_whole", "waste_pct", "quote_date", "url"],
  },
  // Coverage needed: the takeoff unit (LF) differs from a known buy unit (BOX) and no coverage is typed.
  { id: "batch-5-coverage-needed", op: "problems", input: row({ name: "Screws", unit_price: "20", sell_unit: "BOX", takeoff_unit: "LF" }), expect: ["coverage"] },
  // A blank row has no problems (it is not saved).
  { id: "batch-6-blank", op: "problems", input: row({}), expect: [] },
  // The classification found by code ("22 02 03", "22.02.03 PVC"), by a path's last part, or not at all (a name
  // two nodes share is never guessed: none here share one).
  { id: "batch-7-node-finder", op: "findNode", input: ["22 02 03", "22.02.03 PVC pipe", "Plumbing › Domestic Water", "Rough carpentry", "Nowhere"], expect: ["n220203", "n220203", "n2202", "n0601", null] },
  // A CSV's headings guessed: Description, Unit (the buy unit), Unit Price (cost), Mfr, Category (classification);
  // "Remarks" is the note; "Color" is ignored. A heading kept from the last import wins ("Size" kept as SKU).
  {
    id: "batch-8-mapping",
    op: "guessMapping",
    input: { headings: ["Description", "Unit", "Unit Price", "Mfr", "Category", "Remarks", "Color", "Size"], kept: { Size: "sku" } },
    expect: { Description: "name", Unit: "sell_unit", "Unit Price": "unit_price", Mfr: "manufacturer", Category: "node", Remarks: "note", Color: "", Size: "sku" },
  },
  // Records by the mapping: a record with nothing mapped is left out (2 of 3 kept), numbers kept as text.
  {
    id: "batch-9-map-records",
    op: "mapRecords",
    input: { records: [{ D: "Pipe", P: 30 }, { D: "", P: "" }, { D: "Elbow", P: "2.5" }], mapping: { D: "name", P: "unit_price" } },
    expect: [["Pipe", "30"], ["Elbow", "2.5"]],
  },
  // The key a row prices: an item already in a list with the same description and size (case and spaces folded),
  // else a new item when IntelCost has nothing close.
  {
    id: "batch-10-suggest-key",
    op: "suggestKey",
    input: { rows: [row({ name: "PVC  pipe", size_spec: "2 IN" }), row({ name: "Zebra widget", size_spec: "x" })], existing: [{ mat_key: "item:abc", name: "pvc pipe", size_spec: "2 in" }] },
    expect: [["existing", "item:abc"], ["new", null]],
  },
  // A row as the api takes it: the cost without $ and commas, units upper case, dates in ISO, round up on by default,
  // the link dated today, the node and list as confirmed.
  {
    id: "batch-11-row-to-price",
    op: "rowToPrice",
    input: row({ name: " Plywood ", size_spec: "4x8", unit_price: "$1,042.50", sell_unit: "sheet", takeoff_unit: "sf", coverage: "32", quote_date: "1/15/2026", url: "https://x.example/q" }),
    expect: { mat_key: "item:new", name: "Plywood", unit_price: 1042.5, sell_unit: "SHEET", takeoff_unit: "SF", coverage: 32, quote_date: "2026-01-15", round_whole: true, classification_ref_id: "n220203", list_uuid: "L1", links: [{ label: "Supplier sheet", url: "https://x.example/q", checked_on: "2026-12-20" }] },
  },
  // "Priced from <list>" (D-1531 6): a named list's and Workspace prices' basis, the rest kept; IntelCost's and a
  // project price unchanged.
  {
    id: "batch-12-priced-from",
    op: "pricedFrom",
    input: [
      { price_source: "workspace", price_basis: "Price list ABC Supply 2026 Q1 · Quote, ABC · 2026-01-15" },
      { price_source: "workspace", price_basis: "Workspace price · Pat, 2026-12-01" },
      { price_source: "intelcost", price_basis: "IntelCost price · 2026.4 · grade B" },
      { price_source: "project", price_basis: "Project price · Pat, 2026-12-01" },
    ],
    expect: ["Priced from ABC Supply 2026 Q1 · Quote, ABC · 2026-01-15", "Priced from Workspace prices · Pat, 2026-12-01", "IntelCost price · 2026.4 · grade B", "Project price · Pat, 2026-12-01"],
  },
];

export async function runBatch(page) {
  return page.evaluate(
    async ({ cases, nodes }) => {
      const b = await import("/src/lib/estimate/batchRows.ts");
      const d = await import("/src/lib/estimate/componentDisplay.ts");
      const find = b.nodeFinder(nodes);
      return cases.map((c) => {
        try {
          switch (c.op) {
            case "pasteCells":
              return b.pasteCells(c.input);
            case "pasteInto": {
              const grid = b.pasteInto(Array.from({ length: c.input.rows }, b.blankRow), c.input.at, c.input.cells);
              return { rows: grid.length, cells: c.expect.cells.map(([f, r]) => [f, r, grid[r][f]]) };
            }
            case "problems":
              return b.rowProblems(c.input, find).map((p) => p.field);
            case "findNode":
              return c.input.map((t) => find(t)?.uuid ?? null);
            case "guessMapping":
              return b.guessMapping(c.input.headings, c.input.kept);
            case "mapRecords":
              return b.mapRecords(c.input.records, c.input.mapping).map((r) => [r.name, r.unit_price]);
            case "suggestKey":
              return c.input.rows.map((r) => {
                const k = b.suggestKey(r, c.input.existing, []);
                return [k.kind, k.kind === "new" ? null : k.matKey];
              });
            case "rowToPrice": {
              const p = b.rowToPrice(c.input, "item:new", find(c.input.node)?.uuid ?? "n220203", "L1", "2026-12-20");
              return Object.fromEntries(Object.keys(c.expect).map((k) => [k, p[k]]));
            }
            case "pricedFrom":
              return c.input.map((x) => d.pricedFrom(x));
            default:
              return { error: `unknown op ${c.op}` };
          }
        } catch (error) {
          return { error: String(error?.message ?? error) };
        }
      });
    },
    { cases: BATCH_CASES, nodes: NODES },
  );
}

export function checkBatch(answers, wrong) {
  for (const [i, c] of BATCH_CASES.entries()) {
    const a = answers?.[i];
    if (a === undefined || (a && !Array.isArray(a) && a.error)) {
      wrong.push(`${c.id}: ${a?.error ?? "no answer"}`);
      continue;
    }
    const want = c.op === "pasteInto" ? { rows: c.expect.rows, cells: c.expect.cells } : c.expect;
    // A mapping is heading to field, whatever the order its keys come in (a kept heading is placed first).
    const sorted = (o) => (o && !Array.isArray(o) && typeof o === "object" ? Object.fromEntries(Object.entries(o).sort(([x], [y]) => (x < y ? -1 : 1))) : o);
    const got = c.op === "guessMapping" ? sorted(a) : a;
    const expected = c.op === "guessMapping" ? sorted(want) : want;
    if (JSON.stringify(got) !== JSON.stringify(expected)) wrong.push(`${c.id}: ${JSON.stringify(a)}, expected ${JSON.stringify(want)}`);
  }
}
