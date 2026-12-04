# F46 addition — the overlay's "As drawn" colour (D-1446)

**Status:** picked up 2026-12-04. **Repos:** app (the api field is in: `OverlaySettings.drawn_color`, api `9a50da5`).
**Decision:** D-1446 2.

## Problem → solution

An estimator comparing two sheets in "As drawn" sees the overlay's ink in the drawing's own black, so it blends into the
sheet under it. → A colour for the overlay's ink, picked beside Opacity, saved with the overlay.

## What it does

1. In the overlay bar (`OverlayViewBar.tsx`), next to Opacity, a small colour swatch. Clicking it opens a palette:
   **Original** (the default: today's look, unchanged), **Red**, **Blue**, **Green**, **Magenta**, **Orange**, **Black**.
   The swatch and palette show only in **As drawn**; **Highlight changes** stays exactly as it is.
2. The colour takes the overlay's dark ink; paper (white) stays transparent; opacity applies on top, as today.
3. **Saved per overlay** in `overlay.drawn_color` (`"red" | "blue" | "green" | "magenta" | "orange" | "black"`,
   null = Original), through the same save as the opacity (`PUT` of the overlay settings), with the same rule: the
   value shown wins while a save is in flight, saves go one at a time, no jump back (D-1305). Undo takes a colour
   change back, as for opacity.
4. **Performance:** recoloured once when the colour changes and cached with the drawn picture (D-1310's `DrawnBlend`
   path in `OverlayLayer.tsx`); no work per frame, pan or zoom.
5. **Memory (the founder, 2026-12-04, replacing "no higher than today"):** staging already has D-1310 and the founder
   saw 1.6 GB there. **Target, on a production build (`app-prod`), the IntelCost tab alone (Chrome's Task Manager
   row for the tab, not the GPU or browser process): 600–800 MB with 1–2 overlays, under 1 GB with 3.** The
   measurements show the tab apart from Chrome's GPU and browser processes, and say which part of the 1.6 GB is the
   tab. Fixes to cover:
   - overlays drawn only as on-screen tiles at screen resolution;
   - pictures freed when they leave the screen, when an overlay closes and when the sheet changes;
   - one blended copy per overlay, not several;
   - pdf.js caches and GPU textures released;
   - no full-sheet picture kept at full resolution.
   Proof adds: memory back to the bare-sheet level after every overlay is closed.
7. **The overlay row's label (the founder, 2026-12-04):** in the sheets/takeoff panel the overlay row reads
   "overlay · <sheet number> – <sheet name>" instead of "overlay". The number always shows; the name truncates with an
   ellipsis when the panel is narrow; the hover tip keeps the full number and name. Opacity, eye and delete stay where
   they are. Proof: screenshots at the narrowest and a wide panel, with 1 and with 3 overlays.
6. The shades come from the design tokens (`docs/code_style/design.md`), never a hex in a component (hard rule 4).
   No new toolbar button (D-1425).

## Proof

Gates (`gate-commit.sh app`), the full QT, and a browser smoke on a throwaway copy: screenshots of Original, Red and
Blue at 100% and at 50% opacity; the colour still there after a reload; Highlight changes unchanged. Memory on the
production build (`app-prod`), the tab apart from the GPU and browser processes: a bare sheet, 1, 2 and 3 overlays,
before and after, and back to the bare-sheet level once every overlay is closed. Pushed with F49's next push.
