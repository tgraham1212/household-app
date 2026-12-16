import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { CURRENCY, homeMortgage } from "../fixtures/sample";
import { formatMoney, formatWholeUnits } from "../format/money";
import { LoanYears } from "./LoanYears";

const meta = {
  title: "Charts/LoanYears",
  component: LoanYears,
  args: {
    title: "Home Mortgage, each year",
    years: homeMortgage.years.map(({ year, principal, interest }) => ({
      year,
      principal: principal.minor,
      interest: interest.minor,
    })),
    formatTick: (minor: number) => formatWholeUnits(Math.round(minor), CURRENCY),
    formatValue: (minor: number) => formatMoney(Math.round(minor), CURRENCY),
  },
  decorators: [
    (Story, { args }) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Panel title={args.title} note="principal and interest">
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof LoanYears>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Each year until the loan is paid off: principal at the bottom, interest above it. */
export const ToPayoff: Story = {};
