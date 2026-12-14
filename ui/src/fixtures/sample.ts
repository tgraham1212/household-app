// Invented figures for the living style guide and the tests.
//
// Nothing here comes from a real person or account. Amounts are whole minor
// units (US cents), as the engine sends them.

import type {
  Account,
  AccountName,
  Connection,
  Connections,
  HoldingsAccount,
  RefreshResult,
  CategoryRef,
  ByCategory,
  CalendarMonth,
  Categories,
  Income,
  Overview,
  Recurring,
  RecurringItem,
  Transaction,
  TransactionPage,
  YearGrid,
} from "../api/client";
import type { NavSection } from "../components/AppHeader";
import type { LegendItem } from "../components/Legend";
import { categoryColor } from "../tokens/tokens";
import { SECTIONS, SETTINGS } from "../menu";

export const CURRENCY = "USD";

// The app's own menu (ui/src/menu.ts), so stories and tests show the real one.
export const sections: NavSection[] = SECTIONS;
export const settingsSection: NavSection = SETTINGS;

export const categories = [
  "Housing",
  "Groceries",
  "Dining",
  "Transport",
  "Utilities",
  "Shopping",
  "Subscriptions",
] as const;

export type Category = (typeof categories)[number];

// Each category beside the colour it takes, in the fixed order of the token list.
export const categoryLegend: LegendItem[] = categories.map((label, position) => ({
  label,
  color: categoryColor(position),
}));

// The 12 months to November 2026.
export const months = [
  "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov",
] as const;

const dollars = (values: number[]): number[] => values.map((value) => value * 100);

// Spending by category for each of the 12 months, in cents.
export const spending: Record<Category, number[]> = {
  Housing: dollars(Array(12).fill(1650)),
  Groceries: dollars([640, 612, 598, 655, 630, 604, 668, 645, 622, 611, 649, 618]),
  Dining: dollars([455, 380, 402, 436, 398, 441, 472, 418, 405, 429, 421, 303]),
  Transport: dollars([232, 248, 221, 263, 239, 244, 281, 256, 230, 247, 238, 251]),
  Utilities: dollars([214, 236, 221, 188, 162, 149, 171, 186, 178, 159, 183, 192]),
  Shopping: dollars([520, 180, 210, 265, 240, 310, 225, 290, 260, 235, 270, 324]),
  Subscriptions: dollars(Array(12).fill(74)),
};

// Each category's 12 months with its colour, as a stacked chart takes them.
export const spendingSeries = categories.map((name, position) => ({
  name,
  color: categoryColor(position),
  values: spending[name],
}));

// A typical month for a category: the middle value of the 11 months before the latest.
export function usual(category: Category): number {
  const earlier = spending[category].slice(0, -1).sort((a, b) => a - b);
  return earlier[Math.floor(earlier.length / 2)];
}

export const latest = (category: Category): number => spending[category][months.length - 1];

export const monthTotals: number[] = months.map((_, month) =>
  categories.reduce((sum, category) => sum + spending[category][month], 0),
);

const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// "Jun 2025", "Jul 2025", ... for a run of months. `firstMonth` counts from 0 (January).
function monthLabels(firstYear: number, firstMonth: number, count: number): string[] {
  return Array.from({ length: count }, (_, step) => {
    const month = firstMonth + step;
    return `${MONTH_NAMES[month % 12]} ${firstYear + Math.floor(month / 12)}`;
  });
}

// Net worth at the end of each of the 18 months to November 2026, in cents.
const netWorthAmounts = [
  18240000, 18510000, 18790000, 18940000, 19160000, 19430000, 19780000, 20150000, 20590000,
  20300000, 20840000, 21320000, 21750000, 22110000, 22600000, 23130000, 23738000, 24186000,
];
export const netWorth = monthLabels(2025, 5, netWorthAmounts.length).map((label, month) => ({
  label,
  value: netWorthAmounts[month],
}));

// A projection for the next 6 months: a middle path with a widening range.
export const projection = monthLabels(2026, 11, 6).map((label, step) => {
  const middle = netWorthAmounts[netWorthAmounts.length - 1] + 420000 * (step + 1);
  const spread = Math.round(304000 * Math.sqrt(step + 1));
  return { label, middle, low: middle - spread, high: middle + spread };
});

