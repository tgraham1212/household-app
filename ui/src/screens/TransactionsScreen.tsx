// Spending, Register (requirement 10.14): the chosen account's transactions, or
// every account's together, newest first, a page at a time, and the day the
// history begins.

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
  /** The chosen account's page of transactions, or all accounts', once it has arrived. */
  page: TransactionPage | null;
  onChoose: (accountId: number | null) => void;
  onPage: (page: number) => void;
}

const ALL = "all";

/** The account picker, for the right of the views row. A null account is all of them. */
export function AccountPicker({
  accounts,
  chosenId,
  onChoose,
}: {
  accounts: Account[];
  chosenId: number | null;
  onChoose: (accountId: number | null) => void;
}) {
  return (
    <select
      aria-label="Account"
      className={`${styles.select} ${styles.picker}`}
      value={chosenId ?? ALL}
      onChange={(event) => onChoose(event.target.value === ALL ? null : Number(event.target.value))}
    >
      <option value={ALL}>All accounts</option>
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
  const note = [account?.institution, page.history_begins_on && `History begins ${formatDay(page.history_begins_on)}`]
    .filter(Boolean)
    .join(". ");
  return (
    <Panel title={account ? accountTitle(account) : "All accounts"} note={note}>
      {total === 0 ? (
        <p>No transactions yet.</p>
      ) : (
        <>
          <TransactionsTable
            caption={account ? `Transactions of ${account.name}` : "Transactions of all accounts"}
            transactions={transactions}
            accounts={account ? undefined : accounts}
          />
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
