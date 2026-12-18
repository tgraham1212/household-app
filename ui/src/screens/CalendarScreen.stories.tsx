import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import type { CalendarMonth } from "../api/client";
import { calendarMonth } from "../fixtures/sample";
import { CalendarScreen, CalendarStepper } from "./CalendarScreen";

/** November 2026 in full: an invented month with spending on most days. */
const november: CalendarMonth = {
  month: "2026-11",
  today: "2026-12-13",
  days: Array.from({ length: 30 }, (_, index) => ({
    on: `2026-11-${String(index + 1).padStart(2, "0")}`,
    spent: { minor: index === 1 ? 161240 : index % 4 === 3 ? 0 : 1200 + ((index * 3779) % 9400), currency: "USD" },
    groups: [],
    to_sort: { minor: 0, currency: "USD" },
    income: { minor: 0, currency: "USD" },
    due: 0,
  })),
  total: { minor: 0, currency: "USD" },
  before: "2026-10",
  after: "2026-12",
  history_begins_on: "2025-06-14",
  transactions: [],
  groups: [],
  usual_month: null,
  usual_rests_on: 0,
  usual_to_day: null,
  through: "2026-11-30",
  still_to_come: null,
};
november.total.minor = november.days.reduce((sum, day) => sum + day.spent.minor, 0);

const meta = {
  title: "Screens/Cash flow, Calendar",
  component: CalendarScreen,
  args: { month: calendarMonth },
} satisfies Meta<typeof CalendarScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The month under way: days still to come show their number only. */
export const ThisMonth: Story = { name: "this month, to the 13th" };

export const AWholeMonth: Story = { name: "a whole month", args: { month: november } };

/** The stepper that sits at the right of the views row. */
export const Stepper: Story = {
  name: "with its month stepper",
  render: () => {
    const [month, setMonth] = useState<CalendarMonth>(calendarMonth);
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-6)" }}>
        <div style={{ alignSelf: "flex-end" }}>
          <CalendarStepper month={month} onChoose={(next) => setMonth(next === "2026-11" ? november : calendarMonth)} />
        </div>
        <CalendarScreen month={month} />
      </div>
    );
  },
};
