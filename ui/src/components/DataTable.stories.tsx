import type { Meta, StoryObj } from "@storybook/react-vite";

import { categories, CURRENCY, latest, usual, type Category } from "../fixtures/sample";
import { DataTable, type Column } from "./DataTable";
import { Money } from "./Money";

const meta = {
  title: "Components/DataTable",
  decorators: [
    (Story) => (
      <div style={{ padding: "var(--space-7)", maxWidth: 520 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta;

export default meta;
type Story = StoryObj<typeof meta>;

const columns: Column<Category>[] = [
  { id: "name", header: "Category", rowHeader: true, cell: (category) => category },
  {
    id: "usual",
    header: "Usual month",
    align: "right",
    cell: (category) => <Money minor={usual(category)} currency={CURRENCY} whole />,
  },
  {
    id: "latest",
    header: "November",
    align: "right",
    cell: (category) => <Money minor={latest(category)} currency={CURRENCY} whole />,
  },
  {
    id: "difference",
    header: "Difference",
    align: "right",
    cell: (category) => <Money minor={latest(category) - usual(category)} currency={CURRENCY} whole />,
  },
];

const sum = (amount: (category: Category) => number) =>
  categories.reduce((running, category) => running + amount(category), 0);

const total = {
  name: "Total",
  usual: <Money minor={sum(usual)} currency={CURRENCY} whole />,
  latest: <Money minor={sum(latest)} currency={CURRENCY} whole />,
  difference: <Money minor={sum(latest) - sum(usual)} currency={CURRENCY} whole />,
};

const table = (extra: { withTotal?: boolean; selectedKey?: string } = {}) => (
  <DataTable
    caption="November spending by category, against a usual month"
    columns={columns}
    rows={[...categories]}
    rowKey={(category) => category}
    selectedKey={extra.selectedKey}
    total={extra.withTotal ? total : undefined}
  />
);

/** The total row sits under a single rule and is closed by the double rule. */
export const WithATotal: Story = { render: () => table({ withTotal: true }) };

/** With no total, no row carries the double rule. */
export const WithoutATotal: Story = { render: () => table() };

/** The selected row takes the selected background and heavier lettering. */
export const WithASelectedRow: Story = {
  render: () => table({ withTotal: true, selectedKey: "Dining" }),
};
