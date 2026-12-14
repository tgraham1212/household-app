import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Button } from "./Button";

afterEach(cleanup);

test("a button reports a click, and does not send a form unless asked to", () => {
  const onClick = vi.fn();
  render(<Button onClick={onClick}>Copy</Button>);

  const button = screen.getByRole("button", { name: "Copy" }) as HTMLButtonElement;
  expect(button.type).toBe("button");
  fireEvent.click(button);
  expect(onClick).toHaveBeenCalledTimes(1);
});

test("a submit button sends its form", () => {
  const onSubmit = vi.fn((event: { preventDefault: () => void }) => event.preventDefault());
  render(
    <form onSubmit={onSubmit}>
      <Button kind="main" type="submit">
        Sign in
      </Button>
    </form>,
  );

  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(onSubmit).toHaveBeenCalledTimes(1);
});

test("a switched-off button does nothing", () => {
  const onClick = vi.fn();
  render(
    <Button kind="main" disabled onClick={onClick}>
      Try again in 8 s
    </Button>,
  );

  const button = screen.getByRole("button", { name: "Try again in 8 s" }) as HTMLButtonElement;
  expect(button.disabled).toBe(true);
  fireEvent.click(button);
  expect(onClick).not.toHaveBeenCalled();
});

test("a link-style action is still a button, so the keyboard reaches it", () => {
  render(<Button kind="link">Forgot the password?</Button>);

  expect(screen.getByRole("button", { name: "Forgot the password?" })).toBeTruthy();
});

test("a compact button is the shorter kind", () => {
  render(<Button compact>Recurring</Button>);

  expect(screen.getByRole("button", { name: "Recurring" }).className).toMatch(/compact/);
});
