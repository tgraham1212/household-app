// Requirement 7.7: gains and losses are told apart without colour.

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { Change, describeChange } from "./Change";

afterEach(cleanup);

test("a gain or loss carries a sign as well as a colour", () => {
  render(
    <>
      <Change percent={4.2} />
      <Change percent={-4.2} />
      <Change percent={0} />
    </>,
  );

  // The data-direction attribute is what the stylesheet colours by.
  const gain = screen.getByText("+4.2%");
  expect(gain.parentElement?.dataset.direction).toBe("gain");

  const loss = screen.getByText("−4.2%");
  expect(loss.parentElement?.dataset.direction).toBe("loss");

  const none = screen.getByText("0.0%");
  expect(none.parentElement?.dataset.direction).toBe("none");
  expect(none.parentElement?.textContent).toBe("0.0%"); // no arrow either
});

test("for spending, a rise takes the loss colour but keeps its plus sign", () => {
  render(
    <>
      <Change percent={8.5} riseIsLoss />
      <Change percent={-6.7} riseIsLoss />
    </>,
  );

  expect(screen.getByText("+8.5%").parentElement?.dataset.direction).toBe("loss");
  expect(screen.getByText("▲")).toBeTruthy();
  expect(screen.getByText("−6.7%").parentElement?.dataset.direction).toBe("gain");
});

test("the sign is decided after rounding", () => {
  expect(describeChange(0.04)).toEqual({ text: "0.0%", direction: "none" });
  expect(describeChange(-0.04)).toEqual({ text: "0.0%", direction: "none" });
  expect(describeChange(0.05)).toEqual({ text: "+0.1%", direction: "gain" });
  expect(describeChange(-12.345)).toEqual({ text: "−12.3%", direction: "loss" });
  expect(describeChange(100)).toEqual({ text: "+100.0%", direction: "gain" });
});

test("the arrow is hidden from screen readers, which read the sign", () => {
  render(<Change percent={-1.5} />);

  const arrow = screen.getByText("▼");
  expect(arrow.getAttribute("aria-hidden")).toBe("true");
});