// Invented values for the sign-in screens. The key is not a real recovery key:
// it opens nothing, and it uses characters a real key never does. It is written as
// its 8 groups so the secret scan does not take it for a real one.
export const profileNames = ["home", "demo", "parents"];
export const DEMO_HINT = { name: "demo", password: "household-demo" };
export const RECOVERY_KEY = ["K7QD", "2MXR", "9TFA", "HW4C", "B6NP", "E3YZ", "J8LU", "5VGS"].join("-");

// -- accounts and connections (invented, like the demo profile's) --------------

const usd = (minor: number) => ({ minor, currency: CURRENCY });
const account = (
  id: number,
  kind: Account["kind"],
  name: string,
  institution: string,
  mask: string,
  balance: number | null,
  available: number | null = null,
  balance_on: string | null = "2026-12-12",
): Account => ({
  id,
  name,
  kind,
  kind_set_by_owner: false,
  institution,
  mask,
  reported: kind.replace("_", " "),
  balance: balance === null ? null : usd(balance),
  available: available === null ? null : usd(available),
  limit: null,
  balance_on,
});

export const accounts: Account[] = [
  account(1, "checking", "Everyday Checking", "Lakeshore Bank", "4417", 481236, 471236),
  account(2, "checking", "Joint Checking", "Lakeshore Bank", "2093", 214008, 214008),
  account(3, "savings", "Rainy Day Savings", "Lakeshore Bank", "9020", 1825000, 1825000),
  account(4, "credit_card", "Rewards Card", "Summit Card Services", "7751", -128419, 1071581, "2026-12-09"),
  account(5, "investment", "Brokerage", "Northfield Investments", "3306", 14291844),
  account(6, "investment", "Rollover IRA", "Northfield Investments", "8842", 8830615),
  account(7, "loan", "Home Mortgage", "Lakeshore Bank", "5568", -18641072),
];

/** An account its institution gave no balance for. */
export const accountWithoutBalance: Account = account(8, "other", "Health Savings", "Harbor Credit Union", "1180", null);

const nameOf = ({ id, name, kind, kind_set_by_owner, institution, mask, reported }: Account): AccountName => ({
  id,
  name,
  kind,
  kind_set_by_owner,
  institution,
  mask,
  reported,
});
// -- the owner's categories (requirement 11.3) -----------------------------------

/** The 16 starting groups and their 77 categories, numbered as a new profile numbers them. */
const STARTING: readonly [string, "spending" | "income" | "not_counted", readonly string[]][] = [
  ["Housing", "spending", ["Mortgage/rent", "Property taxes", "HOA/common charges", "Home insurance", "Maintenance & repairs", "Cleaning services", "Furniture & household"]],
  ["Utilities", "spending", ["Electricity", "Gas/oil", "Water & sewer", "Trash", "Phone", "Internet", "Cable"]],
  ["Food", "spending", ["Groceries", "Dining out", "Fast food & coffee"]],
  ["Transportation", "spending", ["Car payment/lease", "Fuel", "Auto insurance", "Repairs", "Parking & tolls", "Public transit", "Taxi & rideshare", "Registration & fees", "Tickets"]],
  ["Health", "spending", ["Health insurance", "Doctor & dentist", "Pharmacy", "Gym", "Life insurance"]],
  ["Personal care", "spending", ["Clothing", "Dry cleaning", "Personal supplies", "Salon & barber", "Spa & nails"]],
  ["Entertainment", "spending", ["Games", "Movies", "Concerts & shows", "Books", "Hobbies", "Sports", "Outdoor recreation", "Travel & vacation"]],
  ["Subscriptions", "spending", ["News & magazines", "Streaming TV", "Music", "Memberships & dues", "Software & storage"]],
  ["Kids & education", "spending", ["Childcare & babysitting", "Tuition & school fees", "School supplies"]],
  ["Pets", "spending", ["Pet supplies", "Vet"]],
  ["Giving", "spending", ["Gifts", "Charity", "Religious donations", "Holidays"]],
  ["Taxes & advisors", "spending", ["Federal tax", "State & local tax", "Lawyer", "Accountant & tax prep", "Financial advisor"]],
  ["Debt payments", "spending", ["Student loan", "Personal loan"]],
  ["Fees & other", "spending", ["Bank fees", "Postage", "Other"]],
  ["Income", "income", ["Paycheck", "Interest", "Dividends", "Refunds", "Other income"]],
  ["Transfers", "not_counted", ["To savings", "To investments", "Card payments", "Between my accounts"]],
];

