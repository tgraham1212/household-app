import type { Meta, StoryObj } from "@storybook/react-vite";

import { Money } from "./Money";

const meta = {
  title: "Figures/Money",
  component: Money,
  args: { minor: 123456, currency: "USD" },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Money>;

export default meta;
type Story = StoryObj<typeof meta>;

export const FullAmount: Story = {};

export const Negative: Story = { args: { minor: -500 } };

/** Dense tables show whole units; point at the figure to see the exact amount. */
export const WholeUnits: Story = { args: { whole: true } };

/** Equal-width digits keep a right-aligned column lined up digit under digit. */
export const Column: Story = {
  render: () => (
    <div style={{ display: "inline-flex", flexDirection: "column", alignItems: "flex-end" }}>
      {[111111, 888888, 4705, -165000, 24186000].map((minor) => (
        <Money key={minor} minor={minor} currency="USD" />
      ))}
    </div>
  ),
};

export const OtherCurrencies: Story = {
  render: () => (
    <div style={{ display: "inline-flex", flexDirection: "column", alignItems: "flex-end" }}>
      <Money minor={99999999} currency="EUR" />
      <Money minor={1500} currency="JPY" />
      <Money minor={1234567} currency="KWD" />
    </div>
  ),
};
