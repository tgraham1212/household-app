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
  Transaction,
  TransactionPage,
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
// Sample categories as the engine names them: [id, name, group id, group, counts as].
const CATEGORY_REFS: Record<string, CategoryRef> = Object.fromEntries(
  (
    [
      [21, "Groceries", 3, "Food", "spending"],
      [22, "Dining out", 3, "Food", "spending"],
      [1, "Mortgage/rent", 1, "Housing", "spending"],
      [5, "Maintenance & repairs", 1, "Housing", "spending"],
      [25, "Fuel", 4, "Transportation", "spending"],
      [53, "Books", 7, "Entertainment", "spending"],
      [69, "Paycheck", 15, "Income", "income"],
      [74, "To savings", 16, "Transfers", "not_counted"],
    ] as const
  ).map(([id, name, group_id, group, counts_as]) => [name, { id, name, group_id, group, counts_as }]),
);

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
  category: category === null ? null : CATEGORY_REFS[category],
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
};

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
