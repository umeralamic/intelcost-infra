/**
 * Schedule rows (F61; the plan §5, §17): activities, days, crews, the order, the critical path and the three cases from
 * the app's own `computeSchedule`. Test figures, not a starter set: the stages, scopes, crews, lead times and lines here
 * are invented. Hand-worked, an 8-hour day and a 5-day week:
 *
 *   line 1  768 h ÷ crew 4 ÷ 8 = 24 days   line 2  288 h ÷ 2 ÷ 8 = 18 days   line 3  880 h ÷ 5 ÷ 8 = 22 days
 *
 * Lines 1 and 2 are one trade in the first stage, one after the other: 42 days. Line 3 follows in the next stage.
 *   one stage, two trades     42 days beside 22: 42 days, 9 weeks, lines 1 and 2 set it
 *   a fixed overlap of 5      42 − 5 + 22 = 59 days, 12 weeks
 *   a quarter of 42           10.5, so 11 days: 42 − 11 + 22 = 53 days, 11 weeks
 *   no overlap                42 + 22 = 64 days, 13 weeks
 */

const SET = { daysPerWeek: 5, hoursPerDay: 8, startupWeeks: 0, punchDays: 0, closeoutDays: 0, overlapShare: 0.25, overlapMax: 15, crewCapDays: 60, crewCap: 4, phaseOverlapWeeks: 2, absorb: 0.8, floatWeeks: 2 };
const STAGES = [
  { key: "s1", name: "First", follows: [], overlap: 5 },
  { key: "s2", name: "Second", follows: ["s1"], overlap: 5 },
  { key: "s3", name: "Third", follows: ["s2"], overlap: 0 },
  { key: "s4", name: "Fourth", follows: ["s3"], overlap: 0 },
  { key: "end", name: "Closing", follows: [], overlap: 0, closing: true },
];
const line = (key, stage, trade, hours, crewSize, more = {}) => {
  const { rule, ...rest } = more;
  return { key, name: key, scope: { key: `n-${stage}-${trade}`, name: `${trade} ${stage}` }, division: { key: "d", name: "Division" }, trade, rule: stage ? { stage, ...rule } : null, qty: 1, hours, crewSize, productionPerDay: null, cost: 100, ...rest };
};
const ONE = line("1", "s1", "A", 768, 4);
const TWO = line("2", "s1", "A", 288, 2);
const THREE = line("3", "s2", "B", 880, 5);
const A = "all|d|s1|A";
const B = "all|d|s2|B";
const days = (key, stage, trade, n, more) => line(key, stage, trade, null, 3, { typedDays: n, ...more });

