// Requirement 10.16: the connections view shows each connection's state.

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Connections } from "../api/client";
import { connections, connectionsReopened, connectionsWaiting, refreshResult } from "../fixtures/sample";
import { formatMoment } from "../format/dates";
import { ConnectionsScreen, type ConnectionsScreenProps } from "./ConnectionsScreen";

afterEach(cleanup);

function show(state: Connections, props: Partial<ConnectionsScreenProps> = {}) {
  const handlers = { onTakeOver: vi.fn(), onConnect: vi.fn(), onRenew: vi.fn() };
  const view = render(<ConnectionsScreen state={state} {...handlers} {...props} />);
  return { ...handlers, ...view };
}

const TODAY = new Date().toISOString();
const EARLIER = "2026-12-09T23:10:00Z";

test("shows each connection with its last refresh and what needs attention", () => {
  // One refreshed today, one refused at the last refresh.
  const state: Connections = {
    ...connections,
    connections: [
      { ...connections.connections[1], refreshed_at: TODAY, attention: [] },
      { ...connections.connections[3], refreshed_at: EARLIER, attention: ["Refused at the last refresh (ITEM_LOCKED)"] },
    ],
  };
  const { rerender, onRenew, onTakeOver, onConnect } = show(state);

  const healthy = screen.getByText("Lakeshore Bank").closest("tr") as HTMLElement;
  expect(healthy.textContent).toContain(formatMoment(TODAY));
  expect(healthy.textContent).toContain("Nothing");
  const failing = screen.getByText("Summit Card Services").closest("tr") as HTMLElement;
  expect(failing.textContent).toContain(formatMoment(EARLIER));
  expect(failing.textContent).toContain("Refused at the last refresh (ITEM_LOCKED)");
  fireEvent.click(screen.getByRole("button", { name: "Renew" }));
  expect(onRenew).toHaveBeenCalledWith(4);

  // While a refresh runs the view says what is being read; when it ends, what was and was not updated.
  rerender(
    <ConnectionsScreen state={{ ...state, refresh: { state: "running", institution: "Lakeshore Bank" } }} onTakeOver={onTakeOver} onConnect={onConnect} onRenew={onRenew} />,
  );
  expect(screen.getByRole("status").textContent).toBe("Refreshing Lakeshore Bank.");
  rerender(
    <ConnectionsScreen state={{ ...state, refresh: { state: "running", institution: null, step: "Reading Zillow's home values" } }} onTakeOver={onTakeOver} onConnect={onConnect} onRenew={onRenew} />,
  );
  expect(screen.getByRole("status").textContent).toBe("Reading Zillow's home values.");
  rerender(
    <ConnectionsScreen state={{ ...state, refresh: { state: "finished", result: refreshResult } }} onTakeOver={onTakeOver} onConnect={onConnect} onRenew={onRenew} />,
  );
  expect(screen.getByText("3 of 4 connections were read.")).toBeTruthy();
  expect(screen.getByText("6 new transactions.")).toBeTruthy();
  expect(screen.getByText("Summit Card Services asks you to sign in again.")).toBeTruthy();
  expect(screen.getByText("Market prices: 11 symbols read, 1 not known to Tiingo (NFSCV).")).toBeTruthy();
  expect(screen.getByText("1 home value was read. Zillow could not be reached.")).toBeTruthy();
});

test("shows the last refresh kept from before the app was closed", () => {
  // Requirement 10.29: the engine answers the result kept in the profile.
  show(connectionsReopened);
  const last = screen.getByRole("region", { name: "Last refresh" });
  expect(last.textContent).toContain(formatMoment("2026-12-15T08:05:00Z"));
  expect(screen.getByRole("status").textContent).toBe("All connections were read.");
  expect(screen.getByText("RentCast refused the key.")).toBeTruthy();
  expect(screen.getByText("2 new transactions.")).toBeTruthy();
});

test("offers to add the logins already on this PC, and reports what was added", () => {
  const { onTakeOver, rerender, onConnect, onRenew } = show(connectionsWaiting);

  expect(screen.getByRole("heading", { name: "4 logins made earlier on this PC" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Add them to this profile" }));
  expect(onTakeOver).toHaveBeenCalledTimes(1);
  expect(screen.getByText("None yet.")).toBeTruthy();

  rerender(
    <ConnectionsScreen
      state={connections}
      takenOver={{ taken: ["Lakeshore Bank"], refused: ["A login was refused: it carries transfer."] }}
      onTakeOver={onTakeOver}
      onConnect={onConnect}
      onRenew={onRenew}
    />,
  );
  expect(screen.getByText("Added: Lakeshore Bank.")).toBeTruthy();
  expect(screen.getByRole("alert").textContent).toContain("A login was refused");
});

test("says at Connect how many logins are left, for good", () => {
  const { onConnect, rerender, onTakeOver, onRenew } = show(connections);

  expect(screen.getByText("Opens your browser. Uses 1 of the 6 logins left, for good.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Connect an institution" }));
  expect(onConnect).toHaveBeenCalledTimes(1);

  rerender(<ConnectionsScreen state={{ ...connections, logins_used: 10 }} onTakeOver={onTakeOver} onConnect={onConnect} onRenew={onRenew} />);
  expect((screen.getByRole("button", { name: "Connect an institution" }) as HTMLButtonElement).disabled).toBe(true);
  expect(screen.getByText("All 10 logins are used.")).toBeTruthy();

  // The demo profile connects to nothing.
  rerender(<ConnectionsScreen state={{ ...connections, can_connect: false }} onTakeOver={onTakeOver} onConnect={onConnect} onRenew={onRenew} />);
  expect(screen.queryByRole("button", { name: "Connect an institution" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Renew" })).toBeNull();
});

test("while Plaid's page is open, connecting and renewing wait for it", () => {
  show({ ...connections, linking: { state: "waiting", what: "connect" } });

  expect(screen.getByText("Waiting for Plaid's page in your browser.")).toBeTruthy();
  expect((screen.getByRole("button", { name: "Connect an institution" }) as HTMLButtonElement).disabled).toBe(true);
});
