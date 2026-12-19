// Settings, Account kinds (requirements 10.10, 12.42, 12.60 and 12.62): each account's
// kind, and each investment account's type, Retirement or Brokerage, as its
// institution reports it or as the owner has set it; and each fund's kind, one
// kind or a split by share. What the owner sets is kept by later refreshes;
// "As reported" hands the account or fund back to the institution.

import { useState } from "react";

import {
  ACCOUNT_KINDS,
  type Account,
  type AccountKind,
  type Fund,
  type FundChoice,
  type FundKind,
  FUND_KINDS,
  INVESTMENT_TYPES,
  type InvestmentType,
  SPLIT_KINDS,
  type Split,
  type SplitKind,
} from "../api/client";
import { DataTable } from "../components/DataTable";
import { Panel } from "../components/Panel";
import { formatMoneyWhole } from "../format/money";
import parts from "./AccountKindsScreen.module.css";
import styles from "./views.module.css";
import { TYPE_NAMES } from "./investmentParts";
import { accountTitle, KIND_GROUPS } from "./views";

export interface AccountKindsScreenProps {
  accounts: Account[];
  /** The funds held; with none, no Funds panel is shown. */
  funds: Fund[];
  /** Set an account's kind, or null to follow what its institution reports. */
  onSetKind: (accountId: number, kind: AccountKind | null) => void;
  /** Set an investment account's type, or null to follow what its institution reports. */
  onSetType: (accountId: number, type: InvestmentType | null) => void;
  /** Set a fund's kind or split; { kind: null } follows what its institution reports. */
  onSetFundKind: (securityId: number, choice: FundChoice) => void;
}

const AS_REPORTED = "";
const SPLIT = "split";
const SPLIT_NAMES: Record<SplitKind, string> = {
  us_stocks: "US stocks",
  international_stocks: "International stocks",
  bonds: "Bonds",
  cash: "Cash",
};
const FUND_KIND_NAMES: Record<FundKind, string> = { ...SPLIT_NAMES, other: "Other" };

type Typed = Record<SplitKind, string>;

/** The shares as typed, when each is a whole number from 0 to 100 and they add up to 100. */
function validSplit(typed: Typed): Split | null {
  const split = {} as Split;
  let total = 0;
  for (const kind of SPLIT_KINDS) {
    const text = typed[kind].trim();
    if (!/^\d{1,3}$/.test(text)) return null;
    split[kind] = Number(text);
    if (split[kind] > 100) return null;
    total += split[kind];
  }
  return total === 100 ? split : null;
}

function FundKindCell({ fund, onSet }: { fund: Fund; onSet: (choice: FundChoice) => void }) {
  const [splitting, setSplitting] = useState(fund.split !== null);
  const [typed, setTyped] = useState<Typed>(() => {
    const start = {} as Typed;
    for (const kind of SPLIT_KINDS) start[kind] = String(fund.split?.[kind] ?? 0);
    return start;
  });
  const label = fund.symbol ?? fund.name;

  return (
    <>
      <select
        aria-label={`Kind of ${label}`}
        className={styles.select}
        value={splitting ? SPLIT : (fund.kind ?? AS_REPORTED)}
        onChange={(event) => {
          const chosen = event.target.value;
          if (chosen === SPLIT) {
            setSplitting(true);
            return;
          }
          setSplitting(false);
          onSet({ kind: chosen === AS_REPORTED ? null : (chosen as FundKind) });
        }}
      >
        <option value={AS_REPORTED}>As reported: Funds</option>
        {FUND_KINDS.map((kind) => (
          <option key={kind} value={kind}>
            {FUND_KIND_NAMES[kind]}
          </option>
        ))}
        <option value={SPLIT}>Split by share</option>
      </select>
      {splitting && (
        <div className={parts.split}>
          {SPLIT_KINDS.map((kind) => (
            <span key={kind} className={parts.share}>
              <label htmlFor={`split-${fund.security_id}-${kind}`}>{SPLIT_NAMES[kind]}</label>
              <input
                id={`split-${fund.security_id}-${kind}`}
                className={parts.box}
                type="text"
                inputMode="numeric"
                value={typed[kind]}
                onChange={(event) => {
                  const next = { ...typed, [kind]: event.target.value };
                  setTyped(next);
                  const split = validSplit(next);
                  if (split) onSet({ split });
                }}
              />
              <span aria-hidden="true">%</span>
            </span>
          ))}
          <span className={parts.rule} data-adds-up={validSplit(typed) !== null}>
            Shares add up to 100%
          </span>
        </div>
      )}
    </>
  );
}

export function AccountKindsScreen({ accounts, funds, onSetKind, onSetType, onSetFundKind }: AccountKindsScreenProps) {
  return (
    <>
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
      {funds.length > 0 && (
        <Panel title="Funds" note={`${funds.length} ${funds.length === 1 ? "fund" : "funds"}`}>
          <DataTable
            caption="Funds"
            rows={funds}
            rowKey={(fund) => String(fund.security_id)}
            columns={[
              { id: "symbol", header: "Symbol", rowHeader: true, cell: (fund) => fund.symbol ?? "" },
              { id: "name", header: "Name", cell: (fund) => fund.name },
              { id: "accounts", header: "Accounts", cell: (fund) => fund.accounts.join(", ") },
              {
                id: "value",
                header: "Value",
                align: "right",
                cell: (fund) => (fund.value ? formatMoneyWhole(fund.value.minor, fund.value.currency) : ""),
              },
              { id: "reported", header: "Institution calls it", cell: (fund) => fund.reported ?? "" },
              {
                id: "kind",
                header: "Kind",
                cell: (fund) => <FundKindCell fund={fund} onSet={(choice) => onSetFundKind(fund.security_id, choice)} />,
              },
            ]}
          />
        </Panel>
      )}
    </>
  );
}