export const SCHEDULE_CASES = [
  { id: "sch-parallel", lines: [ONE, TWO, line("3", "s1", "B", 880, 5)], expect: { end: 42, field: 9, path: A, activities: 2, [`days.${A}`]: 42, "float.all|d|s1|B": 20 } },
  { id: "sch-overlap-fixed", set: { overlapShare: 0 }, lines: [ONE, TWO, THREE], expect: { end: 59, field: 12, path: `${A},${B}`, [`es.${B}`]: 37 } },
  { id: "sch-overlap-share", lines: [ONE, TWO, THREE], expect: { end: 53, field: 11, path: `${A},${B}`, [`es.${B}`]: 31, shortestField: 10 } },
  { id: "sch-sequential", lines: [ONE, TWO, { ...THREE, rule: { stage: "s2", overlap: 0 } }], expect: { end: 64, field: 13 } },
  // 90 days overlap 15 at most (a quarter is 22.5); 3 days overlap 3, never 5: the next one cannot start first.
  { id: "sch-overlap-cap", set: { crewCapDays: 200 }, lines: [days("1", "s1", "A", 90), days("2", "s2", "B", 10)], expect: { [`es.${B}`]: 75, end: 90, field: 18 } },
  { id: "sch-overlap-short", lines: [days("1", "s1", "A", 3), days("2", "s2", "B", 10)], expect: { [`es.${B}`]: 0, end: 10 } },
  // A cure of 6 days and an inspection of 2 are waited out whatever the overlap: 20 + 8 − 5 = 23.
  { id: "sch-cure", lines: [days("1", "s1", "A", 20, { rule: { passive: 6, passiveMin: 2, inspection: 2 } }), days("2", "s2", "B", 10)], expect: { [`es.${B}`]: 23, end: 33, field: 7, shortestField: 4 } },
  // Three rough-ins together take the longest, 24 days; typed one after another they take 18 + 24 + 12 = 54.
  { id: "sch-together", lines: [days("1", "s3", "A", 18), days("2", "s3", "B", 24), days("3", "s3", "C", 12)], expect: { end: 24, activities: 3 } },
  { id: "sch-in-sequence", lines: [days("1", "s3", "A", 18), days("2", "s3", "B", 24), days("3", "s3", "C", 12)], links: [{ from: "all|d|s3|A", to: "all|d|s3|B" }, { from: "all|d|s3|B", to: "all|d|s3|C" }], expect: { end: 54 } },
  // 6,400 h on a crew of 4 is 200 days: a cap of 30 wants 7 crews, 4 is the most, 50 days and 16 people.
  { id: "sch-crews-cap", set: { crewCapDays: 30 }, lines: [line("1", "s1", "A", 6400, 4)], expect: { [`crews.${A}`]: 4, [`wanted.${A}`]: 7, [`days.${A}`]: 50, field: 10, peak: 16 } },
  // 40 and 30 days end to end are 14 weeks; 10 asks for 50 days: the longer one takes a second crew, 20 + 30.
  { id: "sch-crews-target", set: { targetWeeks: 10 }, lines: [days("1", "s2", "A", 40), days("2", "s3", "B", 30)], expect: { "crews.all|d|s2|A": 2, "crews.all|d|s3|B": 1, end: 50, field: 10, fits: true } },
  // 480 units at 32 a day are 15 days; a line with neither hours nor production waits for days, one with no stage too.
  { id: "sch-production", lines: [line("1", "s1", "A", null, null, { qty: 480, productionPerDay: 32 }), line("2", "s1", "A", null, null), line("3", null, "A", 80, 2)], expect: { [`days.${A}`]: 15, [`assumed.${A}`]: true, unscheduled: "2:no_hours,3:no_stage", coverage: 100 } },
  // A 9-week lead holds the second stage, which could start on day 15: 45 + 10; the low lead of 6 weeks, 30 + 10.
  { id: "sch-procurement", lines: [days("1", "s1", "A", 20), days("2", "s2", "B", 10, { rule: { lead: { low: 6, typical: 9, high: 12 } } })], expect: { [`es.${B}`]: 45, end: 55, drivenBy: "procure|all|n-s2-B", field: 11, shortestFinal: 8 } },
  { id: "sch-procurement-removed", lines: [days("1", "s1", "A", 20), days("2", "s2", "B", 10, { rule: { lead: { low: 6, typical: 9, high: 12 } } })], typed: { "procure|all|n-s2-B": { removed: true } }, expect: { [`es.${B}`]: 15, drivenBy: "" } },
  // Two phases of 60 days, the second starting 2 weeks before the first ends: 60 + 60 − 10 = 110 days, 22 weeks.
  { id: "sch-phases", phases: [{ key: "p1", name: "One" }, { key: "p2", name: "Two" }], lines: [days("1", "s1", "A", 60, { phase: "p1" }), days("2", "s1", "A", 60, { phase: "p2" })], expect: { end: 110, field: 22 } },
  // 15 days, others for 6 weeks, 10 days: 55 days elapsed, 11 weeks, 5 of them ours, in 2 visits.
  { id: "sch-part", lines: [days("1", "s2", "A", 15), days("2", "s4", "A", 10)], gates: [{ key: "g", name: "Others", weeks: 6, after: "s2", before: "s4" }], expect: { field: 11, onSite: 5, visits: 2, end: 55 } },
  // A week of start-up, 20 days, punch 5, close-out 15: 45 days; 4 field weeks lose 1 day to weather and 1 to a holiday.
  // Substantial (30 + 2) ÷ 5 = 7 weeks, final 47 ÷ 5 = 10, field 22 ÷ 5 = 5; 3 weeks of delays at 80 % is 12 days: field
  // 34 ÷ 5 = 7, substantial 9, final 12. The commitment is 7 + 2.
  {
    id: "sch-cases",
    set: { startupWeeks: 1, punchDays: 5, closeoutDays: 15, weatherEveryWeeks: 4, holidayEveryWeeks: 5 },
    drivers: [{ key: "a", name: "a", weeks: 1 }, { key: "b", name: "b", weeks: 2 }],
    lines: [days("1", "s1", "A", 20)],
    expect: { end: 45, lostDays: 2, field: 5, substantial: 7, final: 10, longestField: 7, longestSubstantial: 9, longestFinal: 12, shortestSubstantial: 6, commitment: 9, path: `startup,${A},punch,closeout` },
  },
  // Typed days, a typed start and a typed lag stand; links that run in a circle are named, not drawn.
  { id: "sch-typed", lines: [ONE, TWO, THREE], typed: { [A]: { days: 30 }, [B]: { start: 40 } }, expect: { [`days.${A}`]: 30, [`es.${B}`]: 40, end: 62 } },
  { id: "sch-typed-lag", lines: [ONE, TWO, THREE], links: [{ from: A, to: B, lag: 4 }], expect: { [`es.${B}`]: 46, end: 68 } },
  { id: "sch-circle", lines: [ONE, TWO, THREE], links: [{ from: B, to: A, lag: 0 }], expect: { cycle: 2 } },
  // No work in the stage it follows: it follows the nearest one before with some.
  { id: "sch-nearest-stage", lines: [days("1", "s1", "A", 20), days("2", "s3", "B", 10)], expect: { "es.all|d|s3|B": 20, end: 30 } },
];

