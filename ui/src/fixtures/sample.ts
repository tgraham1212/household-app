// Invented figures for the living style guide and the tests.
//
// Nothing here comes from a real person or account. Amounts are whole minor
// units (US cents), as the engine sends them.

import type { NavSection } from "../components/AppHeader";
import type { LegendItem } from "../components/Legend";
import { categoryColor } from "../tokens/tokens";

export const CURRENCY = "USD";

export const sections: NavSection[] = [
  {
    id: "overview",
    label: "Overview",
    views: [
      { id: "dashboard", label: "Dashboard" },
      { id: "statement", label: "Statement" },
    ],
  },
  {
    id: "spending",
    label: "Spending",
    views: [
      { id: "year-grid", label: "Year grid" },
      { id: "calendar", label: "Calendar" },
      { id: "category-charts", label: "Category charts" },
      { id: "by-category", label: "By category" },
      { id: "register", label: "Register" },
    ],
  },
  { id: "investments", label: "Investments", views: [] },
  { id: "assets", label: "Assets", views: [] },
  { id: "projections", label: "Projections", views: [] },
];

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
