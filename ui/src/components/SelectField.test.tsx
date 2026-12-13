import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { SelectField } from "./SelectField";

afterEach(cleanup);

test("lists the choices in order, shows the selected one and reports a new choice", () => {
  const onChange = vi.fn();
  render(<SelectField label="Profile" options={["home", "demo", "parents"]} value="demo" onChange={onChange} />);

  const list = screen.getByLabelText("Profile") as HTMLSelectElement;
  expect(within(list).getAllByRole("option").map((option) => option.textContent)).toEqual([
    "home",
    "demo",
    "parents",
  ]);
  expect(list.value).toBe("demo");
  expect(list.getAttribute("autocomplete")).toBe("off");

  fireEvent.change(list, { target: { value: "parents" } });
  expect(onChange.mock.calls).toEqual([["parents"]]);
});
