// Requirement 11.9: Settings lists groups, categories, vendor rules and bank labels.

import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Refusal, type BankLabel, type Categories, type VendorRule } from "../api/client";
import { categoryChoices, categoryRef } from "../fixtures/sample";
import { CategoriesScreen, type CategoriesScreenProps } from "./CategoriesScreen";
import { bankLabelWords } from "./views";

afterEach(cleanup);

// Four vendor rules and 19 bank labels, one of them sent to To sort.
const RULES: VendorRule[] = [
  ["Corner Market", "Groceries", 23],
  ["Cloudbox Storage", "Software & storage", 12],
  ["Payment to Rewards Card", "Card payments", 12],
  ["Harbor Grill", "Dining out", 9],
].map(([vendor, category, transactions], index) => ({
  id: index + 1,
  vendor: vendor as string,
  category: categoryRef(category as string),
  transactions: transactions as number,
  set_on: "2026-12-07",
}));

const LABELS: BankLabel[] = Array.from({ length: 19 }, (_, index) => ({
  label: `GENERAL_MERCHANDISE_SHOP_${String.fromCharCode(65 + index)}`,
  category: index === 18 ? null : categoryRef("Clothing"),
  own_match: index === 0,
  transactions: 19 - index,
}));

const CHOICES: Categories = { ...categoryChoices, vendor_rules: RULES, bank_labels: LABELS };

function show(choices: Categories = CHOICES, overrides: Partial<CategoriesScreenProps> = {}) {
  const done = () => Promise.resolve();
  const props: CategoriesScreenProps = {
    choices,
    onAddGroup: vi.fn(done),
    onChangeGroup: vi.fn(done),
    onAddCategory: vi.fn(done),
    onRenameCategory: vi.fn(done),
    onSetCategorySettings: vi.fn(done),
    onRemoveRule: vi.fn(done),
    onMatchLabel: vi.fn(done),
    ...overrides,
  };
  const view = render(<CategoriesScreen {...props} />);
  return { props, view };
}

// Queries by label and text: a role query over this many options is slow.
const tableNamed = (caption: string) => screen.getByText(caption, { selector: "caption" }).closest("table")!;
const groupTable = () => tableNamed("Groups and their categories");
// Each lookup searches the one panel it is about, not the whole screen.
const panel = (title: string) => within(screen.getByText(title, { selector: "h2" }).closest("section")!);
const groupsPanel = () => panel("Groups and categories");
const rulesPanel = () => panel("Vendor rules");
const labelsPanel = () => panel("Bank's labels");
const button = (name: string) => groupsPanel().getByText(name, { selector: "button" });
const alertText = () => document.querySelector("[role=alert]")?.textContent ?? "";
const groupNames = () =>
  within(groupTable())
    .getAllByRole("rowheader")
    .map((cell) => cell.textContent);

