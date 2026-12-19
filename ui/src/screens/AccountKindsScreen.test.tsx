// Requirements 10.10 and 12.42: the owner sets an account's kind, or an investment
// account's type, or hands it back to the institution.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { accounts, funds } from "../fixtures/sample";
import { AccountKindsScreen } from "./AccountKindsScreen";

afterEach(cleanup);

test("sets a kind, and hands an account back to what its institution reports", () => {
  const onSetKind = vi.fn();
  const owned = accounts.map((account) => (account.id === 2 ? { ...account, kind: "savings" as const, kind_set_by_owner: true } : account));
  render(<AccountKindsScreen accounts={owned} funds={[]} onSetKind={onSetKind} onSetType={() => {}} onSetFundKind={() => {}} />);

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
  render(<AccountKindsScreen accounts={owned} funds={[]} onSetKind={() => {}} onSetType={onSetType} onSetFundKind={() => {}} />);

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

// Requirements 12.60 and 12.62: the owner sets each fund's kind, or splits it by share.
const SIDE_BY_SIDE = ["US stocks", "International stocks", "Bonds", "Cash"] as const;

function renderFunds(onSetFundKind = vi.fn()) {
  render(<AccountKindsScreen accounts={accounts} funds={funds} onSetKind={() => {}} onSetType={() => {}} onSetFundKind={onSetFundKind} />);
  return onSetFundKind;
}

const kindOf = (symbol: string) => screen.getByRole("combobox", { name: `Kind of ${symbol}` }) as HTMLSelectElement;

test("sets each fund's kind", () => {
  const onSetFundKind = renderFunds();

  const table = screen.getByRole("table", { name: "Funds" });
  expect(within(table).getAllByRole("columnheader").map((cell) => cell.textContent)).toEqual([
    "Symbol",
    "Name",
    "Accounts",
    "Value",
    "Institution calls it",
    "Kind",
  ]);
  expect(screen.getByText("5 funds")).toBeTruthy();
  const first = kindOf("NFTSX").closest("tr")!;
  expect(first.textContent).toContain("Northfield Total Stock Index");
  expect(first.textContent).toContain("Rollover IRA, Roth IRA, Brokerage");
  expect(first.textContent).toContain("$141,473");
  expect(first.textContent).toContain("mutual fund");

  // What is stored is shown, in this order.
  expect([...kindOf("NFTSX").options].map((option) => option.textContent)).toEqual([
    "As reported: Funds",
    "US stocks",
    "International stocks",
    "Bonds",
    "Cash",
    "Other",
    "Split by share",
  ]);
  expect(kindOf("NFTSX").selectedOptions[0].textContent).toBe("US stocks");
  expect(kindOf("NFBND").selectedOptions[0].textContent).toBe("As reported: Funds");
  expect(kindOf("NFSCV").selectedOptions[0].textContent).toBe("As reported: Funds");
  expect(kindOf("NFTDF").selectedOptions[0].textContent).toBe("Split by share");
  const split = { "US stocks": "54", "International stocks": "36", Bonds: "10", Cash: "0" };
  for (const name of SIDE_BY_SIDE) expect((screen.getByRole("textbox", { name }) as HTMLInputElement).value).toBe(split[name]);
  expect(screen.getAllByRole("textbox")).toHaveLength(4);

  fireEvent.change(kindOf("NFSCV"), { target: { value: "bonds" } });
  expect(onSetFundKind).toHaveBeenLastCalledWith(8, { kind: "bonds" });
  fireEvent.change(kindOf("NFTSX"), { target: { value: "" } });
  expect(onSetFundKind).toHaveBeenLastCalledWith(funds[0].security_id, { kind: null });
  fireEvent.change(kindOf("NFTDF"), { target: { value: "other" } });
  expect(onSetFundKind).toHaveBeenLastCalledWith(7, { kind: "other" });
});

test("shows no Funds panel when there are no funds, and says 1 fund for one", () => {
  const { rerender } = render(
    <AccountKindsScreen accounts={accounts} funds={[]} onSetKind={() => {}} onSetType={() => {}} onSetFundKind={() => {}} />,
  );
  expect(screen.queryByText("Funds")).toBeNull();
  rerender(<AccountKindsScreen accounts={accounts} funds={[funds[0]]} onSetKind={() => {}} onSetType={() => {}} onSetFundKind={() => {}} />);
  expect(screen.getByText("1 fund")).toBeTruthy();
});

test("sends a split only when it adds up to 100", () => {
  const onSetFundKind = renderFunds();
  expect(screen.queryAllByRole("textbox")).toHaveLength(4); // NFTDF's only

  fireEvent.change(kindOf("NFSCV"), { target: { value: "split" } });
  // A split is chosen, not yet sent.
  expect(onSetFundKind).not.toHaveBeenCalled();
  const row = kindOf("NFSCV").closest("tr")!;
  const box = (name: string) => within(row).getByRole("textbox", { name }) as HTMLInputElement;
  for (const name of SIDE_BY_SIDE) expect(box(name).value).toBe("0");

  const rule = () => within(row).getByText("Shares add up to 100%");
  expect(rule().getAttribute("data-adds-up")).toBe("false");

  fireEvent.change(box("US stocks"), { target: { value: "54" } });
  fireEvent.change(box("International stocks"), { target: { value: "36" } });
  fireEvent.change(box("Bonds"), { target: { value: "9" } });
  expect(onSetFundKind).not.toHaveBeenCalled();
  expect(rule().getAttribute("data-adds-up")).toBe("false");

  fireEvent.change(box("Bonds"), { target: { value: "10" } });
  expect(onSetFundKind).toHaveBeenCalledTimes(1);
  expect(onSetFundKind).toHaveBeenLastCalledWith(8, { split: { us_stocks: 54, international_stocks: 36, bonds: 10, cash: 0 } });
  expect(rule().getAttribute("data-adds-up")).toBe("true");

  // Never a share that is not a whole number, or one outside 0 to 100.
  fireEvent.change(box("Bonds"), { target: { value: "12.5" } });
  fireEvent.change(box("US stocks"), { target: { value: "-4" } });
  fireEvent.change(box("Cash"), { target: { value: "101" } });
  expect(onSetFundKind).toHaveBeenCalledTimes(1);
  expect(rule().getAttribute("data-adds-up")).toBe("false");
});
