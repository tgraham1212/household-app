// Cash over the months ahead as one line from today, with a dashed line at a level to
// stay above (3 months of essentials) and a ringed dot where a bill paid less often than
// monthly falls due, named beside it. Answers "will the cash cover what is coming?" (14.10).

import { CartesianGrid, ComposedChart, Line, ReferenceDot, ReferenceLine, Tooltip, XAxis, YAxis } from "recharts";

import styles from "./charts.module.css";
import { endLabelRoom } from "./NetWorthLine";
import { axisLine, axisTick, chartTheme, roundTicks, tooltipStyle } from "./theme";

export interface CashPoint {
  /** The point's name on the axis, different from every other. */
  label: string;
  /** The cash at that point, in minor units. */
  value: number;
  /** The bills falling due in the month this point ends, named. */
  bills: { name: string; amount: number }[];
}

export interface CashAheadProps {
  /** What the chart shows; the line is named by it. */
  title: string;
  points: readonly CashPoint[];
  /** The level to stay above, drawn dashed with its name. */
  level?: { name: string; value: number };
  formatTick: (value: number) => string;
  formatValue: (value: number) => string;
  width?: number;
  height?: number;
}

/** The rows a bill's name can sit in, nearest the line first. */
export const NAME_ROWS = [
  { position: "bottom", offset: 8 },
  { position: "top", offset: 12 },
  { position: "bottom", offset: 24 },
  { position: "top", offset: 28 },
] as const;

const NAME_CHARACTER = 5.4;
const NAME_GAP = 8;
const Y_AXIS_WIDTH = 52;
const LEFT = 8;

/** The width a name takes on the chart, near enough to keep names apart. */
export function nameWidth(name: string): number {
  return Math.ceil(name.length * NAME_CHARACTER);
}

/**
 * Puts each name, centred at its x, in the first row where it clears the names already in
 * that row and anything else in the way there (such as the figure at the line's end).
 * Returns the row of each name; a name that clears no row goes in the last.
 */
export function placeNames(
  names: readonly { x: number; width: number }[],
  blocked: readonly { row: number; from: number; to: number }[] = [],
): number[] {
  const taken: { row: number; from: number; to: number }[] = [...blocked];
  return names.map(({ x, width }) => {
    const from = x - width / 2;
    const to = x + width / 2;
    const free = NAME_ROWS.findIndex(
      (_, row) => !taken.some((other) => other.row === row && from < other.to + NAME_GAP && other.from < to + NAME_GAP),
    );
    const row = free === -1 ? NAME_ROWS.length - 1 : free;
    taken.push({ row, from, to });
    return row;
  });
}

export function CashAhead({ title, points, level, formatTick, formatValue, width = 500, height = 230 }: CashAheadProps) {
  const rows = points.map(({ label, value }) => ({ label, value }));
  const last = points[points.length - 1];
  const ticks = roundTicks(0, Math.max(...points.map(({ value }) => value), level?.value ?? 0), 3);
  const endText = formatValue(last?.value ?? 0);
  const right = endLabelRoom(endText);
  // Where each point falls across the chart, to keep the bills' names clear of each other.
  const plotLeft = LEFT + Y_AXIS_WIDTH;
  const step = points.length > 1 ? (width - right - plotLeft) / (points.length - 1) : 0;
  const lastX = plotLeft + step * (points.length - 1);
  const billed = points
    .map((point, index) => ({ ...point, x: plotLeft + step * index, name: point.bills.map(({ name }) => name).join(", ") }))
    .filter(({ bills }) => bills.length > 0);
  const nameRows = placeNames(
    billed.map(({ x, name }) => ({ x, width: nameWidth(name) })),
    [0, 1].map((row) => ({ row, from: lastX + 4, to: lastX + 14 + nameWidth(endText) * 1.3 })),
  );

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <ComposedChart
        width={width}
        height={height}
        data={rows}
        margin={{ top: 30, right, bottom: 0, left: LEFT }}
        accessibilityLayer
      >
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis dataKey="label" tick={axisTick} tickLine={false} axisLine={axisLine} tickMargin={6} minTickGap={8} />
        <YAxis
          width={Y_AXIS_WIDTH}
          ticks={ticks}
          domain={[0, ticks[ticks.length - 1]]}
          tick={axisTick}
          tickLine={false}
          axisLine={false}
          tickFormatter={formatTick}
        />
        {level && (
          <ReferenceLine
            y={level.value}
            stroke={chartTheme.muted}
            strokeWidth={chartTheme.referenceWidth}
            strokeDasharray={chartTheme.referenceDash}
            label={{ value: level.name, position: "insideBottomRight", fill: chartTheme.label, fontSize: chartTheme.labelSize }}
          />
        )}
        <Tooltip
          {...tooltipStyle}
          cursor={{ stroke: chartTheme.axis }}
          isAnimationActive={false}
          labelFormatter={(label) => {
            const bills = points.find((point) => point.label === label)?.bills ?? [];
            return [String(label), ...bills.map(({ name, amount }) => `${name} ${formatValue(amount)} due`)].join(", ");
          }}
          formatter={(value) => [formatValue(Number(value)), "Cash"]}
        />
        <Line
          dataKey="value"
          name="Cash"
          stroke={chartTheme.series}
          strokeWidth={chartTheme.lineWidth}
          strokeLinejoin="round"
          strokeLinecap="round"
          dot={false}
          isAnimationActive={false}
        />
        {billed.map(({ label, value, name }, index) => (
          <ReferenceDot
            key={label}
            x={label}
            y={value}
            r={chartTheme.dotRadius}
            fill={chartTheme.surface}
            stroke={chartTheme.value}
            strokeWidth={2}
            label={{
              value: name,
              ...NAME_ROWS[nameRows[index]],
              fill: chartTheme.value,
              fontSize: chartTheme.labelSize,
            }}
          />
        ))}
        {last && (
          <ReferenceDot
            x={last.label}
            y={last.value}
            r={4}
            fill={chartTheme.series}
            stroke={chartTheme.surface}
            strokeWidth={2}
            label={{
              value: endText,
              position: "right",
              offset: 10,
              fill: chartTheme.value,
              fontSize: chartTheme.valueSize,
              fontWeight: 600,
            }}
          />
        )}
      </ComposedChart>
    </figure>
  );
}
