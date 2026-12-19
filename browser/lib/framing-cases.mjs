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

// D-1508: a drawn member sets the direction and one member's station; the others at ± k × spacing strictly inside the
// section, and one at each edge. Every row above with the members down the page (90°), drawn again with the line on
// the old start edge (the section's greatest x, which is its least v at 90°), must give the same answer.
const greatestX = (sections) => Math.max(...sections.flatMap((s) => s.ring.map((p) => p[0])));
for (const c of [...FRAMING_CASES]) {
  if (!c.sections.every((s) => s.angleDeg === 90)) continue;
  const x = greatestX(c.sections);
  FRAMING_CASES.push({
    ...c,
    id: `${c.id}-drawn-edge`,
    sections: c.sections.map(({ angleDeg: _angle, ...s }) => ({ ...s, line: [[x, 0], [x, 1]] })),
  });
}
// Off-centre: the 20' x 14' floor, members down the page through x = 10.5. Stations at x = 10.5 ± k x 16" strictly
// inside (k = -7..7: x = 1.1667 .. 19.8333, 15 members) and one at each edge (x = 0, x = 20); x = 19.8333 is 2" from
// the edge member at x = 20 and goes (D-1510): 16 members, 14' each.
FRAMING_CASES.push({
  id: "framing-drawn-off-centre",
  sections: [{ ring: rect(20, 14), line: [[10.5, 0], [10.5, 1]] }],
  framing: JOIST,
  expect: { groups: [["member", 14, 16, 16, 14]], lf: 224 },
});
// At 30 degrees: the same floor turned 30 degrees, the line 0.5' in from its first long side and along it. In the
// section's own frame: stations 0.5 + k x 16" strictly inside 0..14 (k = 0..10, 11 members) and the two edges;
// 13.8333 is 2" from the edge at 14 and goes (D-1510): 12 members, 20' each (rounded up to the next 2 ft: 20).
const turn30 = ([x, y]) => [x * Math.cos(Math.PI / 6) - y * Math.sin(Math.PI / 6), x * Math.sin(Math.PI / 6) + y * Math.cos(Math.PI / 6)];
FRAMING_CASES.push({
  id: "framing-drawn-30deg",
  sections: [{ ring: rect(20, 14).map(turn30), line: [turn30([0, 0.5]), turn30([1, 0.5])] }],
  framing: JOIST,
  expect: { groups: [["member", 20, 12, 12, 20]], lf: 240 },
});

// D-1510: a station closer than 4" to an edge member goes; the edge member stays. The 20' x 14' floor, members down
// the page. A line 1" in from x = 0: that station goes, x = 1/12 + k x 16" for k = 1..14 (to 18.75) and the two edges,
// 16 members. A line 6" in: it stays, x = 0.5 + k x 16" for k = 0..14 (to 19.1667) and the two edges, 17 members.
FRAMING_CASES.push(
  {
    id: "framing-gap-1in",
    sections: [{ ring: rect(20, 14), line: [[1 / 12, 0], [1 / 12, 1]] }],
    framing: JOIST,
    expect: { groups: [["member", 14, 16, 16, 14]], lf: 224 },
  },
  {
    id: "framing-gap-6in",
    sections: [{ ring: rect(20, 14), line: [[0.5, 0], [0.5, 1]] }],
    framing: JOIST,
    expect: { groups: [["member", 14, 17, 17, 14]], lf: 238 },
  },
);

