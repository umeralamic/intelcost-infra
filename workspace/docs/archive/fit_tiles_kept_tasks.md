# F51 — Sharp fit picture from kept tiles (D-1470)

**Problem.** A re-open with the PDF already on disk takes 1.86 s from click to a sharp picture (D-1469 5): pdf.js opens the
file in 0.47 s and draws it in 1.17 s. Until then the canvas shows the 2048 px fit image, soft at a dense screen. F50's
4096 px tiles would be sharp at fit, but from S3 they take 1.4 s (median), no faster.

**Solution.** Keep each sheet's fit tiles (F50's 4096 level, 12 tiles of 1024 px, 0.2 to 1 MB) on disk with its PDF, and
draw them the moment a sheet opens; pdf.js takes over when its frame lands, as it does after a gesture.

## Decisions (D-1470)

1. **One kept record per sheet's fit tiles**, in the kept-files store (`core/files/keptFiles.ts`): key
   `fit-tiles/<sheet>|v<tile_version>|<width>`, the 12 WebP files end to end in one Blob, their byte lengths in the record
   (`parts`), so a tile is a slice of the Blob read from disk when drawn. Keyed by `tile_version`: a re-prepared or
   re-uploaded sheet is a new key and its old tiles are never read.
2. **Evicted with its PDF.** Every kept record names its group (the sheet's PDF key; a PDF is its own group). Past the
   250 MB cap whole groups go, least recently opened first (a group's last opening is its latest member's). Sign-out
   (the database deleted), a removed member and a deleted project (`pruneKeptFiles`, by workspace and project) take
   the tiles as they take the PDF: the record carries the same scope.
3. **Fetched beside the PDF**, never in its way: when the canvas opens a sheet and when a nearby sheet is fetched ahead
   (`sheetPrefetch`), if the sheet's tiles are made for its version (`zoom_tiles` in the asset answer) and not kept.
   Links from `GET …/sheet/<uuid>/zoom-tiles/<width>`; each tile through `readSheetFile` with that answer asked again as
   its fresh link, the same three tries and limits (a sheet being opened: the open-first, open-second, patient paces of
   D-1469; ahead: low priority, patient). Kept only once all 12 arrived. One fetch per sheet at a time; someone opening
   the sheet takes over a background one (D-1468 4).
4. **Shown while the sheet opens.** From the click until pdf.js's first frame of that sheet, the tile layer
   (`ZoomTileLayer`) shows the kept fit tiles over the whole page at any screen density (also below F50's 2560 px floor),
   without asking the api for links. They are decoded into canvases only while shown, on the CPU (`willReadFrequently`),
   so no GPU copy outlives them (F50b's leak); once pdf.js's frame covers the view the layer lets them go and empties the
   canvases (F50's release). Not kept yet: the layer shows them when the fetch lands, if pdf.js has not. Zoom and pan
   after that are F50 as before.
5. **Nothing else changes.** The settled sheet is pdf.js's frame, pixel for pixel; no new bytes held in memory (the
   slices are read from disk); the tiles' in-memory byte cache (`zoomTileBytes`) is not used for them.

## Proof (as asked)

Production build, bench, direct to S3, on-disk Chrome profile, throwaway copy of P01:
- 20 first-ever opens and 20 re-opens, before and after: click → sharp fit picture (the tiles covering, or pdf.js's
  frame, whichever first) and click → pdf.js's frame; median and slowest.
- Chrome total memory with three overlays at DPR 1 and 2 after 20 opens, before and after: at most +20 MB.
- The settled sheet pixel-identical to before at fit, 100 % and deep.
- A re-prepared sheet (pointed at another page's PDF, version bumped, tiles remade by the worker) shows its new tiles.
- Sign-out empties the store.
- How many sheets the 250 MB holds before and after (average PDF, average PDF + tiles).

## Files

app `core/files/keptFiles.ts` (group, parts, group eviction, `readKeptParts`), `features/takeoff/pdf/sheetTiles.ts`
(new: fetch and keep, read), `features/takeoff/pdf/sheetFiles.ts` (`noteSheetFiles` takes the sheet and its tiles),
`features/takeoff/pdf/sheetLinks.ts` (`readSheetFile` takes a renewer), `features/takeoff/pdf/sheetPrefetch.ts`,
`features/takeoff/pdf/use-page-raster.ts` (start the fetch on open), `features/takeoff/components/ZoomTileLayer.tsx`
(`opening`), `features/takeoff/components/SheetCanvas.tsx` (passes `opening`).
