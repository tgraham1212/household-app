import type { Meta, StoryObj } from "@storybook/react-vite";

import { ChartBox } from "./ChartBox";
import { GainBars } from "./GainBars";

const meta = {
  title: "Charts/GainBars",
  component: GainBars,
  args: {
    title: "Gain by holding",
    bars: [
      { label: "NFTSX", value: 843800 },
      { label: "NFBND", value: 245000 },
      { label: "LNTR", value: 149800 },
      { label: "NFINX", value: 3700 },
    ],
    formatValue: (minor: number) => `${minor < 0 ? "-" : "+"}$${Math.abs(Math.round(minor / 100)).toLocaleString("en-US")}`,
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 620 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof GainBars>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Gains only, largest first. */
export const Gains: Story = {
  render: (args) => (
    <ChartBox height={110} fallbackWidth={560} grow="row">
      {(size) => <GainBars {...args} {...size} />}
    </ChartBox>
  ),
};

/** A loss goes the other way from the zero line, in the loss colour. */
export const WithALoss: Story = {
  args: {
    bars: [
      { label: "NFTSX", value: 843800 },
      { label: "NFBND", value: 245000 },
      { label: "NFINX", value: 3700 },
      { label: "SMTS", value: -12000 },
    ],
  },
  render: (args) => (
    <ChartBox height={110} fallbackWidth={560} grow="row">
      {(size) => <GainBars {...args} {...size} />}
    </ChartBox>
  ),
};
