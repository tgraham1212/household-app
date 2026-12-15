// Requirement 10.16, second scenario: Refresh is unavailable while a refresh runs.

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { formatMoment } from "../format/dates";
import { RefreshLine } from "./RefreshLine";

afterEach(cleanup);

const AT = "2026-12-13T12:42:00Z";

test("says when the data was last refreshed and offers Refresh", () => {
  const onRefresh = vi.fn();
  render(<RefreshLine refreshedAt={AT} onRefresh={onRefresh} />);

  expect(screen.getByRole("status").textContent).toBe(`Refreshed ${formatMoment(AT, false)}`);
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect(onRefresh).toHaveBeenCalledTimes(1);
});

test("switches Refresh off while a refresh runs, and says what is being read", () => {
  render(<RefreshLine refreshedAt={AT} running reading="Lakeshore Bank" toFix={1} />);

  expect(screen.getByRole("status").textContent).toBe("Refreshing Lakeshore Bank");
  expect((screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement).disabled).toBe(true);
  expect(screen.queryByRole("button", { name: /to fix/ })).toBeNull();
});

test("says a later step of the refresh as it is", () => {
  render(<RefreshLine refreshedAt={AT} running step="Reading Zillow's home values" />);

  expect(screen.getByRole("status").textContent).toBe("Reading Zillow's home values");
});

test("marks connections that need attention and leads to them", () => {
  const onFix = vi.fn();
  render(<RefreshLine refreshedAt={null} toFix={2} onFix={onFix} />);

  expect(screen.getByRole("status").textContent).toBe("Never refreshed");
  fireEvent.click(screen.getByRole("button", { name: "2 to fix: connections need attention" }));
  expect(onFix).toHaveBeenCalledTimes(1);
});
