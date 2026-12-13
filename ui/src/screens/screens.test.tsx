// The five screens shown on the plate, each on its own with stand-in actions:
// what each sends, and what each says when it is refused.

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Refusal } from "../api/client";
import { DEMO_HINT, profileNames, RECOVERY_KEY } from "../fixtures/sample";
import { LockedScreen } from "./LockedScreen";
import { NewProfileScreen } from "./NewProfileScreen";
import { RecoveryKeyScreen } from "./RecoveryKeyScreen";
import { ResetPasswordScreen } from "./ResetPasswordScreen";
import { SignInScreen } from "./SignInScreen";

afterEach(cleanup);

const LIST = { profiles: profileNames, last_used: null, demo: DEMO_HINT };

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function choose(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
}

function field(label: string) {
  return screen.getByLabelText(label) as HTMLInputElement;
}

// -- sign in ---------------------------------------------------------------------

test("sign in: Enter sends the chosen profile and the password", async () => {
  const onSignIn = vi.fn().mockResolvedValue(undefined);
  render(<SignInScreen list={LIST} onSignIn={onSignIn} onForgot={() => {}} onNewProfile={() => {}} />);

  expect((screen.getByLabelText("Profile") as HTMLSelectElement).value, "the first, with none used last").toBe("home");
  fireEvent.change(screen.getByLabelText("Profile"), { target: { value: "parents" } });
  type("Password", "an invented phrase");
  fireEvent.submit(field("Password").closest("form")!);

  await vi.waitFor(() => expect(onSignIn.mock.calls).toEqual([["parents", "an invented phrase"]]));
  await vi.waitFor(() => expect(field("Password").value).toBe(""));
});

test("sign in: the links say which profile the password was forgotten for", () => {
  const onForgot = vi.fn();
  const onNewProfile = vi.fn();
  render(<SignInScreen list={LIST} onSignIn={async () => {}} onForgot={onForgot} onNewProfile={onNewProfile} />);

  fireEvent.change(screen.getByLabelText("Profile"), { target: { value: "parents" } });
  choose("Forgot the password?");
  choose("New profile");

  expect(onForgot.mock.calls).toEqual([["parents"]]);
  expect(onNewProfile).toHaveBeenCalledTimes(1);
});

test("sign in: an engine that does not answer is said in words", async () => {
  const onSignIn = vi.fn().mockRejectedValue(new TypeError("Failed to fetch"));
  render(<SignInScreen list={LIST} onSignIn={onSignIn} onForgot={() => {}} onNewProfile={() => {}} />);

  type("Password", "an invented phrase");
  choose("Sign in");

  expect((await screen.findByRole("alert")).textContent).toContain("The engine did not answer. Try again.");
  expect((screen.getByRole("button", { name: "Sign in" }) as HTMLButtonElement).disabled).toBe(false);
});

test("sign in: every field asks the browser not to remember it, and nothing is posted", () => {
  const { container } = render(
    <SignInScreen list={LIST} onSignIn={async () => {}} onForgot={() => {}} onNewProfile={() => {}} />,
  );

  const form = container.querySelector("form")!;
  expect(form.getAttribute("autocomplete")).toBe("off");
  expect(form.getAttribute("action"), "the form has nowhere to post to").toBeNull();
  expect(form.getAttribute("method")).toBeNull();
  for (const control of Array.from(form.querySelectorAll("input, select"))) {
    expect(control.getAttribute("autocomplete")).toBe("off");
    expect(control.getAttribute("name")).toBeNull();
  }
});

// -- locked ----------------------------------------------------------------------

