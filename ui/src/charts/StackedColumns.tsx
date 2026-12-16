// Columns split into parts, one column per period. Answers "how big is the
// total, and what is it made of?". Every part is named in a legend. A line may
// run across the columns (such as income against spending), and the last few
// periods may be marked as still ahead.

import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceArea,
  Tooltip,
  XAxis,
  YAxis,
  type BarShapeProps,
} from "recharts";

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
  /** The periods along the bottom, such as months. Each is different from the rest. */
  labels: readonly string[];
  /** The parts of each column, from the bottom up. */
  series: ColumnSeries[];
  /** A line across the columns, in the same units, such as income. It is named in the legend. */
  line?: ColumnSeries;
  /** How many of the last periods have not happened yet: drawn fainter and marked "ahead". */
  ahead?: number;
  /** Turns a value into the short text on the axis. */
  formatTick: (value: number) => string;
  /** Turns a value into the full text in the pointer box. */
  formatValue: (value: number) => string;
  width?: number;
  height?: number;
}

// How faint a column that has not happened yet is drawn.
const AHEAD_OPACITY = 0.5;

// One part of a column, drawn a little short so a gap in the surface colour
// separates it from its neighbours. Columns from `aheadFrom` on are fainter.
function segmentFor(aheadFrom: number) {
  return function segment({ x, y, width, height, fill, index }: BarShapeProps) {
    const gap = chartTheme.segmentGap;
    return (
      <rect
        x={x}
        y={y + gap / 2}
        width={width}
        height={Math.max(1, height - gap)}
        rx={chartTheme.segmentRadius}
        fill={fill}
        opacity={index >= aheadFrom ? AHEAD_OPACITY : undefined}
      />
    );
  };
}

export function StackedColumns({
  title,
  labels,
  series,
  line,
  ahead = 0,
  formatTick,
  formatValue,
  width = 640,
  height = 260,
}: StackedColumnsProps) {
  const rows = labels.map((label, period) => ({
    label,
    ...Object.fromEntries(series.map(({ name, values }) => [name, values[period]])),
    ...(line ? { [line.name]: line.values[period] } : {}),
  }));
  const tallest = Math.max(
    ...labels.map((_, period) =>
      Math.max(series.reduce((sum, { values }) => sum + values[period], 0), line ? line.values[period] : 0),
    ),
  );
  const ticks = roundTicks(0, tallest);
  const aheadFrom = ahead > 0 ? labels.length - ahead : labels.length;
  const legended = series.length > 1 || line !== undefined;

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <ComposedChart
        width={width}
        height={height}
        data={rows}
        margin={{ top: ahead > 0 ? 24 : 10, right: 6, bottom: 0, left: 8 }}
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
        {ahead > 0 && (
          <ReferenceArea
            x1={labels[aheadFrom]}
            x2={labels[labels.length - 1]}
            fill={chartTheme.grid}
            fillOpacity={0.5}
            label={{
              // Above the shading, so a line near the top of the chart never crosses it.
              value: "ahead",
              position: "top",
              fill: chartTheme.label,
              fontSize: chartTheme.labelSize,
            }}
          />
        )}
        <Tooltip
          {...tooltipStyle}
          cursor={{ fill: chartTheme.grid }}
          isAnimationActive={false}
          labelFormatter={(label) => (labels.indexOf(String(label)) >= aheadFrom ? `${label}, ahead` : String(label))}
          formatter={(value) => formatValue(Number(value))}
        />
        {series.map(({ name, color }) => (
          <Bar
            key={name}
            dataKey={name}
            stackId="all"
            fill={colorVar(color)}
            shape={segmentFor(aheadFrom)}
            isAnimationActive={false}
          />
        ))}
        {line && (
          <Line
            dataKey={line.name}
            name={line.name}
            stroke={colorVar(line.color)}
            strokeWidth={chartTheme.lineWidth}
            strokeLinejoin="round"
            strokeLinecap="round"
            dot={false}
            isAnimationActive={false}
          />
        )}
      </ComposedChart>
      {legended && (
        <Legend
          label={`${title}: series`}
          items={[
            ...series.map(({ name, color }) => ({ label: name, color })),
            ...(line ? [{ label: line.name, color: line.color, mark: "line" as const }] : []),
          ]}
        />
      )}
    </figure>
  );
}
