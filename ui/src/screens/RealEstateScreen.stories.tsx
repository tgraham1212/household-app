import type { Meta, StoryObj } from "@storybook/react-vite";

import { Refusal } from "../api/client";
import { propertiesSample } from "../fixtures/sample";
import { RealEstateScreen } from "./RealEstateScreen";

const meta = {
  title: "Screens/RealEstateScreen",
  component: RealEstateScreen,
  args: {
    properties: propertiesSample,
    onAdd: () => Promise.resolve(3),
    onChange: () => Promise.resolve(),
    onRemove: () => Promise.resolve(),
  },
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)" }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof RealEstateScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The home, valued by RentCast and linked to its mortgage, and a cabin at the owner's own value. */
export const TwoProperties: Story = {};

/** A save the engine refuses shows its words above the fields. */
export const Refused: Story = {
  args: { onChange: () => Promise.reject<void>(new Refusal(422, "A ZIP code has 5 digits.")) },
};

/** No properties yet. */
export const Nothing: Story = { args: { properties: { properties: [], loans: [], zillow: false } } };
