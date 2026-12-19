// The screen's one data client against a stand-in engine: each request of
// docs/local-api.md, and a refusal the screens can read.

import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  accounts,
  byCategory,
  byGroup,
  calendarMonth,
  categoryChoices,
  connections,
  connectionsWaiting,
  debtsSample,
  netWorthSample,
  propertiesSample,
  holdingOpened,
  holdings,
  holdingsView,
  income,
  performance,
  taxRates,
  tradesSample,
  overviewMtd,
  recurring,
  toSortPage,
  transactionPage,
  yearGrid,
} from "../fixtures/sample";
import { assumptions, assumptionDefaults, longTerm, monthly } from "../fixtures/projections";
import { history, importResult } from "../fixtures/history";
import {
  addCategory,
  getHistory,
  importStatement,
  removeImport,
  addGroup,
  addProperty,
  changeProperty,
  getDebts,
  getNetWorth,
  getProperties,
  removeProperty,
  changeGroup,
  getByCategory,
  getHolding,
  getInvestmentHoldings,
  getPerformance,
  getTaxRates,
  getTrades,
  getAssumptions,
  getLongTerm,
  getMonthly,
  setAssumptions,
  setCategorySettings,
  setInvestmentType,
  setTaxRates,
  getCalendar,
  getCategories,
  getIncome,
  getOverview,
  getRecurring,
  getYearGrid,
  markVendor,
  matchBankLabel,
  removeVendorRule,
  renameCategory,
  ruleReach,
  setTransactionCategory,
  connectInstitution,
  copyRecoveryKey,
  createProfile,
  forgetRecoveryKey,
  getStatus,
  listAccounts,
  listConnections,
  listHoldings,
  listProfiles,
  listTransactions,
  lock,
  Refusal,
  refreshConnections,
  renewConnection,
  setAccountKind,
  setNewPassword,
  signIn,
  takeOverConnections,
  type PropertyFields,
} from "./client";

const STATUS = {
  app: "Household",
  version: "0.1.0",
  profile: "home",
  locked: null,
  recovery_key_waiting: false,
  backup: { newest: "2026-12-13T10:15:00Z", missed: null },
  rentcast: { this_month: 1, free: 50, stop_at: 10 },
};

interface Sent {
  method: string;
  path: string;
  body: unknown;
}

let sent: Sent[];
let answers: Array<{ status: number; body?: unknown }>;

// The stand-in engine: records each request and gives the next answer in line.
beforeEach(() => {
  sent = [];
  answers = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string, init: RequestInit = {}) => {
      sent.push({
        method: init.method ?? "GET",
        path,
        body: typeof init.body === "string" ? JSON.parse(init.body) : undefined,
      });
      const { status, body } = answers.shift() ?? { status: 200, body: STATUS };
      return new Response(status === 204 ? null : JSON.stringify(body), { status });
    }),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

test("every request goes to the engine's own address with the method the engine expects", async () => {
  answers.push(
    { status: 200, body: STATUS },
    { status: 200, body: { profiles: ["demo", "home"], last_used: "home", demo: { name: "demo", password: "household-demo" } } },
    { status: 201, body: { name: "home", recovery_key: "AAAA-BBBB" } },
    { status: 200, body: STATUS },
    { status: 200, body: { ...STATUS, profile: null, locked: "home", backup: null } },
    { status: 204 },
    { status: 204 },
    { status: 200, body: STATUS },
    { status: 200, body: STATUS },
  );

  expect(await getStatus()).toEqual(STATUS);
  expect((await listProfiles()).demo.password).toBe("household-demo");
  expect(await createProfile("home", "an invented phrase")).toEqual({ name: "home", recovery_key: "AAAA-BBBB" });
  expect((await signIn("home", "an invented phrase")).profile).toBe("home");
  expect((await lock()).locked).toBe("home");
  expect(await copyRecoveryKey()).toBeUndefined();
  expect(await forgetRecoveryKey()).toBeUndefined();
  await setNewPassword("home", "another phrase", { recoveryKey: "AAAA-BBBB" });
  await setNewPassword("home", "another phrase", { windowsAccount: true });

  expect(sent).toEqual([
    { method: "GET", path: "/api/status", body: undefined },
    { method: "GET", path: "/api/profiles", body: undefined },
    { method: "POST", path: "/api/profiles", body: { name: "home", password: "an invented phrase" } },
    { method: "PUT", path: "/api/profiles/open", body: { name: "home", password: "an invented phrase" } },
    { method: "DELETE", path: "/api/profiles/open", body: undefined },
    { method: "POST", path: "/api/profiles/open/recovery-key/copy", body: undefined },
    { method: "DELETE", path: "/api/profiles/open/recovery-key", body: undefined },
    {
      method: "POST",
      path: "/api/profiles/home/password",
      body: { new_password: "another phrase", recovery_key: "AAAA-BBBB" },
    },
    {
      method: "POST",
      path: "/api/profiles/home/password",
      body: { new_password: "another phrase", windows_account: true },
    },
  ]);
});

