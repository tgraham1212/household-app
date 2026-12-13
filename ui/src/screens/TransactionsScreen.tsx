// Spending, Register (requirement 10.14): the chosen account's transactions,
// newest first, a page at a time, and the day its history begins.

import type { Account, TransactionPage } from "../api/client";
import { Button } from "../components/Button";
import { Panel } from "../components/Panel";
import { formatDay } from "../format/dates";
import styles from "./views.module.css";
import { accountTitle, TransactionsTable } from "./views";

export const PAGE_SIZE = 100;

export interface TransactionsScreenProps {
  /** The accounts to choose from. */
  accounts: Account[];
  /** The chosen account's page of transactions, once it has arrived. */
  page: TransactionPage | null;
  onChoose: (accountId: number) => void;
  onPage: (page: number) => void;
}

/** The account picker, for the right of the views row. */
export function AccountPicker({ accounts, chosenId, onChoose }: { accounts: Account[]; chosenId: number | null; onChoose: (accountId: number) => void }) {
  return (
    <select
      aria-label="Account"
      className={`${styles.select} ${styles.picker}`}
      value={chosenId ?? ""}
      onChange={(event) => onChoose(Number(event.target.value))}
    >
      {accounts.map((account) => (
        <option key={account.id} value={account.id}>
          {account.name}, {account.institution ?? "no institution"} {account.mask ? `…${account.mask}` : ""}
        </option>
      ))}
    </select>
  );
}

export function TransactionsScreen({ accounts, page, onPage }: TransactionsScreenProps) {
  if (accounts.length === 0) {
    return (
      <Panel title="Register">
        <p>No accounts yet.</p>
      </Panel>
    );
  }
  if (page === null) return null;
  const { account, transactions, total } = page;
  const first = (page.page - 1) * PAGE_SIZE + 1;
  const last = first + transactions.length - 1;
  const note = [account.institution, page.history_begins_on && `History begins ${formatDay(page.history_begins_on)}`]
    .filter(Boolean)
    .join(". ");
  return (
    <Panel title={accountTitle(account)} note={note}>
      {total === 0 ? (
        <p>No transactions yet.</p>
      ) : (
        <>
          <TransactionsTable caption={`Transactions of ${account.name}`} transactions={transactions} />
          <div className={styles.pager}>
            <span className={styles.quiet}>
              {first.toLocaleString("en-US")} to {last.toLocaleString("en-US")} of {total.toLocaleString("en-US")}
            </span>
            <span className={styles.pagerButtons}>
              <Button kind="link" disabled={page.page <= 1} onClick={() => onPage(page.page - 1)}>
                Newer
              </Button>
              <Button kind="link" disabled={page.page >= page.pages} onClick={() => onPage(page.page + 1)}>
                Older
              </Button>
            </span>
          </div>
        </>
      )}
    </Panel>
  );
}
