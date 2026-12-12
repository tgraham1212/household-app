import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import App from "./App";
import { getStatus } from "./api/client";

vi.mock("./api/client");

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

test("shows version and open profile", async () => {
  vi.mocked(getStatus).mockResolvedValue({
    app: "Household",
    version: "0.1.0",
    profile: "demo",
  });

  render(<App />);

  expect(await screen.findByRole("heading", { name: "Household" })).toBeTruthy();
  expect(screen.getByText("0.1.0")).toBeTruthy();
  expect(screen.getByText("demo")).toBeTruthy();
});

test("says the engine is not running when it does not answer", async () => {
  vi.mocked(getStatus).mockRejectedValue(new Error("timed out"));

  render(<App />);

  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toBe("The engine is not running.");
});
