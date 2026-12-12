// Requirements 4.5 and 7.8: figures line up, and whole-unit figures keep the exact amount.

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { Money } from "./Money";

afterEach(cleanup);

test("figures use equal-width digits", () => {
  render(
    <>
      <Money minor={111111} currency="USD" />
      <Money minor={888888} currency="USD" whole />
    </>,
  );

  // The "figures" class sets equal-width digits (ui/src/base.css).
  expect(screen.getByText("$1,111.11").className).toBe("figures");
  expect(screen.getByText("8,889").className).toBe("figures");
});

test("whole-unit figures carry the exact amount", () => {
  render(<Money minor={123456} currency="USD" whole />);

  const figure = screen.getByText("1,235");
  expect(figure.getAttribute("title")).toBe("$1,234.56");
});

test("a full amount needs no tooltip", () => {
  render(<Money minor={-500} currency="USD" />);

  expect(screen.getByText("−$5.00").hasAttribute("title")).toBe(false);
});
