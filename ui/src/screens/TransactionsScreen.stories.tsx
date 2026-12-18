import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import type { RegisterNarrowing, Show, Transaction } from "../api/client";
import {
  accounts,
  allAccountsPage,
  categoryRef,
  marketPage,
  startingGroups,
  transactionPage,
  vendorHistory,
  vendorSeenOnce,
} from "../fixtures/sample";
import { AccountPicker, REGISTER_UNNARROWED, RegisterFilters, RegisterVendor, TransactionsScreen } from "./TransactionsScreen";

const meta = {
  title: "Screens/Cash flow, Register",
  component: TransactionsScreen,
  args: { accounts, page: transactionPage, onChoose: () => {}, onPage: () => {} },
} satisfies Meta<typeof TransactionsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

// The Register as the engine fills it now: vendors, bank labels, repeats, and three to sort.
const card = (
  id: number,
  posted_on: string,
  vendor: string,
  category: string | null,
  minor: number,
  extra: Partial<Transaction> = {},
): Transaction => ({
  id,
  account_id: 4,
  account: "Rewards Card",
  posted_on,
  description: vendor.toUpperCase(),
  merchant: null,
  vendor,
  bank_label: "GENERAL_MERCHANDISE_SUPERSTORES",
  category: category === null ? null : categoryRef(category),
  category_from: category === null ? "none" : "bank",
  repeats: null,
  pending: false,
  amount: { minor, currency: "USD" },
  ...extra,
});

const sorted: Transaction[] = [
  card(3415, "2026-12-13", "Harbor Grill", "Dining out", -6490, { bank_label: "FOOD_AND_DRINK_RESTAURANT" }),
  card(3414, "2026-12-12", "Fernwood Pharmacy", null, -2349, { bank_label: "MEDICAL_PHARMACIES_AND_SUPPLEMENTS" }),
  card(3413, "2026-12-12", "City Power & Light", "Electricity", -12700, {
    account_id: 1,
    account: "Everyday Checking",
    bank_label: "RENT_AND_UTILITIES_GAS_AND_ELECTRICITY",
    repeats: "monthly",
  }),
  card(3412, "2026-12-11", "Payroll, Ridgeline Design", "Paycheck", 285000, {
    account_id: 1,
    account: "Everyday Checking",
    bank_label: "INCOME_WAGES",
    repeats: "twice_monthly",
  }),
  card(3411, "2026-12-09", "Streamline TV", "Streaming TV", -1799, {
    bank_label: "ENTERTAINMENT_TV_AND_MOVIES",
    repeats: "monthly",
  }),
  card(3410, "2026-12-07", "Corner Market", "Personal supplies", -5830, { description: "CORNER MARKET 0412" }),
  card(3409, "2026-12-06", "Tall Pines Hardware", null, -6713, { bank_label: "HOME_IMPROVEMENT_HARDWARE" }),
  card(3408, "2026-12-04", "Cash withdrawal", null, -10000, {
    account_id: 1,
    account: "Everyday Checking",
    bank_label: "TRANSFER_OUT_WITHDRAWAL",
  }),
  card(3407, "2026-12-02", "Lakeshore Bank mortgage payment", "Mortgage/rent", -165000, {
    account_id: 1,
    account: "Everyday Checking",
    bank_label: "LOAN_PAYMENTS_MORTGAGE_PAYMENT",
    repeats: "monthly",
  }),
];

const registerPage = { ...allAccountsPage, transactions: sorted, total: 3402, to_sort: 3, pages: 35 };

const panel = {
  groups: startingGroups,
  onReach: async () => 23,
  onSave: () => {},
};

/** The list with the chosen transaction beside it. */
export const WithPanel: Story = {
  name: "with the panel",
  args: { page: registerPage, chosenId: 3410, ...panel },
};

/** The vendor of the chosen transaction beneath it: 76 visits, a weekly rhythm, 12 bars. */
export const WithVendor: Story = {
  name: "with the vendor",
  args: { page: registerPage, chosenId: 3410, ...panel, onVendor: async () => vendorHistory, onShowVendor: () => {} },
};

/** A vendor seen once has no other visits to list. */
export const VendorSeenOnce: Story = {
  name: "a vendor seen once",
  args: { page: registerPage, chosenId: 3410, ...panel, onVendor: async () => vendorSeenOnce, onShowVendor: () => {} },
};