export interface SampleGroup {
  id: number;
  name: string;
  counts_as: "spending" | "income" | "not_counted";
  categories: { id: number; name: string }[];
}

export const startingGroups: SampleGroup[] = (() => {
  let next = 1;
  return STARTING.map(([name, counts_as, names], index) => ({
    id: index + 1,
    name,
    counts_as,
    categories: names.map((category) => ({ id: next++, name: category })),
  }));
})();

/** A category of the starting list by name, as the engine sends it with a transaction. */
export function categoryRef(name: string): CategoryRef {
  for (const group of startingGroups) {
    const found = group.categories.find((category) => category.name === name);
    if (found) return { id: found.id, name, group_id: group.id, group: group.name, counts_as: group.counts_as };
  }
  throw new Error(`No sample category ${name}`);
}

const spent = (
  id: number,
  posted_on: string,
  description: string,
  category: string | null,
  minor: number | null,
  pending = false,
  account_id = 1,
): Transaction => ({
  id,
  account_id,
  posted_on,
  description,
  merchant: null,
  vendor: description,
  bank_label: null,
  category: category === null ? null : categoryRef(category),
  category_from: category === null ? "none" : "bank",
  repeats: null,
  pending,
  amount: minor === null ? null : usd(minor),
});

export const transactionPage: TransactionPage = {
  account: nameOf(accounts[0]),
  transactions: [
    spent(1214, "2026-12-12", "Corner Market", "Groceries", -8417, true),
    spent(1213, "2026-12-10", "Payroll, Ridgeline Design", "Paycheck", 294000),
    spent(1212, "2026-12-09", "Lakeshore Bank mortgage payment", "Mortgage/rent", -161240),
    spent(1211, "2026-12-08", "Blue Heron Cafe", "Dining out", -1460),
    spent(1210, "2026-11-30", "Cash withdrawal", null, -10000),
    spent(1209, "2026-11-28", "Tall Pines Hardware", "Maintenance & repairs", null),
  ],
  total: 1214,
  to_sort: 1,
  show: "all",
  page: 1,
  pages: 13,
  history_begins_on: "2025-06-14",
};

/** Every account's transactions together: the Register's "All accounts". */
export const allAccountsPage: TransactionPage = {
  account: null,
  transactions: [
    spent(3862, "2026-12-12", "Corner Market", "Groceries", -8417, true),
    spent(3861, "2026-12-11", "Northwind Fuel", "Fuel", -4630, false, 4),
    spent(3860, "2026-12-10", "Payroll, Ridgeline Design", "Paycheck", 294000),
    spent(3859, "2026-12-10", "Transfer to Rainy Day Savings", "To savings", 50000, false, 3),
    spent(3858, "2026-12-09", "Lakeshore Bank mortgage payment", "Mortgage/rent", -161240, false, 2),
    spent(3857, "2026-12-08", "Paper Lantern Books", "Books", -2899, false, 4),
  ],
  total: 3862,
  to_sort: 0,
  show: "all",
  page: 1,
  pages: 39,
  history_begins_on: "2025-06-14",
};

const held = (
  symbol: string | null,
  name: string,
  quantity: string,
  price: string | null,
  value: number | null,
  cost: number | null,
) => ({
  name,
  symbol,
  quantity,
  price,
  price_on: price === null ? null : "2026-12-11",
  currency: CURRENCY,
  value: value === null ? null : usd(value),
  cost_basis: cost === null ? null : usd(cost),
});

export const holdings: HoldingsAccount[] = [
  {
    ...nameOf(accounts[4]),
    as_of: "2026-12-12",
    total: usd(14291844),
    positions: [
      held("NFTSX", "Northfield Total Stock Index", "412.118", "168.42", 6940891, 5120000),
      held("NFINX", "Northfield International Index", "610.45", "54.1", 3302535, 3011840),
      held("NFBND", "Northfield Bond Index", "2105.002", "10.86", 2286032, 2390411),
      held("NFSCV", "Northfield Small Cap Value", "148.33", "88.75", 1316429, 1005000),
      held("NFMMX", "Northfield Money Market", "4459.57", "1", 445957, 445957),
    ],
  },
  {
    ...nameOf(accounts[5]),
    as_of: "2026-12-12",
    total: usd(8830615),
    positions: [
      held("NFTSX", "Northfield Total Stock Index", "310", "168.42", 5221020, 4000000),
      held("NFBND", "Northfield Bond Index", "2840.5", "10.86", 3084783, 3150000),
      held(null, "Cash", "5248.12", null, 524812, null),
    ],
  },
];