test("locked: names the profile, sends the password, and offers the two ways out", async () => {
  const onUnlock = vi.fn().mockRejectedValue(new Refusal(403, "That password does not open the home profile.", 2));
  const onForgot = vi.fn();
  const onSwitch = vi.fn();
  render(<LockedScreen profile="home" onUnlock={onUnlock} onForgot={onForgot} onSwitch={onSwitch} />);

  expect(screen.getByRole("heading", { level: 2, name: "home is locked" })).toBeTruthy();
  type("Password", "not the password");
  choose("Unlock");

  const notice = await screen.findByRole("alert");
  expect(notice.textContent).toContain("That password does not open the home profile.");
  expect(notice.textContent).toContain("You can try again in 2 seconds.");
  expect(onUnlock.mock.calls).toEqual([["not the password"]]);
  expect(field("Password").getAttribute("aria-invalid")).toBe("true");
  expect((screen.getByRole("button", { name: "Try again in 2 s" }) as HTMLButtonElement).disabled).toBe(true);

  choose("Forgot the password?");
  choose("Switch profile");
  expect(onForgot).toHaveBeenCalledTimes(1);
  expect(onSwitch).toHaveBeenCalledTimes(1);
});

// -- new profile -----------------------------------------------------------------

function fillNewProfile(name: string, password: string, again = password) {
  type("Name", name);
  type("Password", password);
  type("Password again", again);
  choose("Create profile");
}

test("new profile: states the two rules under their fields and nothing else", () => {
  render(<NewProfileScreen onCreate={async () => {}} onBack={() => {}} />);

  expect(field("Name").getAttribute("aria-describedby")).toBe(
    screen.getByText("Letters, digits, hyphen and underscore.").id,
  );
  expect(field("Password").getAttribute("aria-describedby")).toBe(screen.getByText("At least 12 characters.").id);
  expect(field("Password again").getAttribute("aria-describedby")).toBeNull();
  expect(field("Password").type).toBe("password");
  expect(field("Password again").type).toBe("password");
  expect(screen.queryByRole("alert")).toBeNull();
});

test("new profile: two different passwords are caught before anything is sent", () => {
  const onCreate = vi.fn();
  render(<NewProfileScreen onCreate={onCreate} onBack={() => {}} />);

  fillNewProfile("home", "an invented phrase", "an invented phrasee");

  expect(screen.getByRole("alert").textContent).toContain("The two passwords are not the same.");
  expect(field("Password again").getAttribute("aria-invalid")).toBe("true");
  expect(onCreate).not.toHaveBeenCalled();
});

test.each([
  [new Refusal(400, "A password is at least 12 characters."), "Password"],
  [new Refusal(400, "A profile name is 1 to 40 characters: letters, digits, hyphen and underscore."), "Name"],
  [new Refusal(409, "A profile named 'home' already exists."), "Name"],
])("new profile: the engine's refusal is shown and its field marked (%#)", async (refusal, label) => {
  const onCreate = vi.fn().mockRejectedValue(refusal);
  render(<NewProfileScreen onCreate={onCreate} onBack={() => {}} />);

  fillNewProfile("home", "short");

  expect((await screen.findByRole("alert")).textContent).toContain(refusal.message);
  expect(onCreate.mock.calls).toEqual([["home", "short"]]);
  for (const other of ["Name", "Password", "Password again"]) {
    expect(field(other).getAttribute("aria-invalid"), other).toBe(other === label ? "true" : null);
  }
  // The person can correct it and try again.
  expect((screen.getByRole("button", { name: "Create profile" }) as HTMLButtonElement).disabled).toBe(false);
});

test("new profile: the way back is offered only when there is a profile to sign in to", () => {
  const onBack = vi.fn();
  const { rerender } = render(<NewProfileScreen onCreate={async () => {}} onBack={onBack} />);
  choose("Back to sign in");
  expect(onBack).toHaveBeenCalledTimes(1);

  rerender(<NewProfileScreen onCreate={async () => {}} />);
  expect(screen.queryByRole("button", { name: "Back to sign in" })).toBeNull();
});

// -- recovery key ----------------------------------------------------------------

