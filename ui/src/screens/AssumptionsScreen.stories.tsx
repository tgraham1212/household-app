import type { Meta, StoryObj } from "@storybook/react-vite";

import { taxRates } from "../fixtures/sample";
import { AssumptionsScreen } from "./AssumptionsScreen";

const meta = {
  title: "Screens/Settings, Assumptions",
  component: AssumptionsScreen,
  args: { rates: taxRates, onSave: () => Promise.resolve(), onDefaults: () => Promise.resolve() },
} satisfies Meta<typeof AssumptionsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The default rates: 22%, 15% and 5%. */
export const Defaults: Story = { name: "the defaults" };

/** A long-term rate of 20% set by the owner. */
export const Changed: Story = { name: "a rate changed", args: { rates: { ...taxRates, long_term: "20" } } };