test("copying the key sends no text, so a page cannot choose what is copied", async () => {
  answers.push({ status: 204 });
  await copyRecoveryKey();

  expect(sent[0].body).toBeUndefined();
});

test("a refusal carries its code, its message and the seconds to wait", async () => {
  answers.push({
    status: 403,
    body: { detail: "That password does not open the home profile.", wait_seconds: 8 },
  });

  const refusal = await signIn("home", "not the password").catch((error: unknown) => error);

  expect(refusal).toBeInstanceOf(Refusal);
  expect(refusal).toMatchObject({
    code: 403,
    message: "That password does not open the home profile.",
    waitSeconds: 8,
  });
});

test("a refusal with no wait says so", async () => {
  answers.push({ status: 409, body: { detail: "A profile named 'home' already exists." } });

  const refusal = await createProfile("home", "an invented phrase").catch((error: unknown) => error);

  expect(refusal).toMatchObject({ code: 409, message: "A profile named 'home' already exists.", waitSeconds: null });
});

test("an engine that does not answer is not mistaken for a refusal", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));

  const failure = await getStatus().catch((error: unknown) => error);

  expect(failure).toBeInstanceOf(TypeError);
  expect(failure).not.toBeInstanceOf(Refusal);
});

test("the accounts requests go to the addresses of docs/local-api.md and give back what the engine sent", async () => {
  answers.push(
    { status: 200, body: { accounts } },
    { status: 204 },
    { status: 204 },
    { status: 200, body: transactionPage },
    { status: 200, body: { ...transactionPage, page: 3 } },
    { status: 200, body: { ...transactionPage, account: null } },
    { status: 200, body: { accounts: holdings } },
  );

  expect(await listAccounts()).toEqual(accounts);
  expect(await setAccountKind(4, "loan")).toBeUndefined();
  expect(await setAccountKind(4, null)).toBeUndefined();
  expect((await listTransactions(1)).history_begins_on).toBe("2025-06-14");
  expect((await listTransactions(1, 3)).page).toBe(3);
  expect((await listTransactions(null, 2)).account).toBeNull();
  expect(await listHoldings()).toEqual(holdings);

  expect(sent).toEqual([
    { method: "GET", path: "/api/accounts", body: undefined },
    { method: "PUT", path: "/api/accounts/4/kind", body: { kind: "loan" } },
    { method: "PUT", path: "/api/accounts/4/kind", body: { kind: null } },
    { method: "GET", path: "/api/accounts/1/transactions?page=1", body: undefined },
    { method: "GET", path: "/api/accounts/1/transactions?page=3", body: undefined },
    { method: "GET", path: "/api/transactions?page=2", body: undefined },
    { method: "GET", path: "/api/holdings", body: undefined },
  ]);
});

test("the connections requests send no body: the engine alone decides what is asked of Plaid", async () => {
  const running = { ...connections, refresh: { state: "running", institution: null } };
  const linking = { ...connections, linking: { state: "waiting", what: "connect" } };
  answers.push(
    { status: 200, body: connectionsWaiting },
    { status: 200, body: { ...connections, taken: ["Lakeshore Bank"], refused: [] } },
    { status: 202, body: linking },
    { status: 202, body: linking },
    { status: 202, body: running },
  );

  expect((await listConnections()).waiting).toBe(4);
  expect((await takeOverConnections()).taken).toEqual(["Lakeshore Bank"]);
  expect((await connectInstitution()).linking.state).toBe("waiting");
  expect((await renewConnection(4)).linking.state).toBe("waiting");
  expect((await refreshConnections()).refresh.state).toBe("running");

  expect(sent).toEqual([
    { method: "GET", path: "/api/connections", body: undefined },
    { method: "POST", path: "/api/connections/take-over", body: undefined },
    { method: "POST", path: "/api/connections", body: undefined },
    { method: "POST", path: "/api/connections/4/renewal", body: undefined },
    { method: "POST", path: "/api/connections/refresh", body: undefined },
  ]);
});

