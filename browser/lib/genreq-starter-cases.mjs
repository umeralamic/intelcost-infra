// General requirements rows for D-1607 (each line in its template's cost kind), D-1608 (craft hours at the project's
// wage set, the laborer standing in, the workspace week as the fallback, the words that say which) and D-1612 (the four
// starter jobs: what `starterLinesFor` makes for a job and what the engine prices it at). Every figure is worked by hand
// in the comment beside it. Test figures, not a starter set: every rate and price here is invented.
import { RATES } from "./genreq-cases.mjs";
import { STARTER_PRICES, STARTER_TEMPLATES } from "./genreq-starter-templates.mjs";

const time = (params) => ({ kind: "time", params });
const once = (params) => ({ kind: "one_time", params });
const LABORER_WEEK = { laborer: { unit: "week", rate: 1640 } };
const WAGES_LABORER = { laborer: { rate: 30, craft_name: "Laborer" } };
const WAGES_BOTH = { laborer: { rate: 30, craft_name: "Laborer" }, carpenter: { rate: 42, craft_name: "Carpenter" } };

export const GENREQ_RULE_CASES = [
  // D-1607, the kinds. A per-week line of kind other: 130.00 per 4 weeks = 32.50 a week × 14 = 455.00, in Other, not Equipment.
  { id: "gr-kind-time-other", driver: time({ rate: 130, rate_unit: "4_weeks", count: 1 }), ctx: { weeks: 14, costKind: "other" }, expect: { state: "calculated", otherCost: 455, equipmentCost: 0, itemCost: 455 } },
  // The same rental with no kind stays an equipment rental.
  { id: "gr-kind-time-equipment-default", driver: time({ rate: 130, rate_unit: "4_weeks", count: 1 }), ctx: { weeks: 14 }, expect: { equipmentCost: 455, otherCost: 0, itemCost: 455 } },
  // The line's own kind beats the template's: 100.00 a week × 14 = 1,400.00 material.
  { id: "gr-kind-time-own-kind", driver: time({ rate: 100, rate_unit: "week", cost_kind: "material" }), ctx: { weeks: 14, costKind: "other" }, expect: { materialCost: 1400, otherCost: 0, equipmentCost: 0, itemCost: 1400 } },
  // A survey's visits are subcontract: 2 × 1,300.00 = 2,600.00.
  { id: "gr-kind-onetime-subcontract", driver: once({ visits: 2, amount: 1300 }), ctx: { costKind: "subcontract" }, expect: { subcontractCost: 2600, otherCost: 0, itemCost: 2600 } },
  // A labor template's amount stays other beside its hours: 30 × 52.00 = 1,560.00 labor + 180.00 other.
  { id: "gr-kind-onetime-labor-amount", driver: once({ visits: 1, labor_hours: 30, hourly_wage: 52, amount: 180 }), ctx: { costKind: "labor" }, expect: { laborCost: 1560, otherCost: 180, itemCost: 1740, manHours: 30, wageSource: "typed" } },
  // An equipment amount lands in Equipment.
  { id: "gr-kind-amount-equipment", driver: { kind: "amount", params: { amount: 1700 } }, ctx: { costKind: "equipment" }, expect: { equipmentCost: 1700, otherCost: 0, materialCost: 0, itemCost: 1700 } },
  // A labor lump: the labor column carries it, one hour a unit (1 LS).
  { id: "gr-kind-amount-labor-lump", driver: { kind: "amount", params: { amount: 4000 } }, ctx: { costKind: "labor" }, expect: { laborCost: 4000, manHours: 1, itemCost: 4000 } },
  // A quantity of equipment, 3 × 380.00 each.
  { id: "gr-kind-quantity-equipment", driver: { kind: "quantity", params: { basis: "typed", quantity: 3, rate: 380 } }, ctx: { costKind: "equipment" }, expect: { quantity: 3, equipmentCost: 1140, itemCost: 1140 } },
  // A quantity with no kind is material, as before: 10 × 24.00.
  { id: "gr-kind-quantity-default-material", driver: { kind: "quantity", params: { basis: "typed", quantity: 10, rate: 24 } }, ctx: {}, expect: { materialCost: 240, itemCost: 240 } },

  // D-1608, the rate a craft's hours take. The wage set's laborer: 64 × 30.00 = 1,920.00.
  { id: "gr-wage-onetime-wage-set", driver: once({ visits: 1, labor_hours: 64 }), ctx: { wages: WAGES_LABORER, prices: LABORER_WEEK }, expect: { laborCost: 1920, manHours: 64, wageSource: "wage_set", wageCraft: "Laborer", words: "One time · 1 visit · 64 h × 30.00/h (wage set: Laborer)" } },
  // The role's own craft when the wage set has it: 70 × 42.00 = 2,940.00.
  { id: "gr-wage-onetime-carpenter", driver: once({ visits: 1, labor_hours: 70, role: "Carpenter" }), ctx: { wages: WAGES_BOTH }, expect: { laborCost: 2940, wageSource: "wage_set", wageCraft: "Carpenter", words: "One time · 1 visit · 70 h × 42.00/h (wage set: Carpenter)" } },
  // No carpenter in the wage set: the laborer stands in, and the words say so. 70 × 30.00 = 2,100.00.
  { id: "gr-wage-onetime-laborer-stands-in", driver: once({ visits: 1, labor_hours: 70, role: "Carpenter" }), ctx: { wages: WAGES_LABORER }, expect: { laborCost: 2100, wageCraft: "Laborer", words: "One time · 1 visit · 70 h × 30.00/h (wage set laborer, no Carpenter)" } },
  // No wage set: the workspace's laborer week, 1,640.00 ÷ 40 = 41.00; 64 × 41.00 = 2,624.00.
  { id: "gr-wage-onetime-workspace-week", driver: once({ visits: 1, labor_hours: 64 }), ctx: { wages: {}, prices: LABORER_WEEK }, expect: { laborCost: 2624, wageSource: "workspace", words: "One time · 1 visit · 64 h × 41.00/h (workspace laborer week)" } },
  // A rate typed on the line wins: 30 × 52.00 = 1,560.00.
  { id: "gr-wage-onetime-typed", driver: once({ visits: 1, labor_hours: 30, hourly_wage: 52, role: "Project engineer" }), ctx: { wages: WAGES_LABORER }, expect: { laborCost: 1560, wageSource: "typed", words: "One time · 1 visit · 30 h × 52.00/h (typed)" } },
  // Nothing to price with: the line waits for a rate.
  { id: "gr-wage-onetime-none", driver: once({ visits: 1, labor_hours: 64 }), ctx: { wages: {} }, expect: { state: "needs_basis", note: "needs the laborer's rate", itemCost: 0 } },
  // The old shorthand still reads: laborerRate alone is a wage set with a laborer.
  { id: "gr-wage-onetime-laborer-rate-shorthand", driver: once({ visits: 1, labor_hours: 10 }), ctx: { laborerRate: 32 }, expect: { laborCost: 320, wageSource: "wage_set" } },
  // A cleaning laborer as a share of the time, from the wage set: 14 weeks × 40 h × 0.1 × 30.00 = 1,680.00; 56 production hours, not staff.
  { id: "gr-wage-cleaning-wage-set", driver: time({ staff: [{ role: "Laborer", share: 0.1, price_key: "laborer" }] }), ctx: { weeks: 14, wages: WAGES_LABORER, prices: LABORER_WEEK }, expect: { laborCost: 1680, manHours: 56, staff: false, wageSource: "wage_set", words: "Time · 10% of full time · 30.00/h (wage set: Laborer)" } },
  // The same with no wage set: the workspace week, 14 × 0.1 × 1,640.00 = 2,296.00, burdened as a staff week is.
  { id: "gr-wage-cleaning-workspace-week", driver: time({ staff: [{ role: "Laborer", share: 0.1, price_key: "laborer" }] }), ctx: { weeks: 14, wages: {}, prices: LABORER_WEEK, burden: 0.4 }, expect: { laborCost: 2296, laborBurden: 0, staff: false, wageSource: "workspace", words: "Time · 10% of full time · 41.00/h (workspace laborer week)" } },
  // From the wage set the estimate's burden applies once: 1,680.00 × 0.4 = 672.00 of burden beside it.
  { id: "gr-wage-cleaning-burden", driver: time({ staff: [{ role: "Laborer", share: 0.1, price_key: "laborer" }] }), ctx: { weeks: 14, wages: WAGES_LABORER, burden: 0.4 }, expect: { laborCost: 1680, laborBurden: 672 } },
  // A superintendent beside the laborer: the line is still staff (its hours are supervision) and the words name the laborer's rate.
  { id: "gr-wage-mixed-staff", driver: time({ staff: [{ role: "Superintendent", share: 1, weekly_cost: 2600 }, { role: "Laborer", share: 0.1, price_key: "laborer" }] }), ctx: { weeks: 14, wages: WAGES_LABORER }, expect: { laborCost: 36400 + 1680, staff: true } },

  // D-1618, the part of the job a time line runs on: 18 priced weeks, 14 of them in the field, a hauler at 110.00 a week.
  // Field weeks: 14 × 110.00 = 1,540.00.
  { id: "gr-weeks-of-field", driver: time({ rate: 110, rate_unit: "week", weeks_of: "field" }), ctx: { weeks: 18, fieldWeeks: 14, costKind: "other" }, expect: { state: "calculated", quantity: 14, otherCost: 1540, itemCost: 1540, words: "Time · 110.00/wk · field weeks" } },
  // Without it, all the priced weeks: 18 × 110.00 = 1,980.00.
  { id: "gr-weeks-of-absent", driver: time({ rate: 110, rate_unit: "week" }), ctx: { weeks: 18, fieldWeeks: 14, costKind: "other" }, expect: { quantity: 18, itemCost: 1980, words: "Time · 110.00/wk" } },
  // A laborer's share on field weeks: 14 × 40 h × 0.1 × 30.00 = 1,680.00.
  { id: "gr-weeks-of-field-crew", driver: time({ staff: [{ role: "Laborer", share: 0.1, price_key: "laborer" }], weeks_of: "field" }), ctx: { weeks: 18, fieldWeeks: 14, wages: WAGES_LABORER }, expect: { quantity: 14, laborCost: 1680, manHours: 56, staff: false } },
  // No field weeks typed: the line waits, never a priced 0.
  { id: "gr-weeks-of-field-none", driver: time({ rate: 110, rate_unit: "week", weeks_of: "field" }), ctx: { weeks: null, fieldWeeks: null }, expect: { state: "needs_duration", note: "needs a duration", itemCost: 0 } },
  // Earthwork on a site job with no schedule: the field weeks, 14 × 110.00 = 1,540.00.
  { id: "gr-weeks-of-earthwork-site", driver: time({ rate: 110, rate_unit: "week", weeks_of: "earthwork" }), ctx: { weeks: 18, fieldWeeks: 14, jobType: "site_utilities" }, expect: { state: "calculated", quantity: 14, equipmentCost: 1540, itemCost: 1540, words: "Time · 110.00/wk · earthwork weeks" } },
  // On a general contractor job it waits for the weeks; typed on the line, 6 × 110.00 = 660.00.
  { id: "gr-weeks-of-earthwork-gc", driver: time({ rate: 110, rate_unit: "week", weeks_of: "earthwork" }), ctx: { weeks: 18, fieldWeeks: 14, jobType: "gc_all_trades" }, expect: { state: "needs_basis", note: "needs the earthwork weeks", quantity: 0, itemCost: 0 } },
  { id: "gr-weeks-of-earthwork-gc-typed", driver: time({ rate: 110, rate_unit: "week", weeks_of: "earthwork", weeks: 6 }), ctx: { weeks: 18, fieldWeeks: 14, jobType: "gc_all_trades" }, expect: { state: "calculated", quantity: 6, itemCost: 660, words: "Time · 110.00/wk" } },
  // With a schedule its earthwork weeks win on any job: 5 × 110.00 = 550.00.
  { id: "gr-weeks-of-earthwork-schedule", driver: time({ rate: 110, rate_unit: "week", weeks_of: "earthwork" }), ctx: { weeks: 18, fieldWeeks: 14, earthworkWeeks: 5, jobType: "site_utilities" }, expect: { quantity: 5, itemCost: 550 } },
  // The scope's three figures: the base bid's, and an alternate's added weeks standing for all its time.
  { id: "gr-scope-time-base", kind: "scope", duration: { field_weeks: "14", startup_weeks: 1, closeout_weeks: 3, float_weeks: 2 }, expect: { weeks: 18, fieldWeeks: 14, earthworkWeeks: null } },
  { id: "gr-scope-time-alternate", kind: "scope", duration: { field_weeks: 14, startup_weeks: 1, closeout_weeks: 3, float_weeks: 2 }, alternate: { weeks_added: 3 }, expect: { weeks: 3, fieldWeeks: 3, earthworkWeeks: null } },
];

