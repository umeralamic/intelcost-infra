# F52: As drawn sharp at deep zoom (D-1474)

**Problem.** As drawn's overlays are drawn from the overlay sheets' zoom tiles, 8,192 px across the sheet at most, so
past about 250 % (DPR 1.25) their lines blur while the base sheet stays sharp (morning-report-2026-12-07/overlay-sharp).
**Solution.** Highlight changes' sharp pass reused: once the view rests and the tiles would be stretched over 1.3x, each
shown overlay is drawn again from its PDF at the screen's resolution (4 MP cap), one at a time, and replaces the tiles'
view; the PDFs are let go 60 s after zooming back out.

## Tasks
1. Build (app `features/takeoff/overlay/`): the switch, the pass, the cancel, the PDFs' release (D-1474 2-6).
2. Gates (lint, typecheck, build); QT.
3. Checkpoint: production builds 450a2fc vs F52, DPR 1.5 and 2, three overlays, 2 runs each: memory at 477 and 800 %, a
   minute after back at fit; edge width at 477 %; frames for a pan started 0.8 s into a sharp pass. Report; go on only
   within the ceilings.
4. Full proof: 5 alternating runs a build at DPR 1, 1.5, 2, plus a check at 1.25: edge width (100/244/477/800 %), memory
   (fit, 244, 477, 800 %, a minute and two minutes after back at fit), frames for gestures 0.2, 0.8 and 1.5 s into a pass
   against the bare sheet while pdf.js redraws, rest to fully sharp per zoom for 1 and 3 overlays; looks (colour,
   line-up, opacity) and Highlight changes unchanged; an F51 sheet open unchanged.
5. Measured only: the pass capped at 1.5x on DPR 2 (memory saved, edge width, shots), with a recommendation.
6. Smoke in the MCP browser on a throwaway; push app via gate-push.sh app and the infra mirror.

## Ceilings
+100 MB at 244, 477, 800 % and +20 MB a minute after back at fit (DPR 1.5 and 2, three overlays, against 450a2fc).
