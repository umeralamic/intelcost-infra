// The Earthwork Volumes panel's figures while a Calculate runs (D-1534): the app's src/lib/takeoff/earthwork/volumesShown.ts,
// each against the answer worked by hand. The panel shows this page's own Calculate when it has one, else the saved
// result; while a Calculate runs, it says its figures are the earlier ones (P08, 2026-12-21: the saved 11,630 BCY stayed
// on screen for 26 s as if it were the Calculate's answer, then 13,546).

const SAVED = "Calculating… The figures below are the last saved result until it finishes.";
const PREVIOUS = "Calculating… The figures below are the previous Calculate's until it finishes.";

export const VOLUMES_SHOWN_CASES = [
  { id: "vs-saved-idle", note: "a saved result, no Calculate running: shown as saved, no note", has: { calculate: false, saved: true }, calculating: false, expect: { source: "saved", calculating: false, note: null } },
  { id: "vs-saved-running", note: "the first Calculate in a page over a saved result: the saved figures said to be the last saved ones", has: { calculate: false, saved: true }, calculating: true, expect: { source: "saved", calculating: true, note: SAVED } },
  { id: "vs-fresh-idle", note: "this page's Calculate answered: its own figures, no note", has: { calculate: true, saved: true }, calculating: false, expect: { source: "calculate", calculating: false, note: null } },
  { id: "vs-fresh-running", note: "a second Calculate in the page: the first one's figures said to be the previous Calculate's", has: { calculate: true, saved: true }, calculating: true, expect: { source: "calculate", calculating: true, note: PREVIOUS } },
  { id: "vs-none-running", note: "no result yet, a Calculate running: nothing to pass off, the note alone", has: { calculate: false, saved: false }, calculating: true, expect: { source: "none", calculating: true, note: "Calculating…" } },
  { id: "vs-none-idle", note: "no result and nothing running: none, no note", has: { calculate: false, saved: false }, calculating: false, expect: { source: "none", calculating: false, note: null } },
];
