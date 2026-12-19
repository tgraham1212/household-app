// The app follows the engine's state (requirements 7.17, 8.3, 8.13, 8.14 and 9.8).
// The engine is replaced by a stand-in data client.

import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, onTestFinished, test, vi } from "vitest";

import App, { STATUS_EVERY_MS } from "./App";
import { VIEWS, type MenuView } from "./menu";
import { REGISTER_UNNARROWED } from "./screens/TransactionsScreen";
import * as client from "./api/client";
import { Refusal, type ProfileList, type Status } from "./api/client";
import {
  accounts,
  byGroup,
  calendarMonth,
  categoryChoices,
  connections,
  holdingOpened,
  holdings,
  holdingsView,
  income,
  performance,
  taxRates,
  tradesSample,
  overviewMtd,
  RECOVERY_KEY,
  recurring,
  refreshResult,
  transactionPage,
  vendorHistory,
  yearGrid,
} from "./fixtures/sample";

vi.mock("./api/client", async (original) => ({
  ...(await original<typeof client>()),
  getStatus: vi.fn(),
  listProfiles: vi.fn(),
  createProfile: vi.fn(),
  signIn: vi.fn(),
  lock: vi.fn(),
  copyRecoveryKey: vi.fn(),
  forgetRecoveryKey: vi.fn(),
  setNewPassword: vi.fn(),
  listAccounts: vi.fn(),
  listConnections: vi.fn(),
  listHoldings: vi.fn(),
  listTransactions: vi.fn(),
  getVendorHistory: vi.fn(),
  refreshConnections: vi.fn(),
  getOverview: vi.fn(),
  getIncome: vi.fn(),
  getRecurring: vi.fn(),
  getCategories: vi.fn(),
  getYearGrid: vi.fn(),
  getCalendar: vi.fn(),
  getByCategory: vi.fn(),
  getInvestmentHoldings: vi.fn(),
  getHolding: vi.fn(),
  getPerformance: vi.fn(),
  getTrades: vi.fn(),
  getTaxRates: vi.fn(),
}));

const engine = vi.mocked(client);

const SIGNED_OUT: Status = {
  app: "Household",
  version: "0.1.0",
  profile: null,
  locked: null,
  recovery_key_waiting: false,
  backup: null,
  rentcast: { this_month: 0, free: 50, stop_at: 10 },
};
const MADE = { newest: "2026-12-13T10:15:00Z", missed: null };
const OPEN: Status = { ...SIGNED_OUT, profile: "home", backup: MADE };
const LOCKED: Status = { ...SIGNED_OUT, locked: "home" };
const LIST: ProfileList = {
  profiles: ["demo", "home"],
  last_used: "home",
  demo: { name: "demo", password: "household-demo" },
};
const WRONG = new Refusal(403, "That password does not open the home profile.", 8);

beforeEach(() => {
  engine.listProfiles.mockResolvedValue(LIST);
  engine.listAccounts.mockResolvedValue(accounts);
  engine.listConnections.mockResolvedValue(connections);
  engine.listHoldings.mockResolvedValue(holdings);
  engine.listTransactions.mockResolvedValue(transactionPage);
  engine.getVendorHistory.mockResolvedValue(vendorHistory);
  engine.getOverview.mockResolvedValue(overviewMtd);
  engine.getIncome.mockResolvedValue(income);
  engine.getRecurring.mockResolvedValue(recurring);
  engine.getCategories.mockResolvedValue(categoryChoices);
  engine.getYearGrid.mockResolvedValue(yearGrid);
  engine.getCalendar.mockResolvedValue(calendarMonth);
  engine.getByCategory.mockResolvedValue(byGroup);
  engine.getInvestmentHoldings.mockResolvedValue(holdingsView);
  engine.getHolding.mockResolvedValue(holdingOpened);
  engine.getPerformance.mockResolvedValue(performance);
  engine.getTrades.mockResolvedValue(tradesSample);
  engine.getTaxRates.mockResolvedValue(taxRates);
});

/** Open Settings, then one of its views. */
async function openSettings(view: string) {
  fireEvent.click(await screen.findByRole("button", { name: "Settings" }));
  fireEvent.click(await screen.findByRole("link", { name: view }));
}

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.resetAllMocks();
});

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function choose(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
}