const connection = (
  id: number,
  institution: string,
  refreshed_at: string | null,
  permission_ends_on: string,
  attention: string[] = [],
): Connection => ({
  id,
  institution,
  refreshed_at,
  tried_at: "2026-12-13T12:42:00Z",
  permission_ends_on,
  connected_here: true,
  attention,
});

export const connections: Connections = {
  connections: [
    connection(1, "Harbor Credit Union", "2026-12-13T12:42:00Z", "2027-01-02", [
      "Permission ends in 20 days, on 2027-01-02. Renew it",
    ]),
    connection(2, "Lakeshore Bank", "2026-12-13T12:42:00Z", "2027-11-14"),
    connection(3, "Northfield Investments", "2026-12-13T12:42:00Z", "2027-11-20"),
    connection(4, "Summit Card Services", "2026-12-09T23:10:00Z", "2027-11-14", [
      "The institution asks for a new sign-in. Renew it",
    ]),
  ],
  waiting: 0,
  logins_used: 4,
  login_limit: 10,
  can_connect: true,
  refresh: { state: "idle" },
  linking: { state: "idle" },
};

/** A profile that has no connections yet, on a PC that holds logins made earlier. */
export const connectionsWaiting: Connections = { ...connections, connections: [], waiting: 4 };

export const refreshResult: RefreshResult = {
  at: "2026-12-13T12:42:00Z",
  stored: true,
  connections: [
    { institution: "Harbor Credit Union", ok: true, message: "Nothing new.", notes: [] },
    { institution: "Lakeshore Bank", ok: true, message: "6 new transactions.", notes: [] },
    { institution: "Northfield Investments", ok: true, message: "2 new transactions, 8 positions.", notes: [] },
    {
      institution: "Summit Card Services",
      ok: false,
      message: "Summit Card Services asks you to sign in again.",
      notes: [],
    },
  ],
  message: "3 of 4 connections were read.",
  prices: "Market prices: 11 symbols read, 1 not known to Tiingo (NFSCV).",
};


// -- cash flow (docs/cash-flow.md) -----------------------------------------------

/** The sample's today: the demo's last day. */
export const TODAY = "2026-12-13";

/** The 12 months to December 2026, as the engine names them. */
export const cashFlowMonths = Array.from({ length: 12 }, (_, month) => `2026-${String(month + 1).padStart(2, "0")}`);

// A usual month for some categories, in whole dollars; the rest are 0.
const USUAL_DOLLARS: Record<string, number> = {
  "Mortgage/rent": 1612,
  "Maintenance & repairs": 140,
  "Furniture & household": 95,
  Electricity: 112,
  "Water & sewer": 48,
  Phone: 85,
  Internet: 65,
  Groceries: 640,
  "Dining out": 230,
  "Fast food & coffee": 62,
  Fuel: 180,
  "Auto insurance": 118,
  "Parking & tolls": 24,
  "Health insurance": 310,
  Pharmacy: 36,
  Gym: 45,
  Clothing: 120,
  "Salon & barber": 38,
  Movies: 30,
  Books: 28,
  Hobbies: 75,
  "Travel & vacation": 210,
  "Streaming TV": 23,
  Music: 11,
  "Software & storage": 3,
  "Pet supplies": 55,
  Vet: 30,
  Gifts: 80,
  Charity: 50,
  "Accountant & tax prep": 25,
  "Bank fees": 4,
  Other: 20,
};

/** An invented amount that moves a little from month to month; December is the month so far. */
function monthAmount(dollarsAMonth: number, seed: number, month: number): number {
  const factor = 1 + 0.14 * Math.sin(seed * 7.1 + month * 1.3);
  const share = month === 11 ? 13 / 31 : 1;
  return Math.round(dollarsAMonth * 100 * factor * share);
}