// D-1510 split lines: every member crossing one is cut there into pieces, each with its own bearing, minimum and
// rounding. A 20' x 28' floor, members down the page (28' each, 16 of them at 16").
const SPLIT_FLOOR = { ring: rect(20, 28), angleDeg: 90 };
const TAN30 = Math.tan(Math.PI / 6);
FRAMING_CASES.push(
  // Split at y = 12: every 28' member is a 12' and a 16'.
  {
    id: "framing-split-28-at-12",
    sections: [{ ...SPLIT_FLOOR, splits: [[[-1, 12], [21, 12]]] }],
    framing: JOIST,
    expect: { groups: [["member", 16, 16, 16, 16], ["member", 12, 16, 16, 12]], lf: 448 },
  },
  // At 30 degrees, y = 10 + x tan 30: the member at x is cut at that y, both pieces rounded up to the next 2 ft
  // (x = 0: 10 + 18; x = 17.33: 20.007 so 22, and 7.993 so 8; ...). Worked by hand: 22 x3, 20 x2, 18 x6, 16 x5,
  // 14 x5, 12 x5, 10 x3, 8 x3; 478 LF.
  {
    id: "framing-split-30deg",
    sections: [{ ...SPLIT_FLOOR, splits: [[[-2, 10 - 2 * TAN30], [22, 10 + 22 * TAN30]]] }],
    framing: JOIST,
    expect: {
      groups: [
        ["member", 22, 3, 3, 22],
        ["member", 20, 2, 2, 20],
        ["member", 18, 6, 6, 18],
        ["member", 16, 5, 5, 16],
        ["member", 14, 5, 5, 14],
        ["member", 12, 5, 5, 12],
        ["member", 10, 3, 3, 10],
        ["member", 8, 3, 3, 8],
      ],
      lf: 478,
    },
  },
  // Split at y = 12 with an opening x 7..10, y 14..20: the members at x = 8 and 9.33 are 0..14 and 20..28, the first
  // cut at 12 (12 + 2 + 8); the other 14 are 12 + 16; the two trimmers (x = 7 and 10, 0..28) cut at 12 too (D-1511:
  // 12 + 16 each) and two headers of 3' (4'), doubled.
  {
    id: "framing-split-opening",
    sections: [{ ...SPLIT_FLOOR, openings: [[[7, 14], [10, 14], [10, 20], [7, 20]]], splits: [[[-1, 12], [21, 12]]] }],
    framing: { ...JOIST, doubling: "double" },
    expect: {
      groups: [["member", 16, 14, 14, 16], ["member", 12, 16, 16, 12], ["member", 8, 2, 2, 8], ["member", 2, 2, 2, 2], ["trimmer", 16, 4, 4, 16], ["trimmer", 12, 4, 4, 12], ["header", 4, 4, 4, 4]],
      lf: 224 + 192 + 16 + 4 + 64 + 48 + 16,
    },
  },
  // D-1511: a split through the opening, y = 17. The members at x = 8 and 9.33 stop at the opening (0..14 and 20..28),
  // so the line misses them: 14 and 8. The other 14 are 17 + 11 (18 and 12 at the next 2 ft). The trimmers run the
  // full 28' beside the opening and are cut there too: 18 + 12 each, doubled; the headers stay whole (3', 4').
  {
    id: "framing-split-trimmers",
    sections: [{ ...SPLIT_FLOOR, openings: [[[7, 14], [10, 14], [10, 20], [7, 20]]], splits: [[[-1, 17], [21, 17]]] }],
    framing: { ...JOIST, doubling: "double" },
    expect: {
      groups: [["member", 18, 14, 14, 18], ["member", 14, 2, 2, 14], ["member", 12, 14, 14, 12], ["member", 8, 2, 2, 8], ["trimmer", 18, 4, 4, 18], ["trimmer", 12, 4, 4, 12], ["header", 4, 4, 4, 4]],
      lf: 252 + 28 + 168 + 16 + 72 + 48 + 16,
    },
  },
  // Two split lines, y = 10 and y = 20: 10 + 10 + 8.
  {
    id: "framing-split-two",
    sections: [{ ...SPLIT_FLOOR, splits: [[[-1, 10], [21, 10]], [[-1, 20], [21, 20]]] }],
    framing: JOIST,
    expect: { groups: [["member", 10, 32, 32, 10], ["member", 8, 16, 16, 8]], lf: 448 },
  },
);

