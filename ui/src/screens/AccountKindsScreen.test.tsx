// Requirement 10.10: the owner sets an account's kind, or hands it back to the institution.

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { accounts } from "../fixtures/sample";
import { AccountKindsScreen } from "./AccountKindsScreen";

afterEach(cleanup);

test("sets a kind, and hands an account back to what its institution reports", () => {
  const onSetKind = vi.fn();
  const owned = accounts.map((account) => (account.id === 2 ? { ...account, kind: "savings" as const, kind_set_by_owner: true } : account));
  render(<AccountKindsScreen accounts={owned} onSetKind={onSetKind} />);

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
