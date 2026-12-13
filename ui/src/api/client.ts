// The one place the screen talks to the engine (requirement 5.5).
// Every other screen file gets its data by calling the functions here.
// Paths are relative, so the screen works wherever the engine serves it:
// a browser tab or the app's own window.
//
// The requests are listed in docs/local-api.md. Passwords and recovery keys
// are sent in the body of a request and kept nowhere by this file.

/** What the newest backup came to at this sign-in: one or the other is set. */
export interface BackupStatus {
  /** When the newest backup copy was made (UTC, ISO 8601). */
  newest: string | null;
  /** Why this sign-in made no copy. */
  missed: string | null;
}

export interface Status {
  app: string;
  version: string;
  /** The profile that is open, if one is. */
  profile: string | null;
  /** The profile that was locked, which the screen offers to unlock. */
  locked: string | null;
  /** A new profile's recovery key is waiting to be confirmed as saved. */
  recovery_key_waiting: boolean;
  backup: BackupStatus | null;
}

export interface ProfileList {
  profiles: string[];
  last_used: string | null;
  /** The demo profile's password is published; the sign-in screen states it. */
  demo: { name: string; password: string };
}

export interface CreatedProfile {
  name: string;
  /** Shown once. The engine returns it at no other time. */
  recovery_key: string;
}

/** The engine answered, and the answer was no. */
export class Refusal extends Error {
  /** The HTTP status code, as listed in docs/local-api.md. */
  readonly code: number;
  /** Seconds before another password will be looked at, when a wait is set. */
  readonly waitSeconds: number | null;

  constructor(code: number, message: string, waitSeconds: number | null = null) {
    super(message);
    this.name = "Refusal";
    this.code = code;
    this.waitSeconds = waitSeconds;
  }
}

const TIMEOUT_MS = 5000;
// Setting a password runs Argon2id twice and may write a safety copy first.
const SLOW_TIMEOUT_MS = 30000;

async function request<T>(path: string, init?: RequestInit, timeout = TIMEOUT_MS): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const response = await fetch(`/api/${path}`, {
      ...init,
      signal: controller.signal,
      headers: { "Content-Type": "application/json" },
    });
    if (response.status === 204) return undefined as T;
    const body = await response.json();
    if (!response.ok) {
      const wait = typeof body.wait_seconds === "number" ? body.wait_seconds : null;
      throw new Refusal(response.status, body.detail ?? `Request failed (${response.status})`, wait);
    }
    return body as T;
  } finally {
    clearTimeout(timer);
  }
}

function send<T>(method: string, path: string, body?: object, timeout?: number): Promise<T> {
  const init: RequestInit = { method };
  if (body !== undefined) init.body = JSON.stringify(body);
  return request<T>(path, init, timeout);
}

export function getStatus(): Promise<Status> {
  return request<Status>("status");
}

export function listProfiles(): Promise<ProfileList> {
  return request<ProfileList>("profiles");
}

/** Create a profile and open it. The answer carries its recovery key, once. */
export function createProfile(name: string, password: string): Promise<CreatedProfile> {
  return send<CreatedProfile>("POST", "profiles", { name, password }, SLOW_TIMEOUT_MS);
}

/** Sign in, or unlock: open the named profile with its password. */
export function signIn(name: string, password: string): Promise<Status> {
  return send<Status>("PUT", "profiles/open", { name, password }, SLOW_TIMEOUT_MS);
}

/** Lock: the engine closes the open profile. */
export function lock(): Promise<Status> {
  return send<Status>("DELETE", "profiles/open");
}

/** Ask the engine to put the waiting recovery key on the clipboard. No text is sent. */
export function copyRecoveryKey(): Promise<void> {
  return send<void>("POST", "profiles/open/recovery-key/copy");
}

/** The key has been saved; the engine forgets it. */
export function forgetRecoveryKey(): Promise<void> {
  return send<void>("DELETE", "profiles/open/recovery-key");
}

export type WayIn = { recoveryKey: string } | { windowsAccount: true };

/** Set a new password, given the recovery key or this PC's Windows account. */
export function setNewPassword(name: string, newPassword: string, wayIn: WayIn): Promise<Status> {
  const body =
    "recoveryKey" in wayIn
      ? { new_password: newPassword, recovery_key: wayIn.recoveryKey }
      : { new_password: newPassword, windows_account: true };
  return send<Status>("POST", `profiles/${encodeURIComponent(name)}/password`, body, SLOW_TIMEOUT_MS);
}