// D-1510 as stored: each section read from its shape_meta (page 0..1, the page `page` feet across and down) with the
// item's Direction, by the app's `sectionFrom` and the api's `section_from`. Clear sets `framing_cleared`: no members,
// no components, whatever the Direction. Its Undo is the shape_meta as it was: the drawn rows' answer again.
const metaFloor = (meta, direction, w = 20, h = 14) => ({ direction, sections: [{ ring: rect(w, h), page: [w, h], meta }] });
const OFF_CENTRE_LINE = [[10.5 / 20, 0], [10.5 / 20, 1 / 14]];
const SPLIT_12 = [[-1 / 20, 12 / 28], [21 / 20, 12 / 28]];
FRAMING_CASES.push(
  { id: "framing-clear", ...metaFloor({ framing_line: OFF_CENTRE_LINE, framing_cleared: true }, "draw"), framing: JOIST, expect: { groups: [], lf: 0 } },
  { id: "framing-clear-horizontal", ...metaFloor({ framing_cleared: true, framing_splits: [SPLIT_12] }, "horizontal"), framing: JOIST, expect: { groups: [], lf: 0 } },
  // D-1511: Clear keeps the split lines; the member drawn again after it (framing_cleared gone) is split at 12 as before.
  {
    id: "framing-clear-redraw-keeps-splits",
    ...metaFloor({ framing_line: [[10.5 / 20, 0], [10.5 / 20, 1 / 28]], framing_splits: [SPLIT_12] }, "draw", 20, 28),
    framing: JOIST,
    expect: { groups: [["member", 16, 16, 16, 16], ["member", 12, 16, 16, 12]], lf: 448 },
  },
  { id: "framing-clear-undo",...metaFloor({ framing_line: OFF_CENTRE_LINE }, "draw"), framing: JOIST, expect: { groups: [["member", 14, 16, 16, 14]], lf: 224 } },
  // Split lines are stored with the section: at Vertical, then at 24" (11 members), each still 12 + 16.
  { id: "framing-meta-split", ...metaFloor({ framing_splits: [SPLIT_12] }, "vertical", 20, 28), framing: JOIST, expect: { groups: [["member", 16, 16, 16, 16], ["member", 12, 16, 16, 12]], lf: 448 } },
  {
    id: "framing-meta-split-24in",
    ...metaFloor({ framing_splits: [SPLIT_12] }, "vertical", 20, 28),
    framing: { ...JOIST, spacing_in: 24 },
    expect: { groups: [["member", 16, 11, 11, 16], ["member", 12, 11, 11, 12]], lf: 308 },
  },
);

// D-1514: pieces shorter than the minimum length packed into boards of it, first fit decreasing, per kind across the
// item; a packed group's sixth entry is what its board is cut to. Rounding none, so a 3' run is a 3' piece.
const EXACT = { ...JOIST, rounding: "none", min_length_ft: 8 };
FRAMING_CASES.push(
  // 16 members of 3': two to an 8' board, 8 boards.
  { id: "framing-pack-3ft", sections: [{ ring: rect(20, 3), angleDeg: 90 }], framing: EXACT, expect: { groups: [["member", 8, 8, 8, 8, [3, 3]]], lf: 64 } },
  // 16 of 4.9' and 16 of 3' (two sections): each 4.9' opens a board, each 3' fills one (4.9 + 3 + 2 cuts <= 8; D-1516:
  // 5 + 3 no longer fits with the cut between): 16 boards.
  {
    id: "framing-pack-mixed",
    sections: [{ ring: rect(20, 4.9), angleDeg: 90 }, { ring: rect(20, 3), angleDeg: 90 }],
    framing: EXACT,
    expect: { groups: [["member", 8, 16, 16, 8, [4.9, 3]]], lf: 128 },
  },
  // 15 of 3' (18.67' wide): 7 boards of two and one of one.
  {
    id: "framing-pack-odd",
    sections: [{ ring: rect(56 / 3, 3), angleDeg: 90 }],
    framing: EXACT,
    expect: { groups: [["member", 8, 1, 1, 8, [3]], ["member", 8, 7, 7, 8, [3, 3]]], lf: 64 },
  },
  // At or above the minimum: bought as before.
  { id: "framing-pack-long", sections: [{ ring: rect(20, 10), angleDeg: 90 }], framing: EXACT, expect: { groups: [["member", 10, 16, 16, 10]], lf: 160 } },
  // Cut from 16' stock: 8 boards of 8', two to a stock piece, 4 bought.
  { id: "framing-pack-stock", sections: [{ ring: rect(20, 3), angleDeg: 90 }], framing: { ...EXACT, stock_ft: 16 }, expect: { groups: [["member", 8, 8, 4, 16, [3, 3]]], lf: 64 } },
);

