// Parts the data views share: kind names, amounts that may be missing, and
// the tables of transactions and positions.

import type { ReactNode } from "react";

import type { AccountKind, AccountName, Amount, Position, RegisterColumn, Rhythm, SortOrder, Transaction } from "../api/client";
import { CategoryPicker } from "../components/CategoryPicker";
import type { CategoryGroupChoice } from "../components/CategorySelect";
import { ariaSort, ColumnHeading } from "../components/ColumnHeading";
import { DataTable } from "../components/DataTable";
import { Money } from "../components/Money";
import { formatDay } from "../format/dates";
import { formatDecimal, formatPrice } from "../format/money";
import styles from "./views.module.css";

/** The kinds as groups are headed, in the order they are shown. */
export const KIND_GROUPS: Record<AccountKind, string> = {
  checking: "Checking",
  savings: "Savings",
  credit_card: "Credit cards",
  investment: "Investments",
  loan: "Loans",
  other: "Other",
};

/** The kinds whose balance is what is owed, so that it is taken away from what is held. */
export const OWED_KINDS: readonly AccountKind[] = ["credit_card", "loan"];

/** What a figure the institution did not give is shown as (requirement 4.3). */
export const NOT_GIVEN = "not given";

export function NotGiven({ text = NOT_GIVEN }: { text?: string }) {
  return <span className={styles.quiet}>{text}</span>;
}

/** An amount, or "not given". */
export function AmountOrNot({ amount }: { amount: Amount | null }) {
  return amount ? <Money minor={amount.minor} currency={amount.currency} /> : <NotGiven />;
}

/** How often a recurring item comes, in words (requirement 11.21). */
/** How often something repeats, in words: "every week". */
export const RHYTHM_WORDS: Record<Rhythm, string> = {
  weekly: "every week",
  every_two_weeks: "every two weeks",
  twice_monthly: "twice a month",
  monthly: "every month",
  every_three_months: "every three months",
  yearly: "every year",
};

// The bank's primary labels; a detailed label starts with one of them.
const PRIMARY_LABELS = [
  "BANK_FEES",
  "ENTERTAINMENT",
  "FOOD_AND_DRINK",
  "GENERAL_MERCHANDISE",
  "GENERAL_SERVICES",
  "GOVERNMENT_AND_NON_PROFIT",
  "HOME_IMPROVEMENT",
  "INCOME",
  "LOAN_PAYMENTS",
  "MEDICAL",
  "PERSONAL_CARE",
  "RENT_AND_UTILITIES",
  "TRANSFER_IN",
  "TRANSFER_OUT",
  "TRANSPORTATION",
  "TRAVEL",
  "OTHER",
];

const words = (label: string) => label.toLowerCase().replace(/_/g, " ");

