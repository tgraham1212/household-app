// Requirement 11.9: one drop-down of the owner's categories, groups as headings.

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { startingGroups } from "../fixtures/sample";
import { CategorySelect } from "./CategorySelect";

afterEach(cleanup);

test("lists each group as a heading with its categories beneath", () => {
  const { container } = render(
    <CategorySelect label="Category" groups={startingGroups} value={null} onChange={() => {}} noneLabel="To sort" />,
  );

  const headings = [...container.querySelectorAll("optgroup")].map((group) => group.label);
  expect(headings).toHaveLength(16);
  expect(headings[0]).toBe("Housing");
  const food = container.querySelector('optgroup[label="Food"]');
  expect([...(food?.querySelectorAll("option") ?? [])].map((option) => option.textContent)).toEqual([
    "Groceries",
    "Dining out",
    "Fast food & coffee",
  ]);
  expect((screen.getByRole("combobox", { name: "Category" }) as HTMLSelectElement).value).toBe("");
});

test("reports a category, a whole group or To sort", () => {
  const onChange = vi.fn();
  const food = startingGroups.find((group) => group.name === "Food")!;
  render(
    <CategorySelect
      label="Category"
      groups={startingGroups}
      value={{ kind: "category", id: food.categories[0].id }}
      onChange={onChange}
      wholeGroups
      noneLabel="To sort"
    />,
  );
  const select = screen.getByRole("combobox", { name: "Category" });
  expect(screen.getByRole("option", { name: "All of Food" })).toBeTruthy();

  fireEvent.change(select, { target: { value: `category:${food.categories[1].id}` } });
  fireEvent.change(select, { target: { value: `group:${food.id}` } });
  fireEvent.change(select, { target: { value: "" } });

  expect(onChange.mock.calls).toEqual([
    [{ kind: "category", id: food.categories[1].id }],
    [{ kind: "group", id: food.id }],
    [null],
  ]);
});

test("offers no whole groups and no To sort unless asked", () => {
  render(
    <CategorySelect label="Category" groups={startingGroups} value={{ kind: "category", id: 1 }} onChange={() => {}} />,
  );

  expect(screen.queryByRole("option", { name: /^All of/ })).toBeNull();
  expect(screen.queryByRole("option", { name: "To sort" })).toBeNull();
});

test("with nothing chosen yet and no To sort, says Choose and cannot go back to it", () => {
  render(<CategorySelect label="Category" groups={startingGroups} value={null} onChange={() => {}} />);

  expect(screen.queryByRole("option", { name: "To sort" })).toBeNull();
  const prompt = screen.getByRole("option", { name: "Choose" }) as HTMLOptionElement;
  expect(prompt.selected).toBe(true);
  expect(prompt.disabled).toBe(true);
});
