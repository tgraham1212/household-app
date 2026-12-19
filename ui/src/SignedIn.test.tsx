// The mouse's back and forward buttons move between the screens shown, as in a
// browser (issue 16). The engine is replaced by a stand-in data client.

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import * as client from "./api/client";
import type { Status } from "./api/client";
import {
  accounts,
  funds,
  byGroup,
  calendarMonth,
  categoryChoices,
  connections,
  holdingsView,
  income,
  overviewMtd,
  recurring,
  tradesSample,
  transactionPage,
  yearGrid,
} from "./fixtures/sample";
import { SignedIn } from "./SignedIn";

vi.mock("./api/client", async (original) => ({
  ...(await original<typeof client>()),
  listAccounts: vi.fn(),
  listFunds: vi.fn(),
  setFundKind: vi.fn(),
  listConnections: vi.fn(),
  listTransactions: vi.fn(),
  getOverview: vi.fn(),
  getIncome: vi.fn(),
  getRecurring: vi.fn(),
  getCategories: vi.fn(),
  getYearGrid: vi.fn(),
  getCalendar: vi.fn(),
  getByCategory: vi.fn(),
  getInvestmentHoldings: vi.fn(),
  getTrades: vi.fn(),
  setTransactionCategory: vi.fn(),
  ruleReach: vi.fn(),
}));

const engine = vi.mocked(client);

const OPEN: Status = {
  app: "Household",
  version: "0.1.0",
  profile: "home",
  locked: null,
  recovery_key_waiting: false,
  backup: null,
  rentcast: { this_month: 0, free: 50, stop_at: 10 },
};

beforeEach(() => {
  engine.listAccounts.mockResolvedValue(accounts);
  engine.listFunds.mockResolvedValue(funds);
  engine.setFundKind.mockResolvedValue(undefined);
  engine.listConnections.mockResolvedValue(connections);
  engine.listTransactions.mockResolvedValue(transactionPage);
  engine.getOverview.mockResolvedValue(overviewMtd);
  engine.getIncome.mockResolvedValue(income);
  engine.getRecurring.mockResolvedValue(recurring);
  engine.getCategories.mockResolvedValue(categoryChoices);
  engine.getYearGrid.mockResolvedValue(yearGrid);
  engine.getCalendar.mockResolvedValue(calendarMonth);
  engine.getByCategory.mockResolvedValue(byGroup);
  engine.getInvestmentHoldings.mockResolvedValue(holdingsView);
  engine.getTrades.mockResolvedValue(tradesSample);
  engine.setTransactionCategory.mockResolvedValue(undefined);
  engine.ruleReach.mockResolvedValue(0);
});

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

const BACK = 3;
const FORWARD = 4;

/** Press and let go of one of the mouse's side buttons. */
function press(button: number) {
  fireEvent.mouseUp(window, { button });
}

/** The tab and the view that are marked as shown. */
function shown(): string {
  const tab = within(screen.getByRole("navigation", { name: "Sections" })).queryByRole("link", { current: "page" });
  // A tab with one view (the Overview) shows no row of views.
  const views = screen.queryByRole("navigation", { name: "Views" });
  const view = views ? within(views).getByRole("link", { current: "page" }).textContent : tab?.textContent;
  return `${tab?.textContent ?? "Settings"} / ${view}`;
}

async function openApp() {
  render(<SignedIn status={OPEN} onLock={() => {}} />);
  await screen.findByRole("navigation", { name: "Sections" });
}

function visitTab(name: string) {
  fireEvent.click(within(screen.getByRole("navigation", { name: "Sections" })).getByRole("link", { name }));
}

test("back returns to the screen shown before, and forward goes to the one left", async () => {
  await openApp();
  visitTab("Cash flow");
  visitTab("Investments");
  expect(shown()).toBe("Investments / Holdings");

  press(BACK);
  expect(shown()).toBe("Cash flow / Year grid");
  press(BACK);
  expect(shown()).toBe("Overview / Overview");
  press(FORWARD);
  expect(shown()).toBe("Cash flow / Year grid");
  press(FORWARD);
  expect(shown()).toBe("Investments / Holdings");
});