/** Let answers from the stand-in engine arrive, and move the clock on. */
async function pass(milliseconds = 0) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(milliseconds);
  });
}

test("shows version and open profile", async () => {
  engine.getStatus.mockResolvedValue({ ...OPEN, profile: "demo" });

  render(<App />);

  expect(await screen.findByRole("heading", { name: "Household" })).toBeTruthy();
  await openSettings("Status");
  expect(await screen.findByText("0.1.0")).toBeTruthy();
  expect(screen.getByText("demo")).toBeTruthy();
  expect(screen.getByText("demo profile, read-only")).toBeTruthy();
});

test("says the engine is not running when it does not answer", async () => {
  engine.getStatus.mockRejectedValue(new Error("timed out"));

  render(<App />);

  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toBe("The engine is not running.");
});

test("asks for the password before showing anything of a profile", async () => {
  engine.getStatus.mockResolvedValue(SIGNED_OUT);
  engine.signIn.mockResolvedValue(OPEN);

  render(<App />);

  // The profile used last is offered first; nothing of any profile is shown.
  const profiles = (await screen.findByLabelText("Profile")) as HTMLSelectElement;
  expect(profiles.value).toBe("home");
  expect(screen.queryByText("0.1.0")).toBeNull();

  type("Password", "an invented phrase");
  choose("Sign in");

  expect(await screen.findByText("home profile, read-only")).toBeTruthy();
  expect(engine.signIn.mock.calls).toEqual([["home", "an invented phrase"]]);
});

test("a wrong password is refused in one sentence, with the wait counting down", async () => {
  vi.useFakeTimers();
  engine.getStatus.mockResolvedValue(SIGNED_OUT);
  engine.signIn.mockRejectedValueOnce(WRONG).mockResolvedValue(OPEN);
  render(<App />);
  await pass();

  type("Password", "not the password");
  choose("Sign in");
  await pass();

  const notice = screen.getByRole("alert");
  expect(notice.textContent).toContain("That password does not open the home profile.");
  expect(notice.textContent).toContain("You can try again in 8 seconds.");
  const password = screen.getByLabelText("Password") as HTMLInputElement;
  expect(password.value, "the refused password is not left in the field").toBe("");
  expect(password.getAttribute("aria-invalid")).toBe("true");
  const button = screen.getByRole("button", { name: "Try again in 8 s" }) as HTMLButtonElement;
  expect(button.disabled).toBe(true);

  // The wait counts down, and nothing is sent to the engine while it runs.
  await pass(3000);
  expect(screen.getByRole("alert").textContent).toContain("You can try again in 5 seconds.");
  fireEvent.submit(screen.getByLabelText("Password").closest("form")!);
  await pass(4000);
  expect(screen.getByRole("alert").textContent).toContain("You can try again in 1 second.");
  expect(engine.signIn).toHaveBeenCalledTimes(1);

  // When it is over the button is offered again, and the right password opens the profile.
  await pass(1000);
  expect(screen.getByRole("alert").textContent).toBe("!That password does not open the home profile.");
  type("Password", "an invented phrase");
  choose("Sign in");
  await pass();
  expect(screen.getByText("home profile, read-only")).toBeTruthy();
});

test("a password offered during a wait is reported as not tried", async () => {
  engine.getStatus.mockResolvedValue(SIGNED_OUT);
  engine.signIn.mockRejectedValue(new Refusal(429, "Wait 31 seconds before trying another password for home.", 31));
  render(<App />);
  await screen.findByLabelText("Profile");

  type("Password", "an invented phrase");
  choose("Sign in");

  const notice = await screen.findByRole("alert");
  expect(notice.textContent).toContain("That password was not tried.");
  expect(notice.textContent).toContain("You can try again in 31 seconds.");
});

test("states the demo password when the demo profile is chosen", async () => {
  engine.getStatus.mockResolvedValue(SIGNED_OUT);
  render(<App />);
  const profiles = await screen.findByLabelText("Profile");
  expect(screen.queryByText(/household-demo/)).toBeNull();

  fireEvent.change(profiles, { target: { value: "demo" } });

  const hint = screen.getByText("The demo password is household-demo");
  expect(screen.getByLabelText("Password").getAttribute("aria-describedby")).toBe(hint.id);
});

