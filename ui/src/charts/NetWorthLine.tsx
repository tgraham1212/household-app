// Net worth at each month end as one line over a faint area. Answers "how has
// net worth moved?". When every figure is above 0 the axis starts at a round
// figure near the lowest one, not at 0, so the line is not flattened (13.27).

import { Area, CartesianGrid, ComposedChart, ReferenceDot, Tooltip, XAxis, YAxis } from "recharts";

import styles from "./charts.module.css";
import { axisLine, axisTick, chartTheme, monthTicks, roundTicks, shortMonth, tooltipStyle } from "./theme";

export interface NetWorthLineProps {
  /** What the chart shows; with one series this is what names it. */
  title: string;
  /** The month ends, as YYYY-MM-DD, the last being today. */
  days: readonly string[];
  /** Net worth at each day, in minor units. */
  values: readonly number[];
  /** Turns a value into the short text on the axis. */
  formatTick: (value: number) => string;
  /** Turns a value into the full text at the line's end and in the pointer box. */
  formatValue: (value: number) => string;
  width?: number;
  height?: number;
}

/** The value axis: near the figures when all are above 0, and through 0 otherwise. */
export function lineTicks(values: readonly number[]): number[] {
  if (values.length === 0) return roundTicks(0, 0);
  const low = Math.min(...values);
  const high = Math.max(...values);
  if (low > 0) {
    const ticks = roundTicks(low, high);
    if (ticks[0] > 0) return ticks;
    // The steps are wider than the lowest figure: start at its leading digit instead.
    const unit = 10 ** Math.floor(Math.log10(low));
    const first = Math.floor(low / unit) * unit;
    return [first, ...ticks.filter((tick) => tick > first)];
  }
  return roundTicks(Math.min(0, low), Math.max(0, high));
}

const AREA_OPACITY = 0.1;
const LABEL_CHARACTER = 8; // the width of a character of the end label, near enough

/** The room on the right for the latest figure, written past the line's end. A chart
 * drawn under this one can take the same room so that their months line up. */
export function endLabelRoom(text: string): number {
  return Math.ceil(text.length * LABEL_CHARACTER) + 24;
}

export function NetWorthLine({
  title,
  days,
  values,
  formatTick,
  formatValue,
  width = 1180,
  height = 260,
}: NetWorthLineProps) {
  const rows = days.map((day, index) => ({ day, value: values[index] }));
  const ticks = lineTicks(values);
  const lastDay = days[days.length - 1];
  const lastValue = values[values.length - 1];
  const room = lastDay === undefined ? 20 : endLabelRoom(formatValue(lastValue));

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <ComposedChart
        width={width}
        height={height}
        data={rows}
        margin={{ top: 12, right: room, bottom: 0, left: 8 }}
        accessibilityLayer
      >
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis
          dataKey="day"
          ticks={monthTicks(days)}
          tickFormatter={shortMonth}
          tick={axisTick}
          tickLine={false}
          axisLine={axisLine}
          tickMargin={6}
        />
        <YAxis
          width={64}
          ticks={ticks}
          domain={[ticks[0], ticks[ticks.length - 1]]}
          allowDataOverflow
          tick={axisTick}
          tickLine={false}
          axisLine={false}
          tickFormatter={formatTick}
        />
        <Tooltip
          {...tooltipStyle}
          cursor={{ stroke: chartTheme.axis }}
          isAnimationActive={false}
          labelFormatter={(day) => shortMonth(String(day))}
          formatter={(value) => [formatValue(Number(value)), title]}
        />
        <Area
          dataKey="value"
          name={title}
          baseValue={ticks[0]}
          stroke={chartTheme.series}
          strokeWidth={chartTheme.lineWidth}
          strokeLinejoin="round"
          fill={chartTheme.series}
          fillOpacity={AREA_OPACITY}
          dot={false}
          isAnimationActive={false}
        />
        {lastDay !== undefined && (
          <ReferenceDot
            x={lastDay}
            y={lastValue}
            r={4}
            fill={chartTheme.series}
            stroke={chartTheme.surface}
            strokeWidth={2}
            label={{
              value: formatValue(lastValue),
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
