// Requirements 13.1, 13.2 and 13.16: Settings › Real estate.

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Refusal, type Properties, type PropertyFields } from "../api/client";
import { cabinProperty, homeProperty, propertiesSample } from "../fixtures/sample";
import { RealEstateScreen } from "./RealEstateScreen";

afterEach(cleanup);

/** Each figure of a property's section, by its label. */
const factsOf = (section: HTMLElement) =>
  Object.fromEntries(within(section).getAllByRole("term").map((term) => [term.textContent, term.nextElementSibling?.textContent]));

const section = (name: string) =>
  screen.getAllByRole("region").find((region) => within(region).getByRole("heading").textContent === name) as HTMLElement;

const type = (within_: HTMLElement, label: string, value: string) =>
  fireEvent.change(within(within_).getByLabelText(label), { target: { value } });

const handlers = () => ({
  onAdd: vi.fn((_: PropertyFields) => Promise.resolve(2)),
  onChange: vi.fn((_: number, __: PropertyFields) => Promise.resolve()),
  onRemove: vi.fn((_: number) => Promise.resolve()),
});

test("adds, changes and removes a property", async () => {
  const onlyHome: Properties = { ...propertiesSample, properties: [homeProperty] };
  const engine = handlers();
  const { rerender } = render(<RealEstateScreen properties={onlyHome} {...engine} />);

  // Adding Cabin, a second home with an own value of $245,000 and no loan.
  fireEvent.click(screen.getByRole("button", { name: "Add a property" }));
  const added = section("New property");
  expect((within(added).getByLabelText("Use") as HTMLSelectElement).value).toBe("Second home");
  type(added, "Name", "Cabin");
  type(added, "Street", "8 Sample Pond Road");
  type(added, "City", "Exampleton");
  type(added, "State", "ZZ");
  type(added, "ZIP code", "00000");
  fireEvent.click(within(added).getByRole("button", { name: "My own value" }));
  type(added, "My own value, $", "245,000");
  fireEvent.click(within(added).getByRole("button", { name: "Add it" }));
  await waitFor(() => expect(screen.queryByRole("heading", { name: "New property" })).toBeNull());
  expect(engine.onAdd).toHaveBeenCalledWith({
    name: "Cabin",
    use: "second",
    street: "8 Sample Pond Road",
    city: "Exampleton",
    state: "ZZ",
    zip: "00000",
    value_source: "own",
    beds: null,
    baths: null,
    square_feet: null,
    bought_in: null,
    own_value_minor: 24500000,
    loan_account_id: null,
  });

  // The engine's answer lists Cabin with its address and value.
  rerender(<RealEstateScreen properties={propertiesSample} {...engine} />);
  const cabin = section("Cabin");
  expect(cabin.textContent).toContain("second home");
  const typedIn = (label: string) => (within(cabin).getByLabelText(label) as HTMLInputElement).value;
  expect([typedIn("Street"), typedIn("City"), typedIn("State"), typedIn("ZIP code")]).toEqual([
    "8 Sample Pond Road",
    "Exampleton",
    "ZZ",
    "00000",
  ]);
  expect(factsOf(cabin).Value).toBe("$245,000");

  // Changing the home's square feet sends all its fields again.
  const home = section("Home");
  type(home, "Square feet", "1,900");
  fireEvent.click(within(home).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(engine.onChange).toHaveBeenCalledTimes(1));
  expect(engine.onChange).toHaveBeenCalledWith(1, expect.objectContaining({ square_feet: 1900, loan_account_id: 7 }));

  // Removing the home asks once; its loan account stays.
  fireEvent.click(within(home).getByRole("button", { name: "Remove" }));
  expect(home.textContent).toContain("Remove Home and its estimates? Its loan account stays.");
  expect(engine.onRemove).not.toHaveBeenCalled();
  fireEvent.click(within(home).getByRole("button", { name: "Remove it" }));
  await waitFor(() => expect(engine.onRemove).toHaveBeenCalledWith(1));
  expect(engine.onRemove).toHaveBeenCalledTimes(1);

  // A ZIP code of 4 digits: the engine refuses it, and the form stays open with its words.
  engine.onAdd.mockImplementation(() => Promise.reject(new Refusal(422, "A ZIP code has 5 digits.")));
  fireEvent.click(screen.getByRole("button", { name: "Add a property" }));
  const again = section("New property");
  type(again, "Name", "Lot");
  type(again, "ZIP code", "1234");
  fireEvent.click(within(again).getByRole("button", { name: "Add it" }));
  expect((await within(again).findByRole("alert")).textContent).toContain("A ZIP code has 5 digits.");
  expect(section("New property")).toBe(again);

  // A number that cannot be read is refused here, in the engine's words, and nothing is sent.
  engine.onAdd.mockClear();
  type(again, "Beds", "three");
  fireEvent.click(within(again).getByRole("button", { name: "Add it" }));
  expect(within(again).getByRole("alert").textContent).toContain("Beds is a whole number of 0 or more.");
  expect(engine.onAdd).not.toHaveBeenCalled();
});

test("shows each property's figures", () => {
  render(<RealEstateScreen properties={propertiesSample} {...handlers()} />);

  // The home takes its value from RentCast, and its mortgage owes $186,411.
  expect(factsOf(section("Home"))).toEqual({
    Value: "$431,500",
    "Estimate, 1 Dec 2026": "$431,500",
    Owed: "$186,411",
    Equity: "$245,089",
    "Grows, typical": "+4.7% a year",
  });

  // The cabin has the owner's own value and no loan.
  expect(factsOf(section("Cabin"))).toEqual({
    Value: "$245,000",
    "Estimate, 20 Nov 2026": "$238,000",
    Owed: "none",
    Equity: "$245,000",
    "Grows, typical": "+4.7% a year",
  });
});

test("names Zillow as the source", () => {
  // A ZIP code with an index held: the credit line is shown.
  render(<RealEstateScreen properties={propertiesSample} {...handlers()} />);
  expect(screen.getByText("Home values: Zillow")).toBeTruthy();
  cleanup();

  // No index held for any property: no credit line.
  const unindexed: Properties = {
    ...propertiesSample,
    properties: [{ ...cabinProperty, indexed: false, growth: null }],
    zillow: false,
  };
  render(<RealEstateScreen properties={unindexed} {...handlers()} />);
  expect(screen.queryByText("Home values: Zillow")).toBeNull();
  expect(factsOf(section("Cabin"))["Grows, typical"]).toBe("not known");
});
