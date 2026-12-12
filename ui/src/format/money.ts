// Turning an amount into text on the screen (requirements 4.4 and 4.5).
//
// The engine sends every amount as a whole number of minor units (cents for
// US dollars) with a currency code. The text is built from that whole number
// with whole-number arithmetic only, so no rounding error can creep back in.
// See docs/calculations.md, Calc 1 (full amounts) and Calc 2 (whole units).

// Digits after the decimal point, for currencies that do not use 2.
// These two lists mirror the engine's (engine/household/money.py); a test
// fails if they drift apart.
const MINOR_DIGITS: Readonly<Record<string, number>> = { JPY: 0, KRW: 0, BHD: 3, KWD: 3 };
const SYMBOLS: Readonly<Record<string, string>> = {
  USD: "$",
  EUR: "€",
  GBP: "£",
  JPY: "¥",
  CAD: "CA$",
};

// A true minus sign, which is as wide as a plus sign and a digit.
export const MINUS = "−";

export function minorDigits(currency: string): number {
  return MINOR_DIGITS[currency] ?? 2;
}

function assertWhole(minor: number): void {
  if (!Number.isSafeInteger(minor)) {
    throw new RangeError(
      `An amount must be a whole number of minor units, got ${minor}. ` +
        "The engine sends whole numbers; do not divide or multiply them on the screen.",
    );
  }
}

// 1234567 -> "1,234,567"
function group(whole: number): string {
  return String(whole).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

// Splits a non-negative whole number of minor units into whole units and the
// remainder. The remainder is taken first because it is exact; dividing first
// can be off by one for very large amounts.
function split(magnitude: number, scale: number): [whole: number, fraction: number] {
  const fraction = magnitude % scale;
  return [(magnitude - fraction) / scale, fraction];
}

// The full amount: 123456 minor units of USD -> "$1,234.56".
export function formatMoney(minor: number, currency: string): string {
  assertWhole(minor);
  const digits = minorDigits(currency);
  const [whole, fraction] = split(Math.abs(minor), 10 ** digits);
  let number = group(whole);
  if (digits > 0) number += `.${String(fraction).padStart(digits, "0")}`;
  const sign = minor < 0 ? MINUS : "";
  const symbol = SYMBOLS[currency];
  return symbol ? `${sign}${symbol}${number}` : `${sign}${number} ${currency}`;
}

// The amount in whole currency units, for dense tables: 123456 minor units of
// USD -> "1,235". Rounds to the nearest unit, halves away from zero (Calc 2).
export function formatWholeUnits(minor: number, currency: string): string {
  assertWhole(minor);
  const scale = 10 ** minorDigits(currency);
  const [whole, fraction] = split(Math.abs(minor), scale);
  const rounded = fraction * 2 >= scale ? whole + 1 : whole;
  const sign = minor < 0 && rounded > 0 ? MINUS : "";
  return `${sign}${group(rounded)}`;
}