test("a refused connection request carries the engine's own words", async () => {
  answers.push({ status: 409, body: { detail: "A refresh is already running." } });

  const refusal = await refreshConnections().catch((error: unknown) => error);

  expect(refusal).toMatchObject({ code: 409, message: "A refresh is already running." });
});

test("the cash flow requests go to the addresses of docs/local-api.md and give back what the engine sent", async () => {
  answers.push(
    { status: 200, body: overviewMtd },
    { status: 200, body: yearGrid },
    { status: 200, body: calendarMonth },
    { status: 200, body: calendarMonth },
    { status: 200, body: byGroup },
    { status: 200, body: byCategory },
    { status: 200, body: income },
    { status: 200, body: recurring },
    { status: 200, body: categoryChoices },
    { status: 200, body: { others: 34 } },
    { status: 200, body: toSortPage },
  );

  expect(await getOverview("YTD")).toEqual(overviewMtd);
  expect(await getYearGrid()).toEqual(yearGrid);
  expect(await getCalendar()).toEqual(calendarMonth);
  await getCalendar("2026-11");
  expect(await getByCategory({ kind: "group", id: 3 })).toEqual(byGroup);
  await getByCategory({ kind: "category", id: 15 });
  expect(await getIncome()).toEqual(income);
  expect(await getRecurring()).toEqual(recurring);
  expect(await getCategories()).toEqual(categoryChoices);
  expect(await ruleReach(596, 15)).toBe(34);
  expect(await listTransactions(null, 2, "to_sort")).toEqual(toSortPage);

  expect(sent.map(({ method, path }) => `${method} ${path}`)).toEqual([
    "GET /api/overview?period=ytd",
    "GET /api/cash-flow/year-grid",
    "GET /api/cash-flow/calendar",
    "GET /api/cash-flow/calendar?month=2026-11",
    "GET /api/cash-flow/by-category?group=3",
    "GET /api/cash-flow/by-category?category=15",
    "GET /api/cash-flow/income",
    "GET /api/cash-flow/recurring",
    "GET /api/categories",
    "GET /api/categories/transactions/596/reach?category=15",
    "GET /api/transactions?page=2&show=to_sort",
  ]);
});

test("the owner's category changes are local records with the bodies the engine expects", async () => {
  answers.push(
    { status: 204 },
    { status: 204 },
    { status: 201, body: { id: 17 } },
    { status: 204 },
    { status: 201, body: { id: 78 } },
    { status: 204 },
    { status: 204 },
    { status: 204 },
    { status: 204 },
    { status: 204 },
  );

  await setTransactionCategory(596, 15, true);
  await setTransactionCategory(597, null, false);
  expect(await addGroup("Boat", "spending")).toBe(17);
  await changeGroup(17, { position: 2 });
  expect(await addCategory(17, "Moorings")).toBe(78);
  await renameCategory(78, "Mooring fees");
  await setCategorySettings(78, { essential: true, everyday: false });
  await removeVendorRule(1);
  await matchBankLabel("TRAVEL/FLIGHTS", null);
  await markVendor("Tunebox", "one_time");

  expect(sent).toEqual([
    { method: "PUT", path: "/api/categories/transactions/596", body: { category_id: 15, every_time: true } },
    { method: "PUT", path: "/api/categories/transactions/597", body: { category_id: null, every_time: false } },
    { method: "POST", path: "/api/categories/groups", body: { name: "Boat", counts_as: "spending" } },
    { method: "PUT", path: "/api/categories/groups/17", body: { position: 2 } },
    { method: "POST", path: "/api/categories", body: { group_id: 17, name: "Moorings" } },
    { method: "PUT", path: "/api/categories/78", body: { name: "Mooring fees" } },
    { method: "PUT", path: "/api/categories/78", body: { essential: true, everyday: false } },
    { method: "DELETE", path: "/api/categories/vendor-rules/1", body: undefined },
    { method: "PUT", path: "/api/categories/bank-labels/TRAVEL%2FFLIGHTS", body: { category_id: null } },
    { method: "PUT", path: "/api/recurring/vendors", body: { vendor: "Tunebox", decision: "one_time" } },
  ]);
});

