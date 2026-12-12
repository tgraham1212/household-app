// Columns split into parts, one column per period. Answers "how big is the
// total, and what is it made of?". Every part is named in a legend.

import { Bar, BarChart, CartesianGrid, Tooltip, XAxis, YAxis, type BarShapeProps } from "recharts";

import { Legend } from "../components/Legend";
import type { ColorToken } from "../tokens/tokens";
import styles from "./charts.module.css";
import { axisLine, axisTick, chartTheme, colorVar, roundTicks, tooltipStyle } from "./theme";

export interface ColumnSeries {
  /** The part's name, such as a category. */
  name: string;
  /** The colour token it is drawn in. */
  color: ColorToken;
  /** One value per period, in the order of `labels`. */
  values: number[];
}

export interface StackedColumnsProps {
  /** What the chart shows. With one series this is what names it. */
  title: string;
  /** The periods along the bottom, such as months. */
  labels: readonly string[];
  /** The parts of each column, from the bottom up. */
  series: ColumnSeries[];
  /** Turns a value into the short text on the axis. */
  formatTick: (value: number) => string;
  /** Turns a value into the full text in the pointer box. */
  formatValue: (value: number) => string;
  width?: number;
  height?: number;
}

// One part of a column, drawn a little short so a gap in the surface colour
// separates it from its neighbours.
function segment({ x, y, width, height, fill }: BarShapeProps) {
  const gap = chartTheme.segmentGap;
  return (
    <rect
      x={x}
      y={y + gap / 2}
      width={width}
      height={Math.max(1, height - gap)}
      rx={chartTheme.segmentRadius}
      fill={fill}
    />
  );
}

export function StackedColumns({
  title,
  labels,
  series,
  formatTick,
  formatValue,
  width = 640,
  height = 260,
}: StackedColumnsProps) {
  const rows = labels.map((label, period) => ({
    label,
    ...Object.fromEntries(series.map(({ name, values }) => [name, values[period]])),
  }));
  const tallest = Math.max(
    ...labels.map((_, period) => series.reduce((sum, { values }) => sum + values[period], 0)),
  );
  const ticks = roundTicks(0, tallest);

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <BarChart
        width={width}
        height={height}
        data={rows}
        margin={{ top: 10, right: 6, bottom: 0, left: 8 }}
        barCategoryGap={chartTheme.columnGap}
        accessibilityLayer
      >
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis dataKey="label" tick={axisTick} tickLine={false} axisLine={axisLine} tickMargin={6} />
        <YAxis
          width={52}
          ticks={ticks}
          domain={[0, ticks[ticks.length - 1]]}
          tick={axisTick}
          tickLine={false}
          axisLine={false}
          tickFormatter={formatTick}
        />
        <Tooltip
          {...tooltipStyle}
          cursor={{ fill: chartTheme.grid }}
          isAnimationActive={false}
          formatter={(value) => formatValue(Number(value))}
        />
        {series.map(({ name, color }) => (
          <Bar
            key={name}
            dataKey={name}
            stackId="all"
            fill={colorVar(color)}
            shape={segment}
            isAnimationActive={false}
          />
        ))}
      </BarChart>
      {series.length > 1 && (
        <Legend label={`${title}: series`} items={series.map(({ name, color }) => ({ label: name, color }))} />
      )}
    </figure>
  );
}
