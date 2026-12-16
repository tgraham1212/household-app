// Invented sample answers for Projections › Monthly and Long term, and Settings › Assumptions.
// The figures follow the round 5 B mock-ups: a usual month of 6,240.00 in and 4,531.00 out,
// net worth near 520k today. They hold together (parts add up to their totals) so the screens
// can be built and drawn before the engine answers; they are not the engine's calculation.

import type { Amount, AssumptionValues, Assumptions, LongTerm, LongTermPart, Monthly, Projected } from "../api/client";

const usd = (minor: number): Amount => ({ minor, currency: "USD" });

const TODAY = "2026-12-16";

// -- Settings › Assumptions -------------------------------------------------------------

export const assumptionDefaults: AssumptionValues = {
  return_low: "4.5",
  return_expected: "7.5",
  return_high: "9.5",
  raise: "3.5",
  inflation: "2.5",
  left_over: "cash",
};

/** The defaults, as a new profile holds them. */
export const assumptions: Assumptions = { ...assumptionDefaults, defaults: assumptionDefaults };

/** The owner's own values: a lower expected return, growth to investments. */
export const assumptionsChanged: Assumptions = {
  ...assumptionDefaults,
  return_expected: "6.75",
  inflation: "3",
  left_over: "investments",
  defaults: assumptionDefaults,
};

// -- Projections › Monthly ----------------------------------------------------------------

// A usual month, in cents. Essential 3,350.00 and Discretionary 1,181.00 make 4,531.00.
const SCHEDULED = { essential: 245000, discretionary: 31000 };
const EVERYDAY = { essential: 72000, discretionary: 56100 };
const ONE_TIME = { essential: 18000, discretionary: 31000 };
const INCOME = 624000;
const ESSENTIAL = SCHEDULED.essential + EVERYDAY.essential + ONE_TIME.essential;
const SPENDING = ESSENTIAL + SCHEDULED.discretionary + EVERYDAY.discretionary + ONE_TIME.discretionary;
const LEFT_OVER = INCOME - SPENDING;
const TO_INVESTMENTS = 100000;
const CASH_GROWTH = LEFT_OVER - TO_INVESTMENTS;
const CASH = 2412000;

/** The 12 whole months before December 2026, then December and the 5 after it ahead. */
function monthsByKind(): Monthly["months"] {
  // Small invented swings around the usual month so the columns are not all alike.
  const swing = [3, -2, 1, 4, -3, 0, 2, -1, 5, -4, 1, 2, 0, 0, 0, 0, 0, 0];
  const oneTime = [41000, 18500, 9000, 22000, 64500, 12000, 142000, 186000, 15500, 8000, 37000, 32500];
  const months: Monthly["months"] = [];
  for (let index = 0; index < 18; index++) {
    const year = 2025 + Math.floor((11 + index) / 12);
    const month = ((11 + index) % 12) + 1;
    const ahead = index >= 12;
    const scheduled = SCHEDULED.essential + SCHEDULED.discretionary + swing[index] * 1500;
    const everyday = EVERYDAY.essential + EVERYDAY.discretionary + swing[index] * 2200;
    months.push({
      month: `${year}-${String(month).padStart(2, "0")}`,
      ahead,
      income: usd(ahead ? INCOME : INCOME + (index === 5 ? 180000 : 0)),
      scheduled: usd(scheduled + (ahead && month === 3 ? 162000 : 0)),
      everyday: usd(everyday),
      one_time: usd(ahead ? ONE_TIME.essential + ONE_TIME.discretionary : oneTime[index]),
    });
  }
  return months;
}

/** Today, then each of the next 12 month ends; the bills paid less often than monthly are named. */
function cashAhead(): Monthly["cash_ahead"] {
  const points: Monthly["cash_ahead"] = [{ on: TODAY, cash: usd(CASH), bills: [] }];
  const bills: Record<string, { name: string; amount: Amount }[]> = {
    "2027-03": [{ name: "Home insurance", amount: usd(162000) }],
    "2027-04": [{ name: "Property taxes", amount: usd(284000) }],
    "2027-07": [{ name: "Auto insurance", amount: usd(96000) }],
    "2027-10": [{ name: "Property taxes", amount: usd(284000) }],
  };
  let cash = CASH + Math.round((CASH_GROWTH * 15) / 31);
  for (let step = 0; step < 12; step++) {
    const year = 2026 + Math.floor((11 + step) / 12);
    const month = ((11 + step) % 12) + 1;
    const key = `${year}-${String(month).padStart(2, "0")}`;
    const due = bills[key] ?? [];
    if (step > 0) cash += CASH_GROWTH;
    cash -= due.reduce((sum, bill) => sum + bill.amount.minor, 0);
    const last = new Date(Date.UTC(year, month, 0)).getUTCDate();
    points.push({ on: `${key}-${String(last).padStart(2, "0")}`, cash: usd(cash), bills: due });
  }
  return points;
}