test("a name already used is refused in the engine's own words", async () => {
  answers.push({ status: 409, body: { detail: "There is already a group called Food." } });

  const refusal = await addGroup("food", "spending").catch((error: unknown) => error);

  expect(refusal).toBeInstanceOf(Refusal);
  expect((refusal as Refusal).code).toBe(409);
  expect((refusal as Refusal).message).toBe("There is already a group called Food.");
});

test("the investment requests go to the addresses of docs/local-api.md and give back what the engine sent", async () => {
  answers.push(
    { status: 200, body: holdingsView },
    { status: 200, body: holdingsView },
    { status: 200, body: holdingOpened },
    { status: 200, body: performance },
    { status: 200, body: performance },
    { status: 200, body: tradesSample },
    { status: 200, body: tradesSample },
    { status: 204 },
    { status: 204 },
    { status: 200, body: taxRates },
    { status: 200, body: { ...taxRates, long_term: "20" } },
    { status: 200, body: taxRates },
  );

  expect(await getInvestmentHoldings()).toEqual(holdingsView);
  await getInvestmentHoldings("brokerage", "account");
  expect(await getHolding(2, "retirement")).toEqual(holdingOpened);
  expect(await getPerformance()).toEqual(performance);
  await getPerformance("YTD", "9");
  expect(await getTrades()).toEqual(tradesSample);
  await getTrades("brokerage", "long", "2025");
  expect(await setInvestmentType(5, "retirement")).toBeUndefined();
  expect(await setInvestmentType(5, null)).toBeUndefined();
  expect(await getTaxRates()).toEqual(taxRates);
  expect((await setTaxRates({ income: "22", long_term: "20", state: "5" })).long_term).toBe("20");
  expect(await setTaxRates("defaults")).toEqual(taxRates);

  expect(sent).toEqual([
    { method: "GET", path: "/api/investments/holdings?accounts=all&by=holding", body: undefined },
    { method: "GET", path: "/api/investments/holdings?accounts=brokerage&by=account", body: undefined },
    { method: "GET", path: "/api/investments/holdings/2?accounts=retirement", body: undefined },
    { method: "GET", path: "/api/investments/performance?period=2Y&accounts=all", body: undefined },
    { method: "GET", path: "/api/investments/performance?period=YTD&accounts=9", body: undefined },
    { method: "GET", path: "/api/investments/trades?accounts=all&term=any&sold=last-2-years", body: undefined },
    { method: "GET", path: "/api/investments/trades?accounts=brokerage&term=long&sold=2025", body: undefined },
    { method: "PUT", path: "/api/accounts/5/investment-type", body: { type: "retirement" } },
    { method: "PUT", path: "/api/accounts/5/investment-type", body: { type: null } },
    { method: "GET", path: "/api/settings/tax-rates", body: undefined },
    { method: "PUT", path: "/api/settings/tax-rates", body: { income: "22", long_term: "20", state: "5" } },
    { method: "PUT", path: "/api/settings/tax-rates", body: { defaults: true } },
  ]);
});

test("the projections requests go to the addresses of docs/local-api.md and give back what the engine sent", async () => {
  answers.push(
    { status: 200, body: monthly },
    { status: 200, body: longTerm },
    { status: 200, body: assumptions },
    { status: 200, body: { ...assumptions, inflation: "3" } },
    { status: 200, body: assumptions },
  );

  expect(await getMonthly()).toEqual(monthly);
  expect(await getLongTerm()).toEqual(longTerm);
  expect(await getAssumptions()).toEqual(assumptions);
  expect((await setAssumptions({ ...assumptionDefaults, inflation: "3" })).inflation).toBe("3");
  expect(await setAssumptions("defaults")).toEqual(assumptions);

  expect(sent).toEqual([
    { method: "GET", path: "/api/projections/monthly", body: undefined },
    { method: "GET", path: "/api/projections/long-term", body: undefined },
    { method: "GET", path: "/api/settings/assumptions", body: undefined },
    { method: "PUT", path: "/api/settings/assumptions", body: { ...assumptionDefaults, inflation: "3" } },
    { method: "PUT", path: "/api/settings/assumptions", body: { defaults: true } },
  ]);
});

