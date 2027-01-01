// The general requirements rows (F59 step c1, D-1594; plan §17): the driver module's figures through the app's own
// engine, `grLine` → `evaluateComponent` → `computeLineCost` (rules 2, no wastage, multiplier 1), each against the
// answer worked by hand in the comment beside it. Test figures, not a starter set: every rate, price and percent here is invented.
// `weeks`, `scope` and `marker` rows call the module's helpers alone. `expect` names the result fields: money to the
// cent, words and flags exact. Step c4 (D-1592): `check` rows call `tableCheck` (§3.2) and `bid` rows `computeBid`
// (the gross-up of the bond with the percent-of-bid lines).

const staff = (...rows) => rows.map(([role, share, weekly_cost]) => ({ role, share, weekly_cost }));
const SUPER_TEST = staff(["Superintendent", 1, 2000]);
const PM_TEST = staff(["Project manager", 0.25, 3600]);
const SUPER_STARTER = staff(["Superintendent", 1, 2600]);
const PM_STARTER = staff(["Project manager", 0.25, 3400]);
const time = (params) => ({ kind: "time", params });

/** The percent table for the check rows (§3.2; `workspace_gr_rate` rows as the api reads them), invented: a general
 *  contractor's seven percents add to 14% under 300,000, 10% from 300,000, 8.5% from 600,000 and 7.5% from 1,200,000;
 *  site and utilities has no permit fee and no final cleaning, and one percent of five places. */
const rate = (job_type, band_low, band_high, [permit_pct, utilities_pct, toilets_pct, power_pct, mobilization_pct, cleaning_pct, supervision_pct]) => ({ job_type, band_low, band_high, permit_pct, utilities_pct, toilets_pct, power_pct, mobilization_pct, cleaning_pct, supervision_pct });
export const RATES = [
  rate("gc_all_trades", 0, 300000, [1.2, 0.3, 0.25, 0.75, 3.5, 0.8, 7.2]),
  rate("gc_all_trades", 300000, 600000, [0.8, 0.24, 0.16, 0.5, 2.5, 0.6, 5.2]),
  rate("gc_all_trades", 600000, 1200000, [0.7, 0.2, 0.14, 0.46, 2.1, 0.5, 4.4]),
  rate("gc_all_trades", 1200000, null, [0.6, 0.17, 0.13, 0.4, 1.8, 0.4, 4]),
  // The api's Decimals arrive as strings.
  rate("site_utilities", "0", null, ["0", "0.15", "0.12345", "0.35", "1.6", "0", "2.1"]),
];
const gc = (directCost, more = {}) => ({ kind: "check", rates: RATES, jobType: "gc_all_trades", directCost, ...more });
/** Built lines, like with like (fix 6): mobilization 3,000.00 and the field office 1,050.00 both under the table's
 *  mobilization line; two lines the table has no line for, 5,500.00 together. */
const LIKEWISE = [
  { checkLine: "permit_fee", amount: 3200 },
  { checkLine: "utilities", amount: 960 },
  { checkLine: "toilets", amount: 560 },
  { checkLine: "power", amount: 2000 },
  { checkLine: "mobilization", amount: 3000 },
  { checkLine: "mobilization", amount: 1050 },
  { checkLine: "cleaning", amount: 3600 },
  { checkLine: "supervision", amount: 33000 },
  { checkLine: "none", amount: 2000 },
  { checkLine: null, amount: 3500 },
];
/** D-1592's gross-up: a subtotal of 150,000.00 with the bond at 1.5% and general liability at 1%. */
const GROSS = { totals: { directCost: 150000, materialCost: 0 }, rates: { bondPct: 1.5, percentOfBid: [{ key: "gl", label: "General liability", pct: 1 }] } };

