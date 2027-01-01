# Release notes for testers

What a tester sees change, newest first. Each entry names its decisions in `DECISIONS.md`.

## For the next tester candidate (in preparation, 2026-12-30)

Lines for the candidate after `e57cc04` / `d995ed5`; they go out with it, not before.

**What's new**

- **Assemblies price from your price lists.** A material in an assembly can be picked from a price list, like a material
  on an item; where the assembly is linked, that material is priced through the project's price-list order, with the
  price's source shown. Assemblies saved before keep pricing as they did (D-1571).
- **A line with no sheet.** A row inserted on Estimating no longer borrows a sheet: it has none, it sits in no sheet's
  Takeoff panel, and Estimating's Sheet filter gained a **No sheet** choice that shows such lines (D-1585). General
  requirements built from the job's duration are coming behind this (F59); nothing of them shows yet (D-1590).

## Tester candidate: framing, price lists and sharper sheets (2026-12-20; updated 2026-12-30)

Prepared for the promotion of `umer-dev` to staging at api `e57cc04` and app `d995ed5` (the points without F58, whose
code is dark and goes with its own note). The tester text, the smoke checklist and Abdullah's note are in
`intelcost-infra/morning-report-2026-12-20/`, outside git (D-1259).

**Before promotion (added 2026-12-31; changed 2027-01-01, D-1583):** no fixture-suite run is required for this
staging promotion. It rests on the quantity table, the staging smoke checklist and the founder's own checks. The full
run restored from `fixtures-archive-2026-09-28` (`./fx-suite.sh release`, D-814, D-1057; `docs/tasks/SINCE_ARCHIVE.md`)
is parked until the founder asks for it, and is raised once more only when a production promotion is planned. For the
record: none was done for the 2026-12-09 promotion or for this package; the last run covering every fixture was
2026-11-16/17 (116 of 165 passed), the last `release` 2026-11-07, the last run of any kind 2026-11-24; the step, what it
takes (about 4 hours clean, 7 to 9 with reruns; the bench up and idle; the fx database rebuilt; the fixtures already
known to need updates) and where it runs are section 0 of Abdullah's note in that folder.

**What's new**

- **Framing members.** Draw an area in the new **Framing members** mode, then click **Draw member** and two points along
  one joist, rafter or stud; IntelCost fills the area at your spacing and shows each member's length. Turn them, cut
  openings (trimmers and headers added), split them, add blocking, bridging and hangers; on Estimating the members are
  priced like any other component (D-1503 to D-1518, D-1522).
- **Price lists.** More than one price list per workspace, for example one per supplier; each project picks which lists
  it uses and in what order; every price shows where it came from (D-1528 to D-1531).
- **Add many prices at once.** Paste rows from a spreadsheet, or pick a CSV or Excel file; the columns are guessed,
  rows that need fixing are marked, the mapping is remembered; a batch can be undone (D-1531).
- **Cost components in the measurement dialog,** with an **Other** kind that starts at 1 LS (D-1494, D-1496, D-1497).

**What changed**

- **Sheets open faster and stay sharp** when you zoom, and open sharp straight away when you come back (D-1453,
  D-1463, D-1470, D-1471, D-1474 to D-1479, D-1524).
- **Overlays stay crisp** at deep zoom, and "As drawn" can take a colour (D-1446, D-1474 to D-1479).
- **Dot patterns now show.** Stippled paving and legend boxes show their dots, as the PDF does (D-1480, D-1519, D-1520).
- **Smoother zoom:** the wheel zooms where the cursor is, and the status bar has a zoom menu (D-1490, D-1493, D-1500 to
  D-1502).
- **Auto Count's panel** looks like the other panels, with four cards a row and more than one selection (D-1498,
  D-1499).
- **Price labels** say where each price came from: typed on the item, your workspace list, or the IntelCost price
  (D-1506).
- **Downloads recover** from a dropped connection instead of starting over (D-1525).
- **Whose work:** a picker in place of "Show all" lists one person's work in the panels (D-1515).
- **Bid packages.** The Sheets panel lists the markings of the package you're on, with "N on other packages" under a
  sheet that has more; the status line says when the package hides marks; another package's eye draws its markings
  faded, for reference only (D-1539).
- **Print matches the sheet:** the package you're on at full strength, a reference package faded, the others left off;
  Only mine and Fade others followed; a footer names the bid package and what was faded or left off (D-1540 to D-1542).
- **Shared equipment pool:** usage overrides set before this release should be re-checked; an older Calculate could
  remove them, now fixed (D-1538).

## Tester candidate: panels, utilities and sheets (2026-11-13)

Tagged `tester-candidate-2026-11-13`. A fixture-suite pass on the test laptop was the condition for testers when this
was written (D-1057); since 2027-01-01 (D-1583) a staging promotion rests on the quantity table, the staging smoke
checklist and the founder's own checks instead.

**Takeoff and Sheets panels**

- **New look.** Panel text is Times New Roman by default, items 12 px, sub-items and cost components 11 px (Settings ›
  Panel text still changes it). Lines run the panel's full width and sub-item rows fit their text (D-1236, D-1241).
