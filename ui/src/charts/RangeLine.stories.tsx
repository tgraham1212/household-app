import type { Meta, StoryObj } from "@storybook/react-vite";

import { Panel } from "../components/Panel";
import { longTerm } from "../fixtures/projections";
import { dollars, thousands } from "../screens/investmentParts";
import { RangeLine } from "./RangeLine";

const points = longTerm.points;
const net = (which: "expected" | "low" | "high" | "today_dollars") => points.map((point) => point.net_worth[which].minor);

const meta = {
  title: "Charts/RangeLine",
  component: RangeLine,
  args: {
    title: "Net worth over 20 years",
    labels: points.map((point) => point.on.slice(0, 4)),
    expected: net("expected"),
    low: net("low"),
    high: net("high"),
    todayDollars: net("today_dollars"),
    labelsShown: points.filter((point) => point.years % 5 === 0).map((point) => point.on.slice(0, 4)),
    formatTick: thousands,
    formatValue: dollars,
  },
  decorators: [
    (Story, { args }) => (
      <div style={{ padding: "var(--space-7)", maxWidth: args.compact ? 260 : undefined }}>
        <Panel title={args.compact ? "Investments" : "Net worth"}>
          <Story />
        </Panel>
      </div>
    ),
  ],
} satisfies Meta<typeof RangeLine>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The expected line with its low and high lines, and the moment a loan is paid off. */
export const TwentyYears: Story = { args: { marker: { at: "2041", text: "mortgage paid off" } } };

/** Five years ahead: the same chart, cut short. */
export const FiveYears: Story = {
  args: {
    title: "Net worth over 5 years",
    labels: points.slice(0, 6).map((point) => point.on.slice(0, 4)),
    expected: net("expected").slice(0, 6),
    low: net("low").slice(0, 6),
    high: net("high").slice(0, 6),
    todayDollars: net("today_dollars").slice(0, 6),
    labelsShown: points.slice(0, 6).map((point) => point.on.slice(0, 4)),
  },
};

/** Small, with no value axis, for placing beside others on one scale. */
export const Small: Story = {
  args: {
    compact: true,
    title: "Investments over 20 years",
    expected: points.map((point) => point.parts.investments.expected.minor),
    low: points.map((point) => point.parts.investments.low.minor),
    high: points.map((point) => point.parts.investments.high.minor),
    todayDollars: points.map((point) => point.parts.investments.today_dollars.minor),
    labelsShown: undefined,
    color: "category-2",
  },
};

/** A figure below 0 brings 0 onto the axis, drawn as a line. */
export const ThroughZero: Story = {
  args: {
    expected: net("expected").map((value) => value - 90000000),
    low: net("low").map((value) => value - 90000000),
    high: net("high").map((value) => value - 90000000),
  },
};
