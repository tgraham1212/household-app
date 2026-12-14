import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { sections, settingsSection } from "../fixtures/sample";
import { AppHeader } from "./AppHeader";
import { MonthStepper } from "./MonthStepper";
import { PeriodChoice } from "./PeriodChoice";
import { RefreshLine } from "./RefreshLine";

const meta = {
  title: "Components/AppHeader",
  component: AppHeader,
  args: { profile: "demo" },
  decorators: [
    (Story) => (
      <div style={{ padding: "0 var(--space-7) var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof AppHeader>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Before the app has any sections, the header shows no menu at all. */
export const NoSections: Story = { name: "no sections" };

/** Sections stand on the double rule as tabs; the views of the open section sit below it. */
export const CashFlowYearGrid: Story = {
  name: "Cash flow, Year grid",
  args: {
    sections,
    currentSection: "cash-flow",
    currentView: "year-grid",
    controls: <MonthStepper label="November 2026" onPrevious={() => {}} onNext={() => {}} nextDisabled />,
  },
};

/** The Overview has one view, so the row under the rule holds only its periods. */
export const OverviewPeriods: Story = {
  name: "Overview, periods",
  args: {
    sections,
    currentSection: "overview",
    currentView: "overview",
    controls: <PeriodChoice value="MTD" onChange={() => {}} />,
  },
};

/** While a profile is open the header offers Lock beside its name. */
export const WithLock: Story = {
  name: "with Lock",
  args: { profile: "home", onLock: () => {} },
};

/** The refresh line, then the gear for Settings and the padlock for Lock. */
export const WithSettings: Story = {
  name: "with Settings and the refresh line",
  args: {
    profile: "home",
    onLock: () => {},
    sections,
    settings: settingsSection,
    currentSection: "assets",
    status: <RefreshLine refreshedAt="2026-12-13T12:42:00Z" toFix={1} />,
  },
};

/** While Settings is open, the gear is filled and Settings' views sit under the rule. */
export const InSettings: Story = {
  name: "in Settings",
  args: {
    profile: "home",
    onLock: () => {},
    sections,
    settings: settingsSection,
    currentSection: "settings",
    currentView: "connections",
    status: <RefreshLine refreshedAt="2026-12-13T12:42:00Z" />,
  },
};

export const NoProfileOpen: Story = {
  name: "no profile open",
  args: { profile: null },
};

/** Click a section or a view to move the markers. */
export const Clickable: Story = {
  render: (args) => {
    const [place, setPlace] = useState({ section: "cash-flow", view: "year-grid" });
    return (
      <AppHeader
        {...args}
        sections={sections}
        currentSection={place.section}
        currentView={place.view}
        onNavigate={(sectionId, viewId) => {
          const first = sections.find((section) => section.id === sectionId)?.views[0]?.id ?? "";
          setPlace({ section: sectionId, view: viewId ?? first });
        }}
      />
    );
  },
};