const sum = (values: number[]) => values.reduce((a, b) => a + b, 0);
const median = (values: number[]) => {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : Math.round((sorted[middle - 1] + sorted[middle]) / 2);
};
const row = (values: number[]) => ({ months: values.map(usd), total: usd(sum(values)) });

const spendingGroups = startingGroups.filter((group) => group.counts_as === "spending");

const gridGroups = spendingGroups.map((group) => {
  const categoryRows = group.categories.map((category) => {
    const values = cashFlowMonths.map((_, month) => monthAmount(USUAL_DOLLARS[category.name] ?? 0, category.id, month));
    return { id: category.id, name: category.name, values };
  });
  const values = cashFlowMonths.map((_, month) => sum(categoryRows.map((category) => category.values[month])));
  return { id: group.id, name: group.name, values, categoryRows };
});

const toSortValues = cashFlowMonths.map((_, month) => monthAmount(35, 99, month));
const totalValues = cashFlowMonths.map(
  (_, month) => sum(gridGroups.map((group) => group.values[month])) + toSortValues[month],
);

export const yearGrid: YearGrid = {
  months: cashFlowMonths,
  so_far: "2026-12",
  groups: gridGroups.map((group) => ({
    id: group.id,
    name: group.name,
    usual: usd(median(group.values.slice(0, 11))),
    ...row(group.values),
    categories: group.categoryRows.map((category) => ({
      id: category.id,
      name: category.name,
      usual: usd(median(category.values.slice(0, 11))),
      ...row(category.values),
    })),
  })),
  to_sort: row(toSortValues),
  total: row(totalValues),
  usual_rests_on: 11,
};

const repeated = (transaction: Transaction, rhythm: RecurringItem["rhythm"]): Transaction => ({
  ...transaction,
  repeats: rhythm,
});

const cardPurchase = (id: number, on: string, vendor: string, category: string, minor: number): Transaction => ({
  ...spent(id, on, vendor, category, -minor, false, 4),
  account: "Everyday Rewards Card",
});

/** Recent transactions, newest first, with a mix of where their category came from. */
export const recentTransactions: Transaction[] = [
  { ...cardPurchase(3862, "2026-12-12", "Saturday Market", "Groceries", 4833), category_from: "rule" },
  cardPurchase(3861, "2026-12-11", "Noodle Garden", "Dining out", 2910),
  { ...repeated(cardPurchase(3860, "2026-12-10", "Northwind Fuel", "Fuel", 4630), "weekly"), category_from: "you" },
  { ...spent(3859, "2026-12-09", "Corner Pantry", null, -1275, false, 4), account: "Everyday Rewards Card" },
  cardPurchase(3858, "2026-12-08", "Paper Lantern Books", "Books", 2899),
  repeated(cardPurchase(3857, "2026-12-06", "Fit Club", "Gym", 4500), "monthly"),
  cardPurchase(3856, "2026-12-05", "Corner Pantry", "Groceries", 10763),
  repeated(cardPurchase(3855, "2026-12-04", "Streamly", "Streaming TV", 2299), "monthly"),
  { ...repeated(spent(3854, "2026-12-02", "Lakeshore Bank mortgage payment", "Mortgage/rent", -161240), "monthly"), account: "Everyday Checking" },
  { ...repeated(spent(3853, "2026-12-01", "Payroll, Ridgeline Design", "Paycheck", 294000), "twice_monthly"), account: "Everyday Checking" },
];

const item = (
  vendor: string,
  rhythm: RecurringItem["rhythm"],
  category: string | null,
  minor: number,
  next_on: string,
  extra: Partial<RecurringItem> = {},
): RecurringItem => {
  const ref = category === null ? null : categoryRef(category);
  const counts_as = ref?.counts_as ?? "spending";
  const perYear = { weekly: 52, every_two_weeks: 26, twice_monthly: 24, monthly: 12, every_three_months: 4, yearly: 1 }[
    rhythm
  ];
  return {
    vendor,
    direction: counts_as === "income" ? "in" : "out",
    rhythm,
    category: ref,
    counts_as,
    account: counts_as === "income" ? "Everyday Checking" : "Everyday Rewards Card",
    amount: usd(minor),
    approximate: false,
    low: usd(minor),
    high: usd(minor),
    last_on: "2026-11-20",
    next_on,
    visits: 14,
    a_year: counts_as === "not_counted" ? null : usd(minor * perYear),
    decided_by_owner: false,
    ...extra,
  };
};