test("lists groups, categories, vendor rules and bank labels", { timeout: 30000 }, async () => {
  // The view is opened: 16 groups with their 77 categories, 4 rules with Remove, 19 labels.
  const { props, view } = show();
  expect(groupNames()).toHaveLength(16);
  expect(groupNames()[0]).toBe("Housing");
  const rows = within(groupTable()).getAllByRole("row").slice(1);
  const categoryCount = rows
    .map((row) => within(row).getAllByRole("cell")[1].textContent!.split(", ").length)
    .reduce((a, b) => a + b, 0);
  expect(categoryCount).toBe(77);
  expect(within(rows[0]).getByLabelText("What Housing counts as")).toHaveProperty(
    "value",
    "spending",
  );
  expect(groupsPanel().getByLabelText("What Transfers counts as")).toHaveProperty("value", "not_counted");
  expect(groupsPanel().getByText("16 groups, 77 categories")).toBeTruthy();

  const rules = within(tableNamed("Vendor rules")).getAllByRole("row").slice(1);
  expect(rules).toHaveLength(4);
  for (const rule of RULES) {
    expect(rulesPanel().getByLabelText(`Remove the rule for ${rule.vendor}`)).toBeTruthy();
  }
  await act(async () => {
    fireEvent.click(rulesPanel().getByLabelText("Remove the rule for Harbor Grill"));
  });
  expect(props.onRemoveRule).toHaveBeenCalledWith(4);

  const labelSelects = labelsPanel().getAllByLabelText(/^Category for /);
  expect(labelSelects).toHaveLength(19);
  expect(labelSelects.filter((select) => (select as HTMLSelectElement).value === "")).toHaveLength(1);
  expect(labelsPanel().getByText("19 seen in the last 12 months")).toBeTruthy();
  await act(async () => {
    fireEvent.change(labelSelects[18], { target: { value: `category:${categoryRef("Gifts").id}` } });
  });
  expect(props.onMatchLabel).toHaveBeenCalledWith(LABELS[18].label, categoryRef("Gifts").id);

  // A category is added: Grooming, last in Pets, and then offered everywhere categories are chosen.
  const pets = CHOICES.groups.find((group) => group.name === "Pets")!;
  fireEvent.click(groupsPanel().getByLabelText("Change Pets"));
  fireEvent.change(groupsPanel().getByLabelText("New category in Pets"), { target: { value: "Grooming" } });
  await act(async () => {
    fireEvent.click(button("Add category"));
  });
  expect(props.onAddCategory).toHaveBeenCalledWith(pets.id, "Grooming");
  expect((groupsPanel().getByLabelText("New category in Pets") as HTMLInputElement).value).toBe("");
  const withGrooming: Categories = {
    ...CHOICES,
    groups: CHOICES.groups.map((group) =>
      group.id === pets.id ? { ...group, categories: [...group.categories, { id: 78, name: "Grooming", essential: false, everyday: false }] } : group,
    ),
  };
  view.rerender(<CategoriesScreen {...props} choices={withGrooming} />);
  const petsRow = within(groupTable()).getByRole("rowheader", { name: "Pets" }).closest("tr")!;
  expect(within(petsRow).getAllByRole("cell")[1].textContent).toBe("Pet supplies, Vet, Grooming");
  const options = [...labelSelects[0].querySelectorAll("option")].map((option) => option.textContent);
  expect(options).toContain("Grooming");

  // A group is moved: Health above Transportation, then listed first of the two everywhere.
  const health = CHOICES.groups.find((group) => group.name === "Health")!;
  await act(async () => {
    fireEvent.click(groupsPanel().getByLabelText("Move Health up"));
  });
  expect(props.onChangeGroup).toHaveBeenCalledWith(health.id, { position: 4 });
  const moved = [...withGrooming.groups];
  const at = moved.findIndex((group) => group.id === health.id);
  [moved[at - 1], moved[at]] = [moved[at], moved[at - 1]];
  view.rerender(<CategoriesScreen {...props} choices={{ ...withGrooming, groups: moved }} />);
  expect(groupNames().indexOf("Health")).toBeLessThan(groupNames().indexOf("Transportation"));
  const headings = [...view.container.querySelectorAll("optgroup")].slice(0, 16).map((group) => group.label);
  expect(headings.indexOf("Health")).toBeLessThan(headings.indexOf("Transportation"));
  expect(groupsPanel().getByLabelText("Move Housing up")).toHaveProperty("disabled", true);

  // A name already used: the engine refuses and its words are shown; what was typed stays.
  const refuse = () => Promise.reject(new Refusal(409, "There is already a group called Food."));
  view.rerender(
    <CategoriesScreen {...props} choices={{ ...withGrooming, groups: moved }} onAddGroup={vi.fn(refuse)} />,
  );
  fireEvent.change(groupsPanel().getByLabelText("New group"), { target: { value: "food" } });
  await act(async () => {
    fireEvent.click(button("Add group"));
  });
  expect(alertText()).toContain("There is already a group called Food.");
  expect((groupsPanel().getByLabelText("New group") as HTMLInputElement).value).toBe("food");

  view.rerender(
    <CategoriesScreen
      {...props}
      choices={{ ...withGrooming, groups: moved }}
      onRenameCategory={vi.fn(() => Promise.reject(new Refusal(409, "There is already a category called Groceries.")))}
    />,
  );
  fireEvent.click(groupsPanel().getByLabelText("Change Food"));
  fireEvent.change(groupsPanel().getByLabelText("Category"), { target: { value: "Dining out" } });
  fireEvent.change(groupsPanel().getByLabelText("New name"), { target: { value: "groceries" } });
  await act(async () => {
    fireEvent.click(button("Rename category"));
  });
  expect(alertText()).toContain("There is already a category called Groceries.");
});

