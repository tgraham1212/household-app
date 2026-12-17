// The Register's chosen transaction, beside the list (requirement 11.22): its
// amount and date, its category to change once or every time for its vendor,
// then what the bank said about it. Nothing is saved until Save is chosen.

import { useEffect, useState } from "react";

import type { CategoryGroup, Transaction } from "../api/client";
import { Button } from "../components/Button";
import { CategorySelect, type CategoryChoice } from "../components/CategorySelect";
import { Checkbox } from "../components/Checkbox";
import { Panel } from "../components/Panel";
import { formatDay } from "../format/dates";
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
