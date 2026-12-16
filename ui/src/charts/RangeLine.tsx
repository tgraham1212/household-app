// A projection as one line with its range: the expected path in a solid line, a low and a
// high line either side of it, and the band between them. Answers "where is this heading,
// and how far off could it be?". A small version, with no value axis, is drawn beside others
// on one shared scale; a marker names a moment on the way, such as a loan paid off.

import { Area, CartesianGrid, ComposedChart, Line, ReferenceLine, Tooltip, XAxis, YAxis } from "recharts";

import { Legend } from "../components/Legend";
import type { ColorToken } from "../tokens/tokens";
import styles from "./charts.module.css";
import { axisLine, axisTick, chartTheme, colorVar, roundTicks, tooltipStyle } from "./theme";

export interface RangeMarker {
  /** The label of the point it stands on, as in `labels`. */
  at: string;
  /** What it says beside the line. */
  text: string;
}

export interface RangeLineProps {
  /** What the chart shows; names the figure. */
  title: string;
  /** One label for each point, such as the year. */
  labels: readonly string[];
  expected: readonly number[];
  low: readonly number[];
  high: readonly number[];
  /** The expected figures in today's dollars, for the pointer box. */
  todayDollars?: readonly number[];
  /** The value axis. Charts that are compared with each other are given the same ticks. */
  ticks?: readonly number[];
  /** Turns a value into the short text on the axis and at the line's end. */
  formatTick: (value: number) => string;
  /** Turns a value into the full text in the pointer box. */
  formatValue: (value: number) => string;
  /** The colour token of the expected line. */
  color?: ColorToken;
  /** The labels to write along the bottom. */
  labelsShown?: readonly string[];
  /** Small: no value axis and no legend. */
  compact?: boolean;
  /** Write the last expected figure past the line's end. */
  endLabel?: boolean;
  marker?: RangeMarker;
  width?: number;
  height?: number;
}

const EDGE_DASH = "4 4";
const EDGE_WIDTH = 1;
const LABEL_CHARACTER = 8;

interface Row {
  label: string;
  expected: number;
  low: number;
  high: number;
  today?: number;
  range: [number, number];
}

/** The ticks that cover every figure of the series, with 0 when a figure is near it. */
export function rangeTicks(series: readonly (readonly number[])[]): number[] {
  const all = series.flat();
  if (all.length === 0) return roundTicks(0, 0);
  return roundTicks(Math.min(0, ...all), Math.max(0, ...all));
}

/** The box that follows the pointer: the year, the three figures and today's dollars. */
export function RangeTip({
  row,
  formatValue,
}: {
  row: Pick<Row, "label" | "expected" | "low" | "high" | "today"> | undefined;
  formatValue: (value: number) => string;
}) {
  if (!row) return null;
  const lines: [string, number][] = [
    ["Expected", row.expected],
    ["Low", row.low],
    ["High", row.high],
  ];
  if (row.today !== undefined) lines.push(["In today's dollars", row.today]);
  return (
    <div style={tooltipStyle.contentStyle}>
      <div style={tooltipStyle.labelStyle}>{row.label}</div>
      {lines.map(([name, value]) => (
        <div key={name} style={tooltipStyle.itemStyle}>
          {name}: {formatValue(value)}
        </div>
      ))}
    </div>
  );
}

export function RangeLine({
  title,
  labels,
  expected,
  low,
  high,
  todayDollars,
  ticks: given,
  formatTick,
  formatValue,
  color = "accent",
  labelsShown,
  compact = false,
  endLabel = true,
  marker,
  width = compact ? 232 : 820,
  height = compact ? 150 : 300,
}: RangeLineProps) {
  const rows: Row[] = labels.map((label, index) => ({
    label,
    expected: expected[index],
    low: low[index],
    high: high[index],
    today: todayDollars?.[index],
    range: [low[index], high[index]],
  }));
  const ticks = given ? [...given] : rangeTicks([expected, low, high]);
  const lastExpected = expected[expected.length - 1];
  const lastText = lastExpected === undefined ? "" : formatTick(lastExpected);
  const right = endLabel ? Math.ceil(lastText.length * LABEL_CHARACTER) + 16 : 12;
  const bottom = labelsShown ?? (compact ? [labels[0], labels[labels.length - 1]] : labels);

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <ComposedChart
        width={width}
        height={height}
        data={rows}
        margin={{ top: 12, right, bottom: 0, left: compact ? 6 : 8 }}
        accessibilityLayer
      >
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis
          dataKey="label"
          ticks={[...bottom]}
          interval={0}
          tick={axisTick}
          tickLine={false}
          axisLine={axisLine}
          tickMargin={6}
          padding={compact ? { left: 0, right: 0 } : undefined}
        />
        <YAxis
          hide={compact}
          width={compact ? 0 : 64}
          ticks={ticks}
          domain={[ticks[0], ticks[ticks.length - 1]]}
          allowDataOverflow
          tick={axisTick}
          tickLine={false}
          axisLine={false}
          tickFormatter={formatTick}
        />
        {ticks[0] < 0 && <ReferenceLine y={0} stroke={chartTheme.axis} />}
        <Tooltip
          cursor={{ stroke: chartTheme.axis }}
          isAnimationActive={false}
          content={({ active, payload }) =>
            active && payload && payload.length > 0 ? (
              <RangeTip row={payload[0].payload as Row} formatValue={formatValue} />
            ) : null
          }
        />
        <Area
          dataKey="range"
          name="Range"
          stroke="none"
          fill={colorVar("range-band")}
          fillOpacity={1}
          activeDot={false}
          isAnimationActive={false}
        />
        <Line
          dataKey="low"
          name="Low"
          stroke={colorVar("range-edge")}
          strokeWidth={EDGE_WIDTH}
          strokeDasharray={EDGE_DASH}
          dot={false}
          activeDot={false}
          isAnimationActive={false}
        />
        <Line
          dataKey="high"
          name="High"
          stroke={colorVar("range-edge")}
          strokeWidth={EDGE_WIDTH}
          strokeDasharray={EDGE_DASH}
          dot={false}
          activeDot={false}
          isAnimationActive={false}
        />
        <Line
          dataKey="expected"
          name="Expected"
          stroke={colorVar(color)}
          strokeWidth={chartTheme.lineWidth}
          strokeLinejoin="round"
          strokeLinecap="round"
          dot={false}
          isAnimationActive={false}
          label={
            endLabel
              ? ({ index, x, y }: { index?: number; x?: number | string; y?: number | string }) =>
                  index === rows.length - 1 ? (
                    <text
                      key="end"
                      x={Number(x) + 8}
                      y={Number(y) + 4}
                      fill={chartTheme.value}
                      fontSize={chartTheme.valueSize}
                      fontWeight={600}
                    >
                      {lastText}
                    </text>
                  ) : (
                    <g key={index} />
                  )
              : undefined
          }
        />
        {marker && (
          <ReferenceLine
            x={marker.at}
            stroke={chartTheme.label}
            strokeDasharray={chartTheme.referenceDash}
            strokeWidth={1}
            label={{
              value: marker.text,
              position: compact ? "insideTop" : "insideTopRight",
              fill: chartTheme.label,
              fontSize: chartTheme.labelSize,
            }}
          />
        )}
      </ComposedChart>
      {!compact && (
        <Legend
          label={`${title}: series`}
          items={[
            { label: "Expected", color, mark: "line" },
            { label: "Low and high", color: "range-edge", mark: "dashed" },
            { label: "Range", color: "range-edge", mark: "band" },
          ]}
        />
      )}
    </figure>
  );
}
