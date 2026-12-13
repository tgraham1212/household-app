import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { sections } from "../fixtures/sample";
import { AppHeader } from "./AppHeader";
import { MonthStepper } from "./MonthStepper";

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
export const SpendingYearGrid: Story = {
  name: "Spending, Year grid",
  args: {
    sections,
    currentSection: "spending",
    currentView: "year-grid",
    controls: <MonthStepper label="November 2026" onPrevious={() => {}} onNext={() => {}} nextDisabled />,
  },
};

/** While a profile is open the header offers Lock beside its name. */
export const WithLock: Story = {
  name: "with Lock",
  args: { profile: "home", onLock: () => {} },
};

export const NoProfileOpen: Story = {
  name: "no profile open",
  args: { profile: null },
};

/** Click a section or a view to move the markers. */
export const Clickable: Story = {
  render: (args) => {
    const [place, setPlace] = useState({ section: "spending", view: "year-grid" });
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