// D-1516: short pieces packed on their exact cut length, a 1/8" saw cut for each cut (one between each two pieces, one
// after the last unless they fill the board exactly); rounding is the board's.
FRAMING_CASES.push(
  // 16 of 2.6': three to an 8' board (7.8' + 3 cuts = 7.83'), 5 boards and one of one.
  {
    id: "framing-pack-kerf",
    sections: [{ ring: rect(20, 2.6), angleDeg: 90 }],
    framing: EXACT,
    expect: { groups: [["member", 8, 1, 1, 8, [2.6]], ["member", 8, 5, 5, 8, [2.6, 2.6, 2.6]]], lf: 48 },
  },
  // The same with rounding up to the next 2 ft: the pieces stay 2.6' (rounded they were 4', two to a board).
  {
    id: "framing-pack-kerf-rounded",
    sections: [{ ring: rect(20, 2.6), angleDeg: 90 }],
    framing: { ...JOIST, min_length_ft: 8 },
    expect: { groups: [["member", 8, 1, 1, 8, [2.6]], ["member", 8, 5, 5, 8, [2.6, 2.6, 2.6]]], lf: 48 },
  },
  // 5' + 3' = 8' exactly, but the cut between them takes 1/8": they no longer share (16 boards of 5', 8 of 3' x2).
  {
    id: "framing-pack-kerf-tight",
    sections: [{ ring: rect(20, 5), angleDeg: 90 }, { ring: rect(20, 3), angleDeg: 90 }],
    framing: EXACT,
    expect: { groups: [["member", 8, 8, 8, 8, [3, 3]], ["member", 8, 16, 16, 8, [5]]], lf: 192 },
  },
  // The D-1514 smoke: a 3.3' x 10' area, members across it, rounding to the foot, minimum 8': 9 pieces of 3.3' (4' when
  // rounded), two to a board as before: 4 boards and one of one, 40 LF.
  {
    id: "framing-pack-smoke-d1514",
    sections: [{ ring: rect(3.3, 10), angleDeg: 0 }],
    framing: { ...JOIST, rounding: "ft", min_length_ft: 8 },
    expect: { groups: [["member", 8, 1, 1, 8, [3.3]], ["member", 8, 4, 4, 8, [3.3, 3.3]]], lf: 40 },
  },
);

// D-1514 doubles: one more copy of the nearest member's run, a thickness over (1 1/2" for a 2x).
FRAMING_CASES.push(
  // Row 1's floor (16 of 14') with a double at the member at x = 8: 17.
  { id: "framing-double", sections: [{ ...ROW1, doubles: [[8, 7]] }], framing: JOIST, expect: { groups: [["member", 14, 17, 17, 14]], lf: 238 } },
  // Two at x = 8 and one at the last member (x = 20, drawn inside): 19.
  { id: "framing-double-three", sections: [{ ...ROW1, doubles: [[8, 7], [8, 7], [20, 7]] }], framing: JOIST, expect: { groups: [["member", 14, 19, 19, 14]], lf: 266 } },
  // Split at 12 on the 20' x 28' floor, a double at x = 8: its run's two pieces again, 17 of each.
  {
    id: "framing-double-split",
    sections: [{ ...SPLIT_FLOOR, splits: [[[-1, 12], [21, 12]]], doubles: [[8, 5]] }],
    framing: JOIST,
    expect: { groups: [["member", 16, 17, 17, 16], ["member", 12, 17, 17, 12]], lf: 476 },
  },
  // As stored: `framing_doubles` on the page (0..1), read by sectionFrom / section_from.
  { id: "framing-double-meta", ...metaFloor({ framing_doubles: [[8 / 20, 7 / 14]] }, "vertical"), framing: JOIST, expect: { groups: [["member", 14, 17, 17, 14]], lf: 238 } },
);

