// Parts the Holdings, Performance and Trades views share: signed amounts and
// percentages, whole dollars, time held, account names and the account filter.
// A gain or loss always carries its sign, so it is never told by colour alone
// (requirement 7.8).

import type { AccountChoice, Amount, InvestmentAccount, Term } from "../api/client";
import { WordChoice } from "../components/WordChoice";
import { formatMoney, formatWholeUnits, MINUS } from "../format/money";
import styles from "./investments.module.css";

type Direction = "gain" | "loss" | "none";

const direction = (value: number): Direction => (value > 0 ? "gain" : value < 0 ? "loss" : "none");
const sign = (value: number) => (value > 0 ? "+" : value < 0 ? MINUS : "");

/** Whole dollars, signed or not: 26214000 is "$262,140", or "+$262,140". */
export function dollars(minor: number, signed = false): string {
  const text = formatWholeUnits(Math.abs(minor), "USD");
  return `${signed ? sign(Math.round(minor / 100)) : minor < 0 ? MINUS : ""}$${text}`;
}

/** Thousands of dollars, for the tightest figures: 26214000 is "$262k"; under $500 is in dollars. */
export function thousands(minor: number): string {
  if (Math.abs(minor) < 50000) return dollars(minor);
  // Cents divided by 1,000 are tens of dollars; written as whole units of them, they read in thousands.
  return `${minor < 0 ? MINUS : ""}$${formatWholeUnits(Math.round(Math.abs(minor) / 1000), "USD")}k`;
}

/** A percentage to 0.1 with its sign: 39.2 is "+39.2%". */
export function percentText(value: number, signed = true): string {
  return `${signed ? sign(value) : value < 0 ? MINUS : ""}${Math.abs(value).toFixed(1)}%`;
}

/** Points against the S&P 500: -3.6 is "−3.6 pts". */
export function pointsText(value: number): string {
  return `${sign(value)}${Math.abs(value).toFixed(1)} pts`;
}

/** A gain or loss in whole dollars, coloured and signed. */
export function SignedMoney({ amount, exact = false }: { amount: Amount | null; exact?: boolean }) {
  if (!amount) return <span className={styles.quiet}>not known</span>;
  const text = exact
    ? `${sign(amount.minor)}${formatMoney(Math.abs(amount.minor), amount.currency)}`
    : dollars(amount.minor, true);
  return (
    <span className={styles.signed} data-direction={direction(amount.minor)} title={formatMoney(amount.minor, amount.currency)}>
      {text}
    </span>
  );
}

/** A percentage, coloured and signed. */
export function SignedPercent({ value, unit = "%" }: { value: number | null; unit?: "%" | "pts" }) {
  if (value === null) return <span className={styles.quiet}>not known</span>;
  return (
    <span className={styles.signed} data-direction={direction(value)}>
      {unit === "%" ? percentText(value) : pointsText(value)}
    </span>
  );
}

/** How long a trade was held: under a year in months ("6 mo"), else in years ("1.3 yr"). */
export function heldFor(days: number): string {
  if (days < 365) return `${Math.max(1, Math.round(days / 30.44))} mo`;
  return `${(days / 365.25).toFixed(1)} yr`;
}

/** A term as it is written in a table. */
export function termWords(term: Term | "unknown"): string {
  return term === "unknown" ? "not known" : term;
}

/** An account's name with the last digits of its number, the digits quiet. */
export function AccountName({ account }: { account: Pick<InvestmentAccount, "name" | "mask"> }) {
  return (
    <>
      {account.name}
      {account.mask && <span className={styles.quiet}> …{account.mask}</span>}
    </>
  );
}

export const TYPE_NAMES = { retirement: "Retirement", brokerage: "Brokerage" } as const;

const ACCOUNT_OPTIONS = [
  { id: "all", word: "All", name: "All accounts" },
  { id: "retirement", word: "Retirement", name: "Retirement accounts" },
  { id: "brokerage", word: "Brokerage", name: "Brokerage accounts" },
] as const;

/** All, Retirement or Brokerage, for the views row. */
export function AccountTypeChoice({ value, onChange }: { value: AccountChoice; onChange: (choice: AccountChoice) => void }) {
  return <WordChoice label="Accounts" options={ACCOUNT_OPTIONS} value={value} onChange={onChange} />;
}