test("recovery key: the tick box enables Continue", async () => {
  const onContinue = vi.fn().mockResolvedValue(undefined);
  render(
    <RecoveryKeyScreen profile="home" recoveryKey={RECOVERY_KEY} onCopy={async () => {}} onContinue={onContinue} />,
  );

  expect(screen.getByRole("heading", { level: 2, name: "Recovery key for home" })).toBeTruthy();
  const proceed = screen.getByRole("button", { name: "Continue" }) as HTMLButtonElement;
  expect(proceed.disabled).toBe(true);
  fireEvent.click(proceed);
  expect(onContinue).not.toHaveBeenCalled();

  const saved = screen.getByRole("checkbox", { name: "I have saved this key. It will not be shown again." });
  fireEvent.click(saved);
  expect(proceed.disabled).toBe(false);
  fireEvent.click(saved);
  expect(proceed.disabled, "unticked again").toBe(true);
  fireEvent.click(saved);
  fireEvent.click(proceed);

  await vi.waitFor(() => expect(onContinue).toHaveBeenCalledTimes(1));
});

test("recovery key: Copy asks the engine and Print prints, and neither needs the tick box", async () => {
  const onCopy = vi.fn().mockResolvedValue(undefined);
  const onPrint = vi.fn();
  const clipboard = vi.fn();
  vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText: clipboard } });
  render(
    <RecoveryKeyScreen
      profile="home"
      recoveryKey={RECOVERY_KEY}
      onCopy={onCopy}
      onContinue={async () => {}}
      onPrint={onPrint}
    />,
  );

  choose("Copy");
  expect(await screen.findByRole("button", { name: "Copied" })).toBeTruthy();
  expect(onCopy).toHaveBeenCalledTimes(1);
  expect(clipboard, "the screen itself puts nothing on the clipboard").not.toHaveBeenCalled();
  choose("Print");
  expect(onPrint).toHaveBeenCalledTimes(1);
  vi.unstubAllGlobals();
});

test("recovery key: Print uses the browser's own print when nothing else is given", () => {
  const print = vi.spyOn(window, "print").mockImplementation(() => {});
  render(
    <RecoveryKeyScreen profile="home" recoveryKey={RECOVERY_KEY} onCopy={async () => {}} onContinue={async () => {}} />,
  );

  choose("Print");

  expect(print).toHaveBeenCalledTimes(1);
  print.mockRestore();
});

test("recovery key: a refused Copy is said in words", async () => {
  const onCopy = vi.fn().mockRejectedValue(new Refusal(503, "The clipboard is in use by another program. Try again."));
  render(<RecoveryKeyScreen profile="home" recoveryKey={RECOVERY_KEY} onCopy={onCopy} onContinue={async () => {}} />);

  choose("Copy");

  expect((await screen.findByRole("alert")).textContent).toContain("The clipboard is in use by another program.");
  expect(screen.getByRole("button", { name: "Copy" })).toBeTruthy();
});

test("recovery key: after a reload the key is not on the screen, and Copy still reaches it", () => {
  render(<RecoveryKeyScreen profile="home" recoveryKey={null} onCopy={async () => {}} onContinue={async () => {}} />);

  expect(screen.queryByRole("group")).toBeNull();
  expect((screen.getByRole("button", { name: "Copy" }) as HTMLButtonElement).disabled).toBe(false);
  expect((screen.getByRole("button", { name: "Print" }) as HTMLButtonElement).disabled).toBe(true);
});

// -- reset password --------------------------------------------------------------

function fillNewPassword(password: string, again = password) {
  type("New password", password);
  type("New password again", again);
  choose("Set new password");
}

