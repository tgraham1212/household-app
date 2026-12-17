import type { Meta, StoryObj } from "@storybook/react-vite";

import { Refusal } from "../api/client";
import { assumptions, assumptionsChanged } from "../fixtures/projections";
import { taxRates } from "../fixtures/sample";
import { AssumptionsScreen } from "./AssumptionsScreen";

const done = (): Promise<unknown> => Promise.resolve();

const meta = {
  title: "Screens/Settings, Assumptions",
  component: AssumptionsScreen,
  args: {
    rates: taxRates,
    assumptions,
    onSave: done,
    onSaveAssumptions: done,
    onDefaults: done,
  },
} satisfies Meta<typeof AssumptionsScreen>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The defaults: tax rates of 22%, 15% and 5%, returns of 4.5, 7.5 and 9.5, raises 3.5, inflation 2.5, in cash. */
export const Defaults: Story = { name: "the defaults" };

/** A long-term rate of 20% set by the owner. */
export const Changed: Story = { name: "a rate changed", args: { rates: { ...taxRates, long_term: "20" } } };

/** The owner's own assumptions: a lower expected return, higher inflation, money left over to investments. */
export const AssumptionsChanged: Story = { name: "assumptions changed", args: { assumptions: assumptionsChanged } };

/** The engine refuses a low return above the expected, in its own words, beside the fields. */
export const Refused: Story = {
  name: "an assumption refused",
  args: {
    onSaveAssumptions: () => Promise.reject(new Refusal(400, "The low return must not be above the expected return.")),
  },
};
