// Requirement 13.7: Settings › Status shows the RentCast count.

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import type { Status } from "../api/client";
import { StatusScreen } from "./StatusScreen";

afterEach(cleanup);

const STATUS: Status = {
  app: "household",
  version: "0.1.0",
  profile: "demo",
  locked: null,
  recovery_key_waiting: false,
  backup: { newest: "2026-12-15T09:00:00Z", missed: null },
  rentcast: { this_month: 3, free: 50, stop_at: 10 },
};

test("shows the RentCast count", () => {
  // Three requests this month, beside RentCast's 50 free and the app's stop at 10.
  render(<StatusScreen status={STATUS} />);
  const term = screen.getByText("RentCast this month");
  expect(`${term.textContent}: ${term.nextElementSibling?.textContent}`).toBe(
    "RentCast this month: 3 of 50, the app stops at 10",
  );
});
