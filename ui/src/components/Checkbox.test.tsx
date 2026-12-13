import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Checkbox } from "./Checkbox";

afterEach(cleanup);

test("the box is found by its sentence and reports being ticked", () => {
  const onChange = vi.fn();
  render(<Checkbox label="I have saved this key." checked={false} onChange={onChange} />);

  const box = screen.getByRole("checkbox", { name: "I have saved this key." }) as HTMLInputElement;
  expect(box.checked).toBe(false);
  fireEvent.click(box);
  expect(onChange.mock.calls).toEqual([[true]]);
});

test("clicking the sentence ticks the box", () => {
  const onChange = vi.fn();
  render(<Checkbox label="I have saved this key." checked={false} onChange={onChange} />);

  fireEvent.click(screen.getByText("I have saved this key."));
  expect(onChange.mock.calls).toEqual([[true]]);
});
