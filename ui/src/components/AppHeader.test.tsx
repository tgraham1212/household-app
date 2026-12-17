// Requirements 7.10 and 7.11: the header says what is open and offers two levels of navigation.

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { sections, settingsSection } from "../fixtures/sample";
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
    <AppHeader profile="demo" sections={sections} currentSection="cash-flow" currentView="year-grid" />,
  );

  const sectionLinks = within(screen.getByRole("navigation", { name: "Sections" })).getAllByRole("link");
  expect(sectionLinks.map((link) => link.textContent)).toEqual([
    "Overview",
    "Cash flow",
    "Investments",
    "Assets",
    "Projections",
  ]);
  const currentSections = sectionLinks.filter((link) => link.getAttribute("aria-current") === "page");
  expect(currentSections.map((link) => link.textContent)).toEqual(["Cash flow"]);

  // The second level lists the views of the current section only.
  const viewLinks = within(screen.getByRole("navigation", { name: "Views" })).getAllByRole("link");
  expect(viewLinks.map((link) => link.textContent)).toEqual([
    "Year grid",
    "Calendar",
    "By category",
    "Income",
    "Recurring",
    "Register",
  ]);
  const currentViews = viewLinks.filter((link) => link.getAttribute("aria-current") === "page");
  expect(currentViews.map((link) => link.textContent)).toEqual(["Year grid"]);
});

test("a section with one view lists no views but keeps its controls", () => {
  render(
    <AppHeader
      profile="demo"
      sections={sections}
      currentSection="overview"
      currentView="overview"
      controls={<button type="button">MTD</button>}
    />,
  );

  expect(screen.queryByRole("navigation", { name: "Views" })).toBeNull();
  expect(screen.getByRole("button", { name: "MTD" })).toBeTruthy();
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
      currentSection="cash-flow"
      currentView="year-grid"
      onNavigate={onNavigate}
    />,
  );

  fireEvent.click(screen.getByRole("link", { name: "Overview" }));
  fireEvent.click(screen.getByRole("link", { name: "Calendar" }));

  expect(onNavigate.mock.calls).toEqual([["overview", undefined], ["cash-flow", "calendar"]]);
});

// Requirement 8.14.
test("offers Lock while a profile is open", () => {
  const onLock = vi.fn();
  const { rerender } = render(<AppHeader profile="home" onLock={onLock} />);

  fireEvent.click(screen.getByRole("button", { name: "Lock" }));
  expect(onLock).toHaveBeenCalledTimes(1);

  // With sections and views in the header, Lock is still there.
  rerender(
    <AppHeader profile="home" onLock={onLock} sections={sections} currentSection="cash-flow" currentView="year-grid" />,
  );
  expect(screen.getByRole("button", { name: "Lock" })).toBeTruthy();

  // With no profile open there is nothing to lock.
  rerender(<AppHeader profile={null} onLock={onLock} />);
  expect(screen.queryByRole("button", { name: "Lock" })).toBeNull();
});

test("Settings is a gear beside Lock, not a tab, and shows its own views when open", () => {
  const onNavigate = vi.fn();
  const { rerender } = render(
    <AppHeader
      profile="home"
      onLock={() => {}}
      sections={sections}
      settings={settingsSection}
      currentSection="assets"
      onNavigate={onNavigate}
    />,
  );

  const tabs = within(screen.getByRole("navigation", { name: "Sections" })).getAllByRole("link");
  expect(tabs.map((tab) => tab.textContent)).not.toContain("Settings");
  const gear = screen.getByRole("button", { name: "Settings" });
  expect(gear.getAttribute("aria-current")).toBeNull();
  fireEvent.click(gear);
  expect(onNavigate).toHaveBeenCalledWith("settings");

  rerender(
    <AppHeader
      profile="home"
      onLock={() => {}}
      sections={sections}
      settings={settingsSection}
      currentSection="settings"
      currentView="status"
      onNavigate={onNavigate}
    />,
  );
  expect(screen.getByRole("button", { name: "Settings" }).getAttribute("aria-current")).toBe("page");
  const views = within(screen.getByRole("navigation", { name: "Views" })).getAllByRole("link");
  expect(views.map((view) => view.textContent)).toEqual([
    "Connections",
    "History",
    "Categories",
    "Account kinds",
    "Real estate",
    "Assumptions",
    "Status",
  ]);
  const tabsNow = within(screen.getByRole("navigation", { name: "Sections" })).getAllByRole("link");
  expect(tabsNow.filter((tab) => tab.getAttribute("aria-current") === "page")).toEqual([]);
});

test("shows what it is given before the profile, such as the refresh line", () => {
  render(<AppHeader profile="home" status={<span>Refreshed 13 Dec, 7:42 am</span>} />);

  expect(screen.getByText("Refreshed 13 Dec, 7:42 am")).toBeTruthy();
});

test("is marked as the fixed part of the page", () => {
  const { container } = render(<AppHeader profile="demo" />);

  expect(container.querySelector("header")?.getAttribute("data-fixed")).toBe("true");
});

test("publishes its height so focus scrolls clear of it", () => {
  let measure: () => void = () => {};
  vi.stubGlobal(
    "ResizeObserver",
    class {
      constructor(callback: () => void) {
        measure = callback;
      }
      observe() {}
      disconnect() {}
    },
  );
  const { container } = render(<AppHeader profile="demo" />);
  const header = container.querySelector("header") as HTMLElement;
  header.getBoundingClientRect = () => ({ height: 96 }) as DOMRect;

  measure();

  expect(document.documentElement.style.getPropertyValue("--header-height")).toBe("96px");
  vi.unstubAllGlobals();
});