test("back and forward also work across Settings and between its views", async () => {
  await openApp();
  fireEvent.click(screen.getByRole("button", { name: "Settings" }));
  fireEvent.click(within(screen.getByRole("navigation", { name: "Views" })).getByRole("link", { name: "Status" }));
  expect(shown()).toBe("Settings / Status");

  press(BACK);
  expect(shown()).toBe("Settings / Connections");
  press(BACK);
  expect(shown()).toBe("Overview / Overview");
  press(FORWARD);
  press(FORWARD);
  expect(shown()).toBe("Settings / Status");
});

test("back at the start and forward at the end do nothing", async () => {
  await openApp();
  press(BACK);
  expect(shown()).toBe("Overview / Overview");
  press(FORWARD);
  expect(shown()).toBe("Overview / Overview");

  visitTab("Assets");
  press(FORWARD);
  expect(shown()).toBe("Assets / Accounts");
});

test("going somewhere new after back drops the screens that lay ahead", async () => {
  await openApp();
  visitTab("Cash flow");
  visitTab("Investments");
  press(BACK);
  visitTab("Assets");
  expect(shown()).toBe("Assets / Accounts");

  press(FORWARD);
  expect(shown()).toBe("Assets / Accounts");
  press(BACK);
  expect(shown()).toBe("Cash flow / Year grid");
});

test("choosing the screen already shown adds nothing to go back to", async () => {
  await openApp();
  visitTab("Cash flow");
  visitTab("Cash flow");
  press(BACK);
  expect(shown()).toBe("Overview / Overview");
});

test("going back clears the last problem, as a tab does", async () => {
  engine.getYearGrid.mockRejectedValue(new Error("no answer"));
  await openApp();
  visitTab("Cash flow");
  expect((await screen.findByRole("alert")).textContent).toContain("The engine did not answer.");

  press(BACK);
  expect(shown()).toBe("Overview / Overview");
  expect(screen.queryByRole("alert")).toBeNull();
});

test("the other mouse buttons do nothing", async () => {
  await openApp();
  visitTab("Cash flow");
  press(0);
  press(1);
  press(2);
  expect(shown()).toBe("Cash flow / Year grid");
});

test("the side buttons are kept from the window's own navigation", async () => {
  await openApp();
  const up = new MouseEvent("mouseup", { button: BACK, cancelable: true });
  window.dispatchEvent(up);
  expect(up.defaultPrevented).toBe(true);
  const click = new MouseEvent("auxclick", { button: FORWARD, cancelable: true });
  window.dispatchEvent(click);
  expect(click.defaultPrevented).toBe(true);
});

test("a new sign-in starts with no screens to go back to", async () => {
  await openApp();
  visitTab("Cash flow");
  cleanup();

  await openApp();
  expect(shown()).toBe("Overview / Overview");
  press(BACK);
  expect(shown()).toBe("Overview / Overview");
});

test("the buttons stop working once the screen is dropped", async () => {
  await openApp();
  cleanup();
  const up = new MouseEvent("mouseup", { button: BACK, cancelable: true });
  window.dispatchEvent(up);
  expect(up.defaultPrevented).toBe(false);
});

test("choosing Income in By category asks for income, and a group asks for By category", { timeout: 30000 }, async () => {
  await openApp();
  visitTab("Cash flow");
  fireEvent.click(within(screen.getByRole("navigation", { name: "Views" })).getByRole("link", { name: "By category" }));
  // The first spending group opens first: no income is asked for, and there is no Show as switch.
  await screen.findByRole("figure", { name: byGroup.name });
  expect(engine.getIncome).not.toHaveBeenCalled();
  expect(screen.queryByRole("group", { name: "Show as" })).toBeNull();

  fireEvent.change(screen.getByRole("combobox", { name: "Group or category" }), { target: { value: "leading" } });
  await screen.findByRole("figure", { name: "Income" });
  expect(engine.getIncome).toHaveBeenCalledTimes(1);
  expect(screen.getByRole("table", { name: /^Shares of income/ })).toBeTruthy();

  // Back to a group: its own answer is shown again.
  const groupId = categoryChoices.groups.find((group) => group.counts_as === "spending")!.id;
  fireEvent.change(screen.getByRole("combobox", { name: "Group or category" }), { target: { value: `group:${groupId}` } });
  await screen.findByRole("figure", { name: byGroup.name });
});

