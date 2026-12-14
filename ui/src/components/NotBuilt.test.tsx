// Requirement 7.19: a view that is not built yet says so.

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { NotBuilt } from "./NotBuilt";

afterEach(cleanup);

test("says the view is not built yet", () => {
  render(<NotBuilt />);

  expect(screen.getByText("Not built yet.")).toBeTruthy();
});
