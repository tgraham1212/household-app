// Lines over the same days, one per account, with an optional dashed line to
// compare against (the S&P 500). Answers "how has each one done against the
// market?". Every line is named in the legend and again at its right end.

import { CartesianGrid, Line, LineChart, ReferenceLine, Tooltip, usePlotArea, useYAxisScale, XAxis, YAxis } from "recharts";

import { Legend } from "../components/Legend";
import type { ColorToken } from "../tokens/tokens";
import styles from "./charts.module.css";
import { axisLine, axisTick, chartTheme, colorVar, monthTicks, roundTicks, shortMonth, tooltipStyle } from "./theme";

export interface ReturnLine {
  name: string;
  color: ColorToken;
  /** One value a day, in the order of `days`; null where there is none. */
  values: (number | null)[];
}

export interface ReturnChartProps {
  /** What the chart shows. */
  title: string;
  /** The days along the bottom, as YYYY-MM-DD. */
  days: readonly string[];
  lines: ReturnLine[];
  /** A line to compare against, drawn dashed in a quiet colour. */
  reference?: { name: string; values: (number | null)[] };
  /** Turns a value into the short text on the axis. */
  formatTick: (value: number) => string;
  /** Turns a value into the full text at a line's end and in the pointer box. */
  formatValue: (value: number) => string;
  /** Draw a line at zero, for returns. */
  zeroLine?: boolean;
  width?: number;
  height?: number;
}

const REFERENCE = "text-quiet" as const;
const LABEL_GAP = 13; // the least distance between two end labels, in pixels
const LABEL_CHARACTER = 6.8; // the width of a character of the end labels, near enough

interface EndLabel {
  name: string;
  value: number;
  quiet: boolean;
}

/** The last value of a run of values that may have gaps. */
function lastOf(values: readonly (number | null)[]): number | null {
  for (let at = values.length - 1; at >= 0; at -= 1) {
    const value = values[at];
    if (value !== null && value !== undefined) return value;
  }
  return null;
}

/** Spread label positions apart so that none is closer than `gap` to the next. */
export function spread(positions: number[], gap: number): number[] {
  const order = positions.map((y, index) => ({ y, index })).sort((a, b) => a.y - b.y);
  for (let at = 1; at < order.length; at += 1) {
    order[at].y = Math.max(order[at].y, order[at - 1].y + gap);
  }
  const placed = [...positions];
  for (const { y, index } of order) placed[index] = y;
  return placed;
}

// The name and latest value of each line, written just past its end.
function EndLabels({ labels, formatValue }: { labels: EndLabel[]; formatValue: (value: number) => string }) {
  const plot = usePlotArea();
  const scale = useYAxisScale();
  if (!plot || !scale) return null;
  const at = spread(
    labels.map(({ value }) => Number(scale(value))),
    LABEL_GAP,
  );
  return (
    <g>
      {labels.map(({ name, value, quiet }, index) => (
        <text
          key={name}
          x={plot.x + plot.width + 8}
          y={at[index]}
          dominantBaseline="middle"
          fontSize={chartTheme.labelSize + 1}
          fill={quiet ? chartTheme.label : chartTheme.value}
        >
          {name} {formatValue(value)}
        </text>
      ))}
    </g>
  );
}

export function ReturnChart({
  title,
  days,
  lines,
  reference,
  formatTick,
  formatValue,
  zeroLine = false,
  width = 1180,
  height = 300,
}: ReturnChartProps) {
  const rows = days.map((day, index) => {
    const row: Record<string, string | number | null> = { day };
    lines.forEach((line, position) => {
      row[`line${position}`] = line.values[index] ?? null;
    });
    if (reference) row.reference = reference.values[index] ?? null;
    return row;
  });
  const all = [...lines.flatMap((line) => line.values), ...(reference?.values ?? [])].filter(
    (value): value is number => value !== null && value !== undefined,
  );
  const ticks = roundTicks(Math.min(0, ...all), Math.max(0, ...all));

  const labels: EndLabel[] = [
    ...lines.map((line) => ({ name: line.name, value: lastOf(line.values), quiet: false })),
    ...(reference ? [{ name: reference.name, value: lastOf(reference.values), quiet: true }] : []),
  ].filter((label): label is EndLabel => label.value !== null);
  // Room on the right for the longest end label.
  const room = Math.ceil(
    Math.max(80, ...labels.map(({ name, value }) => `${name} ${formatValue(value)}`.length * LABEL_CHARACTER)) + 16,
  );

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <Legend
        label={`${title}: series`}
        items={[
          ...lines.map((line) => ({ label: line.name, color: line.color, mark: "line" as const })),
          ...(reference ? [{ label: reference.name, color: REFERENCE, mark: "dashed" as const }] : []),
        ]}
      />
      <LineChart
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
          tick={axisTick}
          tickLine={false}
          axisLine={false}
          tickFormatter={formatTick}
        />
        {zeroLine && <ReferenceLine y={0} stroke={chartTheme.axis} />}
        <Tooltip
          {...tooltipStyle}
          cursor={{ stroke: chartTheme.axis }}
          isAnimationActive={false}
          formatter={(value) => formatValue(Number(value))}
        />
        {lines.map((line, position) => (
          <Line
            key={line.name}
            dataKey={`line${position}`}
            name={line.name}
            stroke={colorVar(line.color)}
            strokeWidth={chartTheme.lineWidth}
            strokeLinejoin="round"
            strokeLinecap="round"
            dot={false}
            connectNulls={false}
            isAnimationActive={false}
          />
        ))}
        {reference && (
          <Line
            dataKey="reference"
            name={reference.name}
            stroke={colorVar(REFERENCE)}
            strokeWidth={chartTheme.referenceWidth}
            strokeDasharray={chartTheme.referenceDash}
            dot={false}
            isAnimationActive={false}
          />
        )}
        <EndLabels labels={labels} formatValue={formatValue} />
      </LineChart>
    </figure>
  );
}
