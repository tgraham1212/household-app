// Assets, Accounts (requirements 10.13, 10.27 and 10.28): every account grouped by
// kind, with its institution, latest balance, a small line of its last 12 months and
// their change; the net of all accounts below. Beside the list, the chosen account:
// its balance and date, its change over the months, a chart of its month-end balances,
// each month's money in and out, and its latest transactions, or its positions when it
// is an investment account.

import {
  ACCOUNT_KINDS,
  type Account,
  type AccountMonths,
  type Amount,
  type HoldingsAccount,
  type TransactionPage,
} from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { NetWorthLine } from "../charts/NetWorthLine";
import { Sparkline } from "../charts/Sparkline";
import { Button } from "../components/Button";
import { Change, ChangeAmount } from "../components/Change";
import { DataTable } from "../components/DataTable";
import { Money } from "../components/Money";
import { Panel } from "../components/Panel";
import { formatDay, formatMonth } from "../format/dates";
import { formatMoney, formatMoneyWhole, formatWholeUnits } from "../format/money";
import styles from "./views.module.css";
import { accountTitle, AmountOrNot, KIND_GROUPS, NotGiven, OWED_KINDS, PositionsTable, sumOf, TransactionsTable } from "./views";

/** How many of the chosen account's transactions are shown beside the list. */
export const LATEST = 6;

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
  /** The chosen account's months, newest first, once they have arrived. */
  months: AccountMonths | null;
  onChoose: (accountId: number) => void;
  /** Open the chosen account in Cash flow, Register. */
  onOpenRegister: (accountId: number) => void;
  /** Open Investments, Holdings. */
  onOpenHoldings: () => void;
  /** Go to Settings, Connections, to connect an institution. */
  onConnect: () => void;
}

/** A month's money in or out, or a dash for an account that holds no transactions. */
function InOrOut({ amount }: { amount: Amount | null }) {
  return amount ? <Money minor={amount.minor} currency={amount.currency} /> : <NotGiven text="—" />;
}

export function AccountsScreen({ accounts, chosenId, detail, months, onChoose, onOpenRegister, onOpenHoldings, onConnect }: AccountsScreenProps) {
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
  // The change over its months, as money, and the balance it is measured from.
  const owedSince =
    chosen && chosen.months.length > 1
      ? {
          change: chosen.months[chosen.months.length - 1].balance.minor - chosen.months[0].balance.minor,
          first: chosen.months[0].balance.minor,
          currency: chosen.months[0].balance.currency,
        }
      : null;
  // What a card or loan owes is taken away from what the other accounts hold (requirement 10.27).
  const net = sumOf(
    accounts.map((account) =>
      account.balance && OWED_KINDS.includes(account.kind) ? { ...account.balance, minor: -account.balance.minor } : account.balance,
    ),
  );
  return (
    <div className={styles.split}>
      <div className={`${styles.list} ${styles.wideList}`}>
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
                    { id: "balance", header: "Balance", align: "right", width: "118px", cell: (account) => <AmountOrNot amount={account.balance} /> },
                    {
                      id: "line",
                      header: "12 months",
                      width: "96px",
                      cell: (account) => <Sparkline values={account.months.map((month) => month.balance.minor)} />,
                    },
                    {
                      id: "change",
                      header: "Change",
                      align: "right",
                      width: "72px",
                      cell: (account) =>
                        account.change === null ? "" : <Change percent={account.change} whole riseIsLoss={OWED_KINDS.includes(account.kind)} />,
                    },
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
            <div className={styles.stack}>
              <div className={styles.facts}>
                <div className={styles.fact}>
                  <span className={styles.factLabel}>Balance</span>
                  <span className={styles.factBig}>
                    <AmountOrNot amount={chosen.balance} />
                  </span>
                  <span className={styles.factLabel}>{chosen.balance_on ? formatDay(chosen.balance_on) : "not read yet"}</span>
                </div>
                {owedSince && (
                  <div className={styles.fact}>
                    <span className={styles.factLabel}>12 months</span>
                    <span className={styles.factBig}>
                      <ChangeAmount minor={owedSince.change} currency={owedSince.currency} riseIsLoss={OWED_KINDS.includes(chosen.kind)} />
                    </span>
                    <span className={styles.factLabel}>from {formatMoney(owedSince.first, owedSince.currency).replace(/\.\d+$/, "")}</span>
                  </div>
                )}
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
              </div>
              {chosen.months.length > 1 && (
                <ChartBox height={180} fallbackWidth={700} grow="window">
                  {(size) => (
                    <NetWorthLine
                      title="Balance at each month end"
                      days={chosen.months.map(({ month }) => `${month}-01`)}
                      values={chosen.months.map(({ balance }) => balance.minor)}
                      formatTick={(minor) => formatWholeUnits(Math.round(minor), chosen.months[0].balance.currency)}
                      formatValue={(minor) => formatMoney(Math.round(minor), chosen.months[0].balance.currency)}
                      formatLatest={(minor) => formatMoneyWhole(Math.round(minor), chosen.months[0].balance.currency)}
                      {...size}
                    />
                  )}
                </ChartBox>
              )}
            </div>
          </Panel>
          {months && months.account_id === chosen.id && months.months.length > 0 && (
            <Panel title="In and out by month" note={`${months.months.length} ${months.months.length === 1 ? "month" : "months"}`}>
              <DataTable
                caption="In and out by month"
                rows={months.months}
                rowKey={(row) => row.month}
                columns={[
                  { id: "month", header: "Month", rowHeader: true, cell: (row) => `${formatMonth(row.month)}${row.so_far ? " so far" : ""}` },
                  { id: "in", header: "In", align: "right", cell: (row) => <InOrOut amount={row.in} /> },
                  { id: "out", header: "Out", align: "right", cell: (row) => <InOrOut amount={row.out} /> },
                  { id: "balance", header: "Balance at end", align: "right", cell: (row) => <AmountOrNot amount={row.balance} /> },
                ]}
              />
            </Panel>
          )}          {detail?.kind === "holdings" && (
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