test("a group's name and what it counts as are changed in place", { timeout: 30000 }, async () => {
  const { props } = show();
  const subscriptions = CHOICES.groups.find((group) => group.name === "Subscriptions")!;

  await act(async () => {
    fireEvent.change(groupsPanel().getByLabelText("What Subscriptions counts as"), {
      target: { value: "not_counted" },
    });
  });
  expect(props.onChangeGroup).toHaveBeenCalledWith(subscriptions.id, { counts_as: "not_counted" });

  fireEvent.click(groupsPanel().getByLabelText("Change Subscriptions"));
  const name = groupsPanel().getByLabelText("Group name");
  expect((button("Rename group") as HTMLButtonElement).disabled).toBe(true);
  fireEvent.change(name, { target: { value: "Services" } });
  await act(async () => {
    fireEvent.click(button("Rename group"));
  });
  expect(props.onChangeGroup).toHaveBeenLastCalledWith(subscriptions.id, { name: "Services" });

  fireEvent.change(groupsPanel().getByLabelText("New group"), { target: { value: "Boat" } });
  fireEvent.change(groupsPanel().getByLabelText("Counts as"), { target: { value: "Not counted" } });
  await act(async () => {
    fireEvent.click(button("Add group"));
  });
  expect(props.onAddGroup).toHaveBeenCalledWith("Boat", "not_counted");
});

test("bank labels read as plain words", () => {
  expect(bankLabelWords("FOOD_AND_DRINK_GROCERIES")).toBe("Food and drink, groceries");
  expect(bankLabelWords("GENERAL_SERVICES_OTHER_GENERAL_SERVICES")).toBe("General services, other general services");
  expect(bankLabelWords("TRAVEL")).toBe("Travel");
});

test("changes a category's essential and everyday settings", { timeout: 30000 }, async () => {
  const { props } = show();
  const diningRow = () => within(tableNamed("Settings for Food"));
  const essential = () => diningRow().getByLabelText("Dining out: Essential or Discretionary") as HTMLSelectElement;
  const everyday = () => diningRow().getByLabelText("Dining out: Everyday") as HTMLInputElement;

  // Dining out starts Discretionary and Everyday.
  expect(essential().value).toBe("discretionary");
  expect(everyday().checked).toBe(true);

  // The owner switches it to Essential and turns Everyday off: each is sent at once.
  const dining = categoryRef("Dining out").id;
  await act(async () => {
    fireEvent.change(essential(), { target: { value: "essential" } });
  });
  expect(props.onSetCategorySettings).toHaveBeenLastCalledWith(dining, { essential: true });
  await act(async () => {
    fireEvent.click(everyday());
  });
  expect(props.onSetCategorySettings).toHaveBeenLastCalledWith(dining, { everyday: false });
  expect(props.onSetCategorySettings).toHaveBeenCalledTimes(2);

  // The view then shows the engine's answer: Essential and not Everyday.
  cleanup();
  const changed: Categories = {
    ...CHOICES,
    groups: CHOICES.groups.map((group) => ({
      ...group,
      categories: group.categories.map((c) => (c.id === dining ? { ...c, essential: true, everyday: false } : c)),
    })),
  };
  show(changed);
  expect(essential().value).toBe("essential");
  expect(everyday().checked).toBe(false);

  // The groups Income and Transfers show no such settings.
  expect(panel("Essential and everyday").queryByText("Settings for Income", { selector: "caption" })).toBeNull();
  expect(panel("Essential and everyday").queryByText("Settings for Transfers", { selector: "caption" })).toBeNull();
  expect(panel("Essential and everyday").queryByLabelText("Paycheck: Everyday")).toBeNull();

  // A refusal is shown in the engine's words.
  cleanup();
  show(CHOICES, { onSetCategorySettings: () => Promise.reject(new Refusal(404, "That category does not exist.")) });
  await act(async () => {
    fireEvent.click(panel("Essential and everyday").getByLabelText("Dining out: Everyday"));
  });
  expect(alertText()).toContain("That category does not exist.");
});