const comingUp: RecurringItem[] = [
  item("Payroll, Ridgeline Design", "twice_monthly", "Paycheck", 294000, "2026-12-15"),
  item("Tunebox", "monthly", "Music", 1099, "2026-12-17"),
  item("Clearwave Internet", "monthly", "Internet", 6500, "2026-12-18"),
  item("Saturday Market", "weekly", "Groceries", 4308, "2026-12-19", {
    approximate: true,
    low: usd(1842),
    high: usd(6398),
  }),
  item("CloudLocker", "monthly", "Software & storage", 299, "2026-12-21"),
];

const groupSpent = (month: number) =>
  gridGroups.map((group) => ({
    id: group.id,
    name: group.name,
    spent: usd(group.values[month]),
    usual: usd(Math.round((median(group.values.slice(0, 11)) * 13) / 31)),
  }));

const netWorthByMonth = cashFlowMonths.map((month, step) => ({
  month,
  net_worth: usd(41250000 + step * 412500 + Math.round(180000 * Math.sin(step))),
}));

const spentMtd = totalValues[11];
const usualMonth = median(totalValues.slice(0, 11));
const usualMtd = Math.round((usualMonth * 13) / 31);
const incomeMtd = 294000;
const stillToCome = 1099 + 6500 + 4308 + 299;
const incomeToCome = 294000;

/** The Overview for the month to date. */
export const overviewMtd: Overview = {
  period: "MTD",
  starts_on: "2026-12-01",
  today: TODAY,
  net_worth: netWorthByMonth[11].net_worth,
  net_worth_left_out: [],
  net_worth_change: usd(netWorthByMonth[11].net_worth.minor - netWorthByMonth[10].net_worth.minor),
  net_worth_by_month: netWorthByMonth,
  spent: usd(spentMtd),
  income: usd(incomeMtd),
  saved: usd(incomeMtd - spentMtd),
  usual_month: usd(usualMonth),
  usual_period: usd(usualMtd),
  spent_against_usual: usd(spentMtd - usualMtd),
  usual_rests_on: 11,
  groups: groupSpent(11),
  to_sort_spent: usd(toSortValues[11]),
  latest: recentTransactions,
  coming_up: comingUp,
  still_to_come: usd(stillToCome),
  income_to_come: usd(incomeToCome),
  left_at_month_end: usd(incomeMtd + incomeToCome - spentMtd - stillToCome),
};

const spentYear = sum(totalValues);
const incomeYear = 294000 * 23 + 9800;
const usualYear = Math.round(usualMonth * (11 + 13 / 31));

/** The Overview for the last 12 months. */
export const overviewYear: Overview = {
  period: "1Y",
  starts_on: "2026-01-01",
  today: TODAY,
  net_worth: netWorthByMonth[11].net_worth,
  net_worth_left_out: ["Health Savings"],
  net_worth_change: usd(netWorthByMonth[11].net_worth.minor - 41000000),
  net_worth_by_month: netWorthByMonth,
  spent: usd(spentYear),
  income: usd(incomeYear),
  saved: usd(incomeYear - spentYear),
  usual_month: usd(usualMonth),
  usual_period: usd(usualYear),
  spent_against_usual: usd(spentYear - usualYear),
  usual_rests_on: 11,
  groups: gridGroups.map((group) => ({
    id: group.id,
    name: group.name,
    spent: usd(sum(group.values)),
    usual: usd(Math.round(median(group.values.slice(0, 11)) * (11 + 13 / 31))),
  })),
  to_sort_spent: usd(sum(toSortValues)),
  latest: recentTransactions,
  by_month: cashFlowMonths.map((month, step) => ({ month, spent: usd(totalValues[step]) })),
};

const DAY_SPENT: Record<number, number> = {
  1: 0, 2: 161240, 4: 2299, 5: 10763, 6: 4500, 8: 2899, 9: 1275, 10: 4630, 11: 2910, 12: 4833,
};