test("the history requests go to the addresses of docs/local-api.md, and a file is sent as its bytes in base64", async () => {
  answers.push({ status: 200, body: history }, { status: 200, body: importResult }, { status: 204 });
  // "OFX" then 0xE9, an é in Windows-1252: the bytes go as they are, not as text.
  const file = new Blob([new Uint8Array([0x4f, 0x46, 0x58, 0xe9])]);

  expect(await getHistory()).toEqual(history);
  expect(await importStatement(file)).toEqual(importResult);
  expect(await removeImport(1)).toBeUndefined();

  expect(sent).toEqual([
    { method: "GET", path: "/api/accounts/history", body: undefined },
    { method: "POST", path: "/api/accounts/history/imports", body: { file: "T0ZY6Q==" } },
    { method: "DELETE", path: "/api/accounts/history/imports/1", body: undefined },
  ]);
});

test("the assets and real estate requests go to the addresses of docs/local-api.md and give back what the engine sent", async () => {
  const fields: PropertyFields = {
    name: "Home",
    use: "primary",
    street: "100 Demo Lane",
    city: "Exampleton",
    state: "ZZ",
    zip: "00000",
    value_source: "rentcast",
    beds: 3,
    baths: "2",
    square_feet: 1850,
    bought_in: "2018-05",
    own_value_minor: null,
    loan_account_id: 7,
  };
  answers.push(
    { status: 200, body: netWorthSample },
    { status: 200, body: { ...netWorthSample, period: "All" } },
    { status: 200, body: debtsSample },
    { status: 200, body: propertiesSample },
    { status: 201, body: { id: 3 } },
    { status: 204 },
    { status: 204 },
  );

  expect(await getNetWorth()).toEqual(netWorthSample);
  expect((await getNetWorth("All")).period).toBe("All");
  expect(await getDebts()).toEqual(debtsSample);
  expect(await getProperties()).toEqual(propertiesSample);
  expect(await addProperty(fields)).toBe(3);
  expect(await changeProperty(3, { ...fields, value_source: "own", own_value_minor: 45000000 })).toBeUndefined();
  expect(await removeProperty(3)).toBeUndefined();

  expect(sent).toEqual([
    { method: "GET", path: "/api/assets/net-worth?period=2Y", body: undefined },
    { method: "GET", path: "/api/assets/net-worth?period=All", body: undefined },
    { method: "GET", path: "/api/assets/debts", body: undefined },
    { method: "GET", path: "/api/properties", body: undefined },
    { method: "POST", path: "/api/properties", body: fields },
    {
      method: "PUT",
      path: "/api/properties/3",
      body: { ...fields, value_source: "own", own_value_minor: 45000000 },
    },
    { method: "DELETE", path: "/api/properties/3", body: undefined },
  ]);
});

test("a refused property carries the engine's own words", async () => {
  answers.push({ status: 400, body: { detail: "A ZIP code is 5 digits." } });

  const refusal = await getProperties().catch((error: unknown) => error);

  expect(refusal).toMatchObject({ code: 400, message: "A ZIP code is 5 digits." });
});

test("the Register's search, categories and sort, and the Trades search and gain choice, go in the address", async () => {
  answers.push(
    { status: 200, body: transactionPage },
    { status: 200, body: transactionPage },
    { status: 200, body: transactionPage },
    { status: 200, body: tradesSample },
    { status: 200, body: tradesSample },
  );

  await listTransactions(null, 1, "all", null, { q: "  farmers & market ", categories: [3, 15], sort: "category", order: "asc" });
  await listTransactions(7, 2, "to_sort", null, { q: "", categories: [], sort: "date", order: "desc" });
  await listTransactions(null, 1, "all", { key: "oakwood", direction: "out" }, { sort: "amount" });
  await getTrades("all", "any", "last-2-years", { q: "intc", gain: "losses" });
  await getTrades("all", "any", "last-2-years", { q: " ", gain: "any" });

  expect(sent.map(({ path }) => path)).toEqual([
    "/api/transactions?page=1&q=farmers%20%26%20market&categories=3,15&sort=category&order=asc",
    "/api/accounts/7/transactions?page=2&show=to_sort&order=desc",
    "/api/transactions?page=1&vendor=oakwood&direction=out&sort=amount",
    "/api/investments/trades?accounts=all&term=any&sold=last-2-years&q=intc&gain=losses",
    "/api/investments/trades?accounts=all&term=any&sold=last-2-years",
  ]);
});