test("reset: sends the recovery key and the new password", async () => {
  const onReset = vi.fn().mockResolvedValue(undefined);
  render(<ResetPasswordScreen profile="home" onReset={onReset} onBack={() => {}} />);

  expect(screen.getByRole("heading", { level: 2, name: "Reset the password for home" })).toBeTruthy();
  expect(field("Recovery key").type, "shown as typed, so it can be checked against the paper").toBe("text");
  expect(field("New password").getAttribute("aria-describedby")).toBe(screen.getByText("At least 12 characters.").id);
  type("Recovery key", RECOVERY_KEY);
  fillNewPassword("another invented phrase");

  await vi.waitFor(() =>
    expect(onReset.mock.calls).toEqual([["another invented phrase", { recoveryKey: RECOVERY_KEY }]]),
  );
});

test("reset: the Windows account is the other way in, and can be switched back", async () => {
  const onReset = vi.fn().mockResolvedValue(undefined);
  render(<ResetPasswordScreen profile="home" onReset={onReset} onBack={() => {}} />);
  expect(screen.getByText("(this PC only)")).toBeTruthy();

  choose("No recovery key? Use my Windows account");
  expect(screen.queryByLabelText("Recovery key")).toBeNull();
  choose("Use the recovery key");
  expect(screen.getByLabelText("Recovery key")).toBeTruthy();
  choose("No recovery key? Use my Windows account");
  fillNewPassword("another invented phrase");

  await vi.waitFor(() =>
    expect(onReset.mock.calls).toEqual([["another invented phrase", { windowsAccount: true }]]),
  );
});

test("reset: two different passwords are caught before anything is sent", () => {
  const onReset = vi.fn();
  render(<ResetPasswordScreen profile="home" onReset={onReset} onBack={() => {}} />);

  type("Recovery key", RECOVERY_KEY);
  fillNewPassword("another invented phrase", "another invented frase");

  expect(screen.getByRole("alert").textContent).toContain("The two passwords are not the same.");
  expect(field("New password again").getAttribute("aria-invalid")).toBe("true");
  expect(onReset).not.toHaveBeenCalled();
});

test.each([
  [new Refusal(403, "That recovery key does not open the profile."), "Recovery key"],
  [new Refusal(400, "A recovery key is 8 groups of 4 characters. This one has 31."), "Recovery key"],
  [new Refusal(400, "A password is at least 12 characters."), "New password"],
  [new Refusal(503, "A safety copy of home could not be made, so nothing was changed."), null],
  [new Refusal(409, "The profile 'home' is open in another copy of the app. Lock or close that copy first."), null],
])("reset: the engine's refusal is shown and its field marked (%#)", async (refusal, label) => {
  const onReset = vi.fn().mockRejectedValue(refusal);
  render(<ResetPasswordScreen profile="home" onReset={onReset} onBack={() => {}} />);

  type("Recovery key", "not the key");
  fillNewPassword("another invented phrase");

  expect((await screen.findByRole("alert")).textContent).toContain(refusal.message);
  for (const other of ["Recovery key", "New password", "New password again"]) {
    expect(field(other).getAttribute("aria-invalid"), other).toBe(other === label ? "true" : null);
  }
  expect((screen.getByRole("button", { name: "Set new password" }) as HTMLButtonElement).disabled).toBe(false);
});

test.each([
  "Windows did not confirm that it is you, so the password was not changed.",
  "This PC's Windows account cannot open the profile. Use the recovery key.",
])("reset: a refusal of the Windows account is shown (%#)", async (message) => {
  const onReset = vi.fn().mockRejectedValue(new Refusal(403, message));
  render(<ResetPasswordScreen profile="home" onReset={onReset} onBack={() => {}} />);

  choose("No recovery key? Use my Windows account");
  fillNewPassword("another invented phrase");

  expect((await screen.findByRole("alert")).textContent).toContain(message);
  // Going back to the recovery key clears the message.
  choose("Use the recovery key");
  expect(screen.queryByRole("alert")).toBeNull();
});

test("reset: the way back", () => {
  const onBack = vi.fn();
  render(<ResetPasswordScreen profile="home" onReset={async () => {}} onBack={onBack} />);

  choose("Back to sign in");

  expect(onBack).toHaveBeenCalledTimes(1);
});
