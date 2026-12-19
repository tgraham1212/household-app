// Invented figures for the living style guide and the tests.
//
// Nothing here comes from a real person or account. Amounts are whole minor
// units (US cents), as the engine sends them.

import { HOLDING_KINDS } from "../api/client";
import type {
  Account,
  AccountMonths,
  BankKind,
  Fund,
  FundKind,
  HoldingKind,
  KindColumn,
  VendorHistory,
  AccountChoice,
  AccountName,
  GainChoice,
  Holding,
  HoldingRow,
  Holdings,
  HoldingsBy,
  InvestmentAccount,
  InvestmentType,
  Lot,
  Performance,
  SoldChoice,
  TaxRates,
  Term,
  TermChoice,
  Trade,
  TradeGroup,
  Trades,
  Card,
  Debts,
  Loan,
  NetWorth,
  NetWorthMonth,
  Properties,
  Property,
  Connection,
  Connections,
  HoldingsAccount,
  RefreshResult,
  CategoryRef,
  ByCategory,
  CalendarDay,
  CalendarMonth,
  CalendarTransaction,
  Categories,
  Income,
  IncomeSources,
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
  investment_type: kind !== "investment" ? null : name === "Brokerage" ? "brokerage" : "retirement",
  investment_type_set_by_owner: false,
  balance: balance === null ? null : usd(balance),
  available: available === null ? null : usd(available),
  limit: null,
  balance_on,
  transactions: 0,
  months: [],
  change: null,
});

/** The 12 months to December 2026. */
const ACCOUNT_MONTHS = Array.from({ length: 12 }, (_, month) => `2026-${String(month + 1).padStart(2, "0")}`);

/** An account with its transaction count and 12 month-end balances, from `start` to its balance
 * now with a small wave, and their change in percent (requirement 10.13). */
const withHistory = (base: Account, transactions: number, start: number): Account => {
  const now = base.balance?.minor ?? 0;
  const months = ACCOUNT_MONTHS.map((month, step) => {
    const wave = step === 11 ? 0 : Math.round(Math.sin(step * 1.3) * Math.abs(now) * 0.01);
    return { month, balance: usd(Math.round(start + ((now - start) * step) / 11) + wave) };
  });
  const first = months[0].balance.minor;
  const change = first === 0 ? null : Math.round(((now - first) / Math.abs(first)) * 1000) / 10; // a card or loan balance is what is owed, as the engine gives it
  return { ...base, transactions, months, change };
};

export const accounts: Account[] = [
  withHistory(account(1, "checking", "Everyday Checking", "Lakeshore Bank", "4417", 481236, 471236), 1214, 398000),
  withHistory(account(2, "checking", "Joint Checking", "Lakeshore Bank", "2093", 214008, 214008), 640, 190000),
  withHistory(account(3, "savings", "Rainy Day Savings", "Lakeshore Bank", "9020", 1825000, 1825000), 48, 1480000),
  withHistory(account(4, "credit_card", "Rewards Card", "Summit Card Services", "7751", 128419, 1071581, "2026-12-09"), 1960, 134000),
  withHistory(account(5, "investment", "Brokerage", "Northfield Investments", "3306", 14291844), 0, 10800000),
  withHistory(account(6, "investment", "Rollover IRA", "Northfield Investments", "8842", 8830615), 0, 6500000),
  withHistory(account(7, "loan", "Home Mortgage", "Lakeshore Bank", "5568", 18641072), 0, 19380000),
];

/** Everyday Checking's last 12 months, newest first: two paychecks a month in, the rest out
 * (requirement 10.28). */
export const accountMonths: AccountMonths = {
  account_id: 1,
  months: accounts[0].months
    .map(({ month, balance }, step, all) => {
      const before = step === 0 ? balance.minor - 30000 : all[step - 1].balance.minor;
      const paid = step === 11 ? 294000 : 588000;
      return { month, in: usd(paid), out: usd(balance.minor - before - paid), balance, so_far: step === 11 };
    })
    .reverse(),
};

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

/** The starting list's Essential categories, as the engine marks them (requirement 11.28). */
const ESSENTIAL: ReadonlySet<string> = new Set([
  "Mortgage/rent", "Property taxes", "HOA/common charges", "Home insurance", "Maintenance & repairs",
  "Electricity", "Gas/oil", "Water & sewer", "Trash", "Phone", "Internet",
  "Groceries",
  "Car payment/lease", "Fuel", "Auto insurance", "Repairs", "Parking & tolls", "Public transit", "Registration & fees", "Tickets",
  "Health insurance", "Doctor & dentist", "Pharmacy", "Life insurance",
  "Personal supplies",
  "Childcare & babysitting", "Tuition & school fees", "School supplies",
  "Pet supplies", "Vet",
  "Federal tax", "State & local tax", "Lawyer", "Accountant & tax prep",
  "Student loan", "Personal loan",
  "Bank fees", "Postage",
]);

/** The starting list's Everyday categories. */
const EVERYDAY: ReadonlySet<string> = new Set([
  "Groceries", "Dining out", "Fast food & coffee",
  "Fuel", "Parking & tolls", "Public transit", "Taxi & rideshare",
  "Pharmacy", "Personal supplies", "Pet supplies",
]);

export interface SampleGroup {
  id: number;
  name: string;
  counts_as: "spending" | "income" | "not_counted";
  categories: { id: number; name: string; essential: boolean; everyday: boolean }[];
}