test("shows the locked screen once the engine has closed the profile", async () => {
  vi.useFakeTimers();
  engine.getStatus.mockResolvedValue(OPEN);
  engine.signIn.mockResolvedValue(OPEN);
  render(<App />);
  await pass();
  expect(screen.getByText("home profile, read-only")).toBeTruthy();
  fireEvent.click(screen.getByRole("link", { name: "Assets" }));
  await pass();
  expect(screen.getByText("Everyday Checking")).toBeTruthy();

  // Windows locked, so the engine closed the profile. The screen was not told;
  // it finds out the next time it asks.
  engine.getStatus.mockResolvedValue(LOCKED);
  await pass(STATUS_EVERY_MS);

  expect(STATUS_EVERY_MS).toBeLessThanOrEqual(5000);
  expect(screen.getByRole("heading", { name: "home is locked" })).toBeTruthy();
  expect(screen.queryByText("Everyday Checking"), "none of the profile's screen is left").toBeNull();
  expect(screen.queryByText(/Lakeshore Bank/), "none of what the views held is left").toBeNull();
  expect(screen.queryByText("home profile, read-only")).toBeNull();
  expect(screen.queryByRole("banner")).toBeNull();

  // The right password on the locked screen shows the profile again.
  type("Password", "an invented phrase");
  choose("Unlock");
  await pass();
  expect(engine.signIn.mock.calls).toEqual([["home", "an invented phrase"]]);
  expect(screen.getByText("home profile, read-only")).toBeTruthy();
});

test("stops asking the engine once no profile is open", async () => {
  vi.useFakeTimers();
  engine.getStatus.mockResolvedValue(LOCKED);
  render(<App />);
  await pass();
  expect(engine.getStatus).toHaveBeenCalledTimes(1);

  await pass(STATUS_EVERY_MS * 5);

  expect(engine.getStatus).toHaveBeenCalledTimes(1);
});

test("Lock in the header closes the profile and shows the locked screen", async () => {
  engine.getStatus.mockResolvedValue(OPEN);
  engine.lock.mockResolvedValue(LOCKED);
  render(<App />);

  fireEvent.click(await screen.findByRole("button", { name: "Lock" }));

  expect(await screen.findByRole("heading", { name: "home is locked" })).toBeTruthy();
  expect(engine.lock).toHaveBeenCalledTimes(1);
  expect(screen.queryByText("Everyday Checking")).toBeNull();
});

test("a new profile's recovery key is shown once, and Continue waits for the tick box", async () => {
  engine.getStatus.mockResolvedValue(SIGNED_OUT);
  engine.createProfile.mockImplementation(async () => {
    engine.getStatus.mockResolvedValue({ ...OPEN, recovery_key_waiting: true });
    return { name: "home", recovery_key: RECOVERY_KEY };
  });
  engine.forgetRecoveryKey.mockImplementation(async () => {
    engine.getStatus.mockResolvedValue(OPEN);
  });
  engine.copyRecoveryKey.mockResolvedValue();
  render(<App />);
  await screen.findByLabelText("Profile");

  choose("New profile");
  type("Name", "home");
  type("Password", "an invented phrase");
  type("Password again", "an invented phrase");
  choose("Create profile");

  const key = await screen.findByRole("group", { name: "Recovery key, 8 groups of 4" });
  expect(key.textContent).toBe(RECOVERY_KEY.replaceAll("-", ""));
  expect(engine.createProfile.mock.calls).toEqual([["home", "an invented phrase"]]);
  expect(screen.queryByRole("banner"), "the profile's own screen waits for Continue").toBeNull();

  // Copy asks the engine; the screen puts nothing on the clipboard itself.
  choose("Copy");
  expect(await screen.findByRole("button", { name: "Copied" })).toBeTruthy();
  expect(engine.copyRecoveryKey).toHaveBeenCalledTimes(1);

  const proceed = screen.getByRole("button", { name: "Continue" }) as HTMLButtonElement;
  expect(proceed.disabled).toBe(true);
  fireEvent.click(screen.getByRole("checkbox", { name: "I have saved this key. It will not be shown again." }));
  expect(proceed.disabled).toBe(false);
  fireEvent.click(proceed);

  expect(await screen.findByText("home profile, read-only")).toBeTruthy();
  expect(engine.forgetRecoveryKey).toHaveBeenCalledTimes(1);
  expect(screen.queryByText("K7QD")).toBeNull();
});

