import { expect, test } from "vitest";

import { formatDay, formatMoment, formatShortDay } from "./dates";

test("a calendar day is the same day wherever the PC is", () => {
  expect(formatDay("2026-12-12")).toBe("12 Dec 2026");
  expect(formatDay("2026-01-01")).toBe("1 Jan 2026");
  expect(formatShortDay("2026-12-09")).toBe("9 Dec");
});

test("a moment is written in this PC's time, with or without the year", () => {
  const local = new Date(2026, 11, 13, 7, 42).toISOString();
  expect(formatMoment(local)).toBe("13 Dec 2026, 7:42 am");
  expect(formatMoment(local, false)).toBe("13 Dec, 7:42 am");
  expect(formatMoment(new Date(2026, 11, 9, 18, 10).toISOString())).toBe("9 Dec 2026, 6:10 pm");
});

test("September is written Sep, like every other month", () => {
  expect(formatDay("2026-09-02")).toBe("2 Sep 2026");
  expect(formatShortDay("2026-09-30")).toBe("30 Sep");
});