/** A bank label in plain words: `FOOD_AND_DRINK_GROCERIES` is "Food and drink, groceries". */
export function bankLabelWords(label: string): string {
  const primary = PRIMARY_LABELS.find((candidate) => label.startsWith(`${candidate}_`));
  const text = primary ? `${words(primary)}, ${words(label.slice(primary.length + 1))}` : words(label);
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** An account's name with the last digits of its number, as the institution shows them. */
export function accountTitle(account: Pick<AccountName, "name" | "mask">): string {
  return account.mask ? `${account.name} …${account.mask}` : account.name;
}

/** The sum of amounts, when every one is given and all share a currency. */
export function sumOf(amounts: (Amount | null)[]): Amount | null {
  if (amounts.length === 0 || amounts.some((amount) => amount === null)) return null;
  const given = amounts as Amount[];
  const currency = given[0].currency;
  if (given.some((amount) => amount.currency !== currency)) return null;
  return { minor: given.reduce((total, amount) => total + amount.minor, 0), currency };
}

/**
 * Transactions, newest first. Given the accounts, each row also names its account,
 * as the Register does for all accounts together. The Register also asks for the
 * Repeats column, marks what is still to sort, and lets a row be chosen by its
 * description.
 */
/** What a transactions list needs to change each category in place (requirement 11.38). */
export interface TransactionPicking {
  /** The owner's groups and categories; undefined until they arrive. */
  groups: readonly CategoryGroupChoice[] | undefined;
  /** How many other transactions an "every time" rule would change. */
  onReach: (transactionId: number, categoryId: number) => Promise<number>;
  onSave: (transactionId: number, categoryId: number, everyTime: boolean) => void;
}

/** The Register's headings: which sorts, what the Category heading offers, and the group rows. */
export interface TransactionSorting {
  column: RegisterColumn;
  order: SortOrder;
  /** Chosen on a heading: sort by it, or turn its order around. */
  onSort: (column: RegisterColumn) => void;
  /** The Category heading's menu; without it the heading only sorts. */
  categoryMenu?: (close: () => void) => ReactNode;
  /** The Category heading is drawn as filtering. */
  categoryFiltered: boolean;
}

/** The group row over transactions with no category, which come last. */
const TO_SORT_GROUP = "To sort";

export function TransactionsTable({
  caption,
  transactions,
  accounts,
  repeats = false,
  markToSort = false,
  chosenId,
  onChoose,
  picking,
  sorting,
}: {
  caption: string;
  transactions: Transaction[];
  accounts?: Pick<AccountName, "id" | "name" | "mask">[];
  /** Show how often each recurring transaction repeats. */
  repeats?: boolean;
  /** Show "To sort" in the accent colour, as something to do. */
  markToSort?: boolean;
  /** The chosen transaction, marked as the selected row. */
  chosenId?: number | null;
  /** Called with a transaction's id when its row is clicked, or its description chosen from the keyboard. */
  onChoose?: (transactionId: number) => void;
  /** Change each category in place, and mark the rows still to sort (requirements 11.38, 11.39). */
  picking?: TransactionPicking;
  /** Headings that sort, with group rows while sorted by category (requirements 11.41, 11.42). */
  sorting?: TransactionSorting;
}) {
  const heading = (column: RegisterColumn, label: string) => {
    if (!sorting) return { header: label };
    const order = sorting.column === column ? sorting.order : null;
    const menu = column === "category" ? sorting.categoryMenu : undefined;
    return {
      header: (
        <ColumnHeading
          label={label}
          sorted={order}
          onSort={() => sorting.onSort(column)}
          menu={menu}
          filtered={column === "category" && sorting.categoryFiltered}
        />
      ),
      sort: ariaSort(order),
    };
  };
  const named = new Map(accounts?.map((account) => [account.id, accountTitle(account)]));
  const describe = (row: Transaction) => (
    <>
      {row.description}
      {row.pending && <span className={styles.quiet}> pending</span>}
    </>
  );
  return (
    <DataTable
      caption={caption}
      rows={transactions}
      rowKey={(row) => String(row.id)}
      selectedKey={chosenId == null ? undefined : String(chosenId)}
      isMarked={picking ? (row) => row.category === null : undefined}
      onRowClick={onChoose ? (row) => onChoose(row.id) : undefined}
      groupRow={
        sorting?.column === "category"
          ? (row, previous) => {
              const group = row.category?.group ?? TO_SORT_GROUP;
              return group === (previous ? (previous.category?.group ?? TO_SORT_GROUP) : null) ? null : group;
            }
          : undefined
      }
      columns={[
        { id: "date", ...heading("date", "Date"), cell: (row) => formatDay(row.posted_on) },
        ...(accounts ? [{ id: "account", ...heading("account", "Account"), cell: (row: Transaction) => named.get(row.account_id) ?? <NotGiven /> }] : []),
        {
          id: "description",
          ...heading("description", "Description"),
          rowHeader: true,
          cell: (row) =>
            onChoose ? (
              <button type="button" className={styles.pick} onClick={() => onChoose(row.id)}>
                {describe(row)}
              </button>
            ) : (
              describe(row)
            ),
        },
        {
          id: "category",
          ...heading("category", "Category"),
          cell: (row) =>
            picking ? (
              <span data-transaction={row.id}>
                <CategoryPicker
                  label={`Category of ${row.vendor}, ${formatDay(row.posted_on)}`}
                  vendor={row.vendor}
                  current={row.category}
                  groups={picking.groups}
                  onReach={(categoryId) => picking.onReach(row.id, categoryId)}
                  onPick={(categoryId, everyTime) => picking.onSave(row.id, categoryId, everyTime)}
                />
              </span>
            ) : (
              (row.category?.name ??
              (markToSort ? <span className={styles.toSort}>To sort</span> : <NotGiven text="to sort" />))
            ),
        },
        ...(repeats
          ? [
              {
                id: "repeats",
                header: "Repeats",
                cell: (row: Transaction) => (row.repeats ? <NotGiven text={RHYTHM_WORDS[row.repeats]} /> : ""),
              },
            ]
          : []),
        { id: "amount", ...heading("amount", "Amount"), align: "right", cell: (row) => <AmountOrNot amount={row.amount} /> },
      ]}
    />
  );
}

export function PositionsTable({ caption, positions, total }: { caption: string; positions: Position[]; total: Amount | null }) {
  const cost = sumOf(positions.map((position) => position.cost_basis));
  return (
    <DataTable
      caption={caption}
      rows={positions}
      rowKey={(row) => `${row.symbol ?? ""} ${row.name}`}
      columns={[
        { id: "symbol", header: "Symbol", cell: (row) => row.symbol ?? <NotGiven /> },
        { id: "name", header: "Name", rowHeader: true, cell: (row) => row.name },
        { id: "quantity", header: "Quantity", align: "right", cell: (row) => <span className="figures">{formatDecimal(row.quantity)}</span> },
        {
          id: "price",
          header: "Price",
          align: "right",
          cell: (row) =>
            row.price !== null && row.currency ? <span className="figures">{formatPrice(row.price, row.currency)}</span> : <NotGiven />,
        },
        { id: "priced", header: "Priced on", align: "right", cell: (row) => (row.price_on ? formatDay(row.price_on) : "") },
        { id: "value", header: "Value", align: "right", cell: (row) => <AmountOrNot amount={row.value} /> },
        { id: "cost", header: "Cost basis", align: "right", cell: (row) => <AmountOrNot amount={row.cost_basis} /> },
      ]}
      total={{
        name: "Total",
        value: total ? <Money minor={total.minor} currency={total.currency} /> : "",
        cost: cost ? <Money minor={cost.minor} currency={cost.currency} /> : "",
      }}
    />
  );
}
