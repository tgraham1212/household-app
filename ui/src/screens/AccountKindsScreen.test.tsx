// Requirements 10.10 and 12.42: the owner sets an account's kind, or an investment
// account's type, or hands it back to the institution.

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { accounts } from "../fixtures/sample";
import { AccountKindsScreen } from "./AccountKindsScreen";

afterEach(cleanup);

test("sets a kind, and hands an account back to what its institution reports", () => {
  const onSetKind = vi.fn();
  const owned = accounts.map((account) => (account.id === 2 ? { ...account, kind: "savings" as const, kind_set_by_owner: true } : account));
  render(<AccountKindsScreen accounts={owned} onSetKind={onSetKind} onSetType={() => {}} />);

  const everyday = screen.getByRole("combobox", { name: "Kind of Everyday Checking" }) as HTMLSelectElement;
  expect(everyday.selectedOptions[0].textContent).toBe("As reported: Checking");
  fireEvent.change(everyday, { target: { value: "loan" } });
  expect(onSetKind).toHaveBeenLastCalledWith(1, "loan");

  const joint = screen.getByRole("combobox", { name: "Kind of Joint Checking" }) as HTMLSelectElement;
  expect(joint.value).toBe("savings");
  expect(joint.closest("tr")?.textContent).toContain("set by you");
  fireEvent.change(joint, { target: { value: "" } });
  expect(onSetKind).toHaveBeenLastCalledWith(2, null);
});

test("sets retirement or brokerage", () => {
  const onSetType = vi.fn();
  const owned = accounts.map((account) =>
    account.id === 6 ? { ...account, investment_type: "brokerage" as const, investment_type_set_by_owner: true } : account,
  );
  render(<AccountKindsScreen accounts={owned} onSetKind={() => {}} onSetType={onSetType} />);

  // Only investment accounts have a type.
  expect(screen.queryByRole("combobox", { name: "Type of Everyday Checking" })).toBeNull();

  const brokerage = screen.getByRole("combobox", { name: "Type of Brokerage" }) as HTMLSelectElement;
  expect([...brokerage.options].map((option) => option.textContent)).toEqual(["As reported: Brokerage", "Retirement", "Brokerage"]);
  fireEvent.change(brokerage, { target: { value: "retirement" } });
  expect(onSetType).toHaveBeenLastCalledWith(5, "retirement");

  const rollover = screen.getByRole("combobox", { name: "Type of Rollover IRA" }) as HTMLSelectElement;
  expect(rollover.value).toBe("brokerage");
  expect(rollover.closest("tr")?.textContent).toContain("set by you");
  fireEvent.change(rollover, { target: { value: "" } });
  expect(onSetType).toHaveBeenLastCalledWith(6, null);
});

// Planned by the fund-kinds change (#77); written when it is built.
test.todo("sets each fund's kind");
test.todo("sends a split only when it adds up to 100");
