// The look every chart shares. Colours, type sizes and line weights come from
// the tokens, so a chart cannot drift from the rest of the screen.

import type { CSSProperties } from "react";

import { spacing, textSizes, type ColorToken } from "../tokens/tokens";

// A token as a value a chart mark can take. Charts are drawn in SVG, which
// reads CSS variables directly.
export const colorVar = (token: ColorToken): string => `var(--color-${token})`;

export const chartTheme = {
  // Colours by the job they do.
  series: colorVar("accent"), // the main series, and the latest column
  muted: colorVar("mark-muted"), // earlier columns, context
  grid: colorVar("rule-grid"),
  axis: colorVar("rule-axis"),
  label: colorVar("text-quiet"), // axis and reference labels
  value: colorVar("text"), // a figure written on the chart
  surface: colorVar("surface"), // gaps between marks, rings around dots

  // Type.
  labelSize: textSizes.xs,
  valueSize: textSizes.base,

  // Lines.
  lineWidth: 2,
  referenceWidth: 1.5,
  referenceDash: "6 4", // a level to compare against, such as the usual month
  projectionDash: "2 5", // a path that has not happened yet
  bandOpacity: 0.18, // the likely range around a projection

  // Columns.
  columnRadius: 3, // rounded top corners
  columnGap: "19%", // the share of each slot left empty on each side of a column
  segmentRadius: 1.5,
  segmentGap: 2, // the gap between stacked segments, in the surface colour
  dotRadius: 5,
} as const;

// Evenly spaced round numbers that cover `low` to `high`, for the value axis:
// steps of 1, 2, 2.5 or 5 times a power of ten, so labels read 0, 1,000,
// 2,000 and not 0, 950, 1,900.
export function roundTicks(low: number, high: number, steps = 4): number[] {
  if (low === 0 && high === 0) return [0, 1]; // nothing to show yet
  const rough = (high - low || Math.abs(high)) / steps;
  const magnitude = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 2.5, 5, 10].map((times) => times * magnitude).find((size) => size >= rough) ?? rough;
  const first = Math.floor(low / step) * step;
  const count = Math.max(1, Math.ceil((high - first) / step));
  return Array.from({ length: count + 1 }, (_, index) => first + index * step);
}

// The line and tick marks of an axis.
export const axisTick = { fill: chartTheme.label, fontSize: chartTheme.labelSize } as const;
export const axisLine = { stroke: chartTheme.axis } as const;

// The box that follows the pointer and names the figures under it.
export const tooltipStyle: {
  contentStyle: CSSProperties;
  labelStyle: CSSProperties;
  itemStyle: CSSProperties;
} = {
  contentStyle: {
    background: colorVar("surface-band"),
    border: `1px solid ${chartTheme.axis}`,
    borderRadius: 0,
    padding: `${spacing[3]}px ${spacing[4]}px`,
    fontSize: textSizes.sm,
  },
  labelStyle: { color: chartTheme.label, marginBottom: spacing[1] },
  itemStyle: { color: chartTheme.value, padding: 0 },
};

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** A day as its month and short year, for a time axis: "2025-03-03" is "Mar 25". */
export function shortMonth(day: string): string {
  return `${MONTHS[Number(day.slice(5, 7)) - 1]} ${day.slice(2, 4)}`;
}

// The days to label on a time axis: the first day of the series, then the first
// day held in every few months, so that no more than `most` labels are written.
export function monthTicks(days: readonly string[], most = 9): string[] {
  if (days.length === 0) return [];
  const monthIndex = (day: string) => Number(day.slice(0, 4)) * 12 + Number(day.slice(5, 7)) - 1;
  const first = monthIndex(days[0]);
  const span = monthIndex(days[days.length - 1]) - first + 1;
  const step = [1, 2, 3, 6, 12].find((months) => span / months <= most) ?? 12;
  const ticks = [days[0]];
  let last = first;
  for (const day of days) {
    const month = monthIndex(day);
    if (month !== last && (month - first) % step === 0) ticks.push(day);
    if (month !== last) last = month;
  }
  return ticks;
}
