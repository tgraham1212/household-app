// Requirements 4.4 and 4.5: amounts are written from whole minor units.

import { expect, test } from "vitest";

import { formatDecimal, formatMoney, formatMoneyWhole, formatPrice, formatWholeUnits, minorDigits } from "./money";

test("formats from whole minor units", () => {
  expect(formatMoney(123456, "USD")).toBe("$1,234.56");
  expect(formatMoney(-500, "USD")).toBe("−$5.00"); // a true minus sign
  expect(formatMoney(0, "USD")).toBe("$0.00");
  expect(formatMoney(5, "USD")).toBe("$0.05");
  expect(formatMoney(99999999, "EUR")).toBe("€999,999.99");

  // The largest whole number the screen can hold exactly, and its neighbour.
  expect(formatMoney(9007199254740991, "USD")).toBe("$90,071,992,547,409.91");
  expect(formatMoney(9007199254740899, "USD")).toBe("$90,071,992,547,408.99");
});

test("currencies with other decimal places follow the engine's rules", () => {
  expect(minorDigits("USD")).toBe(2);
  expect(formatMoney(1500, "JPY")).toBe("¥1,500");
  expect(formatMoney(1234567, "KWD")).toBe("1,234.567 KWD");
  expect(formatMoney(-250, "CHF")).toBe("−2.50 CHF");
});

test("a number that is not whole is refused", () => {
  expect(() => formatMoney(12.34, "USD")).toThrow(/whole number of minor units/);
  expect(() => formatWholeUnits(0.5, "USD")).toThrow(/whole number of minor units/);
  expect(() => formatMoney(Number.NaN, "USD")).toThrow(RangeError);
  expect(() => formatMoney(2 ** 53, "USD")).toThrow(RangeError);
});

test("whole-unit form rounds half away from zero", () => {
  expect(formatWholeUnits(123449, "USD")).toBe("1,234");
  expect(formatWholeUnits(123450, "USD")).toBe("1,235");
  expect(formatWholeUnits(123456, "USD")).toBe("1,235");
  expect(formatWholeUnits(-123449, "USD")).toBe("−1,234");
  expect(formatWholeUnits(-123450, "USD")).toBe("−1,235");

  // An amount that rounds to nothing carries no sign.
  expect(formatWholeUnits(-49, "USD")).toBe("0");
  expect(formatWholeUnits(49, "USD")).toBe("0");
  expect(formatWholeUnits(50, "USD")).toBe("1");

  // A currency with no minor units has nothing to round.
  expect(formatWholeUnits(1500, "JPY")).toBe("1,500");
  expect(formatWholeUnits(1499, "KWD")).toBe("1");
  expect(formatWholeUnits(1500, "KWD")).toBe("2");
});

test("decimal text keeps every digit it was given, grouped by thousands", () => {
  expect(formatDecimal("2105.002")).toBe("2,105.002");
  expect(formatDecimal("310")).toBe("310");
  expect(formatDecimal("-4.5", 2)).toBe("−4.50");
  expect(formatPrice("168.42", "USD")).toBe("$168.42");
  expect(formatPrice("1", "USD")).toBe("$1.00");
  expect(formatPrice("10.8612", "USD")).toBe("$10.8612");
  expect(formatPrice("12.5", "CHF")).toBe("12.50 CHF");
});

test("the whole-unit amount keeps its currency", () => {
  // Requirement 7.25: the figure at a line's end, without cents.
  expect(formatMoneyWhole(4485453, "USD")).toBe("$44,855");
  expect(formatMoneyWhole(4485449, "USD")).toBe("$44,854");
  expect(formatMoneyWhole(-123450, "USD")).toBe("−$1,235");
  expect(formatMoneyWhole(-49, "USD")).toBe("$0");
  expect(formatMoneyWhole(-250, "CHF")).toBe("−3 CHF");
  expect(formatMoneyWhole(1500, "JPY")).toBe("¥1,500");
});
