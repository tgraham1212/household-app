// Requirements 13.29 and 13.30: Assets › Debts.

import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import type { Debts, Loan } from "../api/client";
import { carLoan, debtsSample } from "../fixtures/sample";
import { DebtsScreen } from "./DebtsScreen";

afterEach(cleanup);

const usd = (minor: number) => ({ minor, currency: "USD" });

/** Each figure of a loan's section, by its label. */
const factsOf = (section: HTMLElement) =>
  Object.fromEntries(within(section).getAllByRole("term").map((term) => [term.textContent, term.nextElementSibling?.textContent]));

/** The loan of requirement 13.20, linked to the primary residence. */
const mortgage: Loan = {
  id: 7,
  name: "Home Mortgage",
  property: "Home",
  owed: usd(18641100),
  rate: "3.25",
  principal_and_interest: usd(125136),
  escrow: usd(39864),
  payment: usd(165000),
  next_due_on: "2027-01-02",
  paid_off: "2042-11",
  years: Array.from({ length: 16 }, (_, step) => ({
    year: 2027 + step,
    principal: usd(907600 + step * 30000),
    interest: usd(592400 - step * 30000),
  })),
};

test("shows each loan with its payoff by year", () => {
  // The home's mortgage comes first, with its figures and a principal and an interest bar a year.
  render(<DebtsScreen debts={{ ...debtsSample, loans: [mortgage, carLoan] }} />);
  const sections = screen.getAllByRole("region");
  expect(sections.map((section) => within(section).getByRole("heading").textContent)).toEqual([
    "Home Mortgage",
    "Car Loan",
    "Credit cards",
  ]);
  expect(factsOf(sections[0])).toEqual({
    Owed: "$186,411",
    Rate: "3.25%",
    Payment: "$1,251.36 + $398.64 escrow",
    "Next due": "2 Jan",
    "Paid off": "Nov 2042",
  });
  const years = within(sections[0]).getByRole("figure", { name: "Home Mortgage, each year" });
  expect(within(years).getAllByRole("listitem").map((item) => item.textContent)).toEqual(["Principal", "Interest"]);
  // Two bars (principal and interest) for each year 2027 to 2042.
  expect(years.querySelectorAll("svg rect[rx]")).toHaveLength(2 * 16);

  // A loan whose rate was not given: what is owed and the next due date, and "–" for the rest.
  const noRate: Loan = { ...carLoan, next_due_on: "2027-01-15" };
  cleanup();
  render(<DebtsScreen debts={{ ...debtsSample, loans: [noRate] }} />);
  const [car] = screen.getAllByRole("region");
  expect(factsOf(car)).toEqual({
    Owed: "$12,840",
    Rate: "–",
    Payment: "–",
    "Next due": "15 Jan",
    "Paid off": "–",
  });
  expect(within(car).queryByRole("figure")).toBeNull();
  expect(car.textContent).toContain("Principal and interest by year: –");
});

test("lists the cards below the loans", () => {
  // Two cards, owing $1,284 and $312: each with its figures, and $1,596 together.
  const debts: Debts = {
    loans: [mortgage],
    cards: [
      { id: 4, name: "Rewards Card", owed: usd(128400), statement: usd(128400), minimum: usd(3500), due_on: "2027-01-03", rate: "22.99" },
      { id: 11, name: "Cash Card", owed: usd(31200), statement: usd(31200), minimum: usd(2500), due_on: "2026-12-28", rate: "19.49" },
    ],
    cards_owed: usd(159600),
  };
  render(<DebtsScreen debts={debts} />);
  const sections = screen.getAllByRole("region");
  expect(within(sections.at(-1) as HTMLElement).getByRole("heading").textContent).toBe("Credit cards");
  const table = screen.getByRole("table", { name: "Each credit card" });
  const rows = within(table)
    .getAllByRole("row")
    .map((row) => within(row).queryAllByRole("cell").map((cell) => cell.textContent));
  expect(rows.slice(1)).toEqual([
    ["$1,284", "$1,284", "$35", "3 Jan", "22.99%"],
    ["$312", "$312", "$25", "28 Dec", "19.49%"],
    ["$1,596", "", "", "", ""],
  ]);
  cleanup();

  // A card whose minimum payment was not given reads "–".
  render(
    <DebtsScreen
      debts={{ ...debts, cards: [{ ...debts.cards[0], minimum: null }], cards_owed: usd(128400) }}
    />,
  );
  const [row] = within(screen.getByRole("table", { name: "Each credit card" })).getAllByRole("row").slice(1, 2);
  expect(within(row).getAllByRole("cell")[2].textContent).toBe("–");
});
