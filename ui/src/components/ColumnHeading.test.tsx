import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { ColumnHeading, MenuChoice, MenuGroup, ariaSort } from "./ColumnHeading";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

test("a heading with no menu sorts when chosen, and shows an arrow while it sorts", () => {
  const onSort = vi.fn();
  const { rerender } = render(<ColumnHeading label="Amount" sorted={null} onSort={onSort} />);

  const heading = screen.getByRole("button", { name: "Amount" });
  expect(heading.textContent).toBe("Amount");
  fireEvent.click(heading);
  expect(onSort).toHaveBeenCalledTimes(1);

  rerender(<ColumnHeading label="Amount" sorted="asc" onSort={onSort} />);
  expect(screen.getByRole("button", { name: "Amount, sorted ascending" }).textContent).toBe("Amount↑");
  rerender(<ColumnHeading label="Amount" sorted="desc" onSort={onSort} />);
  expect(screen.getByRole("button", { name: "Amount, sorted descending" }).textContent).toBe("Amount↓");
});

test("the table cell's aria-sort follows the order", () => {
  expect(ariaSort("asc")).toBe("ascending");
  expect(ariaSort("desc")).toBe("descending");
  expect(ariaSort(null)).toBeUndefined();
});

test("a heading with a filter on is marked, with its funnel shown", () => {
  const { rerender } = render(<ColumnHeading label="Category" sorted={null} filtered menu={() => <p>choices</p>} />);

  const heading = screen.getByRole("button", { name: "Category, filtered" });
  expect(heading.dataset.filtered).toBe("");
  expect(heading.querySelector("[data-funnel]")).not.toBeNull();

  rerender(<ColumnHeading label="Category" sorted={null} menu={() => <p>choices</p>} />);
  const plain = screen.getByRole("button", { name: "Category" });
  expect(plain.dataset.filtered).toBeUndefined();
  // A heading with a menu shows its funnel faintly, so the owner knows it filters.
  expect(plain.querySelector("[data-funnel]")).not.toBeNull();
});

test("a heading with a menu opens it, and Escape or a click elsewhere closes it", () => {
  render(
    <div>
      <ColumnHeading label="Gain" sorted={null} menu={() => <p>Gains or losses</p>} />
      <p>Elsewhere</p>
    </div>,
  );

  const heading = screen.getByRole("button", { name: "Gain" });
  expect(heading.getAttribute("aria-expanded")).toBe("false");
  fireEvent.click(heading);
  expect(heading.getAttribute("aria-expanded")).toBe("true");
  const menu = screen.getByRole("dialog", { name: "Gain" });
  expect(within(menu).getByText("Gains or losses")).toBeTruthy();

  fireEvent.keyDown(menu, { key: "Escape" });
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(document.activeElement).toBe(heading);

  fireEvent.click(heading);
  fireEvent.mouseDown(screen.getByText("Elsewhere"));
  expect(screen.queryByRole("dialog")).toBeNull();
});

test("the menu can close itself, as after a choice", () => {
  render(
    <ColumnHeading
      label="Gain"
      sorted={null}
      menu={(close) => (
        <button type="button" onClick={close}>
          Done
        </button>
      )}
    />,
  );

  fireEvent.click(screen.getByRole("button", { name: "Gain" }));
  fireEvent.click(screen.getByRole("button", { name: "Done" }));
  expect(screen.queryByRole("dialog")).toBeNull();
});

test("the arrow keys move between the menu's choices", () => {
  render(
    <ColumnHeading
      label="Gain"
      sorted={null}
      menu={() => (
        <MenuGroup label="Show">
          <MenuChoice checked={false} onChoose={() => {}}>
            Gains
          </MenuChoice>
          <MenuChoice checked onChoose={() => {}}>
            Losses
          </MenuChoice>
          <MenuChoice checked={false} onChoose={() => {}}>
            Any
          </MenuChoice>
        </MenuGroup>
      )}
    />,
  );

  fireEvent.click(screen.getByRole("button", { name: "Gain" }));
  const menu = screen.getByRole("dialog", { name: "Gain" });
  const [gains, losses, any] = within(menu).getAllByRole("radio");
  // Opening puts the keyboard on the chosen choice.
  expect(document.activeElement).toBe(losses);
  fireEvent.keyDown(menu, { key: "ArrowDown" });
  expect(document.activeElement).toBe(any);
  fireEvent.keyDown(menu, { key: "ArrowDown" });
  expect(document.activeElement).toBe(gains);
  fireEvent.keyDown(menu, { key: "ArrowUp" });
  expect(document.activeElement).toBe(any);
});

test("a choice says whether it is chosen and reports a choice", () => {
  const onChoose = vi.fn();
  render(
    <MenuGroup label="Show">
      <MenuChoice checked onChoose={() => {}}>
        Losses
      </MenuChoice>
      <MenuChoice checked={false} onChoose={onChoose}>
        Any
      </MenuChoice>
    </MenuGroup>,
  );

  const group = screen.getByRole("radiogroup", { name: "Show" });
  const [losses, any] = within(group).getAllByRole("radio");
  expect(losses.getAttribute("aria-checked")).toBe("true");
  expect(any.getAttribute("aria-checked")).toBe("false");
  fireEvent.click(any);
  expect(onChoose).toHaveBeenCalledTimes(1);
});

test("a menu that would run past the window's right edge opens toward the left", () => {
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(function (this: HTMLElement) {
    const left = this.getAttribute("role") === "dialog" ? 1100 : 1100;
    return { left, right: left + 260, top: 0, bottom: 200, width: 260, height: 200, x: left, y: 0, toJSON: () => ({}) } as DOMRect;
  });
  vi.stubGlobal("innerWidth", 1280);

  render(<ColumnHeading label="Gain" sorted={null} menu={() => <p>choices</p>} />);
  fireEvent.click(screen.getByRole("button", { name: "Gain" }));
  expect(screen.getByRole("dialog", { name: "Gain" }).dataset.edge).toBe("right");
  vi.unstubAllGlobals();
});
