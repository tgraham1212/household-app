import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import type { CalendarMonth, CalendarTransaction } from "../api/client";
import { calendarMonth } from "../fixtures/sample";
import { CalendarScreen, CalendarStepper } from "./CalendarScreen";

const usd = (minor: number) => ({ minor, currency: "USD" });

/** A purchase of December's, used as the shape of November's invented ones. */
const template = calendarMonth.transactions.find((transaction) => transaction.counts_as === "spending")!;

const novemberDays = Array.from({ length: 30 }, (_, index) => {
  const minor = index === 1 ? 161240 : index % 4 === 3 ? 0 : 1200 + ((index * 3779) % 9400);
  const group = calendarMonth.groups[index % 3];
  return {
    on: `2026-11-${String(index + 1).padStart(2, "0")}`,
    spent: usd(minor),
    groups: minor > 0 ? [{ group_id: group.id, spent: usd(minor) }] : [],
    to_sort: usd(0),
    income: usd(index === 0 ? 294000 : 0),
    due: 0,
  };
});

const novemberTransactions: CalendarTransaction[] = novemberDays
  .filter((day) => day.spent.minor > 0)
  .map((day, index) => ({
    ...template,
    id: 9000 + index,
    posted_on: day.on,
    description: `Invented purchase ${index + 1}`,
    amount: usd(-day.spent.minor),
    category: { ...template.category!, group_id: day.groups[0].group_id },
    group_id: day.groups[0].group_id,
  }))
  .reverse();

const novemberTotal = novemberDays.reduce((sum, day) => sum + day.spent.minor, 0);

/** November 2026 in full: an invented month with spending on most days, against its usual month. */
const november: CalendarMonth = {
  month: "2026-11",
  today: "2026-12-13",
  days: novemberDays,
  total: usd(novemberTotal),
  before: "2026-10",
  after: "2026-12",
  history_begins_on: "2025-06-14",
  transactions: novemberTransactions,
  groups: calendarMonth.groups,
  usual_month: usd(310000),
  usual_rests_on: 11,
  usual_to_day: novemberDays.map((_, index) => usd(Math.round((310000 * (index + 1)) / 30))),
  through: "2026-11-30",
  still_to_come: null,
};

const meta = {
  title: "Screens/Cash flow, Calendar",
  component: CalendarScreen,
  args: { month: calendarMonth },
} satisfies Meta<typeof CalendarScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The month under way: the latest day with a transaction is chosen first. */
export const ThisMonth: Story = { name: "this month, to the 13th" };

/** The busy Saturday: 14 transactions in 4 groups and a transfer. */
export const BusyDay: Story = { name: "the busy 5th chosen", args: { chosenOn: "2026-12-05" } };

/** A day with nothing on it. */
export const QuietDay: Story = { name: "a day with nothing chosen", args: { chosenOn: "2026-12-03" } };

/** Money in, and a day after today with a bill due. */
export const MoneyIn: Story = { name: "payday chosen", args: { chosenOn: "2026-12-01" } };

export const AWholeMonth: Story = { name: "a whole month", args: { month: november } };

/** No whole month of history yet: no usual figure and no usual line. */
export const NoUsualMonth: Story = {
  name: "no usual month yet",
  args: { month: { ...november, usual_month: null, usual_to_day: null } },
};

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