test("a forgotten password is reset with the recovery key", async () => {
  engine.getStatus.mockResolvedValue(LOCKED);
  engine.setNewPassword.mockResolvedValue(OPEN);
  render(<App />);
  await screen.findByRole("heading", { name: "home is locked" });

  choose("Forgot the password?");
  expect(screen.getByRole("heading", { name: "Reset the password for home" })).toBeTruthy();
  type("Recovery key", RECOVERY_KEY);
  type("New password", "another invented phrase");
  type("New password again", "another invented phrase");
  choose("Set new password");

  expect(await screen.findByText("home profile, read-only")).toBeTruthy();
  expect(engine.setNewPassword.mock.calls).toEqual([
    ["home", "another invented phrase", { recoveryKey: RECOVERY_KEY }],
  ]);
});

test("every screen shown without an open profile uses the plate", async () => {
  engine.getStatus.mockResolvedValue(LOCKED);
  engine.createProfile.mockImplementation(async () => {
    engine.getStatus.mockResolvedValue({ ...OPEN, recovery_key_waiting: true });
    return { name: "second", recovery_key: RECOVERY_KEY };
  });
  render(<App />);
  await screen.findByRole("heading", { name: "home is locked" });

  // The icon and the app's name come first, centred above the screen's own
  // heading and fields, and there is no app header.
  const seen: string[] = [];
  const onThePlate = (step: string) => {
    const main = screen.getByRole("main");
    const first = Array.from(main.querySelectorAll("svg, h1, h2, label, input, select, button")).map(
      (part) => part.tagName.toLowerCase(),
    );
    expect(first.slice(0, 2), step).toEqual(["svg", "h1"]);
    expect(within(main).getByRole("heading", { level: 1 }).textContent, step).toBe("Household");
    expect(screen.queryByRole("banner"), step).toBeNull();
    // No panel and no note explains the step: a rule is stated under its field.
    expect(main.querySelector("section"), step).toBeNull();
    seen.push(step);
  };

  onThePlate("locked");
  choose("Forgot the password?");
  onThePlate("reset password");
  expect(screen.getByText("At least 12 characters.")).toBeTruthy();
  choose("Back to sign in");
  choose("Switch profile");
  expect(screen.getByLabelText("Profile")).toBeTruthy();
  onThePlate("sign in");
  choose("New profile");
  onThePlate("new profile");
  expect(screen.getByText("Letters, digits, hyphen and underscore.")).toBeTruthy();
  expect(screen.getByText("At least 12 characters.")).toBeTruthy();
  type("Name", "second");
  type("Password", "an invented phrase");
  type("Password again", "an invented phrase");
  choose("Create profile");
  await screen.findByRole("group", { name: "Recovery key, 8 groups of 4" });
  onThePlate("recovery key");

  expect(seen).toEqual(["locked", "reset password", "sign in", "new profile", "recovery key"]);
});

test("shows when the last backup was made or why it was missed", async () => {
  const backupOf = () => {
    const names = screen.getAllByRole("term").map((term) => term.textContent);
    return screen.getAllByRole("definition")[names.indexOf("Backup")].textContent;
  };

  // The copy was made, or was already current: its date and time, as this PC shows them.
  engine.getStatus.mockResolvedValue(OPEN);
  render(<App />);
  await openSettings("Status");
  await screen.findByText("Backup");
  const when = new Intl.DateTimeFormat(undefined, { dateStyle: "long", timeStyle: "short" }).format(
    new Date("2026-12-13T10:15:00Z"),
  );
  expect(backupOf()).toBe(`Newest copy made ${when}`);
  expect(when).toContain("2026");
  cleanup();

  // The folder could not be reached: the screen says so and names the folder.
  const missed = "The backup was not made: the folder D:\\Household backups could not be reached.";
  engine.getStatus.mockResolvedValue({ ...OPEN, backup: { newest: null, missed } });
  render(<App />);
  // It is said on the first screen shown after sign-in, and in Settings, Status.
  expect((await screen.findByRole("alert")).textContent).toContain(missed);
  await openSettings("Status");
  await screen.findByText("Backup");
  expect(backupOf()).toBe(missed);
  cleanup();

  // No backup folder has been set.
  engine.getStatus.mockResolvedValue({ ...OPEN, backup: { newest: null, missed: "No backup folder is set." } });
  render(<App />);
  expect((await screen.findByRole("alert")).textContent).toContain("No backup folder is set.");
  await openSettings("Status");
  await screen.findByText("Backup");
  expect(backupOf()).toBe("No backup folder is set.");
});