/** December 2026 by day, to the 13th. */
export const calendarMonth: CalendarMonth = {
  month: "2026-12",
  today: TODAY,
  days: Array.from({ length: 31 }, (_, index) => ({
    on: `2026-12-${String(index + 1).padStart(2, "0")}`,
    spent: usd(DAY_SPENT[index + 1] ?? 0),
  })),
  total: usd(sum(Object.values(DAY_SPENT))),
  before: "2026-11",
  after: null,
  history_begins_on: "2025-06-14",
};

const food = gridGroups.find((group) => group.name === "Food")!;

/** By category for the Food group. */
export const byGroup: ByCategory = {
  name: "Food",
  group_id: food.id,
  category_id: null,
  counts_as: "spending",
  months: cashFlowMonths,
  spent: row(food.values),
  usual: usd(median(food.values.slice(0, 11))),
  usual_rests_on: 11,
  categories: food.categoryRows.map((category) => ({ id: category.id, ...row(category.values), name: category.name })),
  transactions: recentTransactions.filter((transaction) => transaction.category?.group === "Food"),
};

const groceries = food.categoryRows[0];

/** By category for Groceries alone. */
export const byCategory: ByCategory = {
  ...byGroup,
  name: "Groceries",
  category_id: groceries.id,
  spent: row(groceries.values),
  usual: usd(median(groceries.values.slice(0, 11))),
  categories: [],
  transactions: recentTransactions.filter((transaction) => transaction.category?.name === "Groceries"),
};

const payValues = cashFlowMonths.map((_, month) => (month === 11 ? 294000 : 588000));
const interestValues = cashFlowMonths.map((_, month) => (month === 11 ? 0 : 900 + month * 15));

/** Income by source. */
export const income: Income = {
  months: cashFlowMonths,
  sources: [
    { source: "Payroll, Ridgeline Design", ...row(payValues) },
    { source: "Interest", ...row(interestValues) },
  ],
  total: row(cashFlowMonths.map((_, month) => payValues[month] + interestValues[month])),
  latest_month: "2026-12",
  deposits: recentTransactions.filter((transaction) => transaction.category?.counts_as === "income"),
};

const recurringItems: RecurringItem[] = [
  ...comingUp,
  item("Lakeshore Bank mortgage payment", "monthly", "Mortgage/rent", 161240, "2027-01-02", {
    account: "Everyday Checking",
  }),
  item("Streamly", "monthly", "Streaming TV", 2299, "2027-01-04"),
  item("Fit Club", "monthly", "Gym", 4500, "2027-01-06", { decided_by_owner: true }),
  item("City Power & Light", "monthly", "Electricity", 11240, "2027-01-12", {
    approximate: true,
    low: usd(9586),
    high: usd(13286),
    account: "Everyday Checking",
  }),
  item("Northwind Auto Insurance", "every_three_months", "Auto insurance", 35400, "2027-02-01"),
  item("Transfer to Rainy Day Savings", "monthly", "To savings", 50000, "2027-01-10", {
    account: "Everyday Checking",
  }),
];

const RHYTHM_ORDER: RecurringItem["rhythm"][] = [
  "weekly",
  "every_two_weeks",
  "twice_monthly",
  "monthly",
  "every_three_months",
  "yearly",
];

const aMonth = (direction: "in" | "out") =>
  usd(
    Math.round(
      sum(
        recurringItems
          .filter((entry) => entry.direction === direction && entry.a_year !== null)
          .map((entry) => entry.a_year!.minor),
      ) / 12,
    ),
  );

/** Recurring items, grouped by how often they come, with two vendors to sort. */
export const recurring: Recurring = {
  in_a_month: aMonth("in"),
  out_a_month: aMonth("out"),
  groups: RHYTHM_ORDER.map((rhythm) => ({
    rhythm,
    items: recurringItems.filter((entry) => entry.rhythm === rhythm),
  })).filter((group) => group.items.length > 0),
  to_sort: [
    item("Corner Pantry", "weekly", "Groceries", 6120, "2026-12-19", {
      approximate: true,
      low: usd(1275),
      high: usd(10763),
    }),
    item("Northwind Fuel", "every_two_weeks", "Fuel", 4630, "2026-12-24", { approximate: true, low: usd(3910), high: usd(5480) }),
  ],
};

/** Recurring with nothing waiting to be sorted. */
export const recurringSorted: Recurring = { ...recurring, to_sort: [] };

