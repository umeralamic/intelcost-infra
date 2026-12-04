# The hybrid: image tiles while moving, pdf.js once settled (SPEC, for the founder's approval)

Status: **spec only, not built** (D-1449 3, 2026-12-04). Replaces the draft `zoom_hybrid_images.DRAFT.md` as the
proposal to approve; the draft stays as its history. Nothing here is built until the founder says yes.

## Why now

D-1446 and D-1449 measured the founder's complaint (1.6 GB on staging) on production builds of the bench:
V-100 of a throwaway copy of P01 with C-200, C-100 and C-300 As drawn, 1440 x 900, Chrome's per-process memory
footprint (the same figure as Chrome's Task Manager). Before D-1449 (app 058bc98):

| Step | DPR 1: tab / GPU / Chrome total | DPR 2: tab / GPU / Chrome total |
|---|---|---|
| 3 overlays at Fit | 314 / 338 / 978 MB | 330 / 431 / 1,084 MB |
| 3 overlays zoomed in | 436 / 475 / 1,236 MB | 540 / 996 / 1,862 MB |
| no overlay, zoomed deep (control) | 294 / 425 / 1,046 MB | 291 / 579 / 1,194 MB |

After D-1449 1 and 2 (measured the same way): 3 overlays zoomed in 317 / 640 / 1,299 MB at DPR 1 (GPU at zoom not
attributable) and 320 / 611 / 1,271 MB zoomed deep at DPR 2; panned 319 / 359 / 1,020 MB (DPR 1) and 321 / 504 / 1,165 MB
(DPR 2). The tab is back at its bare-sheet level; Chrome's total zoomed with 3 overlays is still 1.0–1.3 GB, the GPU
process the larger part. Staging (no D-1446/D-1449) measured 286 / 527 / 1,147 MB zoomed deep at DPR 2 with 3 overlays and
peaked at 1,590 MB total (control panned, DPR 2).

The GPU process is the largest single part once zoomed: every canvas the sheet keeps (the bitmap cache, 256 MB
budget, held as GPU textures) and every composited layer. D-1449 1 and 2 (built alongside this spec) take the cheap part
of that out; the tables are in `intelcost-infra/morning-report-2026-12-04/sheet-memory/MEMORY.txt`. What is left is
structural: zooming and panning still lean on pdf.js redraws, each overlay is either a 2048 px picture (blurry zoomed)
or its PDF opened in the tab (about 50 MB parsed per overlay, the D-1446 regression D-1449 1 removed).

**Stage G (D-14) is not this.** Stage G drew the sheet from server tiles only and was shelved at 5.5 s to first paint
against 452 ms for pdf.js. The hybrid keeps pdf.js for the first paint and for the settled, sharp picture; the tiles are
only what the GPU scales while the view moves, and what an overlay shows. The 5.5 s path is never on screen first.

## What it is

1. **Made once, after upload.** When a page is ready (`render_status` ready, the fit image made), `worker-previews`
   queues a low-priority job that rasterises the page at two more levels beside today's 2048 px fit image:
   - **4096 px** across (sharp to about 70% at DPR 1 on a 34 in sheet), 1024 x 1024 tiles, about 12 tiles;
   - **8192 px** across (sharp to about 140%), 1024 x 1024 tiles, about 48 tiles.

   WebP, quality fixed, stored in the **upload bucket** beside the fit image, keyed by sheet and version so a new
   version never serves old tiles: `takeoff/{ws}/{project}/pages/{file}/{page}@{level}/{x}_{y}.webp`. The asset answer
   (`/drawing/asset`) carries a `tiles` block per sheet: the levels made, the tile size, a signed URL prefix (or the
   presigned URLs of a level on request). No tile is reference data (hard rule 15): it is the customer's page, in the
   customer's prefix, deleted with the drawing.
2. **First paint stays pdf.js** (D-14, D-100): the fit image, then pdf.js at the zoom on screen, as today.
3. **While the view moves** (wheel, pinch, the zoom menu's jump, a pan): the canvas shows the tiles of the smallest
   level at or above the screen's density, scaled by the GPU, the next level down under them. Only tiles touching the
   view plus a one-tile ring are fetched and decoded (`createImageBitmap`, off the main thread), into a tile LRU with its
   own byte budget (96 / 48 / 24 MB by `deviceMemory`). Above the 8192 level's density the 8192 tiles are stretched.
4. **Once the view settles** (the same `SETTLE_MS`), pdf.js redraws only the on-screen tiles at the screen's resolution
   (D-1449 2's window, capped at the screen) and the swap is one commit, as now. The tiles are the moving picture,
   never the settled one: "sharp at every zoom" (D-35) stands.
5. **Overlays use the overlay sheet's tiles,** not its PDF. As drawn: the overlay's tiles at the level the view needs,
   paper cleared and coloured once per tile and colour (D-1446 2's formula, kept per tile in the LRU), through the
   matrix at its opacity. Highlight changes keeps its PDF path for the settled difference (it needs both sheets' exact
   ink), and uses the tiles for its coarse picture. No overlay PDF is opened for As drawn at any zoom.
6. **Without tiles** (a page still preparing, a failed job, an old version), today's path, unchanged.

## What it does not change

- **Measuring and snapping: nothing.** Every shape is stored normalised to the page (0..1) and every quantity is
  computed from PDF coordinates (hard rule 3, the takeoff-core modules). Snap PDF reads the PDF's vectors through pdf.js
  (`snap/pdfSnapLines.ts`), Find Text and Auto Count read pdf.js text and vectors. Tiles are pixels for the eye only;
  nothing reads them. The QT is unaffected by construction and is still run to the cent.
- First paint, the fit image, the sheet switch and the prerender of neighbours.

## Expected memory (target: Chrome total under about 1 GB zoomed with 3 overlays)

Estimated from today's measured parts (the DPR 2 view is about 1,440 x 1,540 device px of sheet):

| Part, zoomed with 3 overlays, DPR 2 | Today (058bc98) | With D-1449 1+2 | Hybrid |
|---|---|---|---|
| Base raster: settled window and its on-screen copy | 2 x 35 MB | 2 x about 16 MB | 2 x about 16 MB |
| Base bitmap cache (GPU textures) | up to 230 MB | the fit frame and the frame on screen | the same |
| Base tiles while moving (2 levels x about 9 tiles x 4 MB) | none | none | about 72 MB, inside the tile LRU |
| Overlays As drawn | 3 PDFs open (about 150 MB) + 4 MP view | 2048 px fit blend only (blurry zoomed) | tiles, about 36 MB each decoded, inside the LRU (96 MB cap: about 1 level each) |
| Tile LRU budget (full / 8 GB / 4 GB) | none | none | 96 / 48 / 24 MB |

Expected Chrome total, zoomed with 3 overlays: **about 0.8–0.9 GB at DPR 1 and about 1.0–1.15 GB at DPR 2**: the tab
near its bare-sheet level plus the LRU (about 350–450 MB), the GPU process at its 3-overlay Fit level plus the visible
tiles' textures (about 450–600 MB at DPR 2), the browser process and helpers (about 200 MB, unchanged). Under 1 GB at
DPR 2 needs the LRU at its 8 GB budget (48 MB) and the 4096 level only for overlays; that is question 2 below. The step
0 proof is the same table as D-1449 2's (production build, DPR 1 and 2, tab, GPU and total), before and after.

## Storage, worker and upload-time cost per sheet

Measured on the bench's `worker-previews` for the draft (a dense 34 x 22 in electrical sheet, source 1.9 MB):

| Level | Raster | Encode | Stored |
|---|---|---|---|
| 2048 px, the fit image today | 0.61 s | 0.30 s | 277 KB |
| 4096 px, 12 tiles | 0.76 s | 0.86 s | 771 KB |
| 8192 px, 48 tiles | 1.69 s | 2.21 s | 1.8 MB |

- **Per sheet, extra:** about **5.5 s** of one `worker-previews` CPU and about **2.6 MB** stored (10 times the fit
  image). V-100-sized civil sheets (2448 x 1584 pt, 0.8–2.4 MB sources) are in the same range.
- **Per set:** 113 sheets, about 10 minutes of one worker and about 290 MB; 625 sheets (the bench's largest), about
  1 hour and 1.6 GB.
- **Upload-time cost: none on the estimator's path.** The job runs after the page is ready, at low priority behind the
  pages and fit images, so the upload, the split and the first open are as fast as today. Until a sheet's tiles land it
  uses today's path. Egress per zoom into one area: about 12 tiles, 1 MB or less.
- **Deletion:** deleting a drawing or a new version deletes or orphans the old version's tiles with it (the same purge
  as the fit image).

## Hours

| Part | Hours |
|---|---|
| `worker-previews` job: two levels, tiles, upload, retry, the purge with the drawing | 8 |
| api: the asset answer's `tiles` block, signing, a backfill command for existing sets (bench only until approved) | 5 |
| app: tile layer, tile LRU, level choice, the gesture-to-settle handover with D-100's one swap | 16 |
| app: overlays from tiles (As drawn paper clear per tile, Highlight changes' coarse picture), no overlay PDF in As drawn | 8 |
| proof: the memory table (DPR 1 and 2, with and without overlays), pixel compare at Fit / 100% / deep, pan frame times, the full QT, a browser smoke | 6 |
| **Total** | **about 43 hours** |

## Questions for the founder

1. **Approve the hybrid** as above, after D-1449 1 and 2's numbers?
2. **Levels:** 4096 and 8192 for every sheet, or 8192 only for the base and 4096 only for overlays (less storage, and
   the DPR 2 total nearer 1 GB)?
3. **When to make them:** every page as it is prepared, or only a set's pages once opened in takeoff (less storage
   for sets never measured)?
4. **Storage and CPU:** about 2.6 MB and 5.5 s per sheet (1.6 GB and an hour for a 625-sheet set) acceptable on every
   plan, or only on paid plans?
