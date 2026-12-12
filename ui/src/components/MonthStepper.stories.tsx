import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import { MonthStepper } from "./MonthStepper";

const meta = {
  title: "Components/MonthStepper",
  component: MonthStepper,
  args: { label: "November 2026", onPrevious: () => {}, onNext: () => {} },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof MonthStepper>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Stepper: Story = {};

/** At the latest month there is nothing later to show, so "next" is switched off. */
export const AtTheLatestMonth: Story = { args: { nextDisabled: true } };

const monthNames = ["August 2026", "September 2026", "October 2026", "November 2026"];

/** The stepper only reports presses; the screen that uses it decides which month to show. */
export const Working: Story = {
  render: () => {
    const [index, setIndex] = useState(monthNames.length - 1);
    return (
      <MonthStepper
        label={monthNames[index]}
        onPrevious={() => setIndex(index - 1)}
        onNext={() => setIndex(index + 1)}
        previousDisabled={index === 0}
        nextDisabled={index === monthNames.length - 1}
      />
    );
  },
};
