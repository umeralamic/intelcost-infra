# F50 — Hybrid zoom images (tasks)

Spec: [drafts/zoom_hybrid_images.SPEC.md](drafts/zoom_hybrid_images.SPEC.md) (approved, D-1453). How it is built: D-1463.
Bench only until the founder approves staging. Each part is pushed after its proof; a checkpoint after each.

| Part | What | Proof | State |
|---|---|---|---|
| 1 | `worker-previews` tile job (`make_zoom_tiles`): the sheet's one-page PDF rasterised at 4096 and 8192 px, 1024 px WebP tiles under `{sheet}/v{n}/tiles/{width}/{x}_{y}.webp`; `drawing_sheet.zoom_tiles` (JSONB, migration); a version change while it runs clears what it wrote | tiles made for a throwaway set, counts and sizes, timing per sheet, a re-prepare clears them | done, pushed f655255 (D-1463 10) |
| 2 | api: `POST drawing/zoom-tiles` (ordered sheets, priorities, 30 min de-dup); `SheetAssets.zoom_tiles`; `GET drawing/sheet/{sheet}/zoom-tiles/{width}` (signed URLs); the backfill command | unauthorized, not found and second-tenant cases; the backfill run on the bench without the founder's protected projects | done, pushed f655255; backfill queued 613 sheets 03:07:44 UTC (D-1463 10) |
| 3 | app: tile layer while the view moves, tile LRU (96/48/24 MB by deviceMemory), level choice, the hand-over to pdf.js at settle with D-100's one swap | memory table DPR 1 and 2; pixel compare at Fit/100 %/deep; pan frame times | built with 4, committed locally; memory +100-180 MB zoomed (D-1463 Q5); optimisation pass (D-1464): tiles only while moving, bytes-only LRU 48/64 MB, CPU tile canvases, motion level ≤ 2x stretch; within +50 MB zoomed, not panned; the founder chose the GPU tile canvases (D-1465): done, pushed app 2b2fb7e |
| 4 | app: overlays As drawn from tiles (paper cleared per tile and colour), Highlight changes' coarse picture from tiles, no overlay PDF in As drawn | overlays sharp at 100/200/400 %; memory with 3 overlays; full QT; browser smoke | built with 3; Highlight changes coarse stays on fit images (D-1463 Q4); committed locally, not pushed (Q5); D-1464: 4096 level up to 70 % zoom, bytes fetched at once, the sharp canvas on the CPU; done, pushed app 2b2fb7e (D-1465) |
