import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { RECOVERY_KEY } from "../fixtures/sample";
import { KeyGrid } from "./KeyGrid";

afterEach(cleanup);

test("shows the key as 8 groups of 4, in order, under one name", () => {
  render(<KeyGrid recoveryKey={RECOVERY_KEY} />);

  const grid = screen.getByRole("group", { name: "Recovery key, 8 groups of 4" });
  const groups = Array.from(grid.children).map((group) => group.textContent);
  expect(groups).toEqual(RECOVERY_KEY.split("-"));
  expect(groups.every((group) => group?.length === 4)).toBe(true);
});
