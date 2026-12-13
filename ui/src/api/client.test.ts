// The screen's one data client against a stand-in engine: each request of
// docs/local-api.md, and a refusal the screens can read.

import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  copyRecoveryKey,
  createProfile,
  forgetRecoveryKey,
  getStatus,
  listProfiles,
  lock,
  Refusal,
  setNewPassword,
  signIn,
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
