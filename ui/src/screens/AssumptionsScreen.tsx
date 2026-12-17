// Settings, Assumptions: the tax rates the estimated tax on trades uses (requirement
// 12.41), and the projections' assumptions (requirement 14.19). A value outside its
// range or with more than 2 decimal places is refused here, before it is sent.

import { type FormEvent, useEffect, useState } from "react";

import { type AssumptionValues, type Assumptions, type NewTaxRates, Refusal, type TaxRates } from "../api/client";
import { Button } from "../components/Button";
import { Notice } from "../components/Notice";
import { Panel } from "../components/Panel";
import { SelectField } from "../components/SelectField";
import { TextField } from "../components/TextField";
import styles from "./AssumptionsScreen.module.css";

export interface AssumptionsScreenProps {
  rates: TaxRates;
  /** The projections' assumptions (requirement 14.19). */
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

type PercentKey = "return_low" | "return_expected" | "return_high" | "raise" | "inflation";

/** The projections' percents: how each is named, and the range it must be within. */
const PERCENTS: { key: PercentKey; label: string; low: number; high: number }[] = [
  { key: "return_low", label: "Low, % a year", low: -20, high: 30 },
  { key: "return_expected", label: "Expected, % a year", low: -20, high: 30 },
  { key: "return_high", label: "High, % a year", low: -20, high: 30 },
  { key: "raise", label: "Income raises, % a year", low: -10, high: 20 },
  { key: "inflation", label: "Inflation, % a year", low: 0, high: 20 },
];

const LEFT_OVER = { cash: "Stays in cash", investments: "Goes to investments" } as const;
const LEFT_OVER_WORDS = Object.values(LEFT_OVER) as string[];
const leftOverFrom = (words: string): AssumptionValues["left_over"] =>
  words === LEFT_OVER.investments ? "investments" : "cash";

const percentRule = (low: number, high: number) => `Must be from ${low} to ${high}, to 2 decimal places.`;

/** A percent as typed is kept when it is within its range, with at most 2 decimals. */
export function percentIsGood(text: string, low: number, high: number): boolean {
  const trimmed = text.trim();
  if (!/^-?\d{1,2}(\.\d{1,2})?$/.test(trimmed)) return false;
  const value = Number(trimmed);
  return value >= low && value <= high;
}

const percentsOf = (values: AssumptionValues): Record<PercentKey, string> => ({
  return_low: values.return_low,
  return_expected: values.return_expected,
  return_high: values.return_high,
  raise: values.raise,
  inflation: values.inflation,
});

export function AssumptionsScreen({ rates, assumptions, onSave, onSaveAssumptions, onDefaults }: AssumptionsScreenProps) {
  const kept: NewTaxRates = { income: rates.income, long_term: rates.long_term, state: rates.state };
  const [typed, setTyped] = useState<NewTaxRates>(kept);
  const [typedPercents, setTypedPercents] = useState<Record<PercentKey, string> | null>(
    assumptions ? percentsOf(assumptions) : null,
  );
  const [leftOver, setLeftOver] = useState<AssumptionValues["left_over"]>(assumptions?.left_over ?? "cash");
  const [checked, setChecked] = useState(false);
  const [busy, setBusy] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);

  // New rates from the engine replace what was typed.
  useEffect(() => {
    setTyped({ income: rates.income, long_term: rates.long_term, state: rates.state });
    setChecked(false);
  }, [rates.income, rates.long_term, rates.state]);

  // So do new assumptions.
  useEffect(() => {
    if (!assumptions) return;
    setTypedPercents(percentsOf(assumptions));
    setLeftOver(assumptions.left_over);
    setChecked(false);
  }, [assumptions]);

  const percents = assumptions && typedPercents ? typedPercents : null;
  const ratesChanged = FIELDS.some(({ key }) => !sameRate(typed[key], kept[key]) || !rateIsGood(typed[key]));
  const assumptionsChanged =
    assumptions !== undefined &&
    percents !== null &&
    (leftOver !== assumptions.left_over ||
      PERCENTS.some(({ key, low, high }) => !sameRate(percents[key], assumptions[key]) || !percentIsGood(percents[key], low, high)));
  const atDefaults =
    FIELDS.every(({ key }) => sameRate(kept[key], rates.defaults[key])) &&
    (assumptions === undefined ||
      (PERCENTS.every(({ key }) => sameRate(assumptions[key], assumptions.defaults[key])) &&
        assumptions.left_over === assumptions.defaults.left_over));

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
    if (percents && !PERCENTS.every(({ key, low, high }) => percentIsGood(percents[key], low, high))) return;
    send(async () => {
      if (ratesChanged) {
        await onSave({ income: typed.income.trim(), long_term: typed.long_term.trim(), state: typed.state.trim() });
      }
      if (assumptionsChanged && percents && onSaveAssumptions) {
        await onSaveAssumptions({
          return_low: percents.return_low.trim(),
          return_expected: percents.return_expected.trim(),
          return_high: percents.return_high.trim(),
          raise: percents.raise.trim(),
          inflation: percents.inflation.trim(),
          left_over: leftOver,
        });
      }
    });
  };

  const percentField = (key: PercentKey) => {
    const { label, low, high } = PERCENTS.find((one) => one.key === key)!;
    const wrong = checked && percents !== null && !percentIsGood(percents[key], low, high);
    return (
      <TextField
        key={key}
        label={label}
        value={percents?.[key] ?? ""}
        onChange={(value) => setTypedPercents((now) => (now ? { ...now, [key]: value } : now))}
        wrong={wrong}
        hint={wrong ? percentRule(low, high) : undefined}
      />
    );
  };

  return (
    <form className={styles.form} onSubmit={save} noValidate>
      {refused && <Notice message={refused} />}
      {percents && (
        <>
          <Panel title="Market return" note="a year, before tax">
            <div className={styles.fields}>
              {percentField("return_low")}
              {percentField("return_expected")}
              {percentField("return_high")}
            </div>
          </Panel>
          <Panel title="Income and savings">
            <div className={styles.fields}>
              {percentField("raise")}
              {percentField("inflation")}
              <SelectField
                label="Money left over"
                options={LEFT_OVER_WORDS}
                value={LEFT_OVER[leftOver]}
                onChange={(words) => setLeftOver(leftOverFrom(words))}
              />
            </div>
          </Panel>
        </>
      )}
      <Panel title="Tax rates" note="for the estimated tax on trades">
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
      </Panel>
      <div className={styles.actions}>
        <Button type="submit" disabled={busy || !(ratesChanged || assumptionsChanged)}>
          Save
        </Button>
        <Button kind="plain" disabled={busy || atDefaults} onClick={() => send(onDefaults)}>
          Put back the defaults
        </Button>
      </div>
    </form>
  );
}