// Requirement 7.19.
test("lists every section and view, and unbuilt views say so", async () => {
  // Projections' first view stands for a view not built yet, whether or not it is built.
  const standIn = VIEWS.find((entry) => entry.section === "projections") as MenuView;
  const wasBuilt = standIn.built;
  standIn.built = false;
  onTestFinished(() => {
    standIn.built = wasBuilt;
  });
  engine.getStatus.mockResolvedValue(OPEN);
  render(<App />);

  // Once signed in: the five tabs, with the Overview open.
  const nav = await screen.findByRole("navigation", { name: "Sections" });
  const tabs = within(nav).getAllByRole("link");
  expect(tabs.map((tab) => tab.textContent)).toEqual(["Overview", "Cash flow", "Investments", "Assets", "Projections"]);
  expect(tabs.filter((tab) => tab.getAttribute("aria-current") === "page").map((tab) => tab.textContent)).toEqual([
    "Overview",
  ]);

  const viewsOf = (section: string) => {
    fireEvent.click(within(nav).getByRole("link", { name: section }));
    const views = screen.queryByRole("navigation", { name: "Views" });
    return views ? within(views).getAllByRole("link").map((view) => view.textContent) : [];
  };
  expect(viewsOf("Overview")).toEqual([]);
  expect(viewsOf("Cash flow")).toEqual(["Year grid", "Calendar", "By category", "Recurring", "Register"]);
  expect(viewsOf("Investments")).toEqual(["Holdings", "Performance", "Trades"]);
  expect(viewsOf("Assets")).toEqual(["Accounts", "Net worth", "Debts"]);
  expect(viewsOf("Projections")).toEqual(["Monthly", "Long term"]);
  expect(screen.getByText("Not built yet.")).toBeTruthy();
  await openSettings("Categories");
  const settingsViews = within(screen.getByRole("navigation", { name: "Views" })).getAllByRole("link");
  expect(settingsViews.map((view) => view.textContent)).toEqual([
    "Connections",
    "History",
    "Categories",
    "Account kinds",
    "Real estate",
    "Assumptions",
    "Status",
  ]);

  // A view not built yet shows those words and nothing else.
  fireEvent.click(within(nav).getByRole("link", { name: "Projections" }));
  const main = screen.getByRole("main");
  expect(main.textContent).toBe("Not built yet.");
});

test("investments has holdings, performance and trades", async () => {
  engine.getStatus.mockResolvedValue(OPEN);
  render(<App />);

  const nav = await screen.findByRole("navigation", { name: "Sections" });
  fireEvent.click(within(nav).getByRole("link", { name: "Investments" }));
  const views = within(screen.getByRole("navigation", { name: "Views" })).getAllByRole("link");
  expect(views.map((view) => view.textContent)).toEqual(["Holdings", "Performance", "Trades"]);
  expect(views.filter((view) => view.getAttribute("aria-current") === "page").map((view) => view.textContent)).toEqual([
    "Holdings",
  ]);
  expect(screen.queryByRole("link", { name: "Activity" })).toBeNull();
  expect(await screen.findByRole("heading", { name: "Holdings" })).toBeTruthy();
  expect(engine.getInvestmentHoldings).toHaveBeenCalledWith("all", "holding");

  fireEvent.click(screen.getByRole("link", { name: "Performance" }));
  expect(await screen.findByRole("heading", { name: "By account" })).toBeTruthy();
  expect(engine.getPerformance).toHaveBeenCalledWith("2Y", "all");

  fireEvent.click(screen.getByRole("link", { name: "Trades" }));
  expect(await screen.findByRole("heading", { name: "Trades sold" })).toBeTruthy();
  expect(engine.getTrades).toHaveBeenCalledWith("all", "any", "last-2-years", { q: "", gain: "any" });
});

