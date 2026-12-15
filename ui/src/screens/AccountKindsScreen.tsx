// Settings, Account kinds (requirements 10.10 and 12.42): each account's kind,
// and each investment account's type, Retirement or Brokerage, as its
// institution reports it or as the owner has set it. What the owner sets is kept
// by later refreshes; "As reported" hands the account back to the institution.

import { ACCOUNT_KINDS, type Account, type AccountKind, INVESTMENT_TYPES, type InvestmentType } from "../api/client";
import { DataTable } from "../components/DataTable";
import { Panel } from "../components/Panel";
import styles from "./views.module.css";
import { TYPE_NAMES } from "./investmentParts";
import { accountTitle, KIND_GROUPS } from "./views";

export interface AccountKindsScreenProps {
  accounts: Account[];
  /** Set an account's kind, or null to follow what its institution reports. */
  onSetKind: (accountId: number, kind: AccountKind | null) => void;
  /** Set an investment account's type, or null to follow what its institution reports. */
  onSetType: (accountId: number, type: InvestmentType | null) => void;
}

const AS_REPORTED = "";

export function AccountKindsScreen({ accounts, onSetKind, onSetType }: AccountKindsScreenProps) {
  return (
    <Panel title="Account kinds" note={`${accounts.length} ${accounts.length === 1 ? "account" : "accounts"}`}>
      {accounts.length === 0 ? (
        <p>No accounts yet.</p>
      ) : (
        <DataTable
          caption="Account kinds"
          rows={accounts}
          rowKey={(account) => String(account.id)}
          columns={[
            { id: "account", header: "Account", rowHeader: true, cell: (account) => accountTitle(account) },
            { id: "institution", header: "Institution", cell: (account) => account.institution ?? "" },
            { id: "reported", header: "Institution calls it", cell: (account) => account.reported ?? "" },
            {
              id: "kind",
              header: "Kind",
              cell: (account) => (
                <select
                  aria-label={`Kind of ${account.name}`}
                  className={styles.select}
                  value={account.kind_set_by_owner ? account.kind : AS_REPORTED}
                  onChange={(event) => {
                    const chosen = event.target.value;
                    onSetKind(account.id, chosen === AS_REPORTED ? null : (chosen as AccountKind));
                  }}
                >
                  <option value={AS_REPORTED}>
                    {account.kind_set_by_owner ? "As reported" : `As reported: ${KIND_GROUPS[account.kind]}`}
                  </option>
                  {ACCOUNT_KINDS.map((kind) => (
                    <option key={kind} value={kind}>
                      {KIND_GROUPS[kind]}
                    </option>
                  ))}
                </select>
              ),
            },
            {
              id: "type",
              header: "Type",
              cell: (account) => {
                const reported = account.investment_type;
                if (reported === null) return null;
                return (
                  <select
                    aria-label={`Type of ${account.name}`}
                    className={styles.select}
                    value={account.investment_type_set_by_owner ? reported : AS_REPORTED}
                    onChange={(event) => {
                      const chosen = event.target.value;
                      onSetType(account.id, chosen === AS_REPORTED ? null : (chosen as InvestmentType));
                    }}
                  >
                    <option value={AS_REPORTED}>
                      {account.investment_type_set_by_owner ? "As reported" : `As reported: ${TYPE_NAMES[reported]}`}
                    </option>
                    {INVESTMENT_TYPES.map((type) => (
                      <option key={type} value={type}>
                        {TYPE_NAMES[type]}
                      </option>
                    ))}
                  </select>
                );
              },
            },
            {
              id: "by",
              header: "",
              cell: (account) =>
                account.kind_set_by_owner || account.investment_type_set_by_owner ? (
                  <span className={styles.quiet}>set by you</span>
                ) : null,
            },
          ]}
        />
      )}
    </Panel>
  );
}
