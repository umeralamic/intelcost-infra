// Test figures, not a starter set: a small invented set of templates and prices the quantity table's D-1612 rows run through
// `starterLinesFor`. Every line, share, rate, price and percent here is invented to reach each rule once: size bands, a
// job type's own line, a percent read from the band, a price key, a craft's hours, a line that waits for a typed
// quantity, a percent of the bid, two that start off and a hidden one. One object per template as the api reads it
// (`GrTemplateRead`; the uuids are stand-ins, the rules never read them). The band percents come from
// genreq-cases.mjs's RATES, invented too. A real starter set is data: it is loaded into a workspace, never kept here.
const GC = ["gc_all_trades"];
const GC_RES = ["gc_all_trades", "residential"];
const GC_SITE = ["gc_all_trades", "site_utilities"];
const staff = (role, share, price_key) => ({ staff: [{ role, share, price_key }] });
const template = (key, node, driver_kind, default_params, cost_kind, check_line, on_for = {}, extra = {}) => ({
  uuid: `template:${key}`,
  key,
  node_uuid: `node:${node}`,
  driver_kind,
  default_params,
  cost_kind,
  check_line,
  on_for,
  off_reason: null,
  hidden: false,
  is_seed: false,
  ...extra,
});

export const STARTER_TEMPLATES = [
  template("superintendent_small", "T.01", "time", staff("Superintendent", 0.4, "superintendent"), "labor", "supervision", { job_types: GC, cost_below: 250000 }),
  template("superintendent_large", "T.01", "time", staff("Superintendent", 0.8, "superintendent"), "labor", "supervision", { job_types: GC, cost_from: 250000 }),
  template("superintendent_site_residential", "T.01", "time", staff("Superintendent", 0.3, "superintendent"), "labor", "supervision", { job_types: ["site_utilities", "residential"] }),
  template("project_manager", "T.02", "time", staff("Project manager", 0.2, "project_manager"), "labor", "supervision"),
  template("field_office", "T.03", "time", { price_key: "office", count: 1 }, "equipment", "mobilization", { job_types: GC, cost_from: 250000 }),
  template("toilets", "T.04", "time", { price_key: "toilet", count: 2 }, "equipment", "toilets"),
  template("mobilization", "T.05", "one_time", { visits: 1, labor_hours: 50, fees: 800 }, "labor", "mobilization"),
  template("punch_list", "T.06", "one_time", { visits: 1, labor_hours: 60, role: "Carpenter" }, "labor", "none", { job_types: GC_RES }),
  template("cleaning_gc", "T.07", "time", { ...staff("Laborer", 0.1, "laborer"), weeks_of: "field" }, "labor", "none", { job_types: GC, cost_from: 250000 }),
  template("cleaning_residential", "T.07", "time", { ...staff("Laborer", 0.1, "laborer"), weeks_of: "field" }, "labor", "none", { job_types: ["residential"] }),
  template("permits", "T.08", "percent", { percent: 1.5, basis: "direct_cost", percent_of_band: { check_line: "permit_fee", factor: 1 } }, "other", "permit_fee"),
  template("plan_review", "T.09", "percent", { percent: 0.4, basis: "direct_cost", percent_of_band: { check_line: "permit_fee", factor: 0.5 } }, "other", "permit_fee", { job_types: GC }),
  template("small_tools", "T.10", "percent", { percent: 2, basis: "direct_labor" }, "other", "none"),
  template("first_aid", "T.11", "quantity", { basis: "labor_hours", factor: 1, unit: "HR", rate: 0.06, cost_kind: "material" }, "material", "none"),
  template("final_clean", "T.12", "quantity", { basis: "gross_sf", factor: 1, unit: "SF", rate: 0.25, cost_kind: "subcontract" }, "subcontract", "cleaning", { job_types: GC_RES }),
  template("survey", "T.13", "one_time", { visits: 2, amount: 900 }, "subcontract", "none", { job_types: GC_SITE }),
  template("printing", "T.14", "quantity", { basis: "sheets", factor: 2, unit: "EA", rate: 5, cost_kind: "other" }, "other", "none", { job_types: ["site_utilities"] }),
  template("dumpsters", "T.15", "time", { rate: 200, rate_unit: "week", count: 1, weeks_of: "field" }, "other", "none", { job_types: GC_RES }),
  template("water_truck", "T.16", "time", { price_key: "water_truck", count: 1, weeks_of: "earthwork" }, "equipment", "mobilization", { job_types: ["site_utilities"] }),
  template("concrete_testing", "T.17", "quantity", { basis: "typed", unit: "EA", rate: 110, cost_kind: "subcontract" }, "subcontract", "none", { job_types: GC_SITE }),
  template("liability", "T.18", "percent", { percent: 1, basis: "bid" }, "other", "none"),
  template("safety_manager", "T.19", "time", staff("Safety manager", 0.2, "project_manager"), "labor", "supervision", { job_types: GC }, { off_reason: "Off: on when the contract asks for one" }),
  template("snow_removal", "T.20", "amount", {}, "equipment", "none", {}, { off_reason: "Off: on with winter weeks; type the amount" }),
  template("hidden_line", "T.21", "amount", { amount: 999 }, "other", "none", {}, { hidden: true }),
].map((t, position) => ({ ...t, position }));

export const STARTER_PRICES = {
  superintendent: { unit: "week", rate: 2600 },
  project_manager: { unit: "week", rate: 3400 },
  laborer: { unit: "week", rate: 1640 },
  office: { unit: "4_weeks", rate: 300 },
  toilet: { unit: "4_weeks", rate: 160 },
  water_truck: { unit: "week", rate: 500 },
};
