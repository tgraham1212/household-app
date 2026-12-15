// The views row's choices as words: the investment views' filters (12.32, 12.37).

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { WordChoice } from "./WordChoice";

afterEach(cleanup);

test("marks the chosen word and reports a new choice", () => {
  const onChange = vi.fn();
  render(
    <WordChoice
      label="Accounts"
      options={[
        { id: "all", word: "All", name: "All accounts" },
        { id: "retirement", word: "Retirement" },
        { id: "brokerage", word: "Brokerage" },
      ]}
      value="all"
      onChange={onChange}
    />,
  );

  const buttons = within(screen.getByRole("group", { name: "Accounts" })).getAllByRole("button");
  expect(buttons.map((button) => button.textContent)).toEqual(["All", "Retirement", "Brokerage"]);
  expect(buttons.filter((button) => button.getAttribute("aria-pressed") === "true")).toHaveLength(1);
  expect(screen.getByRole("button", { name: "All accounts" }).getAttribute("aria-pressed")).toBe("true");

  fireEvent.click(screen.getByRole("button", { name: "Brokerage" }));
  expect(onChange).toHaveBeenCalledWith("brokerage");
});