/** The one-time costs of the 12 months: 250.00 or more one by one, then the rest by category. */
const oneTimeRows: Monthly["one_time"]["rows"] = [
  { on: "2026-08-14", name: "Ridgeline Roofing", category: "Maintenance & repairs", essential: true, count: 1, amount: usd(186000) },
  { on: "2026-07-02", name: "Coastline Air", category: "Travel & vacation", essential: false, count: 1, amount: usd(142000) },
  { on: "2026-04-21", name: "Brightway Appliances", category: "Furniture & household", essential: false, count: 1, amount: usd(64500) },
  { on: null, name: "Gifts", category: "Gifts", essential: false, count: 14, amount: usd(98500) },
  { on: null, name: "Clothing", category: "Clothing", essential: false, count: 9, amount: usd(67000) },
  { on: null, name: "Doctor & dentist", category: "Doctor & dentist", essential: true, count: 5, amount: usd(30000) },
];

/** Twelve whole months of history: every figure known. */
export const monthly: Monthly = {
  today: TODAY,
  months_used: 12,
  usual: {
    income: usd(INCOME),
    spending: usd(SPENDING),
    essential: usd(ESSENTIAL),
    left_over: usd(LEFT_OVER),
    left_over_percent: Math.round((LEFT_OVER / INCOME) * 1000) / 10,
    to_investments: usd(TO_INVESTMENTS),
    cash_growth: usd(CASH_GROWTH),
    parts: [
      { kind: "scheduled", essential: true, amount: usd(SCHEDULED.essential) },
      { kind: "everyday", essential: true, amount: usd(EVERYDAY.essential) },
      { kind: "one_time", essential: true, amount: usd(ONE_TIME.essential) },
      { kind: "scheduled", essential: false, amount: usd(SCHEDULED.discretionary) },
      { kind: "everyday", essential: false, amount: usd(EVERYDAY.discretionary) },
      { kind: "one_time", essential: false, amount: usd(ONE_TIME.discretionary) },
    ],
  },
  set_aside: usd(ONE_TIME.essential + ONE_TIME.discretionary),
  cushion: {
    cash: usd(CASH),
    months: Math.round((CASH / ESSENTIAL) * 10) / 10,
    line: usd(ESSENTIAL * 3),
  },
  months: monthsByKind(),
  cash_ahead: cashAhead(),
  one_time: {
    rows: oneTimeRows,
    total: usd(oneTimeRows.reduce((sum, row) => sum + row.amount.minor, 0)),
  },
  added_loans: [],
};

/** A loan whose payment was not found in spending, so it was added as a bill (14.5). */
export const monthlyAddedLoan: Monthly = { ...monthly, added_loans: ["Home Mortgage"] };

/** Three whole months of history: the usual month rests on 3, and only 3 past months are drawn. */
export const monthlyThreeMonths: Monthly = {
  ...monthly,
  months_used: 3,
  months: monthly.months.slice(9),
  one_time: {
    rows: [
      { on: "2026-11-12", name: "Brightway Appliances", category: "Furniture & household", essential: false, count: 1, amount: usd(64500) },
      { on: null, name: "Gifts", category: "Gifts", essential: false, count: 6, amount: usd(37000) },
      { on: null, name: "Doctor & dentist", category: "Doctor & dentist", essential: true, count: 3, amount: usd(45500) },
    ],
    total: usd(147000),
  },
};

/** A new profile: not yet a whole month of history, so nothing is projected; only cash is known. */
export const monthlyNoHistory: Monthly = {
  today: TODAY,
  months_used: 0,
  usual: null,
  set_aside: null,
  cushion: { cash: usd(CASH), months: null, line: null },
  months: [],
  cash_ahead: [],
  one_time: { rows: [], total: usd(0) },
  added_loans: [],
};

// -- Projections › Long term --------------------------------------------------------------

// Today's parts, in cents: net worth 519,649.68.
const TODAY_PARTS: Record<LongTermPart, number> = {
  cash: CASH,
  investments: 14291844,
  retirement: 8830615,
  homes: 45200000,
  debts: -18641072 - 128419,
  other: 0,
};
const RETIREMENT_IN = 85000; // a month
const HOME_GROWTH = { low: 0.01, expected: 0.035, high: 0.055 };
const RETURNS = { low: 0.045, expected: 0.075, high: 0.095 };
const INFLATION = 0.025;
const MORTGAGE_RATE = 0.06 / 12;
const MORTGAGE_MONTHS = 174; // paid off June 2041

