// The screen's one data client against a stand-in engine: each request of
// docs/local-api.md, and a refusal the screens can read.

import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  accounts,
  connections,
  connectionsWaiting,
  holdings,
  transactionPage,
} from "../fixtures/sample";
import {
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
} from "./client";

const STATUS = {
  app: "Household",
  version: "0.1.0",
  profile: "home",
  locked: null,
  recovery_key_waiting: false,
  backup: { newest: "2026-12-13T10:15:00Z", missed: null },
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
