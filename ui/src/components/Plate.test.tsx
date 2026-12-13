// Requirement 7.17: one centred layout, headed by the app's icon and name.

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { Plate } from "./Plate";

afterEach(cleanup);

test("the icon and the app's name come first, then the heading, then the content", () => {
  const { container } = render(
    <Plate heading="home is locked">
      <p>The fields</p>
    </Plate>,
  );

  const main = screen.getByRole("main");
  const order = Array.from(main.querySelectorAll("svg, h1, h2, p")).map((part) => part.tagName.toLowerCase());
  expect(order).toEqual(["svg", "h1", "h2", "p"]);
  expect(screen.getByRole("heading", { level: 1, name: "Household" })).toBeTruthy();
  expect(screen.getByRole("heading", { level: 2, name: "home is locked" })).toBeTruthy();
  expect(container.querySelector("header"), "the plate has no app header").toBeNull();
});

test("a plate without a heading shows only the name and the content", () => {
  render(
    <Plate>
      <p>The fields</p>
    </Plate>,
  );

  expect(screen.getAllByRole("heading").map((heading) => heading.textContent)).toEqual(["Household"]);
  expect(screen.getByText("The fields")).toBeTruthy();
});
