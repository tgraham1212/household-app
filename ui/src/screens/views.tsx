// Parts the data views share: kind names, amounts that may be missing, and
// the tables of transactions and positions.

import type { AccountKind, AccountName, Amount, Position, Transaction } from "../api/client";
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

/** What a figure the institution did not give is shown as (requirement 4.3). */
export const NOT_GIVEN = "not given";

export function NotGiven({ text = NOT_GIVEN }: { text?: string }) {
  return <span className={styles.quiet}>{text}</span>;
}

/** An amount, or "not given". */
export function AmountOrNot({ amount }: { amount: Amount | null }) {
  return amount ? <Money minor={amount.minor} currency={amount.currency} /> : <NotGiven />;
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
 * as the Register does for all accounts together.
 */
export function TransactionsTable({
  caption,
  transactions,
  accounts,
}: {
  caption: string;
  transactions: Transaction[];
  accounts?: Pick<AccountName, "id" | "name" | "mask">[];
}) {
  const named = new Map(accounts?.map((account) => [account.id, accountTitle(account)]));
  return (
    <DataTable
      caption={caption}
      rows={transactions}
      rowKey={(row) => String(row.id)}
      columns={[
        { id: "date", header: "Date", cell: (row) => formatDay(row.posted_on) },
        ...(accounts ? [{ id: "account", header: "Account", cell: (row: Transaction) => named.get(row.account_id) ?? <NotGiven /> }] : []),
        {
          id: "description",
          header: "Description",
          rowHeader: true,
          cell: (row) => (
            <>
              {row.description}
              {row.pending && <span className={styles.quiet}> pending</span>}
            </>
          ),
        },
        { id: "category", header: "Category", cell: (row) => row.category?.name ?? <NotGiven text="to sort" /> },
        { id: "amount", header: "Amount", align: "right", cell: (row) => <AmountOrNot amount={row.amount} /> },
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
