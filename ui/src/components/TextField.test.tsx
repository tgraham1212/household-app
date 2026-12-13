// Requirements 7.17, 7.18 and 2.12: a field states its rule, marks a wrong value, and asks not to be remembered.

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { TextField } from "./TextField";

afterEach(cleanup);

test("a field is found by its label and reports what is typed", () => {
  const onChange = vi.fn();
  render(<TextField label="Name" value="" onChange={onChange} />);

  const field = screen.getByLabelText("Name") as HTMLInputElement;
  expect(field.type).toBe("text");
  fireEvent.change(field, { target: { value: "home" } });
  expect(onChange.mock.calls).toEqual([["home"]]);
});

test("a rule is stated under the field and tied to it", () => {
  render(<TextField label="Password" kind="password" value="" onChange={() => {}} hint="At least 12 characters." />);

  const field = screen.getByLabelText("Password") as HTMLInputElement;
  expect(field.type).toBe("password");
  const hint = screen.getByText("At least 12 characters.");
  expect(field.getAttribute("aria-describedby")).toBe(hint.id);
});

test("a wrong value is marked for more than colour", () => {
  const { rerender } = render(<TextField label="Password" kind="password" value="" onChange={() => {}} />);
  expect(screen.getByLabelText("Password").getAttribute("aria-invalid")).toBeNull();

  rerender(<TextField label="Password" kind="password" value="" onChange={() => {}} wrong />);
  expect(screen.getByLabelText("Password").getAttribute("aria-invalid")).toBe("true");
});

test("the browser is asked not to remember what is typed", () => {
  render(
    <>
      <TextField label="Recovery key" value="" onChange={() => {}} />
      <TextField label="Password" kind="password" value="" onChange={() => {}} />
    </>,
  );

  for (const label of ["Recovery key", "Password"]) {
    const field = screen.getByLabelText(label);
    expect(field.getAttribute("autocomplete")).toBe("off");
    expect(field.getAttribute("spellcheck")).toBe("false");
    expect(field.getAttribute("name"), "a named field is one a browser files away").toBeNull();
  }
});
