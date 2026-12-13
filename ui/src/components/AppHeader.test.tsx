// Requirements 7.10 and 7.11: the header says what is open and offers two levels of navigation.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { sections } from "../fixtures/sample";
import { AppHeader } from "./AppHeader";

afterEach(cleanup);

test("shows icon, name, open profile and read-only label", () => {
  const { container } = render(<AppHeader profile="demo" />);

  expect(container.querySelector("header svg")).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Household" })).toBeTruthy();
  expect(screen.getByText("demo profile, read-only")).toBeTruthy();
});

test("says so when no profile is open", () => {
  render(<AppHeader profile={null} />);

  expect(screen.getByText("no profile open, read-only")).toBeTruthy();
});

test("marks the current section and the current view", () => {
  render(
    <AppHeader profile="demo" sections={sections} currentSection="spending" currentView="year-grid" />,
  );

  const sectionLinks = within(screen.getByRole("navigation", { name: "Sections" })).getAllByRole("link");
  expect(sectionLinks.map((link) => link.textContent)).toEqual([
    "Overview",
    "Spending",
    "Investments",
    "Assets",
    "Projections",
  ]);
  const currentSections = sectionLinks.filter((link) => link.getAttribute("aria-current") === "page");
  expect(currentSections.map((link) => link.textContent)).toEqual(["Spending"]);

  // The second level lists the views of the current section only.
  const viewLinks = within(screen.getByRole("navigation", { name: "Views" })).getAllByRole("link");
  expect(viewLinks.map((link) => link.textContent)).toEqual([
    "Year grid",
    "Calendar",
    "Category charts",
    "By category",
    "Register",
  ]);
  const currentViews = viewLinks.filter((link) => link.getAttribute("aria-current") === "page");
  expect(currentViews.map((link) => link.textContent)).toEqual(["Year grid"]);
});

test("shows no menu when the app has no sections yet", () => {
  render(<AppHeader profile="demo" sections={[]} />);

  expect(screen.queryByRole("navigation")).toBeNull();
  expect(screen.getByRole("heading", { name: "Household" })).toBeTruthy();
  expect(screen.getByText("demo profile, read-only")).toBeTruthy();
});

test("reports the section or view that is chosen", () => {
  const onNavigate = vi.fn();
  render(
    <AppHeader
      profile="demo"
      sections={sections}
      currentSection="spending"
      currentView="year-grid"
      onNavigate={onNavigate}
    />,
  );

  fireEvent.click(screen.getByRole("link", { name: "Overview" }));
  fireEvent.click(screen.getByRole("link", { name: "Calendar" }));

  expect(onNavigate.mock.calls).toEqual([["overview", undefined], ["spending", "calendar"]]);
});

// Requirement 8.14.
test("offers Lock while a profile is open", () => {
  const onLock = vi.fn();
  const { rerender } = render(<AppHeader profile="home" onLock={onLock} />);

  fireEvent.click(screen.getByRole("button", { name: "Lock" }));
  expect(onLock).toHaveBeenCalledTimes(1);

  // With sections and views in the header, Lock is still there.
  rerender(
    <AppHeader profile="home" onLock={onLock} sections={sections} currentSection="spending" currentView="year-grid" />,
  );
  expect(screen.getByRole("button", { name: "Lock" })).toBeTruthy();

  // With no profile open there is nothing to lock.
  rerender(<AppHeader profile={null} onLock={onLock} />);
  expect(screen.queryByRole("button", { name: "Lock" })).toBeNull();
});