/** Run in the page (or anywhere the module loads): each case, flattened to the keys `expect` names. */
export const runSchedule = async ({ cases, set, stages }) => {
  const { computeSchedule } = await import("/src/lib/schedule/schedule.ts");
  return cases.map((c) => {
    const answer = computeSchedule({ settings: { ...set, ...(c.set ?? {}) }, stages, phases: c.phases, lines: c.lines, gates: c.gates, drivers: c.drivers, activities: c.typed, links: c.links });
    if (!answer.ok) return { cycle: answer.cycle.length };
    const s = answer.schedule;
    const out = {
      end: s.end, lostDays: s.lostDays, field: s.baseline.field, substantial: s.baseline.substantial, final: s.baseline.final,
      shortestField: s.shortest.field, shortestSubstantial: s.shortest.substantial, shortestFinal: s.shortest.final,
      longestField: s.longest.field, longestSubstantial: s.longest.substantial, longestFinal: s.longest.final,
      commitment: s.commitment, path: s.path.join(), drivenBy: s.drivenBy.join(), peak: s.peak, onSite: s.onSite, visits: s.visits, fits: s.fits,
      activities: s.activities.filter((a) => a.kind === "work").length, unscheduled: s.unscheduled.map((u) => `${u.key}:${u.why}`).join(), coverage: s.costScheduled,
    };
    for (const a of s.activities) Object.assign(out, { [`days.${a.key}`]: a.days, [`es.${a.key}`]: a.es, [`float.${a.key}`]: a.float, [`crews.${a.key}`]: a.crews, [`wanted.${a.key}`]: a.crewsWanted, [`assumed.${a.key}`]: a.crewAssumed });
    return out;
  });
};
export const SCHEDULE_INPUT = { cases: SCHEDULE_CASES, set: SET, stages: STAGES };