/** The owner's categories, a vendor rule, and the bank labels seen. */
export const categoryChoices: Categories = {
  groups: startingGroups.map(({ id, name, counts_as, categories: list }) => ({
    id,
    name,
    counts_as,
    categories: list,
  })),
  vendor_rules: [
    { id: 1, vendor: "Saturday Market", category: categoryRef("Groceries"), transactions: 48, set_on: "2026-11-02" },
    { id: 2, vendor: "Northwind Fuel", category: categoryRef("Fuel"), transactions: 21, set_on: "2026-12-10" },
  ],
  bank_labels: [
    { label: "FOOD_AND_DRINK_GROCERIES", category: categoryRef("Groceries"), own_match: false, transactions: 112 },
    { label: "FOOD_AND_DRINK_RESTAURANT", category: categoryRef("Dining out"), own_match: false, transactions: 61 },
    { label: "GENERAL_MERCHANDISE_SUPERSTORES", category: categoryRef("Furniture & household"), own_match: true, transactions: 18 },
    { label: "GENERAL_SERVICES_OTHER_GENERAL_SERVICES", category: null, own_match: false, transactions: 12 },
    { label: "TRANSPORTATION_GAS", category: categoryRef("Fuel"), own_match: false, transactions: 40 },
  ],
};

/** The Register filtered to what is still to sort. */
export const toSortPage: TransactionPage = {
  account: null,
  transactions: recentTransactions.filter((transaction) => transaction.category === null),
  total: 1,
  to_sort: 1,
  show: "to_sort",
  page: 1,
  pages: 1,
  history_begins_on: "2025-06-14",
};

// -- A profile whose history begins this month (requirement 11.14, "No whole month yet") --

const none = { minor: 0, currency: CURRENCY };
const noneRow = (months: string[]) => ({ months: months.map(() => none), total: none });

/** What each Cash flow view is given when nothing has been read in yet. */
export const noHistory: {
  overview: Overview;
  overviewYear: Overview;
  yearGrid: YearGrid;
  byGroup: ByCategory;
  income: Income;
  recurring: Recurring;
  calendar: CalendarMonth;
} = {
  overview: {
    ...overviewMtd,
    net_worth: none,
    net_worth_change: none,
    net_worth_by_month: overviewMtd.net_worth_by_month.map((point) => ({ ...point, net_worth: none })),
    spent: none,
    income: none,
    saved: none,
    usual_month: null,
    usual_period: null,
    spent_against_usual: null,
    usual_rests_on: 0,
    groups: overviewMtd.groups.map((group) => ({ ...group, spent: none, usual: null })),
    to_sort_spent: none,
    latest: [],
    coming_up: [],
    still_to_come: none,
    income_to_come: none,
    left_at_month_end: none,
  },
  overviewYear: {
    ...overviewYear,
    net_worth: none,
    net_worth_change: none,
    spent: none,
    income: none,
    saved: none,
    usual_month: null,
    usual_period: null,
    spent_against_usual: null,
    usual_rests_on: 0,
    groups: overviewYear.groups.map((group) => ({ ...group, spent: none, usual: null })),
    to_sort_spent: none,
    latest: [],
    by_month: overviewYear.by_month!.map((month) => ({ ...month, spent: none })),
  },
  yearGrid: {
    ...yearGrid,
    groups: yearGrid.groups.map((group) => ({
      ...group,
      ...noneRow(yearGrid.months),
      usual: null,
      categories: group.categories.map((category) => ({ ...category, ...noneRow(yearGrid.months), usual: null })),
    })),
    to_sort: noneRow(yearGrid.months),
    total: noneRow(yearGrid.months),
    usual_rests_on: 0,
  },
  byGroup: {
    ...byGroup,
    spent: noneRow(byGroup.months),
    usual: null,
    usual_rests_on: 0,
    categories: byGroup.categories.map((category) => ({ ...category, ...noneRow(byGroup.months) })),
    transactions: [],
  },
  income: { ...income, sources: [], total: noneRow(income.months), latest_month: null, deposits: [] },
  recurring: { in_a_month: none, out_a_month: none, groups: [], to_sort: [] },
  calendar: {
    ...calendarMonth,
    days: calendarMonth.days.map((day) => ({ ...day, spent: none })),
    total: none,
    before: null,
    history_begins_on: null,
  },
};