// D-1518 blocking, bridging and hangers. Row 1's floor: 16 members at 16" O.C., 15 bays of 16" less 1 1/2" = 14.5".
const BLOCK = 14.5 / 12;
const OPENING_6 = [[[7, 2], [10, 2], [10, 12], [7, 12]]];
const ROW6_GROUPS = [["member", 14, 14, 14, 14], ["member", 2, 4, 4, 2], ["trimmer", 14, 4, 4, 14], ["header", 4, 4, 4, 4]];
FRAMING_CASES.push(
  // One mid-span row: 15 blocks of 14.5", no rounding on a block (cut to the gap).
  { id: "framing-block-mid", sections: [ROW1], framing: { ...JOIST, blocking: "solid" }, expect: { groups: [["member", 14, 16, 16, 14], ["block", BLOCK, 15, 15, BLOCK]], lf: 224 + 15 * BLOCK } },
  // Bought in 8' boards: 15 cuts of 14.5" pack 6 to a board, so 3 boards (6, 6 and 3 cuts).
  {
    id: "framing-block-mid-min",
    sections: [ROW1],
    framing: { ...JOIST, blocking: "solid", min_length_ft: 8 },
    expect: { groups: [["member", 14, 16, 16, 14], ["block", 8, 1, 1, 8, [BLOCK, BLOCK, BLOCK]], ["block", 8, 2, 2, 8, [BLOCK, BLOCK, BLOCK, BLOCK, BLOCK, BLOCK]]], lf: 248 },
  },
  // Every 4' along the 14' span: rows at 4, 8 and 12, so 45 blocks.
  { id: "framing-block-every-4", sections: [ROW1], framing: { ...JOIST, blocking: "solid", blocking_mid: false, blocking_every_ft: 4 }, expect: { groups: [["member", 14, 16, 16, 14], ["block", BLOCK, 45, 45, BLOCK]], lf: 224 + 45 * BLOCK } },
  // Along the split line at y = 6 only: the members break 8' and 6', one row of 15 blocks on the line.
  {
    id: "framing-block-split",
    sections: [{ ...ROW1, splits: [[[0, 6], [20, 6]]] }],
    framing: { ...JOIST, blocking: "solid", blocking_mid: false, blocking_splits: true },
    expect: { groups: [["member", 8, 16, 16, 8], ["member", 6, 16, 16, 6], ["block", BLOCK, 15, 15, BLOCK]], lf: 224 + 15 * BLOCK },
  },
  // Metal bridging: 1 per bay per row, EA, no length.
  { id: "framing-bridging", sections: [ROW1], framing: { ...JOIST, blocking: "metal", blocking_description: "TB16 bridging" }, expect: { groups: [["member", 14, 16, 16, 14], ["bridging", 0, 15, 15, 0]], lf: 224 } },
  // Hangers at the 3' x 10' opening's headers: the 4 tail joists (2' each) land on a header at one end, 4 EA.
  { id: "framing-hanger-opening", sections: [{ ...ROW1, openings: OPENING_6 }], framing: { ...JOIST, doubling: "double", hanger: "LUS210" }, expect: { groups: [...ROW6_GROUPS, ["hanger", 0, 4, 4, 0]], lf: 276 } },
  // Also at rim: 32 rim ends (14 full members x 2, 4 tails x 1) plus the 4 header ends, 36 EA.
  {
    id: "framing-hanger-rim",
    sections: [{ ...ROW1, openings: OPENING_6 }],
    framing: { ...JOIST, doubling: "double", hanger: "LUS210", hanger_rim: true },
    expect: { groups: [...ROW6_GROUPS, ["hanger", 0, 36, 36, 0]], lf: 276 },
  },
);

export async function runFraming(page) {
  return page.evaluate(async (cases) => {
    const f = await import("/src/lib/takeoff/framing/index.ts");
    return cases.map((c) => {
      try {
        const s = f.settingsOf(c.framing, c.pitch ?? null);
        // D-1510: a row with a Direction reads each section from its shape_meta, as the sheet does.
        const sections =
          c.direction === undefined
            ? c.sections
            : c.sections.map((x) => f.sectionFrom(x.ring, x.openings ?? [], x.meta, c.direction, (px, py) => [px * x.page[0], py * x.page[1]])).filter(Boolean);
        const pieces = f.layout(sections, s);
        const groups = f.groups(pieces, s);
        const totals = f.totals(groups, pieces);
        const priced = groups.map((g) => f.priced(g, c.framing.pricing ?? "piece"));
        return {
          groups: groups.map((g) => [g.kind, g.lengthFt, g.count, g.pieces, g.bought, g.boughtLengthFt, g.lf, g.bf, g.cuts]),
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
    // A packed board (D-1514) says what it is cut to as a sixth entry.
    const got = web.groups.map(([kind, length, count, , bought, boughtLength, , , cuts]) => (cuts ? [kind, length, count, bought, boughtLength, cuts] : [kind, length, count, bought, boughtLength]));
    if (!same(got, c.expect.groups)) wrong.push(`${c.id}: groups ${JSON.stringify(got)}, expected ${JSON.stringify(c.expect.groups)}`);
    if (!close(web.totals[1], c.expect.lf)) wrong.push(`${c.id}: ${web.totals[1]} LF, expected ${c.expect.lf}`);
    if (c.expect.bf !== undefined && !close(web.totals[2], c.expect.bf)) wrong.push(`${c.id}: ${web.totals[2]} BF, expected ${c.expect.bf}`);
    if (c.expect.money !== undefined) {
      const money = Math.round(web.priced.reduce((sum, [quantity]) => sum + quantity * c.price, 0) * 100) / 100;
      if (!close(money, c.expect.money)) wrong.push(`${c.id}: $${money}, expected $${c.expect.money}`);
    }
  }
}
