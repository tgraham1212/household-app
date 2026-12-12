import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { Panel } from "./Panel";

afterEach(cleanup);

test("a panel is a named region with its heading, note and content", () => {
  render(
    <Panel title="Spending by category" note="12 months to November">
      <p>The content</p>
    </Panel>,
  );

  const panel = screen.getByRole("region", { name: "Spending by category" });
  expect(within(panel).getByRole("heading", { level: 2, name: "Spending by category" })).toBeTruthy();
  expect(within(panel).getByText("12 months to November")).toBeTruthy();
  expect(within(panel).getByText("The content")).toBeTruthy();
});

test("two panels keep their own names", () => {
  render(
    <>
      <Panel title="Net worth">
        <p>First</p>
      </Panel>
      <Panel title="Cash flow">
        <p>Second</p>
      </Panel>
    </>,
  );

  expect(within(screen.getByRole("region", { name: "Net worth" })).getByText("First")).toBeTruthy();
  expect(within(screen.getByRole("region", { name: "Cash flow" })).getByText("Second")).toBeTruthy();
});