function grow(start: number, yearly: number, added: number, months: number): number {
  const monthly = Math.pow(1 + yearly, 1 / 12) - 1;
  let balance = start;
  for (let step = 0; step < months; step++) balance = Math.round(balance * (1 + monthly) + added);
  return balance;
}

function mortgageLeft(months: number): number {
  const start = 18641072;
  const payment = (start * MORTGAGE_RATE) / (1 - Math.pow(1 + MORTGAGE_RATE, -MORTGAGE_MONTHS));
  let balance = start;
  for (let step = 0; step < Math.min(months, MORTGAGE_MONTHS); step++) {
    balance = balance * (1 + MORTGAGE_RATE) - payment;
  }
  return months >= MORTGAGE_MONTHS ? 0 : Math.round(balance);
}

function projected(expected: number, low: number, high: number, years: number): Projected {
  return {
    expected: usd(expected),
    low: usd(low),
    high: usd(high),
    today_dollars: usd(Math.round(expected / Math.pow(1 + INFLATION, years))),
  };
}

function point(years: number): LongTerm["points"][number] {
  const months = years * 12;
  const level = (figure: number) => projected(figure, figure, figure, years);
  const byRange = (figure: (range: "low" | "expected" | "high") => number) =>
    projected(figure("expected"), figure("low"), figure("high"), years);
  const parts: Record<LongTermPart, Projected> = {
    cash: level(TODAY_PARTS.cash + CASH_GROWTH * months),
    investments: byRange((range) => grow(TODAY_PARTS.investments, RETURNS[range], TO_INVESTMENTS, months)),
    retirement: byRange((range) => grow(TODAY_PARTS.retirement, RETURNS[range], RETIREMENT_IN, months)),
    homes: byRange((range) => Math.round(TODAY_PARTS.homes * Math.pow(1 + HOME_GROWTH[range], years))),
    debts: level(-mortgageLeft(months) - 128419),
    other: level(TODAY_PARTS.other),
  };
  const sum = (range: "low" | "expected" | "high") =>
    Object.values(parts).reduce((total, part) => total + part[range].minor, 0);
  return {
    years,
    on: `${2026 + years}-12-31`,
    net_worth: projected(sum("expected"), sum("low"), sum("high"), years),
    parts,
  };
}

/** The usual case: every part grows, the mortgage is paid off in June 2041. */
export const longTerm: LongTerm = {
  today: TODAY,
  assumptions: assumptionDefaults,
  usual: { income: usd(INCOME), spending: usd(SPENDING) },
  contributions: { investments: usd(TO_INVESTMENTS * 12), retirement: usd(RETIREMENT_IN * 12) },
  points: Array.from({ length: 21 }, (_, years) => point(years)),
  mortgage_paid_off: "2041-06",
  cash_below_zero: null,
  held: [],
  zillow: true,
};

/** Parts held level, and cash falling below zero in year 14. */
export const longTermHeld: LongTerm = {
  ...longTerm,
  cash_below_zero: 14,
  held: [
    { name: "Lake Cabin", why: "no_growth" },
    { name: "Car Loan", why: "no_schedule" },
  ],
};

/** A new profile: not yet a whole month of history, so nothing is added or taken each month. */
export const longTermNoHistory: LongTerm = { ...longTerm, usual: null };

/** Parts held level, with cash and everything else as usual. */
export const longTermHeldLevel: LongTerm = { ...longTerm, held: longTermHeld.held };

/** Cash spent down by 1,800.00 a year, so it falls below zero in year 14; net worth follows. */
export const longTermCashShort: LongTerm = {
  ...longTerm,
  cash_below_zero: 14,
  points: longTerm.points.map((ahead) => {
    const cash = usd(CASH - ahead.years * 180000);
    const level = { expected: cash, low: cash, high: cash, today_dollars: usd(Math.round(cash.minor / Math.pow(1 + INFLATION, ahead.years))) };
    const parts = { ...ahead.parts, cash: level };
    const sum = (range: "expected" | "low" | "high" | "today_dollars") =>
      Object.values(parts).reduce((total, part) => total + part[range].minor, 0);
    return {
      ...ahead,
      parts,
      net_worth: { expected: usd(sum("expected")), low: usd(sum("low")), high: usd(sum("high")), today_dollars: usd(sum("today_dollars")) },
    };
  }),
};