export const startingGroups: SampleGroup[] = (() => {
  let next = 1;
  return STARTING.map(([name, counts_as, names], index) => ({
    id: index + 1,
    name,
    counts_as,
    categories: names.map((category) => ({
      id: next++,
      name: category,
      essential: ESSENTIAL.has(category),
      everyday: EVERYDAY.has(category),
    })),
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
  of: 1214,
  to_sort: 1,
  show: "all",
  page: 1,
  pages: 13,
  history_begins_on: "2025-06-14",
  vendor: null,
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
  of: 3862,
  to_sort: 0,
  show: "all",
  page: 1,
  pages: 39,
  history_begins_on: "2025-06-14",
  vendor: null,
};

/** "All accounts" searched for "market" and sorted by group, then category (requirements
 * 11.40, 11.41): vendors in three groups, the groups in the owner's order. */
export const marketPage: TransactionPage = {
  ...allAccountsPage,
  transactions: [
    spent(3790, "2026-10-16", "Market Street Hardware", "Maintenance & repairs", -4218),
    spent(3611, "2026-06-23", "Market Street Hardware", "Maintenance & repairs", -11864, false, 2),
    spent(3862, "2026-12-12", "Corner Market", "Groceries", -8417, true),
    spent(3844, "2026-12-05", "Saturday Farmers Market", "Groceries", -5905),
    spent(3829, "2026-11-28", "Saturday Farmers Market", "Groceries", -3995),
    spent(3850, "2026-12-08", "Fish Market Grill", "Dining out", -6420),
    spent(3801, "2026-11-14", "Fish Market Grill", "Dining out", -5875),
    spent(3855, "2026-12-03", "Market Square Garage", "Parking & tolls", -1400, false, 4),
    spent(3815, "2026-11-19", "Market Square Garage", "Parking & tolls", -950, false, 4),
  ],
  total: 9,
  pages: 1,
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
  home_values: "1 home value was read. Zillow could not be reached.",
};


/** The connections as the engine answers them once the app is opened again: no refresh in
 * memory, so the result kept in the profile from before (requirement 10.29). */
export const connectionsReopened: Connections = {
  ...connections,
  refresh: {
    state: "finished",
    result: {
      at: "2026-12-15T08:05:00Z",
      stored: true,
      connections: [
        { institution: "Harbor Credit Union", ok: true, message: "Nothing new.", notes: [] },
        { institution: "Lakeshore Bank", ok: true, message: "2 new transactions.", notes: [] },
      ],
      message: "All connections were read.",
      prices: "Market prices: 11 symbols read.",
      home_values: "RentCast refused the key.",
    },
  },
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

/** The transactions still to sort, newest first: Corner Pantry among the 10 latest, and two older. */
export const toSortTransactions: Transaction[] = [
  recentTransactions[3],
  { ...spent(3801, "2026-11-28", "Bigbox Superstore", null, -6420, false, 4), account: "Everyday Rewards Card" },
  { ...spent(3795, "2026-11-21", "Harbor Hardware Co", null, -2318, false, 4), account: "Everyday Rewards Card" },
];

// What Saturday Market came to in each of the 12 months to December 2026 (so far), in cents.
const SATURDAY_MARKET_MONTHS = [19840, 17210, 18960, 15420, 17730, 22880, 19310, 17650, 16420, 16980, 18870, 9671];

/** The vendor of the Register's first transaction, seen weekly (requirement 11.35). */
export const vendorHistory: VendorHistory = {
  vendor: "Saturday Market",
  key: "saturday market",
  direction: "out",
  count: 76,
  first_on: "2025-01-04",
  usual: usd(4308),
  rhythm: "weekly",
  months: SATURDAY_MARKET_MONTHS.map((minor, month) => ({ month: `2026-${String(month + 1).padStart(2, "0")}`, total: usd(minor) })),
  total: usd(SATURDAY_MARKET_MONTHS.reduce((a, b) => a + b, 0)),
  latest: [
    ["2026-12-05", 4838], ["2026-11-28", 3995], ["2026-11-21", 4501], ["2026-11-14", 4992],
    ["2026-11-07", 5466], ["2026-10-31", 1842], ["2026-10-24", 1926], ["2026-10-17", 2178],
  ].map(([on, minor], step) => cardPurchase(3790 - step * 9, on as string, "Saturday Market", "Groceries", minor as number)),
};

/** A vendor seen only once. */
export const vendorSeenOnce: VendorHistory = {
  vendor: "Paper Lantern Books",
  key: "paper lantern books",
  direction: "out",
  count: 1,
  first_on: "2026-12-08",
  usual: usd(2899),
  rhythm: null,
  months: SATURDAY_MARKET_MONTHS.map((_, month) => ({ month: `2026-${String(month + 1).padStart(2, "0")}`, total: usd(month === 11 ? 2899 : 0) })),
  total: usd(2899),
  latest: [],
};

/** The days an item is due after 13 December 2026, to the end of November 2027 (requirement 11.33). */
function dueDays(next_on: string, rhythm: RecurringItem["rhythm"]): string[] {
  const END = "2027-11-30";
  const [year, month, day] = next_on.split("-").map(Number);
  const at = (y: number, m: number, d: number) => new Date(Date.UTC(y, m - 1, d)).toISOString().slice(0, 10);
  const days: string[] = [];
  if (rhythm === "twice_monthly") {
    const pair = day === 1 || day === 15 ? [1, 15] : [day, Math.min(day + 15, 28)];
    for (let step = 0; step < 12; step++) {
      for (const each of pair) {
        const on = at(2026, 12 + step, each);
        if (on >= next_on && on <= END) days.push(on);
      }
    }
    return days;
  }
  const months: Record<string, number> = { monthly: 1, every_three_months: 3, yearly: 12 };
  for (let step = 0; ; step++) {
    const on = months[rhythm]
      ? at(year, month + step * months[rhythm], day)
      : at(year, month, day + step * (rhythm === "weekly" ? 7 : 14));
    if (on > END) return days;
    days.push(on);
  }
}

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
    due: dueDays(next_on, rhythm),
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
  to_sort_count: toSortTransactions.length,
  latest_to_sort: toSortTransactions,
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
  to_sort_count: toSortTransactions.length,
  latest_to_sort: toSortTransactions,
  by_month: cashFlowMonths.map((month, step) => ({ month, spent: usd(totalValues[step]) })),
};

/** A busy Saturday: 13 purchases in 4 groups and a transfer (requirement 11.29). */
const BUSY_DAY = "2026-12-05";
const busyDay: Transaction[] = [
  cardPurchase(4001, BUSY_DAY, "Saturday Market", "Groceries", 6412),
  cardPurchase(4002, BUSY_DAY, "Hilltop Bakery", "Fast food & coffee", 975),
  cardPurchase(4003, BUSY_DAY, "Noodle Garden", "Dining out", 4860),
  cardPurchase(4004, BUSY_DAY, "Bean There Coffee", "Fast food & coffee", 625),
  cardPurchase(4005, BUSY_DAY, "Northwind Fuel", "Fuel", 4118),
  cardPurchase(4006, BUSY_DAY, "Riverside Parking", "Parking & tolls", 1200),
  cardPurchase(4007, BUSY_DAY, "Paper Lantern Books", "Books", 2247),
  cardPurchase(4008, BUSY_DAY, "Lakeview Cinema", "Movies", 3150),
  cardPurchase(4009, BUSY_DAY, "Craft Corner", "Hobbies", 2789),
  cardPurchase(4010, BUSY_DAY, "Threadline Outfitters", "Clothing", 5840),
  cardPurchase(4011, BUSY_DAY, "Clip & Comb", "Salon & barber", 3500),
  cardPurchase(4012, BUSY_DAY, "Sweet Spoon", "Fast food & coffee", 780),
  { ...spent(4013, BUSY_DAY, "Transfer to Rainy Day Savings", "To savings", -50000), account: "Everyday Checking" },
];

/** What a transaction counts as, as the engine decides it for these samples. */
const countsAs = (transaction: Transaction): CalendarTransaction["counts_as"] =>
  transaction.category?.counts_as ?? "spending";

/** December 2026's transactions, newest first, each with what it counts as and its group. */
const decemberTransactions: CalendarTransaction[] = [...recentTransactions, ...busyDay]
  .map((transaction) => ({
    ...transaction,
    counts_as: countsAs(transaction),
    group_id: transaction.category?.group_id ?? null,
  }))
  .sort((a, b) => b.posted_on.localeCompare(a.posted_on) || b.id - a.id);

const decemberSpendingGroups = spendingGroups.map((group) => ({ id: group.id, name: group.name }));

/** Recurring bills (items that count as spending) next due after the 13th, counted by day. */
const dueOn = (day: string) =>
  comingUp.filter((entry) => entry.next_on === day && entry.counts_as === "spending").length;

function calendarDay(day: string): CalendarDay {
  const onDay = decemberTransactions.filter((transaction) => transaction.posted_on === day);
  const spendingMinor = (transaction: CalendarTransaction) =>
    transaction.counts_as === "spending" && transaction.amount ? -transaction.amount.minor : 0;
  const groups = decemberSpendingGroups
    .map((group) => ({
      group_id: group.id,
      spent: sum(onDay.filter((transaction) => transaction.group_id === group.id).map(spendingMinor)),
    }))
    .filter((group) => group.spent !== 0)
    .map((group) => ({ group_id: group.group_id, spent: usd(group.spent) }));
  return {
    on: day,
    spent: usd(sum(onDay.map(spendingMinor))),
    groups,
    to_sort: usd(sum(onDay.filter((transaction) => transaction.group_id === null).map(spendingMinor))),
    income: usd(
      sum(
        onDay
          .filter((transaction) => transaction.counts_as === "income")
          .map((transaction) => transaction.amount?.minor ?? 0),
      ),
    ),
    due: day > TODAY ? dueOn(day) : 0,
  };
}

const decemberDays = Array.from({ length: 31 }, (_, index) => calendarDay(`2026-12-${String(index + 1).padStart(2, "0")}`));
const usualCalendarMonth = median(totalValues.slice(0, 11));

/** December 2026 by day, to the 13th, with a busy Saturday on the 5th. */
export const calendarMonth: CalendarMonth = {
  month: "2026-12",
  today: TODAY,
  days: decemberDays,
  total: usd(sum(decemberDays.map((day) => day.spent.minor))),
  before: "2026-11",
  after: null,
  history_begins_on: "2025-06-14",
  transactions: decemberTransactions,
  groups: decemberSpendingGroups,
  usual_month: usd(usualCalendarMonth),
  usual_rests_on: 11,
  usual_to_day: decemberDays.map((_, index) => usd(Math.round((usualCalendarMonth * (index + 1)) / 31))),
  through: TODAY,
  still_to_come: usd(stillToCome),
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

const incomeValues = cashFlowMonths.map((_, month) => payValues[month] + interestValues[month]);
const latestDeposits = recentTransactions.filter((transaction) => transaction.category?.counts_as === "income");

/** The 12 months' deposits, newest first: two paychecks a month and interest at each month's end. */
const yearDeposits: Transaction[] = cashFlowMonths
  .flatMap((month, step) => {
    const found: Transaction[] = [];
    if (step < 11) {
      const last = new Date(Date.UTC(2026, step + 1, 0)).getUTCDate();
      found.push({
        ...spent(5000 + step * 3, `${month}-${last}`, "Interest", "Interest", interestValues[step]),
        account: "Rainy Day Savings",
      });
      found.push({
        ...spent(5001 + step * 3, `${month}-15`, "Payroll, Ridgeline Design", "Paycheck", 294000),
        account: "Everyday Checking",
      });
    }
    found.push({
      ...spent(5002 + step * 3, `${month}-01`, "Payroll, Ridgeline Design", "Paycheck", 294000),
      account: "Everyday Checking",
    });
    return found;
  })
  .sort((a, b) => b.posted_on.localeCompare(a.posted_on) || b.id - a.id);

/** Income by source, as the Year grid and By category's Income both show it. */
export const incomeSources: IncomeSources = {
  sources: [
    { source: "Payroll, Ridgeline Design", ...row(payValues) },
    { source: "Interest", ...row(interestValues) },
  ],
  total: row(incomeValues),
  latest_month: "2026-12",
  latest_deposits: latestDeposits,
};

/** By category with Income chosen. */
export const income: Income = {
  months: cashFlowMonths,
  ...incomeSources,
  deposits: yearDeposits,
  usual_month: usd(median(incomeValues.slice(0, 11))),
  usual_rests_on: 11,
};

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
  income: incomeSources,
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

const recurringBills = recurringItems.filter((entry) => entry.counts_as === "spending");
const dueBy = (last: string) =>
  recurringBills.flatMap((entry) => entry.due.filter((on) => on <= last).map(() => entry.amount.minor));
const AHEAD = Array.from({ length: 12 }, (_, step) => new Date(Date.UTC(2026, 11 + step, 1)).toISOString().slice(0, 7));

/** Recurring items, grouped by how often they come, with two vendors to sort. */
export const recurring: Recurring = {
  in_a_month: aMonth("in"),
  out_a_month: aMonth("out"),
  bills: recurringBills.length,
  due_soon: { amount: usd(sum(dueBy("2027-01-12"))), count: dueBy("2027-01-12").length, through: "2027-01-12" },
  months_ahead: AHEAD.map((month) => ({
    month,
    bills: usd(sum(recurringBills.flatMap((entry) => entry.due.filter((on) => on.startsWith(month)).map(() => entry.amount.minor)))),
  })),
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
  of: 1,
  to_sort: 1,
  show: "to_sort",
  page: 1,
  pages: 1,
  history_begins_on: "2025-06-14",
  vendor: null,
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
    to_sort_count: 0,
    latest_to_sort: [],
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
    to_sort_count: 0,
    latest_to_sort: [],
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
    income: { sources: [], total: noneRow(yearGrid.months), latest_month: null, latest_deposits: [] },
  },
  byGroup: {
    ...byGroup,
    spent: noneRow(byGroup.months),
    usual: null,
    usual_rests_on: 0,
    categories: byGroup.categories.map((category) => ({ ...category, ...noneRow(byGroup.months) })),
    transactions: [],
  },
  income: {
    ...income,
    sources: [],
    total: noneRow(income.months),
    latest_month: null,
    latest_deposits: [],
    deposits: [],
    usual_month: null,
    usual_rests_on: 0,
  },
  recurring: {
    in_a_month: none,
    out_a_month: none,
    groups: [],
    to_sort: [],
    bills: 0,
    due_soon: { amount: none, count: 0, through: "2027-01-12" },
    months_ahead: [],
  },
  calendar: {
    ...calendarMonth,
    days: calendarMonth.days.map((day) => ({ ...day, spent: none })),
    total: none,
    before: null,
    history_begins_on: null,
  },
};

// -- investments (invented; docs/investments.md) --------------------------------

const investmentAccount = (id: number, name: string, mask: string, type: InvestmentType): InvestmentAccount => ({
  id,
  name,
  mask,
  institution: "Northfield Investments",
  type,
});

/** The three investment accounts, in the order of the by-account table: Retirement first. */
export const rollover = investmentAccount(6, "Rollover IRA", "8842", "retirement");
export const roth = investmentAccount(9, "Roth IRA", "2210", "retirement");
export const brokerage = investmentAccount(5, "Brokerage", "3306", "brokerage");
export const investmentAccounts = [rollover, roth, brokerage];

interface Invented {
  id: number;
  symbol: string;
  name: string;
  price: string;
  /** Shares in each account. */
  shares: [InvestmentAccount, number][];
  /** Paid and today's change, in cents, across every account. */
  paid: number;
  change: number;
  kind: BankKind;
}

// Six holdings worth $262,140.00, $141,472.80 of it NFTSX, on $214,600.00 paid (requirement 12.30).
const INVENTED: Invented[] = [
  { id: 1, symbol: "NFTSX", name: "Northfield Total Stock Index", price: "168.42", shares: [[rollover, 300], [roth, 140], [brokerage, 400]], paid: 10800000, change: 88200, kind: "funds" },
  { id: 2, symbol: "AAPL", name: "Apple", price: "231.5", shares: [[rollover, 30], [brokerage, 120]], paid: 2430000, change: 22500, kind: "single_stocks" },
  { id: 3, symbol: "NFBND", name: "Northfield Bond Index", price: "10.86", shares: [[rollover, 2800]], paid: 3192000, change: -2800, kind: "funds" },
  { id: 4, symbol: "MSFT", name: "Microsoft", price: "452.1", shares: [[roth, 25], [brokerage, 30]], paid: 1815000, change: 11550, kind: "single_stocks" },
  { id: 5, symbol: "NFINX", name: "Northfield International Index", price: "61.7", shares: [[roth, 179], [brokerage, 200]], paid: 2633000, change: 3790, kind: "funds" },
  { id: 6, symbol: "COST", name: "Costco", price: "910.55", shares: [[brokerage, 8]], paid: 590000, change: -1200, kind: "single_stocks" },
];

const cents = (price: string, shares: number) => Math.round(Number(price) * 100 * shares);
const tenth = (value: number) => Math.round(value * 10) / 10 + 0; // + 0 turns -0 into 0

/** Weekly closes over the 2 years to 11 December 2026, from about 3/4 of today's price, with a
 * wave; the last is today's price (requirement 12.47). */
function weeklyLine(price: string, seed: number): HoldingRow["line"] {
  const end = Date.UTC(2026, 11, 11);
  const last = Number(price);
  return Array.from({ length: 105 }, (_, week) => {
    const wave = week === 104 ? 0 : Math.sin(week / 6 + seed) * last * 0.03;
    const close = last * (0.75 + (0.25 * week) / 104) + wave;
    return { on: new Date(end - (104 - week) * 7 * 86400000).toISOString().slice(0, 10), close: close.toFixed(2) };
  });
}

/** A holding's row across some accounts; paid and change are shared out by shares. */
function holdingRow(invented: Invented, among: InvestmentAccount[]): HoldingRow | null {
  const own = invented.shares.filter(([account]) => among.includes(account));
  const shares = own.reduce((sum, [, count]) => sum + count, 0);
  if (shares === 0) return null;
  const allShares = invented.shares.reduce((sum, [, count]) => sum + count, 0);
  const value = own.reduce((sum, [, count]) => sum + cents(invented.price, count), 0);
  const paid = Math.round((invented.paid * shares) / allShares);
  return {
    security_id: invented.id,
    symbol: invented.symbol,
    name: invented.name,
    shares: String(shares),
    price: invented.price,
    value: usd(value),
    paid: usd(paid),
    gain: usd(value - paid),
    gain_ratio: tenth(((value - paid) * 100) / paid),
    lots_without_cost: 0,
    change: usd(Math.round((invented.change * shares) / allShares)),
    accounts: own.map(([account]) => account),
    line: weeklyLine(invented.price, invented.id),
    kind: invented.kind,
  };
}

function holdingRows(among: InvestmentAccount[]): HoldingRow[] {
  return INVENTED.map((invented) => holdingRow(invented, among))
    .filter((row): row is HoldingRow => row !== null)
    .sort((a, b) => b.value!.minor - a.value!.minor);
}

/** What the owner set the sample's funds to; NFBND is not set, so it shows as Funds (12.60). */
const SAMPLE_FUND_KINDS: Record<string, FundKind> = { NFTSX: "us_stocks", NFINX: "international_stocks" };

/** The accounts' value by kind, their cash included (requirement 12.49). */
function kindTotals(accounts: InvestmentAccount[], cashIn: Map<number, number>): Record<HoldingKind, number> {
  const totals = Object.fromEntries(HOLDING_KINDS.map((kind) => [kind, 0])) as Record<HoldingKind, number>;
  for (const account of accounts) {
    totals.cash += cashIn.get(account.id) ?? 0;
    for (const invented of INVENTED) {
      for (const [holder, count] of invented.shares) {
        if (holder === account) totals[SAMPLE_FUND_KINDS[invented.symbol] ?? invented.kind] += cents(invented.price, count);
      }
    }
  }
  return totals;
}

/** What the money is in, by column, as the engine works it out (design Decision 4 of
 * fund-kinds). The cash is held in the first Brokerage account chosen, or else the first. */
function whatItIsIn(choice: AccountChoice, among: InvestmentAccount[], cash: number): KindColumn[] {
  const holder = among.find((account) => account.type === "brokerage") ?? among[0];
  const cashIn = new Map(holder ? [[holder.id, cash]] : []);
  const columns: [AccountChoice, InvestmentAccount[]][] = [[choice, among]];
  if (choice === "all" && new Set(among.map((account) => account.type)).size > 1) {
    for (const type of ["retirement", "brokerage"] as const) columns.push([type, among.filter((account) => account.type === type)]);
  }
  const totals = columns.map(([type, accounts]) => [type, kindTotals(accounts, cashIn)] as const);
  const first = totals[0][1];
  const order = HOLDING_KINDS.filter((kind) => first[kind] !== 0).sort(
    (a, b) => first[b] - first[a] || HOLDING_KINDS.indexOf(a) - HOLDING_KINDS.indexOf(b),
  );
  return totals.map(([type, kinds]) => {
    const value = HOLDING_KINDS.reduce((sum, kind) => sum + kinds[kind], 0);
    return {
      type,
      value: usd(value),
      kinds: order
        .filter((kind) => kinds[kind] !== 0)
        .map((kind) => ({ kind, value: usd(kinds[kind]), share: value ? tenth((kinds[kind] * 100) / value) : null })),
    };
  });
}

/** The figures across the top, worked out from the rows as the engine does. */
function holdingFigures(rows: HoldingRow[], cash: number, choice: AccountChoice, among: InvestmentAccount[]): Holdings["figures"] {
  const value = rows.reduce((sum, row) => sum + row.value!.minor, 0) + cash;
  const paid = rows.reduce((sum, row) => sum + row.paid!.minor, 0);
  const gain = rows.reduce((sum, row) => sum + row.gain!.minor, 0);
  const largest = rows[0];
  return {
    value: usd(value),
    paid: usd(paid),
    gain: usd(gain),
    gain_ratio: tenth((gain * 100) / paid),
    lots_without_cost: 0,
    change: usd(rows.reduce((sum, row) => sum + row.change!.minor, 0)),
    largest: largest ? { symbol: largest.symbol, name: largest.name, share: tenth((largest.value!.minor * 100) / value) } : null,
    cash: usd(cash),
    what_it_is_in: whatItIsIn(choice, among, cash),
  };
}

/** Holdings across the accounts of a choice, by holding or by account. */
export function investmentHoldings(choice: AccountChoice = "all", by: HoldingsBy = "holding", cash = 0): Holdings {
  const among = investmentAccounts.filter((account) => choice === "all" || account.type === choice);
  const rows = holdingRows(among);
  return {
    as_of: TODAY,
    accounts: choice,
    by,
    figures: holdingFigures(rows, cash, choice, among),
    rows,
    groups:
      by === "account"
        ? among.map((account) => {
            const own = holdingRows([account]);
            const total = own.reduce((sum, row) => sum + row.value!.minor, 0);
            return { account, rows: own, cash: usd(0), total: usd(total) };
          })
        : [],
  };
}

export const holdingsView: Holdings = investmentHoldings();

/** A fund held today as Settings › Account kinds lists it, from the invented holdings. */
function fundOf(symbol: string, kind: FundKind | null): Fund {
  const invented = INVENTED.find((each) => each.symbol === symbol)!;
  return {
    security_id: invented.id,
    symbol,
    name: invented.name,
    accounts: invented.shares.map(([account]) => account.name),
    value: usd(invented.shares.reduce((sum, [, count]) => sum + cents(invented.price, count), 0)),
    reported: "mutual fund",
    kind,
    split: null,
  };
}

/** The funds held today, largest first (requirement 12.60): two set, one split, two not set. */
export const funds: Fund[] = [
  fundOf("NFTSX", "us_stocks"),
  fundOf("NFBND", null),
  fundOf("NFINX", "international_stocks"),
  {
    security_id: 7,
    symbol: "NFTDF",
    name: "Northfield Target Date 2050",
    accounts: [rollover.name],
    value: usd(1424000),
    reported: "mutual fund",
    kind: null,
    split: { us_stocks: 54, international_stocks: 36, bonds: 10, cash: 0 },
  },
  {
    security_id: 8,
    symbol: "NFSCV",
    name: "Northfield Small Cap Value ETF",
    accounts: [brokerage.name],
    value: usd(418500),
    reported: "etf",
    kind: null,
    split: null,
  },
];

/** Weekdays from `first` to `last`, as YYYY-MM-DD. */
function weekdays(first: string, last: string): string[] {
  const days: string[] = [];
  for (let at = new Date(`${first}T12:00:00Z`); at <= new Date(`${last}T12:00:00Z`); at.setUTCDate(at.getUTCDate() + 1)) {
    if (at.getUTCDay() !== 0 && at.getUTCDay() !== 6) days.push(at.toISOString().slice(0, 10));
  }
  return days;
}

// Apple's closes over 24 months: straight lines between these days, with a small ripple.
const AAPL_PATH: [string, number][] = [
  ["2024-12-13", 196],
  ["2025-02-18", 188.2],
  ["2025-04-04", 147.47],
  ["2025-07-01", 176],
  ["2026-01-02", 201],
  ["2026-06-01", 205],
  ["2026-09-09", 215.4],
  ["2026-12-11", 231.5],
];

function closeOn(day: string, step: number): string {
  const after = AAPL_PATH.findIndex(([on]) => on >= day);
  if (AAPL_PATH[after][0] === day) return AAPL_PATH[after][1].toFixed(2);
  const [fromDay, from] = AAPL_PATH[after - 1];
  const [toDay, to] = AAPL_PATH[after];
  const span = Date.parse(toDay) - Date.parse(fromDay);
  const share = (Date.parse(day) - Date.parse(fromDay)) / span;
  return (from + (to - from) * share + 2.5 * Math.sin(step / 6)).toFixed(2);
}

const lot = (
  opened: string,
  shares: number,
  cost: number,
  price: string,
  term: Term,
  before = false,
): Lot => {
  const value = cents(price, shares);
  return {
    opened,
    before,
    shares: String(shares),
    cost: usd(cost),
    value: usd(value),
    gain: usd(value - cost),
    term,
    long_term_from: before || term === "no tax" ? null : `${Number(opened.slice(0, 4)) + 1}${opened.slice(4, 8)}${String(Number(opened.slice(8)) + 1).padStart(2, "0")}`,
  };
};

/** Apple opened: held in Brokerage and the Rollover IRA (requirement 12.31). */
export const holdingOpened: Holding = {
  ...holdingRow(INVENTED[1], investmentAccounts)!,
  average_paid: "162",
  gain_by_term: { short: usd(32200), long: usd(758200), "no tax": usd(252100) },
  prices: weekdays("2024-12-13", "2026-12-11").map((on, step) => ({ on, close: closeOn(on, step) })),
  buys: [
    { on: "2025-02-18", price: "188.2", shares: "40", account_id: brokerage.id },
    { on: "2025-04-04", price: "147.4667", shares: "30", account_id: rollover.id },
    { on: "2026-09-09", price: "215.4", shares: "20", account_id: brokerage.id },
  ],
  groups: [
    {
      account: brokerage,
      lots: [
        lot("2024-12-16", 60, 804000, "231.5", "long", true),
        lot("2025-02-18", 40, 752800, "231.5", "long"),
        lot("2026-09-09", 20, 430800, "231.5", "short"),
      ],
    },
    { account: rollover, lots: [lot("2025-04-04", 30, 442400, "231.5", "no tax")] },
  ],
};

// -- Performance ------------------------------------------------------------------

/** Every other weekday's date over 2 years, for the chart. */
const chartDays = weekdays("2024-12-13", "2026-12-11").filter((_, step) => step % 2 === 0);

/** A return path from 0 to `end` percent, with a dip in spring 2025. */
function path(end: number, dip: number): number[] {
  const last = chartDays.length - 1;
  return chartDays.map((_, step) => {
    const along = step / last;
    const fall = -dip * Math.exp(-(((along - 0.17) / 0.06) ** 2));
    const ripple = step === 0 || step === last ? 0 : 1.2 * Math.sin(step / 5);
    return tenth(end * along + fall + ripple);
  });
}

function values(start: number, end: number, returns: number[]): number[] {
  const last = returns.length - 1;
  return returns.map((r, step) =>
    step === last ? end : Math.round((start + ((end - start) * step) / last) * (1 + (r - (r * step) / last) / 400)),
  );
}

const ROLLOVER_RETURNS = path(14.9, 7);
const ROTH_RETURNS = path(25.9, 11);
const BROKERAGE_RETURNS = path(21.5, 10);

const accountRow = (
  account: InvestmentAccount,
  value: number,
  then: number,
  putIn: number,
  return1y: number,
  return2y: number,
  against: number,
  share: number,
) => ({
  account,
  value: usd(value),
  value_two_years_ago: usd(then),
  put_in: usd(putIn),
  gain: usd(value - then - putIn),
  return_1y: return1y,
  return_2y: return2y,
  against,
  share,
});

/** Two years of all three accounts (requirements 12.33 to 12.36). */
export const performance: Performance = {
  period: "2Y",
  periods: ["3M", "6M", "YTD", "1Y", "2Y"],
  accounts: "all",
  choices: [
    { value: "all", label: "All investment accounts" },
    { value: "retirement", label: "Retirement" },
    { value: "brokerage", label: "Brokerage" },
    ...investmentAccounts.map((account) => ({ value: String(account.id), label: account.name })),
  ],
  start: "2024-12-13",
  end: TODAY,
  since: null,
  figures: {
    value: usd(26222459),
    gain: usd(4157459),
    put_in: usd(2600000),
    return: 19.8,
    return_1y: 12.6,
    market: 23.4,
    against: -3.6,
    dividends: usd(735700),
  },
  chart: {
    days: chartDays,
    lines: [
      { account: rollover, returns: ROLLOVER_RETURNS, values: values(6400000, 8830615, ROLLOVER_RETURNS) },
      { account: roth, returns: ROTH_RETURNS, values: values(2465000, 3100000, ROTH_RETURNS) },
      { account: brokerage, returns: BROKERAGE_RETURNS, values: values(10600000, 14291844, BROKERAGE_RETURNS) },
    ],
    market: path(23.4, 10),
  },
  breakdown: {
    start: usd(19465000),
    put_in: usd(2600000),
    dividends: usd(735700),
    price_changes: usd(3421759),
    end: usd(26222459),
  },
  by_account: {
    groups: [
      {
        type: "retirement",
        accounts: [
          accountRow(rollover, 8830615, 6400000, 1400000, 9.5, 14.9, -8.5, 33.7),
          accountRow(roth, 3100000, 2465000, 0, 16.5, 25.9, 2.5, 11.8),
        ],
      },
      { type: "brokerage", accounts: [accountRow(brokerage, 14291844, 10600000, 1200000, 13.6, 21.5, -1.9, 54.5)] },
    ],
    market: { return_1y: 14.9, return_2y: 23.4 },
    total: {
      value: usd(26222459),
      value_two_years_ago: usd(19465000),
      put_in: usd(2600000),
      gain: usd(4157459),
      return_1y: 12.6,
      return_2y: 19.8,
      against: -3.6,
      share: 100,
    },
  },
  checks: [],
};

// -- Settings › Assumptions ---------------------------------------------------------

export const taxRates: TaxRates = {
  income: "22",
  long_term: "15",
  state: "5",
  defaults: { income: "22", long_term: "15", state: "5" },
};

// -- Trades -----------------------------------------------------------------------

const daysBetween = (from: string, to: string) => Math.round((Date.parse(to) - Date.parse(from)) / 86400000);

const trade = (
  symbol: string,
  name: string,
  account: InvestmentAccount,
  bought: string,
  sold: string,
  shares: number,
  paid: number,
  soldFor: number,
): Trade => {
  const days = daysBetween(bought, sold);
  return {
    symbol,
    name,
    account,
    bought,
    before: false,
    sold,
    days_held: days,
    shares: String(shares),
    paid: usd(paid),
    sold_for: usd(soldFor),
    gain: usd(soldFor - paid),
    return: tenth(((soldFor - paid) * 100) / paid),
    term: account.type === "retirement" ? "no tax" : days > 365 ? "long" : "short",
  };
};

/** 14 trades over 2 years, 9 with a gain; the AAPL sale of 20 Nov 2026 used 2 lots. Newest first. */
const TRADES: Trade[] = [
  trade("AAPL", "Apple", brokerage, "2025-01-10", "2026-11-20", 10, 192000, 229000),
  trade("AAPL", "Apple", brokerage, "2026-03-02", "2026-11-20", 5, 102500, 114500),
  trade("NFSCV", "Northfield Small Cap Value", brokerage, "2025-03-14", "2026-10-22", 20, 142400, 172200),
  trade("META", "Meta Platforms", roth, "2025-02-11", "2026-08-20", 5, 295000, 351000),
  trade("AMZN", "Amazon", rollover, "2025-04-22", "2026-06-03", 25, 430000, 536500),
  trade("T", "AT&T", brokerage, "2025-12-01", "2026-05-12", 100, 260000, 241000),
  trade("BA", "Boeing", rollover, "2025-10-15", "2026-04-01", 10, 205000, 182500),
  trade("NVDA", "Nvidia", brokerage, "2025-08-05", "2026-02-02", 30, 294300, 394200),
  trade("DIS", "Disney", brokerage, "2025-07-02", "2026-01-14", 30, 355200, 312300),
  trade("KO", "Coca-Cola", brokerage, "2024-12-20", "2026-01-08", 60, 366600, 422400),
  trade("NKE", "Nike", rollover, "2025-03-03", "2025-12-01", 20, 190000, 151000),
  trade("INTC", "Intel", brokerage, "2025-01-10", "2025-11-18", 100, 312000, 248000),
  trade("XOM", "Exxon Mobil", roth, "2025-03-03", "2025-09-30", 20, 217000, 231800),
  trade("PYPL", "PayPal", brokerage, "2025-05-06", "2025-07-09", 40, 265200, 291600),
];

const average = (numbers: number[]) =>
  numbers.length === 0 ? null : numbers.reduce((sum, n) => sum + n, 0) / numbers.length;
const gainOf = (trades: Trade[]) => trades.reduce((sum, t) => sum + t.gain!.minor, 0);

function tradeGroup(name: string, trades: Trade[]): TradeGroup {
  const days = average(trades.map((t) => t.days_held));
  const returns = average(trades.map((t) => t.return!));
  return {
    name,
    count: trades.length,
    with_gain: trades.filter((t) => t.gain!.minor > 0).length,
    gain: usd(gainOf(trades)),
    left_out: 0,
    average_return: returns === null ? null : tenth(returns),
    average_days: days === null ? null : Math.round(days),
  };
}

// The term a trade counts as: a Retirement trade's too, by the time it was held.
const counted = (t: Trade) => (t.term === "long" || (t.term === "no tax" && t.days_held > 365) ? "long" : "short");

/** The trades a choice of filters covers, with the figures, groups and total worked out from them. */
export function tradesView(
  choice: AccountChoice = "all",
  term: TermChoice = "any",
  sold: SoldChoice = "last-2-years",
  narrow: { q?: string; gain?: GainChoice } = {},
): Trades {
  const chosen = TRADES.filter(
    (t) =>
      (choice === "all" || t.account.type === choice) &&
      (term === "any" || counted(t) === term) &&
      (sold === "last-2-years" || t.sold.startsWith(sold)),
  );
  // As the engine does (requirements 12.55, 12.56): every word in the symbol, name or account.
  const q = (narrow.q ?? "").trim();
  const gain = narrow.gain ?? "any";
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const shown = chosen.filter(
    (t) =>
      words.every((word) => [t.symbol, t.name, t.account.name].some((text) => (text ?? "").toLowerCase().includes(word))) &&
      (gain === "any" || (gain === "gains" ? t.gain!.minor > 0 : t.gain!.minor <= 0)),
  );
  const gainers = shown.filter((t) => t.gain!.minor > 0);
  const losers = shown.filter((t) => t.gain!.minor <= 0);
  const taxed = shown.filter((t) => t.account.type === "brokerage");
  const averageGain = average(gainers.map((t) => t.return!));
  const averageLoss = average(losers.map((t) => t.return!));
  const days = average(shown.map((t) => t.days_held));
  return {
    accounts: choice,
    term,
    sold,
    years: [2026, 2025],
    q,
    gain,
    of: chosen.length,
    figures: {
      gain: usd(gainOf(shown)),
      count: shown.length,
      sales: new Set(shown.map((t) => `${t.account.id} ${t.symbol} ${t.sold}`)).size,
      with_gain: gainers.length,
      share_with_gain: shown.length ? tenth((gainers.length * 100) / shown.length) : null,
      average_gain: averageGain === null ? null : tenth(averageGain),
      average_loss: averageLoss === null ? null : tenth(averageLoss),
      average_days: days === null ? null : Math.round(days),
      taxable_long: usd(gainOf(taxed.filter((t) => counted(t) === "long"))),
      taxable_short: usd(gainOf(taxed.filter((t) => counted(t) === "short"))),
      left_out: 0,
    },
    trades: shown,
    total: {
      paid: usd(shown.reduce((sum, t) => sum + t.paid!.minor, 0)),
      sold_for: usd(shown.reduce((sum, t) => sum + t.sold_for.minor, 0)),
      gain: usd(gainOf(shown)),
    },
    groups: [
      tradeGroup("Short term", shown.filter((t) => counted(t) === "short")),
      tradeGroup("Long term", shown.filter((t) => counted(t) === "long")),
      tradeGroup("Brokerage", taxed),
      tradeGroup("Retirement", shown.filter((t) => t.account.type === "retirement")),
    ],
    // The Brokerage trades of each year. 2026: a net gain, taxed at 27% short and 20% long;
    // 2025: a net loss against income, tax saved at 27%.
    taxes: [
      {
        year: 2026,
        short_gain: usd(50000),
        long_gain: usd(122600),
        carried_in: usd(0),
        taxed_short: usd(50000),
        taxed_long: usd(122600),
        tax: usd(38020),
        off_income: usd(0),
        saved: usd(0),
        carried_out: usd(0),
        left_out: 0,
        trades: 7,
      },
      {
        year: 2025,
        short_gain: usd(-37600),
        long_gain: usd(0),
        carried_in: usd(0),
        taxed_short: usd(0),
        taxed_long: usd(0),
        tax: usd(0),
        off_income: usd(37600),
        saved: usd(10152),
        carried_out: usd(0),
        left_out: 0,
        trades: 2,
      },
    ],
    soon: [
      {
        symbol: "NFINX",
        account: brokerage,
        bought: "2026-01-20",
        shares: "60",
        long_term_from: "2027-01-21",
        days: 39,
        gain: usd(18000),
        tax_now: usd(4860),
        tax_then: usd(3600),
      },
      {
        symbol: "MSFT",
        account: brokerage,
        bought: "2026-02-03",
        shares: "10",
        long_term_from: "2027-02-04",
        days: 53,
        gain: usd(42100),
        tax_now: usd(11367),
        tax_then: usd(8420),
      },
    ],
    rates: taxRates,
  };
}

export const tradesSample: Trades = tradesView();

// -- assets and real estate (invented, like the demo profile's) -----------------

/** The last day of a month, as YYYY-MM-DD. `month` counts from 1. */
function monthEnd(year: number, month: number): string {
  const last = new Date(Date.UTC(year, month, 0)).getUTCDate();
  return `${year}-${String(month).padStart(2, "0")}-${last}`;
}

/** Net worth's parts at the 25 month ends of 2 years to TODAY, the first being the start. */
function netWorthParts() {
  return Array.from({ length: 25 }, (_, step) => {
    const month = 11 + step; // December 2024 is the start
    const on = step === 24 ? TODAY : monthEnd(2024 + Math.floor(month / 12), (month % 12) + 1);
    const wobble = [0, 180000, -240000, 90000, 310000, -120000][step % 6];
    return {
      on,
      bank: 2310000 + 41000 * step,
      investments: 21800000 + 152000 * step + wobble,
      home: 41020000 + 88000 * step,
      cards: 146000 + (step % 3) * 21000,
      loan: 19260000 - 61000 * step,
    };
  });
}

function netWorthView(): NetWorth {
  const parts = netWorthParts();
  const total = (part: (typeof parts)[number]) => part.bank + part.investments + part.home - part.cards - part.loan;
  const months: NetWorthMonth[] = parts.slice(1).map((part, step) => {
    const before = parts[step];
    const change = total(part) - total(before);
    const markets = part.investments - before.investments - 150000;
    const homeValues = part.home - before.home;
    return {
      on: part.on,
      change: usd(change),
      saved: usd(change - markets - homeValues),
      markets: usd(markets),
      home_values: usd(homeValues),
    };
  });
  const sum = (pick: (month: NetWorthMonth) => number) => months.reduce((all, month) => all + pick(month), 0);
  const first = parts[0];
  const last = parts[parts.length - 1];
  const columns = [0, 6, 12, 18, 24].map((at) => parts[at]);
  const row = (label: string, kind: NetWorth["table"]["rows"][number]["kind"], pick: (part: typeof first) => number) => {
    const values = columns.map(pick);
    return { label, kind, values: values.map(usd), change: usd(values[values.length - 1] - values[0]) };
  };
  const change = total(last) - total(first);
  return {
    period: "2Y",
    today: TODAY,
    net_worth: usd(total(last)),
    change: usd(change),
    change_percent: Math.round((change * 1000) / total(first)) / 10,
    saved: usd(sum((month) => month.saved.minor)),
    markets: usd(sum((month) => month.markets.minor)),
    home_values: usd(sum((month) => month.home_values.minor)),
    start: { on: first.on, net_worth: usd(total(first)) },
    month_ends: parts.slice(1).map((part) => ({ on: part.on, net_worth: usd(total(part)) })),
    months,
    table: {
      on: columns.map((part) => part.on),
      rows: [
        row("Bank accounts", "bank", (part) => part.bank),
        row("Investments", "investments", (part) => part.investments),
        row("Home", "property", (part) => part.home),
        row("Credit cards", "cards", (part) => -part.cards),
        row("Home Mortgage", "loan", (part) => -part.loan),
      ],
    },
    held: [],
    zillow: true,
  };
}

export const netWorthSample: NetWorth = netWorthView();

/** The same 2 years, with a card whose earliest balance is held before 3 March 2025. */
export const netWorthHeld: NetWorth = {
  ...netWorthSample,
  held: [{ name: "Rewards Card", kind: "account", worked_out_from: "2025-03-03" }],
};

/** A loan's principal and interest for each year to its last payment, in whole cents. */
function payoffYears(owed: number, ratePercent: number, payment: number, firstYear: number, firstMonth: number) {
  const r = ratePercent / 1200;
  const years: Loan["years"] = [];
  let balance = owed;
  for (let step = 0; balance > 0; step += 1) {
    const year = firstYear + Math.floor((firstMonth - 1 + step) / 12);
    const interest = Math.round(balance * r);
    const principal = Math.min(balance, payment - interest);
    balance -= principal;
    if (years.length === 0 || years[years.length - 1].year !== year) {
      years.push({ year, principal: usd(0), interest: usd(0) });
    }
    const current = years[years.length - 1];
    current.principal = usd(current.principal.minor + principal);
    current.interest = usd(current.interest.minor + interest);
  }
  return years;
}

const mortgageYears = payoffYears(18641072, 6.125, 132718, 2027, 1);

export const homeMortgage: Loan = {
  id: 7,
  name: "Home Mortgage",
  property: "Home",
  owed: usd(18641072),
  rate: "6.125",
  principal_and_interest: usd(132718),
  escrow: usd(41260),
  payment: usd(173978),
  next_due_on: "2027-01-01",
  paid_off: `${mortgageYears[mortgageYears.length - 1].year}-12`,
  years: mortgageYears,
};

/** A loan its lender gave no details for: its figures read "–". */
export const carLoan: Loan = {
  id: 10,
  name: "Car Loan",
  property: null,
  owed: usd(1284000),
  rate: null,
  principal_and_interest: null,
  escrow: null,
  payment: null,
  next_due_on: null,
  paid_off: null,
  years: [],
};

const cards: Card[] = [
  {
    id: 4,
    name: "Rewards Card",
    owed: usd(128419),
    statement: usd(96210),
    minimum: usd(3500),
    due_on: "2026-12-28",
    rate: "24.49",
  },
  {
    id: 11,
    name: "Store Card",
    owed: usd(18640),
    statement: usd(18640),
    minimum: usd(2500),
    due_on: "2027-01-08",
    rate: "26.99",
  },
];

export const debtsSample: Debts = {
  loans: [homeMortgage, carLoan],
  cards,
  cards_owed: usd(cards.reduce((all, card) => all + (card.owed?.minor ?? 0), 0)),
};

export const homeProperty: Property = {
  id: 1,
  name: "Home",
  use: "primary",
  street: "100 Demo Lane",
  city: "Exampleton",
  state: "ZZ",
  zip: "00000",
  value_source: "rentcast",
  beds: 3,
  baths: "2",
  square_feet: 1850,
  bought_in: "2018-05",
  loan_account_id: 7,
  own_value: null,
  value: usd(43150000),
  estimate: { on: "2026-12-01", value: usd(43150000), low: usd(40100000), high: usd(46200000) },
  owed: usd(18641072),
  equity: usd(43150000 - 18641072),
  growth: { slowest: 4.4, typical: 4.7, fastest: 5.0 },
  indexed: true,
};

export const cabinProperty: Property = {
  id: 2,
  name: "Cabin",
  use: "second",
  street: "8 Sample Pond Road",
  city: "Exampleton",
  state: "ZZ",
  zip: "00000",
  value_source: "own",
  beds: 2,
  baths: "1",
  square_feet: 900,
  bought_in: "2026-03",
  loan_account_id: null,
  own_value: usd(24500000),
  value: usd(24500000),
  estimate: { on: "2026-11-20", value: usd(23800000), low: usd(22100000), high: usd(25500000) },
  owed: null,
  equity: usd(24500000),
  growth: { slowest: 4.4, typical: 4.7, fastest: 5.0 },
  indexed: true,
};

export const propertiesSample: Properties = {
  properties: [homeProperty, cabinProperty],
  loans: [
    { id: 10, name: "Car Loan" },
    { id: 7, name: "Home Mortgage" },
  ],
  zillow: true,
};