export const GENREQ_CASES = [
  // §3.1 time at 14 weeks: 14 × 40 h = 560 crew hours; 560 × 1.00 × 50.00 = 28,000.00.
  { id: "gr-typed-14w-super", driver: time({ staff: SUPER_TEST }), ctx: { weeks: 14, burden: 0.4 }, expect: { state: "calculated", staff: true, quantity: 14, unit: "WK", components: 1, laborCost: 28000, itemCost: 28000, manHours: 560, laborBurden: 0, burdenFraction: 0 } },
  // 560 × 0.25 × 90.00 = 12,600.00; 140 supervision hours.
  { id: "gr-typed-14w-pm", driver: time({ staff: PM_TEST }), ctx: { weeks: 14 }, expect: { laborCost: 12600, itemCost: 12600, manHours: 140 } },
  // Both rows on one labor component: 40,600.00 and 700 hours.
  { id: "gr-typed-14w-supervision", driver: time({ staff: [...SUPER_TEST, ...PM_TEST] }), ctx: { weeks: 14 }, expect: { components: 1, laborCost: 40600, itemCost: 40600, manHours: 700 } },
  // Toilets: 2 × 120.00 per 4 weeks = 60.00 a week × 14 = 840.00, a rental, no labor.
  { id: "gr-typed-14w-toilets", driver: time({ count: 2, rate: 120, rate_unit: "4_weeks" }), ctx: { weeks: 14 }, expect: { state: "calculated", staff: false, quantity: 14, unit: "WK", components: 1, equipmentCost: 840, itemCost: 840, laborCost: 0 } },
  // A second pair of staff rates: 560 × 65.00 = 36,400.00; 140 × 85.00 = 11,900.00; together 48,300.00.
  { id: "gr-starter-14w-super", driver: time({ staff: SUPER_STARTER }), ctx: { weeks: 14 }, expect: { laborCost: 36400, itemCost: 36400, manHours: 560 } },
  { id: "gr-starter-14w-pm", driver: time({ staff: PM_STARTER }), ctx: { weeks: 14 }, expect: { laborCost: 11900, itemCost: 11900 } },
  { id: "gr-starter-14w-supervision", driver: time({ staff: [...SUPER_STARTER, ...PM_STARTER] }), ctx: { weeks: 14 }, expect: { itemCost: 48300 } },
  // The workspace price by key: toilets 160.00 per unit per 4 weeks, 2 units, 14 weeks = 1,120.00.
  { id: "gr-starter-14w-toilets", driver: time({ count: 2, price_key: "toilet" }), ctx: { weeks: 14, prices: { toilet: { unit: "4_weeks", rate: 160 } } }, expect: { equipmentCost: 1120, itemCost: 1120 } },
  // A field office: 300.00 per 4 weeks × 14 = 1,050.00.
  { id: "gr-field-office-14w", driver: time({ rate: 300, rate_unit: "4_weeks" }), ctx: { weeks: 14 }, expect: { equipmentCost: 1050, itemCost: 1050 } },
  // A monthly rate: 520.00 a month is 520 × 12 ÷ 52 = 120.00 a week; × 14 = 1,680.00.
  { id: "gr-month-rate-14w", driver: time({ rate: 520, rate_unit: "month" }), ctx: { weeks: 14 }, expect: { equipmentCost: 1680, itemCost: 1680 } },
  // §3.1 one time, a mobilization: 64 h × 32.00 = 2,048.00 labor + 1,200.00 fees = 3,248.00.
  { id: "gr-mobilization-starter", name: "Mobilization", driver: { kind: "one_time", params: { labor_hours: 64, hourly_wage: 32, fees: 1200, visits: 1 } }, ctx: {}, expect: { state: "calculated", staff: false, quantity: 1, unit: "LS", components: 2, laborCost: 2048, otherCost: 1200, itemCost: 3248, manHours: 64 } },
  // Two visits (§5.7): everything twice, 6,496.00 and 128 hours.
  { id: "gr-mobilization-two-visits", driver: { kind: "one_time", params: { labor_hours: 64, hourly_wage: 32, fees: 1200, visits: 2 } }, ctx: {}, expect: { itemCost: 6496, manHours: 128, note: "2 visits" } },
  // No rate on the line: the project's laborer rate; none anywhere: "needs the laborer's rate", nothing priced.
  { id: "gr-mobilization-laborer-rate", driver: { kind: "one_time", params: { labor_hours: 64, fees: 1200 } }, ctx: { laborerRate: 32 }, expect: { itemCost: 3248 } },
  { id: "gr-mobilization-no-rate", driver: { kind: "one_time", params: { labor_hours: 64, fees: 1200 } }, ctx: {}, expect: { state: "needs_basis", note: "needs the laborer's rate", components: 0, itemCost: 0 } },
  // Fix 14: no duration typed and no schedule: "needs a duration", no components, never a priced $0.
  { id: "gr-needs-duration", driver: time({ staff: SUPER_STARTER }), ctx: { weeks: null }, expect: { state: "needs_duration", note: "needs a duration", staff: true, quantity: 0, components: 0, itemCost: 0 } },
  // §3.5 an alternate's own line runs on weeks_added alone: 3 × 2,600.00 = 7,800.00; the base line stays 36,400.00.
  { id: "gr-alt-weeks-added", driver: time({ staff: SUPER_STARTER }), ctx: { weeks: 14 }, alternateWeeks: 3, expect: { itemCost: 36400, alternate: 7800 } },
  // A deductive alternate carries negative weeks: −1 week of toilets is −60.00.
  { id: "gr-deduct-alt-week", driver: time({ count: 2, rate: 120, rate_unit: "4_weeks" }), ctx: { weeks: -1 }, expect: { quantity: -1, equipmentCost: -60, itemCost: -60 } },
  // §3.6 burden once: 2,600 × 10 weeks under a 40% burden profile is exactly 26,000.00, no burden added, and with a
  // 10-hour day (10 h over 40 at time and a half) the premium on staff is 0 where a production crew's would be 2,600.00.
  { id: "gr-burden-once", driver: time({ staff: SUPER_STARTER }), ctx: { weeks: 10, burden: 0.4, hoursPerDay: 10 }, expect: { laborCost: 26000, itemCost: 26000, laborBurden: 0, burdenFraction: 0, overtime: 0, overtimeIfProduction: 2600 } },
  // §3.1 percent: 1.25% × 400,000.00 = 5,000.00 on one `other` component; 3% of direct labor 120,000.00 = 3,600.00.
  { id: "gr-percent-permit", driver: { kind: "percent", params: { percent: 1.25, basis: "direct_cost" } }, ctx: { directCost: 400000 }, expect: { state: "calculated", quantity: 1, unit: "LS", components: 1, otherCost: 5000, itemCost: 5000, note: "1.25% of direct cost" } },
  { id: "gr-percent-labor", driver: { kind: "percent", params: { percent: 3, basis: "direct_labor" } }, ctx: { directCost: 400000, directLabor: 120000 }, expect: { otherCost: 3600, itemCost: 3600, note: "3% of direct labor" } },
  // §3.1 a quantity: 110 sheets × 2 sets × 5.00 = 1,100.00 of material, no wastage.
  { id: "gr-quantity-blueprints", driver: { kind: "quantity", params: { basis: "sheets", factor: 2, rate: 5 } }, ctx: { sheetCount: 110 }, expect: { state: "calculated", quantity: 220, unit: "EA", components: 1, materialCost: 1100, itemCost: 1100 } },
  // Final cleaning: 12,345 SF × 0.25 = 3,086.25.
  { id: "gr-quantity-final-clean", driver: { kind: "quantity", params: { basis: "gross_sf", rate: 0.25 } }, ctx: { grossSf: 12345 }, expect: { quantity: 12345, unit: "SF", materialCost: 3086.25, itemCost: 3086.25 } },
  // A typed quantity at a subcontract unit rate: 10 × 55.00 = 550.00.
  { id: "gr-quantity-subcontract", driver: { kind: "quantity", params: { basis: "typed", quantity: 10, rate: 55, cost_kind: "subcontract", unit: "EA" } }, ctx: {}, expect: { quantity: 10, unit: "EA", subcontractCost: 550, itemCost: 550 } },
  // No building area yet: "needs the building area", nothing priced.
  { id: "gr-quantity-needs-area", driver: { kind: "quantity", params: { basis: "gross_sf", rate: 0.25 } }, ctx: {}, expect: { state: "needs_basis", note: "needs the building area", unit: "SF", components: 0, itemCost: 0 } },
  // §3.1 a typed amount: casualty insurance 1,850.00.
  { id: "gr-amount-insurance", driver: { kind: "amount", params: { amount: 1850 } }, ctx: {}, expect: { state: "calculated", quantity: 1, unit: "LS", otherCost: 1850, itemCost: 1850 } },
  // A quantity typed over the driver's: 16 weeks at 50.00 × 40 h = 32,000.00, and the line says "typed".
  { id: "gr-typed-over", driver: { ...time({ staff: SUPER_TEST }), typed_over: true }, ctx: { weeks: 14, typedQuantity: 16 }, expect: { state: "typed", quantity: 16, itemCost: 32000 } },
  // Off: nothing made, nothing priced.
  { id: "gr-off", driver: { ...time({ staff: SUPER_TEST }), state: "off" }, ctx: { weeks: 14 }, expect: { state: "off", quantity: 0, components: 0, itemCost: 0 } },
  // D-1594 the weeks: priced = field + start-up + close-out; with float, shown and checked against the contract time.
  { id: "gr-weeks-18", kind: "weeks", duration: { field_weeks: 14, startup_weeks: 1, closeout_weeks: 3, float_weeks: 2, contract_time_weeks: 16 }, expect: { priced: 18, withFloat: 20, over: true, weekHours: 40 } },
  { id: "gr-weeks-50h", kind: "weeks", duration: { field_weeks: 10, startup_weeks: 1, closeout_weeks: 3, float_weeks: 0, contract_time_weeks: 16, days_per_week: 5, hours_per_day: 10 }, expect: { priced: 14, withFloat: 14, over: false, weekHours: 50 } },
  // The api's Decimals arrive as strings.
  { id: "gr-weeks-strings", kind: "weeks", duration: { field_weeks: "14", startup_weeks: "1.00", closeout_weeks: "3", float_weeks: "2", contract_time_weeks: null }, expect: { priced: 18, withFloat: 20, over: false } },
  // §3.5 the scope's weeks: none without a duration or with the defaults; an alternate's weeks_added as typed.
  { id: "gr-scope-none", kind: "scope", duration: null, expect: { weeks: null } },
  { id: "gr-scope-zero", kind: "scope", duration: { field_weeks: 0, startup_weeks: 0, closeout_weeks: 0, float_weeks: 0 }, expect: { weeks: null } },
  { id: "gr-scope-base", kind: "scope", duration: { field_weeks: 14, startup_weeks: 1, closeout_weeks: 3, float_weeks: 2 }, expect: { weeks: 18 } },
  { id: "gr-scope-alt", kind: "scope", duration: { field_weeks: 14, startup_weeks: 1, closeout_weeks: 3, float_weeks: 2 }, alternate: { weeks_added: 3 }, expect: { weeks: 3 } },
  { id: "gr-scope-deduct", kind: "scope", duration: null, alternate: { weeks_added: "-1" }, expect: { weeks: -1 } },
  // §3.3 the marker: the api's origin, or a node under a flagged root; a plain node is not.
  { id: "gr-marker-origin", kind: "marker", item: { origin: "general_requirement", nodeUuid: null }, nodes: {}, expect: { gr: true } },
  { id: "gr-marker-node", kind: "marker", item: { origin: null, nodeUuid: "child" }, nodes: { root: { parent_uuid: null, general_requirements: true }, child: { parent_uuid: "root" } }, expect: { gr: true } },
  { id: "gr-marker-plain", kind: "marker", item: { origin: null, nodeUuid: "other" }, nodes: { other: { parent_uuid: null } }, expect: { gr: false } },
  // D-1592 a percent of the bid: no component and nothing priced on the line; the rate goes to the bid summary's gross-up
  // (state in_bid, the Total cell's words). Off by default (§7.5): off, no rate handed on.
  { id: "gr-percent-bid", name: "General liability", driver: { kind: "percent", params: { percent: 1, basis: "bid" } }, ctx: { directCost: 400000 }, expect: { state: "in_bid", quantity: 1, unit: "LS", components: 0, itemCost: 0, bidPct: 1, note: "1% of the bid total, in the bid summary" } },
  { id: "gr-percent-bid-off", driver: { kind: "percent", params: { percent: 1, basis: "bid" }, state: "off" }, ctx: {}, expect: { state: "off", components: 0, itemCost: 0, bidPct: null } },
  // §3.2 the table check (`tableCheck`): a general contractor at 400,000.00 is the 300,000–600,000 band; each line the
  // band's percent × the direct cost to the cent, the seven together 40,000.00 (10%).
  { id: "gr-gc-400k-permit", ...gc(400000), expect: { permit_feeTable: 3200 } },
  { id: "gr-gc-400k-utilities", ...gc(400000), expect: { utilitiesTable: 960 } },
  { id: "gr-gc-400k-toilets", ...gc(400000), expect: { toiletsTable: 640 } },
  { id: "gr-gc-400k-power", ...gc(400000), expect: { powerTable: 2000 } },
  { id: "gr-gc-400k-mobilization", ...gc(400000), expect: { mobilizationTable: 10000 } },
  { id: "gr-gc-400k-cleaning", ...gc(400000), expect: { cleaningTable: 2400 } },
  { id: "gr-gc-400k-supervision", ...gc(400000), expect: { supervisionTable: 20800 } },
  { id: "gr-gc-400k-total", ...gc(400000), expect: { sevenTable: 40000, band: "300000-600000" } },
  // Site and utilities at 410,000.00: 615.00 + 506.15 + 1,435.00 + 6,560.00 + 8,610.00 = 17,726.15 (506.145 rounds up).
  { id: "gr-site-410k-total", kind: "check", rates: RATES, jobType: "site_utilities", directCost: 410000, expect: { sevenTable: 17726.15, utilitiesTable: 615, toiletsTable: 506.15, powerTable: 1435, mobilizationTable: 6560, supervisionTable: 8610, permit_feeTable: 0, cleaningTable: 0 } },
  // The edge: a cent under 600,000.00 is still the lower band (60,000.00); exactly 600,000.00 is the higher (51,000.00, 8.5%).
  { id: "gr-edge-599999", ...gc(599999.99), expect: { sevenTable: 60000, band: "300000-600000" } },
  { id: "gr-edge-600000", ...gc(600000), expect: { sevenTable: 51000, band: "600000-1200000" } },
  // P-4: a 40,000.00 alternate is read at its 2,000,000.00 base bid's band (7.5%): 3,000.00, not its own band's 5,600.00.
  { id: "gr-alt-40k-at-2m-band", ...gc(40000, { bandCost: 2000000 }), expect: { sevenTable: 3000, band: "1200000-null" } },
  { id: "gr-alt-40k-own-band", ...gc(40000), expect: { sevenTable: 5600, band: "0-300000" } },
  // The flags at 20%: supervision built 33,000.00 vs 20,800.00 is +58.7%, flagged; toilets 560.00 vs 640.00 is −12.5%, not.
  { id: "gr-check-supervision", ...gc(400000, { built: [{ checkLine: "supervision", amount: 33000 }] }), expect: { supervisionBuilt: 33000, supervisionTable: 20800, supervisionRatio: "+58.7%", supervisionFlagged: true } },
  { id: "gr-check-toilets", ...gc(400000, { built: [{ checkLine: "toilets", amount: 560 }] }), expect: { toiletsBuilt: 560, toiletsTable: 640, toiletsRatio: "−12.5%", toiletsFlagged: false } },
  // Like with like (fix 6): mobilization and the field office together 4,050.00 vs 10,000.00 = −59.5%, flagged; final
  // cleaning 3,600.00 vs 2,400.00 = +50.0%, flagged; the seven-line subtotal 47,370.00 vs 40,000.00 = +18.4%, not
  // flagged; the lines the table has none for, 5,500.00, make the grand total 52,870.00, never compared.
  { id: "gr-check-likewise-mobilization", ...gc(400000, { built: LIKEWISE }), expect: { mobilizationBuilt: 4050, mobilizationTable: 10000, mobilizationRatio: "−59.5%", mobilizationFlagged: true, cleaningRatio: "+50.0%", cleaningFlagged: true } },
  { id: "gr-check-likewise-seven", ...gc(400000, { built: LIKEWISE }), expect: { sevenBuilt: 47370, sevenTable: 40000, sevenRatio: "+18.4%", sevenFlagged: false } },
  { id: "gr-check-likewise-grand", ...gc(400000, { built: LIKEWISE }), expect: { notInTable: 5500, grandTotal: 52870 } },
  // No band for the job type: table figures 0, no ratio, nothing flagged.
  { id: "gr-check-no-band", kind: "check", rates: RATES, jobType: "residential", directCost: 400000, built: [{ checkLine: "supervision", amount: 33000 }], expect: { band: null, sevenTable: 0, sevenBuilt: 33000, sevenRatio: null, sevenFlagged: false, supervisionRatio: null, supervisionFlagged: false } },
  // D-1592 the gross-up (`computeBid`): subtotal 150,000.00, bond 1.5%, liability 1%: ÷ 0.975 = 153,846.15 → bond 2,307.69
  // and liability 1,538.46, each its rate × the total.
  { id: "bid-grossup-total", kind: "bid", ...GROSS, expect: { total: 153846.15 } },
  { id: "bid-grossup-bond", kind: "bid", ...GROSS, expect: { bond: 2307.69 } },
  { id: "bid-grossup-liability", kind: "bid", ...GROSS, expect: { "pob:gl": 1538.46 } },
  // Three shares, builder's risk 0.5% too: ÷ 0.97 → bond 2,319.59, liability 1,546.39, builder's risk 773.20; 154,639.18.
  { id: "bid-grossup-three", kind: "bid", totals: GROSS.totals, rates: { bondPct: 1.5, percentOfBid: [...GROSS.rates.percentOfBid, { key: "br", label: "Builder's risk", pct: 0.5 }] }, expect: { total: 154639.18, bond: 2319.59, "pob:gl": 1546.39, "pob:br": 773.2 } },
  // Off by default (§7.5): with no percent-of-bid line the bond alone is the gross-up it was, ÷ 0.985: 2,284.26 and 152,284.26.
  { id: "bid-grossup-off", kind: "bid", totals: GROSS.totals, rates: { bondPct: 1.5 }, expect: { total: 152284.26, bond: 2284.26 } },
];
