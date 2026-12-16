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

export function CashAhead({ title, points, level, formatTick, formatValue, width = 500, height = 230 }: CashAheadProps) {
  const rows = points.map(({ label, value }) => ({ label, value }));
  const last = points[points.length - 1];
  const ticks = roundTicks(0, Math.max(...points.map(({ value }) => value), level?.value ?? 0), 3);
  const billed = points.filter(({ bills }) => bills.length > 0);

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <ComposedChart
        width={width}
        height={height}
        data={rows}
        margin={{ top: 14, right: endLabelRoom(formatValue(last?.value ?? 0)), bottom: 0, left: 8 }}
        accessibilityLayer
      >
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis dataKey="label" tick={axisTick} tickLine={false} axisLine={axisLine} tickMargin={6} minTickGap={8} />
        <YAxis
          width={52}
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
        {billed.map(({ label, value, bills }) => (
          <ReferenceDot
            key={label}
            x={label}
            y={value}
            r={chartTheme.dotRadius}
            fill={chartTheme.surface}
            stroke={chartTheme.value}
            strokeWidth={2}
            label={{
              value: bills.map(({ name }) => name).join(", "),
              position: "bottom",
              offset: 8,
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
              value: formatValue(last.value),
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
