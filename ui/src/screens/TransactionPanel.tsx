// The Register's chosen transaction, beside the list (requirement 11.22): its
// amount and date, its category to change once or every time for its vendor,
// then what the bank said about it. Nothing is saved until Save is chosen.

import { useEffect, useState } from "react";

import type { CategoryGroup, Transaction, VendorHistory } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { ColumnsAgainstUsual } from "../charts/ColumnsAgainstUsual";
import { Button } from "../components/Button";
import { CategorySelect, type CategoryChoice } from "../components/CategorySelect";
import { Checkbox } from "../components/Checkbox";
import { DataTable } from "../components/DataTable";
import { FigureRow } from "../components/FigureRow";
import { Money } from "../components/Money";
import { Panel } from "../components/Panel";
import { formatDay } from "../format/dates";
import { moneyFormats, monthShort } from "./cashFlowParts";
import styles from "./TransactionPanel.module.css";
import { AmountOrNot, bankLabelWords, NotGiven, RHYTHM_WORDS } from "./views";

export interface TransactionPanelProps {
  transaction: Transaction;
  /** The owner's groups and categories, in order. */
  groups: readonly CategoryGroup[];
  /** The name of the transaction's account. */
  account: string | null;
  /** How many other transactions an "every time" rule for this vendor would change. */
  onReach: (transactionId: number, categoryId: number) => Promise<number>;
  /** Save the category: null leaves it to sort; every time makes a rule for the vendor. */
  onSave: (transactionId: number, categoryId: number | null, everyTime: boolean) => void;
  /** Called when Cancel is chosen, after the panel has put back what was there. */
  onCancel?: () => void;
}

/** Where a category came from, in words. A transaction still to sort has no source. */
const CATEGORY_FROM_WORDS: Record<Exclude<Transaction["category_from"], "none">, string> = {
  you: "You",
  rule: "Your rule for this vendor",
  bank: "The bank's label",
  usual: "Vendor's usual",
};

/** How many other transactions an "every time" rule would change, in words. */
function others(count: number): string {
  if (count === 0) return "No other transactions change";
  return count === 1 ? "1 other transaction changes too" : `${count.toLocaleString("en-US")} other transactions change too`;
}

export function TransactionPanel({ transaction, groups, account, onReach, onSave, onCancel }: TransactionPanelProps) {
  const current = transaction.category?.id ?? null;
  const [chosen, setChosen] = useState<number | null>(current);
  const [everyTime, setEveryTime] = useState(false);
  const [reach, setReach] = useState<number | null>(null);

  // Another transaction, or a fresh answer for this one, starts again from what it holds.
  useEffect(() => {
    setChosen(current);
    setEveryTime(false);
  }, [transaction.id, current]);

  // Ticked, the panel asks how far the rule would reach before Save is chosen.
  useEffect(() => {
    setReach(null);
    if (!everyTime || chosen === null) return;
    let open = true;
    onReach(transaction.id, chosen).then(
      (count) => open && setReach(count),
      () => {},
    );
    return () => {
      open = false;
    };
  }, [everyTime, chosen, transaction.id, onReach]);

  const value: CategoryChoice = chosen === null ? null : { kind: "category", id: chosen };
  const changed = chosen !== current || everyTime;
  const amount = transaction.amount;

  return (
    <Panel title={transaction.vendor}>
      <div className={styles.facts}>
        <div className={styles.fact}>
          <span className={styles.label}>Amount</span>
          <span className={styles.big}>
            <AmountOrNot amount={amount} />
          </span>
        </div>
        <div className={styles.fact}>
          <span className={styles.label}>Date</span>
          <span>{formatDay(transaction.posted_on)}</span>
        </div>
      </div>

      <div className={styles.choose}>
        <CategorySelect
          label="Category"
          groups={groups}
          value={value}
          onChange={(choice) => {
            setChosen(choice === null ? null : choice.id);
            if (choice === null) setEveryTime(false);
          }}
          compact
        />
        <Checkbox
          label={`Every time for ${transaction.vendor}`}
          checked={everyTime}
          disabled={chosen === null}
          onChange={setEveryTime}
        />
        {everyTime && reach !== null && <p className={styles.reach}>{others(reach)}</p>}
      </div>

      <dl className={styles.details}>
        <dt>Account</dt>
        <dd>{account ?? <NotGiven />}</dd>
        {transaction.category_from !== "none" && (
          <>
            <dt>Category from</dt>
            <dd>{CATEGORY_FROM_WORDS[transaction.category_from]}</dd>
          </>
        )}
        <dt>Bank said</dt>
        <dd>{transaction.bank_label ? bankLabelWords(transaction.bank_label) : <NotGiven />}</dd>
        <dt>Description</dt>
        <dd>{transaction.description}</dd>
        <dt>Repeats</dt>
        <dd>{transaction.repeats ? RHYTHM_WORDS[transaction.repeats] : "No, one-time"}</dd>
      </dl>

      <div className={styles.buttons}>
        <Button kind="main" compact disabled={!changed} onClick={() => onSave(transaction.id, chosen, everyTime)}>
          Save
        </Button>
        <Button
          compact
          disabled={!changed}
          onClick={() => {
            setChosen(current);
            setEveryTime(false);
            onCancel?.();
          }}
        >
          Cancel
        </Button>
      </div>
    </Panel>
  );
}

