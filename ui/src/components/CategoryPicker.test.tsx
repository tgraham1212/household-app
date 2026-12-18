// A transaction's category, picked in place (requirement 11.38, design Decisions 2 to 4).

import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { CategoryPicker, type CategoryPickerProps } from "./CategoryPicker";

afterEach(cleanup);

const GROUPS = [
  { id: 1, name: "Food", categories: [{ id: 11, name: "Groceries" }, { id: 12, name: "Dining out" }] },
  { id: 2, name: "Fun", categories: [{ id: 21, name: "Books" }, { id: 22, name: "Games" }, { id: 23, name: "Gym" }] },
];

function draw(props: Partial<CategoryPickerProps> = {}) {
  const onPick = vi.fn();
  const onReach = vi.fn(async (_categoryId: number) => 4);
  render(
    <CategoryPicker
      label="Category of Noodle Garden, 11 Dec 2026"
      vendor="Noodle Garden"
      current={{ id: 12, name: "Dining out" }}
      groups={GROUPS}
      onPick={onPick}
      onReach={onReach}
      {...props}
    />,
  );
  const button = screen.getByRole("button", { name: /Category of Noodle Garden/ });
  return { onPick, onReach, button };
}

const list = () => screen.getByRole("listbox");
const active = () => document.getElementById(list().getAttribute("aria-activedescendant")!)!;

test("a click opens the list and a pick saves once, with the box's state", () => {
  const { onPick, button } = draw();
  expect(button.textContent).toContain("Dining out");
  expect(button.getAttribute("aria-haspopup")).toBe("listbox");
  expect(button.getAttribute("aria-expanded")).toBe("false");
  fireEvent.click(button);
  expect(button.getAttribute("aria-expanded")).toBe("true");
  // The groups are named, with their categories beneath.
  expect(screen.getByRole("group", { name: "Food" })).toBeTruthy();
  expect(screen.getByRole("group", { name: "Fun" })).toBeTruthy();
  expect(screen.getAllByRole("option").map((option) => option.textContent)).toEqual([
    "Groceries",
    "Dining out",
    "Books",
    "Games",
    "Gym",
  ]);
  // The current category is the one marked and active.
  expect(screen.getByRole("option", { name: "Dining out" }).getAttribute("aria-selected")).toBe("true");
  expect(active().textContent).toBe("Dining out");
  fireEvent.click(screen.getByRole("option", { name: "Groceries" }));
  expect(onPick).toHaveBeenCalledTimes(1);
  expect(onPick).toHaveBeenCalledWith(11, false);
  expect(screen.queryByRole("listbox")).toBeNull();
});

test("the keyboard moves, picks and closes", () => {
  const { onPick, button } = draw();
  fireEvent.keyDown(button, { key: "ArrowDown" });
  expect(document.activeElement).toBe(list());
  fireEvent.keyDown(list(), { key: "ArrowDown" });
  expect(active().textContent).toBe("Books");
  fireEvent.keyDown(list(), { key: "Home" });
  expect(active().textContent).toBe("Groceries");
  fireEvent.keyDown(list(), { key: "ArrowUp" });
  expect(active().textContent).toBe("Groceries");
  // A letter jumps to the next category starting with it, and round again.
  fireEvent.keyDown(list(), { key: "g" });
  expect(active().textContent).toBe("Games");
  fireEvent.keyDown(list(), { key: "g" });
  expect(active().textContent).toBe("Gym");
  fireEvent.keyDown(list(), { key: "g" });
  expect(active().textContent).toBe("Groceries");
  // Escape closes with nothing saved, and the focus goes back.
  fireEvent.keyDown(list(), { key: "Escape" });
  expect(screen.queryByRole("listbox")).toBeNull();
  expect(onPick).not.toHaveBeenCalled();
  expect(document.activeElement).toBe(button);
  // Open again: End, then Enter picks the last.
  fireEvent.keyDown(button, { key: "Enter" });
  fireEvent.keyDown(list(), { key: "End" });
  fireEvent.keyDown(list(), { key: "Enter" });
  expect(onPick).toHaveBeenCalledWith(23, false);
  expect(document.activeElement).toBe(button);
});

test("picking the current category, unticked, saves nothing", () => {
  const { onPick, button } = draw();
  fireEvent.click(button);
  fireEvent.click(screen.getByRole("option", { name: "Dining out" }));
  expect(onPick).not.toHaveBeenCalled();
  expect(screen.queryByRole("listbox")).toBeNull();
});

test("every time says how far it reaches, for the active category", async () => {
  const onReach = vi.fn(async (categoryId: number) => ({ 11: 0, 21: 1 })[categoryId] ?? 4);
  const { onPick, button } = draw({ onReach });
  fireEvent.click(button);
  const box = screen.getByRole("checkbox", { name: "Every time for Noodle Garden" });
  expect(screen.queryByText(/change/)).toBeNull();
  await act(async () => fireEvent.click(box));
  expect(onReach).toHaveBeenLastCalledWith(12);
  expect(screen.getByText("4 other transactions change too")).toBeTruthy();
  await act(async () => fireEvent.keyDown(list(), { key: "Home" }));
  expect(screen.getByText("No other transactions change")).toBeTruthy();
  await act(async () => fireEvent.keyDown(list(), { key: "b" }));
  expect(screen.getByText("1 other transaction changes too")).toBeTruthy();
  // Ticked, picking the current category is a rule, so it saves.
  fireEvent.click(screen.getByRole("option", { name: "Dining out" }));
  expect(onPick).toHaveBeenCalledWith(12, true);
});

test("a transaction to sort asks for a category, and To sort is not offered", () => {
  const { onPick, button } = draw({ current: null });
  expect(button.textContent).toContain("Choose a category");
  fireEvent.keyDown(button, { key: " " });
  expect(active().textContent).toBe("Groceries");
  expect(screen.queryByRole("option", { name: /To sort/ })).toBeNull();
  fireEvent.keyDown(list(), { key: "Enter" });
  expect(onPick).toHaveBeenCalledWith(11, false);
});

test("a click outside closes the list with nothing saved", () => {
  const { onPick, button } = draw();
  fireEvent.click(button);
  fireEvent.mouseDown(document.body);
  expect(screen.queryByRole("listbox")).toBeNull();
  expect(onPick).not.toHaveBeenCalled();
});

test("before the categories arrive the category is plain text", () => {
  render(
    <CategoryPicker
      label="Category of Noodle Garden"
      vendor="Noodle Garden"
      current={{ id: 12, name: "Dining out" }}
      groups={undefined}
      onPick={vi.fn()}
      onReach={vi.fn()}
    />,
  );
  expect(screen.queryByRole("button")).toBeNull();
  expect(screen.getByText("Dining out")).toBeTruthy();
});
