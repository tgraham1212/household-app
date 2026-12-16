// Settings, Assumptions (requirement 12.41): the tax rates the estimated tax on
// trades uses. Each is a percentage from 0 to 60 to 2 decimal places; a rate
// outside that is refused here, before it is sent.

import { type FormEvent, useEffect, useState } from "react";

import { type AssumptionValues, type Assumptions, type NewTaxRates, Refusal, type TaxRates } from "../api/client";
import { Button } from "../components/Button";
import { Notice } from "../components/Notice";
import { Panel } from "../components/Panel";
import { TextField } from "../components/TextField";
import styles from "./AssumptionsScreen.module.css";

export interface AssumptionsScreenProps {
  rates: TaxRates;
  /** The projections' assumptions (requirement 14.19); piece A of #15 shows them. */
  assumptions?: Assumptions;
  /** Keep new rates; the promise fails when the engine refuses them. */
  onSave: (rates: NewTaxRates) => Promise<unknown>;
  /** Keep new assumptions; the promise fails when the engine refuses them. */
  onSaveAssumptions?: (values: AssumptionValues) => Promise<unknown>;
  /** Put back 22, 15 and 5, and the assumptions' defaults. */
  onDefaults: () => Promise<unknown>;
}

const FIELDS: { key: keyof NewTaxRates; label: string }[] = [
  { key: "income", label: "Income and short-term gains, %" },
  { key: "long_term", label: "Long-term gains, %" },
  { key: "state", label: "State, %" },
];

const RULE = "Must be from 0 to 60, to 2 decimal places.";

/** A rate as typed is kept when it is a number from 0 to 60 with at most 2 decimals. */
export function rateIsGood(text: string): boolean {
  const trimmed = text.trim();
  return /^\d{1,2}(\.\d{1,2})?$/.test(trimmed) && Number(trimmed) <= 60;
}

const sameRate = (a: string, b: string) => Number(a) === Number(b);

export function AssumptionsScreen({ rates, onSave, onDefaults }: AssumptionsScreenProps) {
  const kept: NewTaxRates = { income: rates.income, long_term: rates.long_term, state: rates.state };
  const [typed, setTyped] = useState<NewTaxRates>(kept);
  const [checked, setChecked] = useState(false);
  const [busy, setBusy] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);

  // New rates from the engine replace what was typed.
  useEffect(() => {
    setTyped({ income: rates.income, long_term: rates.long_term, state: rates.state });
    setChecked(false);
  }, [rates.income, rates.long_term, rates.state]);

  const changed = FIELDS.some(({ key }) => !sameRate(typed[key], kept[key]) || !rateIsGood(typed[key]));
  const atDefaults = FIELDS.every(({ key }) => sameRate(kept[key], rates.defaults[key]));

  const send = (change: () => Promise<unknown>) => {
    setBusy(true);
    setRefused(null);
    change().then(
      () => setBusy(false),
      (error: unknown) => {
        setBusy(false);
        setRefused(error instanceof Refusal ? error.message : "The engine did not answer. Try again.");
      },
    );
  };

  const save = (event: FormEvent) => {
    event.preventDefault();
    setChecked(true);
    if (!FIELDS.every(({ key }) => rateIsGood(typed[key]))) return;
    send(() => onSave({ income: typed.income.trim(), long_term: typed.long_term.trim(), state: typed.state.trim() }));
  };

  return (
    <Panel title="Tax rates" note="for the estimated tax on trades">
      <form className={styles.form} onSubmit={save} noValidate>
        {refused && <Notice message={refused} />}
        <div className={styles.fields}>
          {FIELDS.map(({ key, label }) => {
            const wrong = checked && !rateIsGood(typed[key]);
            return (
              <TextField
                key={key}
                label={label}
                value={typed[key]}
                onChange={(value) => setTyped((now) => ({ ...now, [key]: value }))}
                wrong={wrong}
                hint={wrong ? RULE : undefined}
              />
            );
          })}
        </div>
        <div className={styles.actions}>
          <Button type="submit" disabled={busy || !changed}>
            Save
          </Button>
          <Button kind="plain" disabled={busy || atDefaults} onClick={() => send(onDefaults)}>
            Put back the defaults
          </Button>
        </div>
      </form>
    </Panel>
  );
}
