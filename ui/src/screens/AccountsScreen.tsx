// Assets, Accounts (requirement 10.13): every account grouped by kind, with
// its institution, latest balance and that balance's date; the chosen
// account's figures beside the list, with its latest transactions, or its
// positions when it is an investment account.

import { ACCOUNT_KINDS, type Account, type HoldingsAccount, type TransactionPage } from "../api/client";
import { Button } from "../components/Button";
import { DataTable } from "../components/DataTable";
import { Money } from "../components/Money";
import { Panel } from "../components/Panel";
import { formatDay, formatShortDay } from "../format/dates";
import styles from "./views.module.css";
import { accountTitle, AmountOrNot, KIND_GROUPS, PositionsTable, sumOf, TransactionsTable } from "./views";

/** How many of the chosen account's transactions are shown beside the list. */
export const LATEST = 14;

export type AccountDetail =
  | { kind: "transactions"; page: TransactionPage }
  | { kind: "holdings"; account: HoldingsAccount }
  | null;

export interface AccountsScreenProps {
  accounts: Account[];
  /** The account whose figures are shown beside the list. */
  chosenId: number | null;
  /** The chosen account's transactions or positions, once they have arrived. */
  detail: AccountDetail;
  onChoose: (accountId: number) => void;
  /** Open the chosen account in Cash flow, Register. */
  onOpenRegister: (accountId: number) => void;
  /** Open Investments, Holdings. */
  onOpenHoldings: () => void;
  /** Go to Settings, Connections, to connect an institution. */
  onConnect: () => void;
}

export function AccountsScreen({ accounts, chosenId, detail, onChoose, onOpenRegister, onOpenHoldings, onConnect }: AccountsScreenProps) {
  if (accounts.length === 0) {
    return (
      <Panel title="Accounts">
        <div className={styles.stack}>
          <p>No accounts yet.</p>
          <p>
            <Button kind="link" onClick={onConnect}>
              Connect an institution in Settings
            </Button>
          </p>
        </div>
      </Panel>
    );
  }
  const chosen = accounts.find((account) => account.id === chosenId) ?? null;
  const net = sumOf(accounts.map((account) => account.balance));
  return (
    <div className={styles.split}>
      <div className={styles.list}>
        <Panel title="Accounts" note={`${accounts.length} ${accounts.length === 1 ? "account" : "accounts"}`}>
          {ACCOUNT_KINDS.filter((kind) => accounts.some((account) => account.kind === kind)).map((kind, place) => {
            const members = accounts.filter((account) => account.kind === kind);
            const subtotal = members.length > 1 ? sumOf(members.map((account) => account.balance)) : null;
            return (
              <section key={kind} aria-label={KIND_GROUPS[kind]} className={styles.group}>
                <h3 className={styles.kind}>{KIND_GROUPS[kind]}</h3>
                <DataTable
                  caption={KIND_GROUPS[kind]}
                  rows={members}
                  rowKey={(account) => String(account.id)}
                  selectedKey={chosen ? String(chosen.id) : undefined}
                  onRowClick={(account) => onChoose(account.id)}
                  showHeadings={place === 0}
                  columns={[
                    {
                      id: "account",
                      header: "Account",
                      rowHeader: true,
                      cell: (account) => (
                        <button type="button" className={styles.pick} onClick={() => onChoose(account.id)}>
                          {account.name} <span className={styles.quiet}>{account.institution ?? ""}</span>
                        </button>
                      ),
                    },
                    {
                      id: "on",
                      header: "As of",
                      cell: (account) => (account.balance_on ? formatShortDay(account.balance_on) : ""),
                    },
                    { id: "balance", header: "Balance", align: "right", cell: (account) => <AmountOrNot amount={account.balance} /> },
                  ]}
                  total={
                    subtotal
                      ? { account: `Total ${KIND_GROUPS[kind].toLowerCase()}`, balance: <Money minor={subtotal.minor} currency={subtotal.currency} /> }
                      : undefined
                  }
                />
              </section>
            );
          })}
          {net && (
            <div className={styles.net}>
              <span>Net of all accounts</span>
              <Money minor={net.minor} currency={net.currency} />
            </div>
          )}
        </Panel>
      </div>
      {chosen && (
        <div className={styles.detail}>
          <Panel title={accountTitle(chosen)} note={chosen.institution ?? undefined}>
            <div className={styles.facts}>
              <div className={styles.fact}>
                <span className={styles.factLabel}>Balance</span>
                <span className={styles.factBig}>
                  <AmountOrNot amount={chosen.balance} />
                </span>
              </div>
              {chosen.available && (
                <div className={styles.fact}>
                  <span className={styles.factLabel}>Available</span>
                  <Money minor={chosen.available.minor} currency={chosen.available.currency} />
                </div>
              )}
              {chosen.limit && (
                <div className={styles.fact}>
                  <span className={styles.factLabel}>Limit</span>
                  <Money minor={chosen.limit.minor} currency={chosen.limit.currency} />
                </div>
              )}
              <div className={styles.fact}>
                <span className={styles.factLabel}>As of</span>
                <span>{chosen.balance_on ? formatDay(chosen.balance_on) : "not read yet"}</span>
              </div>
            </div>
          </Panel>
          {detail?.kind === "holdings" && (
            <Panel
              title="Holdings"
              note={
                <span className={styles.row}>
                  {detail.account.positions.length} positions.
                  <Button kind="link" onClick={onOpenHoldings}>
                    Open in Investments
                  </Button>
                </span>
              }
            >
              <PositionsTable caption={`Holdings of ${chosen.name}`} positions={detail.account.positions} total={detail.account.total} />
            </Panel>
          )}
          {detail?.kind === "transactions" && (
            <Panel
              title="Latest transactions"
              note={
                <span className={styles.row}>
                  {Math.min(LATEST, detail.page.transactions.length)} of {detail.page.total.toLocaleString("en-US")}.
                  <Button kind="link" onClick={() => onOpenRegister(chosen.id)}>
                    Open in Register
                  </Button>
                </span>
              }
            >
              <TransactionsTable caption={`Latest transactions of ${chosen.name}`} transactions={detail.page.transactions.slice(0, LATEST)} />
            </Panel>
          )}
        </div>
      )}
    </div>
  );
}