/** One starter job (D-1612): `starterLinesFor` over the fixture's templates at the job type and cost, every on line priced
 *  by the engine at 14 weeks, 10 of them in the field (D-1618), a 40-hour week, 2,000 production labor hours, 40 sheets, 10,000 gross SF and 80,000.00 of
 *  direct labor; the band percents from RATES. */
const job = (id, jobType, bandCost, wages, expect) => ({
  id,
  kind: "starters",
  templates: STARTER_TEMPLATES,
  rates: RATES,
  jobType,
  bandCost,
  ctx: { weeks: 14, fieldWeeks: 10, jobType, weekHours: 40, directCost: bandCost, directLabor: 80000, laborHours: 2000, sheetCount: 40, grossSf: 10000, prices: STARTER_PRICES, wages },
  expect,
});

// On every job: toilets 2 × 160.00 ÷ 4 × 14 = 1,120.00; first aid 2,000 × 0.06 = 120.00; small tools 2% × 80,000 = 1,600.00;
// project manager 14 × 0.2 × 3,400 = 9,520.00; mobilization 50 h and 800.00 of fees; liability in the bid.
export const STARTER_CASES = [
  // General contractor, 200,000.00, no wage set (craft hours at the workspace laborer, 41.00): 16 made, 14 on, 2 off.
  // Labor: superintendent 14 × 0.4 × 2,600 = 14,560.00 + project manager 9,520.00 + mobilization 50 × 41 = 2,050.00 + punch
  // list 60 × 41 = 2,460.00 = 28,590.00. Equipment 1,120.00. Material 120.00. Subcontract: final clean 10,000 × 0.25 = 2,500.00
  // + survey 1,800.00 = 4,300.00. Other: fees 800 + permits 1.2% = 2,400 + plan review 0.6% = 1,200 + tools 1,600 + dumpsters
  // 10 field weeks × 200 = 2,000 = 8,000.00. Total 42,130.00. Waiting: concrete testing.
  job("gr-starters-gc-200k", "gc_all_trades", 200000, {}, { made: 16, on: 14, off: 2, calculated: 12, waiting: 1, inBid: 1, itemCost: 42130, laborCost: 28590, equipmentCost: 1120, materialCost: 120, subcontractCost: 4300, otherCost: 8000 }),
  // General contractor, 400,000.00, wage set laborer 30.00 and carpenter 42.00: 18 made, 16 on, 2 off. Labor: superintendent
  // 14 × 0.8 × 2,600 = 29,120 + 9,520 + cleaning 10 field weeks × 40 × 0.1 × 30 = 1,200 + mobilization 1,500 + punch list 60 × 42 = 2,520 =
  // 43,860.00. Equipment 1,120 + field office 300 ÷ 4 × 14 = 1,050 = 2,170.00. Other: 800 + permits 0.8% = 3,200 + plan review
  // 0.4% = 1,600 + 1,600 + 2,000 = 9,200.00. Total 59,650.00.
  job("gr-starters-gc-400k", "gc_all_trades", 400000, WAGES_BOTH, { made: 18, on: 16, off: 2, calculated: 14, waiting: 1, inBid: 1, itemCost: 59650, laborCost: 43860, equipmentCost: 2170, materialCost: 120, subcontractCost: 4300, otherCost: 9200 }),
  // Site and utilities, 410,000.00, wage set laborer 30.00: 13 made, 12 on, 1 off. Labor: superintendent 14 × 0.3 × 2,600 =
  // 10,920 + 9,520 + 1,500 = 21,940.00. Equipment 1,120 + water truck 10 field weeks × 500 = 5,000 = 6,120.00. Subcontract: survey 1,800.00.
  // Other: 800 + tools 1,600 + printing 40 × 2 × 5 = 400 + permits at the site band's 0% = 2,800.00. Total 32,780.00.
  job("gr-starters-site-410k", "site_utilities", 410000, WAGES_LABORER, { made: 13, on: 12, off: 1, calculated: 10, waiting: 1, inBid: 1, itemCost: 32780, laborCost: 21940, equipmentCost: 6120, materialCost: 120, subcontractCost: 1800, otherCost: 2800 }),
  // Residential, 300,000.00, wage set laborer 30.00 and carpenter 42.00: 13 made, 12 on, 1 off. Labor 10,920 + 9,520 + 1,200 +
  // 1,500 + 2,520 = 25,660.00. Subcontract: final clean 2,500.00. Other: 800 + permits at the template's own 1.5% (no
  // residential band) = 4,500 + 1,600 + 2,000 = 8,900.00. Total 38,300.00. Nothing waiting.
  job("gr-starters-residential-300k", "residential", 300000, WAGES_BOTH, { made: 13, on: 12, off: 1, calculated: 11, waiting: 0, inBid: 1, itemCost: 38300, laborCost: 25660, equipmentCost: 1120, materialCost: 120, subcontractCost: 2500, otherCost: 8900 }),
];