- **Right-click instead of ⋮.** An item's whole menu, and a cost row's Edit and Delete, are on the right-click; the row
  says "Right-click for options" on hover, and a long press opens it on touch. A greyed menu entry says why under its
  label (D-1238, D-1240, D-1249).
- **Selection.** A selected item is a pale blue tint with bold dark text; the open sheet is a pale orange row with an
  accent bar on the panel's left edge. In the Sheets panel both run the full row, however deep the sheet is nested
  (D-1247, D-1240, D-1257).
- **Sheet icon.** A drawing sheet with its title block on the right, square corners (D-1256).
- **Others' work.** "Show all" (on by default) shows or hides other people's folders, items, sub-items and cost rows in
  both panels; their markings stay on the drawing (D-1233).
- **Layers.** Bid packages keep the order they were made in; move one up or down in the Bid package list, or drag it in
  Estimating's tabs, and the order is the same everywhere (D-1239).

**Utilities and earthwork**

- **Inputs apart from priced lines.** Drawn runs and structures sit in "Utility Inputs › Sanitary / Storm / Water…";
  Calculate's priced lines sit in "Utilities › …", by pipe size then depth. Utility Inputs and "Grading Inputs" (the
  earthwork inputs, was "Earthwork Markups") are at the bottom of both views, Grading Inputs last. A project made
  before this shows a "Move inputs to Utility Inputs" banner: one click, and Undo puts them back (D-1242, D-1247,
  D-1253).
- **Codes.** A utility run or structure takes its system's Division 33 code (Water, Sanitary Sewer, Storm Drainage…);
  a code you set by hand is kept. Classification shows a Utility Inputs group too (D-1245, D-1253).
- **Descriptions.** After each run's and structure's name, in grey: `6" PVC SDR-26 · C10`, `48" round MH · rim 9.00 ·
  C10`. It follows the settings and shows wherever a run is picked (D-1250).
- **Resume on another sheet.** Resume works on any sheet with a scale; a run continued on another sheet is "SS-1 · C11",
  marked "Continues SS-1", starting at SS-1's end invert. A sheet with no scale offers "Set scale first"; a detail
  sheet asks before continuing (D-1243, D-1246).
- **Names with their sheet.** Lines made once per sheet or site carry it ("Strip topsoil (6") – C16"); a pipe on more
  than one sheet carries each sheet. Existing projects take the new names at their next Calculate (D-1248).
- **Depth and pricing.** Every gravity run is priced at its own depth (D-1229); unit costs show 2 decimals (4 below
  $1), sales tax at the city's rate (D-1138 to D-1140); a Soil Import buys what its fill type names (D-1135, D-1136).
- **Jobs across sheets.** A job (several sheets or a stitched site) is calculated and re-struck as one (D-1133, D-1137).

**Drawing and sheets**

- **Dimensions** stay readable at any zoom: line, heads and text capped, the label along the line (D-1232).
- **Overlay**, first slice: compare two sheets As drawn or with changes highlighted (D-1231).
- **Sheet preparation** retries a passing network or storage error (after 30 s, 2 min and 5 min) before "Couldn't
  prepare this page" (D-1255).
- **New project** asks Currency, Measurement system, Scope of Work and Project Notes (D-1220 to D-1226).

**When testing**

- A page that shows "Couldn't prepare this page" after several minutes is a real failure: report it with the file.
- The Move inputs banner appears only on projects made before this build.

## Disposal, haul trucks and clearing (2026-11-07)

- **Saved estimates: tipping becomes Disposal.** A saved estimate's tipping (dump) fees become their own
  "Disposal" cost kind on the line's next Calculate, and the line's total may change then (D-1029, D-1035).
  Disposal is untaxed unless it is ticked in the Bid Summary's tax ticks; it has its own report and export column.
- **Dump sites.** A company keeps its dump sites (materials taken, fee by the load, LCY, ton, free or paying us,
  distance); each disposal line takes the lowest total of fee and trucking and shows the runner-up. With no site, the
  library's fallback fee is used and a large line is flagged "Check dump fee" until a site is chosen or the fee
  confirmed (D-1035, D-1043).
- **Haul trucks on a cycle.** Trucks off site are counted from a load, dump, dump-queue and travel cycle over the
  haul distance, a setting of its own apart from the mob distance; "Haul distance not set" flags a line without one.
  The Equipment settings show the truck's payload, speeds, dump time and the new dump queue / scale time (D-1035,
  D-1043).
- **Cut to export.** Cut that leaves the site is priced as excavate-and-load straight into the haul trucks, with the
  loader paced to its trucks (D-1037).
- **Clearing.** Medium and heavy clearing run heavier crews and machines than light; the clearing debris haul-off is
  loaded by a wheel loader, so the loader is costed (D-1039, D-1043).
- **Small quantities.** A small line whose work a machine already on the project can do is priced on that machine's
  own hours with no rental minimum or mob, marked "By machines on site" (D-1040).