export interface VendorPanelProps {
  /** The chosen transaction: its vendor's history is asked for when it changes. */
  transactionId: number;
  /** The chosen transaction's category, named under the 12 months' total. */
  category: string | null;
  onVendor: (transactionId: number) => Promise<VendorHistory>;
  /** Called with the vendor's key to list only its transactions. */
  onShowVendor: (vendor: { key: string; direction: "in" | "out" }) => void;
}

/** "1 time", "76 times". */
function times(count: number): string {
  return count === 1 ? "1 time" : `${count.toLocaleString("en-US")} times`;
}

/**
 * The chosen transaction's vendor, under its panel (requirement 11.35): how often it
 * has been seen, the usual amount, the last 12 months, and the latest other times.
 */
export function VendorPanel({ transactionId, category, onVendor, onShowVendor }: VendorPanelProps) {
  const [found, setFound] = useState<VendorHistory | null>(null);

  useEffect(() => {
    let open = true;
    setFound(null);
    Promise.resolve(onVendor(transactionId)).then(
      (answer) => open && answer && setFound(answer),
      () => {},
    );
    return () => {
      open = false;
    };
  }, [transactionId, onVendor]);

  if (found === null) return null;
  const { usual, total, latest } = found;
  const currency = total.currency;
  return (
    <Panel title={found.vendor} note="last 12 months">
      <FigureRow
        noWrap
        figures={[
          {
            label: "Seen",
            value: times(found.count),
            note: found.first_on && `since ${monthShort(found.first_on)} ${found.first_on.slice(0, 4)}`,
          },
          {
            label: "Usual visit",
            value: <Money minor={usual.minor} currency={usual.currency} />,
            note: found.rhythm && `about ${RHYTHM_WORDS[found.rhythm]}`,
          },
          { label: "12 months", value: <Money minor={total.minor} currency={currency} whole />, note: category },
        ]}
      />
      <div className={styles.bars}>
        <ChartBox height={170} fallbackWidth={420} grow="window">
          {(size) => (
            <ColumnsAgainstUsual
              title={`${found.vendor}, month by month`}
              labels={found.months.map((month) => monthShort(month.month))}
              values={found.months.map((month) => month.total.minor)}
              usual={null}
              {...size}
              {...moneyFormats(currency)}
            />
          )}
        </ChartBox>
      </div>
      <h3 className={styles.others}>Other times</h3>
      {latest.length === 0 ? (
        <p className={styles.quiet}>No other visits.</p>
      ) : (
        <>
          <DataTable
            caption={`Other times at ${found.vendor}`}
            rows={latest}
            rowKey={(row) => String(row.id)}
            columns={[
              { id: "date", header: "Date", cell: (row) => formatDay(row.posted_on) },
              { id: "account", header: "Account", cell: (row) => row.account ?? <NotGiven /> },
              { id: "amount", header: "Amount", align: "right", cell: (row) => <AmountOrNot amount={row.amount} /> },
            ]}
          />
          <Button kind="link" onClick={() => onShowVendor({ key: found.key, direction: found.direction })}>
            Show all {found.count.toLocaleString("en-US")} in the list
          </Button>
        </>
      )}
    </Panel>
  );
}
