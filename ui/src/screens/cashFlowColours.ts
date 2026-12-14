// Colours for the cash flow charts (requirement 11.18). The first 7 spending
// groups, in the owner's order, take the 7 category colours; every further
// group is drawn together as "Other" in the muted colour. A chart of one group
// colours its categories the same way, by their place in the group.

import type { ColumnSeries } from "../charts/StackedColumns";
import { categoryColor, categoryColors, type ColorToken } from "../tokens/tokens";

export const OTHER = "Other";

/** The colour of the group or category at this place in the owner's order (0 is first). */
export function cashFlowColour(position: number): ColorToken {
  return position < categoryColors.length ? categoryColor(position) : "mark-muted";
}

/**
 * Series for a stacked chart: one for each of the first 7 entries, in order,
 * and one "Other" holding the sum of the rest, month by month.
 */
export function colourSeries(entries: readonly { name: string; values: readonly number[] }[]): ColumnSeries[] {
  const shown = entries.slice(0, categoryColors.length).map((entry, position) => ({
    name: entry.name,
    color: cashFlowColour(position),
    values: [...entry.values],
  }));
  const rest = entries.slice(categoryColors.length);
  if (rest.length === 0) return shown;
  const months = rest[0].values.length;
  const values = Array.from({ length: months }, (_, month) => rest.reduce((sum, entry) => sum + entry.values[month], 0));
  return [...shown, { name: OTHER, color: "mark-muted", values }];
}
