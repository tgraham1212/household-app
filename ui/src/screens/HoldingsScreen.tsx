// Investments, Holdings (requirement 10.15): each investment account's latest
// positions, with the security's symbol and name, quantity, price, value and
// cost basis, and the account's total value.

import type { HoldingsAccount } from "../api/client";
import { Panel } from "../components/Panel";
import { formatDay } from "../format/dates";
import styles from "./views.module.css";
import { accountTitle, PositionsTable } from "./views";

export interface HoldingsScreenProps {
  accounts: HoldingsAccount[];
}

export function HoldingsScreen({ accounts }: HoldingsScreenProps) {
  if (accounts.length === 0) {
    return (
      <Panel title="Holdings">
        <p>No investment accounts yet.</p>
      </Panel>
    );
  }
  return (
    <div className={styles.stack}>
      {accounts.map((account) => (
        <Panel
          key={account.id}
          title={accountTitle(account)}
          note={[account.institution, account.as_of && `as of ${formatDay(account.as_of)}`].filter(Boolean).join(", ")}
        >
          {account.positions.length === 0 ? (
            <p>No positions held.</p>
          ) : (
            <PositionsTable caption={`Holdings of ${account.name}`} positions={account.positions} total={account.total} />
          )}
        </Panel>
      ))}
    </div>
  );
}