test("a category picked on the Overview is saved once, then the Overview is asked again (11.38)", async () => {
  await openApp();
  const control = await screen.findByRole("button", { name: /^Category of Noodle Garden/ });
  const asked = engine.getOverview.mock.calls.length;
  fireEvent.click(control);
  fireEvent.click(screen.getByRole("option", { name: "Groceries" }));
  const groceries = categoryChoices.groups.flatMap((group) => group.categories).find((category) => category.name === "Groceries")!;
  const noodles = overviewMtd.latest.find((row) => row.vendor === "Noodle Garden")!;
  expect(engine.setTransactionCategory).toHaveBeenCalledTimes(1);
  expect(engine.setTransactionCategory).toHaveBeenCalledWith(noodles.id, groceries.id, false);
  await waitFor(() => expect(engine.getOverview.mock.calls.length).toBeGreaterThan(asked));
});

function visitView(name: string) {
  fireEvent.click(within(screen.getByRole("navigation", { name: "Views" })).getByRole("link", { name }));
}

test("keeps the register's search until the app locks", { timeout: 30000 }, async () => {
  await openApp();
  visitTab("Cash flow");
  visitView("Register");
  const box = await screen.findByRole("searchbox", { name: "Search transactions" });
  fireEvent.change(box, { target: { value: "market" } });
  fireEvent.keyDown(box, { key: "Enter" });
  await waitFor(() =>
    expect(engine.listTransactions).toHaveBeenLastCalledWith(null, 1, "all", null, expect.objectContaining({ q: "market" })),
  );

  // Away and back: the search is still set.
  visitTab("Investments");
  visitTab("Cash flow");
  visitView("Register");
  expect(((await screen.findByRole("searchbox", { name: "Search transactions" })) as HTMLInputElement).value).toBe("market");
  expect(engine.listTransactions).toHaveBeenLastCalledWith(null, 1, "all", null, expect.objectContaining({ q: "market" }));

  // A lock drops the screen; signing in again starts with no search.
  cleanup();
  await openApp();
  visitTab("Cash flow");
  visitView("Register");
  expect(((await screen.findByRole("searchbox", { name: "Search transactions" })) as HTMLInputElement).value).toBe("");
  expect(engine.listTransactions).toHaveBeenLastCalledWith(null, 1, "all", null, expect.objectContaining({ q: "" }));
});

test("keeps the trades search until the app locks", { timeout: 30000 }, async () => {
  await openApp();
  visitTab("Investments");
  visitView("Trades");
  fireEvent.click(await screen.findByRole("button", { name: "Gain" }));
  fireEvent.click(within(screen.getByRole("dialog", { name: "Gain" })).getByRole("radio", { name: "Losses" }));
  await waitFor(() =>
    expect(engine.getTrades).toHaveBeenLastCalledWith("all", "any", "last-2-years", expect.objectContaining({ gain: "losses" })),
  );

  // Away and back: Losses is still chosen.
  visitView("Holdings");
  visitView("Trades");
  expect(await screen.findByRole("button", { name: "Gain, filtered" })).toBeTruthy();

  // A lock drops the screen; signing in again starts with any gain.
  cleanup();
  await openApp();
  visitTab("Investments");
  visitView("Trades");
  expect(await screen.findByRole("button", { name: "Gain" })).toBeTruthy();
  expect(engine.getTrades).toHaveBeenLastCalledWith("all", "any", "last-2-years", expect.objectContaining({ gain: "any" }));
});

test("Settings, Account kinds lists the funds, and a chosen kind is saved and the funds asked for again", { timeout: 30000 }, async () => {
  await openApp();
  fireEvent.click(screen.getByRole("button", { name: "Settings" }));
  fireEvent.click(within(screen.getByRole("navigation", { name: "Views" })).getByRole("link", { name: "Account kinds" }));
  expect(await screen.findByText("5 funds")).toBeTruthy();
  const before = engine.listFunds.mock.calls.length;

  fireEvent.change(screen.getByRole("combobox", { name: "Kind of NFSCV" }), { target: { value: "bonds" } });
  await waitFor(() => expect(engine.setFundKind).toHaveBeenCalledWith(8, { kind: "bonds" }));
  await waitFor(() => expect(engine.listFunds.mock.calls.length).toBeGreaterThan(before));
});