/** Only what is still to sort. */
export const ToSort: Story = {
  name: "to sort",
  args: {
    page: { ...registerPage, transactions: sorted.filter((row) => row.category === null), total: 3, pages: 1, show: "to_sort" },
    ...panel,
  },
};

export const NothingToSort: Story = {
  name: "nothing to sort",
  args: { page: { ...registerPage, transactions: [], total: 0, to_sort: 0, pages: 1, show: "to_sort" }, ...panel },
};

/** Click a description to choose it; change its category and Save. */
export const Choosing: Story = {
  name: "choosing and changing",
  render: (args) => {
    const [chosenId, setChosenId] = useState<number | null>(3410);
    const [rows, setRows] = useState(sorted);
    return (
      <TransactionsScreen
        {...args}
        page={{ ...registerPage, transactions: rows }}
        {...panel}
        chosenId={chosenId}
        onChooseRow={setChosenId}
        onSave={(id, categoryId) =>
          setRows(
            rows.map((row) =>
              row.id !== id
                ? row
                : {
                    ...row,
                    category:
                      categoryId === null
                        ? null
                        : categoryRef(
                            startingGroups.flatMap((group) => group.categories).find((c) => c.id === categoryId)!.name,
                          ),
                    category_from: categoryId === null ? "none" : "you",
                  },
            ),
          )
        }
      />
    );
  },
};

export const AllAccounts: Story = { name: "all accounts", args: { page: allAccountsPage } };

export const OneAccount: Story = { name: "one account" };

export const NoTransactions: Story = {
  name: "no transactions yet",
  args: { page: { ...transactionPage, transactions: [], total: 0, pages: 1, history_begins_on: null } },
};

/** The filters and the account picker sit at the right of the views row. */
export const Controls: Story = {
  name: "filters and account picker",
  render: () => {
    const [show, setShow] = useState<Show>("all");
    return (
      <div style={{ display: "flex", flexWrap: "wrap", gap: "var(--space-4) var(--space-5)" }}>
        <RegisterFilters show={show} toSort={3} onShow={setShow} />
        <RegisterVendor vendor="Saturday Market" onClear={() => {}} />
        <AccountPicker accounts={accounts} chosenId={null} onChoose={() => {}} />
      </div>
    );
  },
};

/** The search, filter and sort kept by the story, as SignedIn keeps them. */
function narrowable(start: RegisterNarrowing, page: Parameters<typeof TransactionsScreen>[0]["page"]) {
  return {
    render: (args: Parameters<typeof TransactionsScreen>[0]) => {
      const [narrow, setNarrow] = useState(start);
      return <TransactionsScreen {...args} page={page} {...panel} narrow={narrow} onNarrow={setNarrow} />;
    },
  };
}

/** Opens the Category heading's menu, as a click would. */
const openCategoryMenu = ({ canvasElement }: { canvasElement: HTMLElement }) => {
  canvasElement.querySelector<HTMLButtonElement>('button[aria-haspopup="dialog"]')?.click();
};

/** A search for "market", sorted by group, then category, with a small row naming each group. */
export const Searching: Story = {
  name: "a search, sorted by group",
  ...narrowable(
    { ...REGISTER_UNNARROWED, q: "market", sort: "category", order: "asc" },
    { ...marketPage, total: 9, of: 649 },
  ),
};

/** Three categories ticked and the Category menu open, over the Food group. */
export const CategoryFilter: Story = {
  name: "a category filter, menu open",
  ...narrowable(
    { ...REGISTER_UNNARROWED, categories: [15, 16, 5], sort: "category", order: "asc" },
    { ...marketPage, total: 9, of: 649 },
  ),
  play: openCategoryMenu,
};

/** Sorted by amount, largest out first. */
export const ByAmount: Story = {
  name: "sorted by amount",
  ...narrowable({ ...REGISTER_UNNARROWED, sort: "amount", order: "asc" }, { ...registerPage, total: 3402, of: 3402 }),
};

/** A search that finds nothing. */
export const NothingMatches: Story = {
  name: "nothing matches",
  ...narrowable({ ...REGISTER_UNNARROWED, q: "zzz" }, { ...marketPage, transactions: [], total: 0, of: 649, pages: 1 }),
};
