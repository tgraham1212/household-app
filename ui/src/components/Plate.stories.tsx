import type { Meta, StoryObj } from "@storybook/react-vite";

import { Button } from "./Button";
import { Plate } from "./Plate";
import { TextField } from "./TextField";

const meta = {
  title: "Components/Plate",
  component: Plate,
  args: {
    children: (
      <>
        <TextField label="Password" kind="password" value="" onChange={() => {}} />
        <Button kind="main">Unlock</Button>
      </>
    ),
  },
} satisfies Meta<typeof Plate>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The icon and name stand on the double rule; the screen's content follows. */
export const NoHeading: Story = { name: "no heading" };

export const WithAHeading: Story = { name: "with a heading", args: { heading: "home is locked" } };

/** The recovery key needs a wider column. */
export const Wide: Story = { args: { heading: "Recovery key for home", width: "wide" } };
