// The one place the screen talks to the engine (requirement 5.5).
// Every other screen file gets its data by calling the functions here.
// Paths are relative, so the screen works wherever the engine serves it:
// a browser tab today, its own window later.

export interface Status {
  app: string;
  version: string;
  profile: string | null;
}

export interface ProfileList {
  profiles: string[];
  open: string | null;
}

const TIMEOUT_MS = 5000;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const response = await fetch(`/api/${path}`, {
      ...init,
      signal: controller.signal,
      headers: { "Content-Type": "application/json" },
    });
    const body = await response.json();
    if (!response.ok) {
      throw new Error(body.detail ?? `Request failed (${response.status})`);
    }
    return body as T;
  } finally {
    clearTimeout(timer);
  }
}

export function getStatus(): Promise<Status> {
  return request<Status>("status");
}

export function listProfiles(): Promise<ProfileList> {
  return request<ProfileList>("profiles");
}

export function createProfile(name: string): Promise<ProfileList> {
  return request<ProfileList>("profiles", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function openProfile(name: string): Promise<ProfileList> {
  return request<ProfileList>("profiles/open", {
    method: "PUT",
    body: JSON.stringify({ name }),
  });
}
