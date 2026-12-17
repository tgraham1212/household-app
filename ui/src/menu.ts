// Every section and view of the app, built or not (requirement 7.19;
// docs/screen-map.md). A view whose `built` is false opens on "Not built yet."
// The header's sections and Settings are made from this one table.

import type { NavSection } from "./components/AppHeader";

export interface MenuView {
  section: string;
  view: string;
  label: string;
  built: boolean;
}

const SECTION_LABELS: Record<string, string> = {
  overview: "Overview",
  "cash-flow": "Cash flow",
  investments: "Investments",
  assets: "Assets",
  projections: "Projections",
  settings: "Settings",
};

export const VIEWS: readonly MenuView[] = [
  { section: "overview", view: "overview", label: "Overview", built: true },
  { section: "cash-flow", view: "year-grid", label: "Year grid", built: true },
  { section: "cash-flow", view: "calendar", label: "Calendar", built: true },
  { section: "cash-flow", view: "by-category", label: "By category", built: true },
  { section: "cash-flow", view: "income", label: "Income", built: true },
  { section: "cash-flow", view: "recurring", label: "Recurring", built: true },
  { section: "cash-flow", view: "register", label: "Register", built: true },
  { section: "investments", view: "holdings", label: "Holdings", built: true },
  { section: "investments", view: "performance", label: "Performance", built: true },
  { section: "investments", view: "trades", label: "Trades", built: true },
  { section: "assets", view: "accounts", label: "Accounts", built: true },
  { section: "assets", view: "net-worth", label: "Net worth", built: true },
  { section: "assets", view: "debts", label: "Debts", built: true },
  { section: "projections", view: "monthly", label: "Monthly", built: true },
  { section: "projections", view: "long-term", label: "Long term", built: true },
  { section: "settings", view: "connections", label: "Connections", built: true },
  { section: "settings", view: "history", label: "History", built: false },
  { section: "settings", view: "categories", label: "Categories", built: true },
  { section: "settings", view: "account-kinds", label: "Account kinds", built: true },
  { section: "settings", view: "real-estate", label: "Real estate", built: true },
  { section: "settings", view: "assumptions", label: "Assumptions", built: true },
  { section: "settings", view: "status", label: "Status", built: true },
];

function section(id: string): NavSection {
  return {
    id,
    label: SECTION_LABELS[id],
    views: VIEWS.filter((entry) => entry.section === id).map(({ view, label }) => ({ id: view, label })),
  };
}

/** The tabs, in order. */
export const SECTIONS: NavSection[] = ["overview", "cash-flow", "investments", "assets", "projections"].map(section);

/** Settings: reached from the gear, not a tab. */
export const SETTINGS: NavSection = section("settings");

/** The view the app opens on. */
export const FIRST_PLACE = { section: "overview", view: "overview" } as const;

export function isBuilt(sectionId: string, viewId: string): boolean {
  return VIEWS.some((entry) => entry.section === sectionId && entry.view === viewId && entry.built);
}

export function firstView(sectionId: string): string {
  return VIEWS.find((entry) => entry.section === sectionId)?.view ?? "";
}