test("each view is reached from the header", async () => {
  engine.getStatus.mockResolvedValue(OPEN);
  render(<App />);

  // Assets, Accounts, with the first account chosen.
  fireEvent.click(await screen.findByRole("link", { name: "Assets" }));
  expect(await screen.findByRole("heading", { name: "Accounts" })).toBeTruthy();
  expect(await screen.findByRole("heading", { name: "Latest transactions" })).toBeTruthy();

  fireEvent.click(screen.getByRole("link", { name: "Cash flow" }));
  fireEvent.click(screen.getByRole("link", { name: "Register" }));
  expect(await screen.findByText(/History begins/)).toBeTruthy();
  // The Register opens on all accounts together, and the picker narrows it to one.
  expect(engine.listTransactions).toHaveBeenLastCalledWith(null, 1, "all", null, REGISTER_UNNARROWED);
  const picker = screen.getByRole("combobox", { name: "Account" }) as HTMLSelectElement;
  expect(picker.selectedOptions[0].textContent).toBe("All accounts");
  fireEvent.change(picker, { target: { value: String(accounts[2].id) } });
  await waitFor(() => expect(engine.listTransactions).toHaveBeenLastCalledWith(accounts[2].id, 1, "all", null, REGISTER_UNNARROWED));
  fireEvent.change(picker, { target: { value: "all" } });
  await waitFor(() => expect(engine.listTransactions).toHaveBeenLastCalledWith(null, 1, "all", null, REGISTER_UNNARROWED));

  fireEvent.click(screen.getByRole("link", { name: "Investments" }));
  expect(await screen.findByRole("heading", { name: "Holdings" })).toBeTruthy();

  await openSettings("Connections");
  expect(await screen.findByRole("heading", { name: "Connections" })).toBeTruthy();
  fireEvent.click(screen.getByRole("link", { name: "Account kinds" }));
  expect(await screen.findByRole("heading", { name: "Account kinds" })).toBeTruthy();
  fireEvent.click(screen.getByRole("link", { name: "Assumptions" }));
  expect(await screen.findByRole("heading", { name: "Tax rates" })).toBeTruthy();
  fireEvent.click(screen.getByRole("link", { name: "Status" }));
  expect(await screen.findByText("0.1.0")).toBeTruthy();
});

test("Refresh in the header starts a refresh and is switched off until it ends", async () => {
  vi.useFakeTimers();
  engine.getStatus.mockResolvedValue(OPEN);
  const running = { ...connections, refresh: { state: "running" as const, institution: "Lakeshore Bank" } };
  engine.refreshConnections.mockResolvedValue(running);
  render(<App />);
  await pass();

  // Two of the sample connections need attention.
  expect(screen.getByRole("button", { name: /^2 to fix/ })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await pass();
  expect(engine.refreshConnections).toHaveBeenCalledTimes(1);
  expect((screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement).disabled).toBe(true);
  expect(screen.getByText("Refreshing Lakeshore Bank")).toBeTruthy();

  engine.listConnections.mockResolvedValue({ ...connections, refresh: { state: "idle" } });
  await pass(2000);
  expect((screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement).disabled).toBe(false);
});

test("a refresh started by signing in shows in the header, and the view is asked again when it ends", async () => {
  // Requirement 10.30: the engine starts the refresh itself; the screen only follows it.
  vi.useFakeTimers();
  engine.getStatus.mockResolvedValue(OPEN);
  engine.listConnections.mockResolvedValue({
    ...connections,
    refresh: { state: "running", institution: "Lakeshore Bank" },
  });
  render(<App />);
  await pass();

  expect(screen.getByText("Refreshing Lakeshore Bank")).toBeTruthy();
  expect((screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement).disabled).toBe(true);
  const asked = engine.getOverview.mock.calls.length;
  expect(asked).toBeGreaterThan(0);

  engine.listConnections.mockResolvedValue({
    ...connections,
    refresh: { state: "finished", result: refreshResult },
  });
  await pass(2000);
  expect(screen.queryByText("Refreshing Lakeshore Bank")).toBeNull();
  expect((screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement).disabled).toBe(false);
  expect(engine.getOverview.mock.calls.length).toBeGreaterThan(asked);
});
