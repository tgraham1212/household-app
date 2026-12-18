// A figure over time as a line, with an optional projection: a dashed middle
// path inside a band for its likely range. Answers "where is this heading?".

import { Area, CartesianGrid, ComposedChart, Line, ReferenceDot, Tooltip, XAxis, YAxis } from "recharts";

import { Legend } from "../components/Legend";
import styles from "./charts.module.css";
import { axisLine, axisTick, chartTheme, roundTicks, tooltipStyle } from "./theme";

export interface TrendPoint {
  /** The period, such as "Nov 2026". */
  label: string;
  value: number;
}

export interface ProjectionPoint {
  label: string;
  /** The middle of the projection. */
  middle: number;
  /** The bottom and top of its likely range. */
  low: number;
  high: number;
}

export interface TrendChartProps {
  /** What the chart shows. With one series this is what names it. */
  title: string;
  /** The name of the line, for the legend and the pointer box. */
  seriesName: string;
  points: TrendPoint[];
  /** What may come next. Leave out to show only what has happened. */
  projection?: ProjectionPoint[];
  /**
   * A level to compare against, such as the usual month: a quiet dashed line with its name
   * written at its right end. It runs beside the series, on the same labels, and may run on
   * past the last real figure. Separate from `projection`, which continues the line.
   */
  reference?: { name: string; points: TrendPoint[] };
  /** Turns a value into the short text on the axis. */
  formatTick: (value: number) => string;
  /** Turns a value into the full text written on the chart. */
  formatValue: (value: number) => string;
  /** Show a label on every this-many periods, so the axis is not crowded. */
  labelEvery?: number;
  width?: number;
  height?: number;
}

interface Row {
  label: string;
  value?: number;
  middle?: number;
  range?: [number, number];
  reference?: number;
}

export function TrendChart({
  title,
  seriesName,
  points,
  projection = [],
  reference,
  formatTick,
  formatValue,
  labelEvery = 3,
  width = 760,
  height = 270,
}: TrendChartProps) {
  const last = points[points.length - 1];
  const projected = projection.length > 0;

  // The projection starts from the latest real figure, so the two lines join.
  const rows: Row[] = [
    ...points.slice(0, -1).map((point) => ({ ...point })),
    projected ? { ...last, middle: last.value, range: [last.value, last.value] } : { ...last },
    ...projection.map(({ label, middle, low, high }) => ({ label, middle, range: [low, high] as [number, number] })),
  ];

  // The reference joins the rows by label; labels past the last real figure get rows of their own.
  const referenceEnd = reference?.points[reference.points.length - 1];
  for (const point of reference?.points ?? []) {
    const row = rows.find((candidate) => candidate.label === point.label);
    if (row) row.reference = point.value;
    else rows.push({ label: point.label, reference: point.value });
  }
  // Where the reference ends beside the last figure, the two labels go either side of the
  // lines, so they never touch: the lower of the two is written beneath.
  const sharedEnd = referenceEnd !== undefined && referenceEnd.label === last.label;
  const figureBelow = sharedEnd && last.value < referenceEnd.value;
  const referenceBelow = sharedEnd && !figureBelow;
  const referenceValues = (reference?.points ?? []).map(({ value }) => value);

  // The value axis does not start at zero: the question is the direction of
  // travel, and a zero baseline would flatten it.
  const lows = [...points.map(({ value }) => value), ...projection.map(({ low }) => low), ...referenceValues];
  const highs = [...points.map(({ value }) => value), ...projection.map(({ high }) => high), ...referenceValues];
  const ticks = roundTicks(Math.min(...lows), Math.max(...highs));

  const describe = (value: unknown): string =>
    Array.isArray(value)
      ? `${formatValue(Number(value[0]))} to ${formatValue(Number(value[1]))}`
      : formatValue(Number(value));

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <ComposedChart
        width={width}
        height={height}
        data={rows}
        margin={{ top: 16, right: 20, bottom: 0, left: 8 }}
        accessibilityLayer
      >
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis
          dataKey="label"
          interval={labelEvery - 1}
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
        <Tooltip
          {...tooltipStyle}
          cursor={{ stroke: chartTheme.axis }}
          isAnimationActive={false}
          formatter={(value) => describe(value)}
        />
        {projected && (
          <Area
            dataKey="range"
            name="Likely range"
            stroke="none"
            fill={chartTheme.series}
            fillOpacity={chartTheme.bandOpacity}
            activeDot={false}
            isAnimationActive={false}
          />
        )}
        {projected && (
          <Line
            dataKey="middle"
            name="Projection"
            stroke={chartTheme.series}
            strokeWidth={chartTheme.lineWidth}
            strokeDasharray={chartTheme.projectionDash}
            strokeLinecap="round"
            dot={false}
            isAnimationActive={false}
          />
        )}
        {reference && (
          <Line
            dataKey="reference"
            name={reference.name}
            stroke={chartTheme.muted}
            strokeWidth={chartTheme.referenceWidth}
            strokeDasharray={chartTheme.referenceDash}
            dot={false}
            activeDot={false}
            isAnimationActive={false}
          />
        )}
        {reference && referenceEnd && (
          <ReferenceDot
            x={referenceEnd.label}
            y={referenceEnd.value}
            r={0}
            label={{
              value: reference.name,
              position: referenceBelow ? "bottom" : "top",
              offset: referenceBelow ? 14 : 8,
              dx: -30,
              fill: chartTheme.label,
              fontSize: chartTheme.labelSize,
            }}
          />
        )}
        <Line
          dataKey="value"
          name={seriesName}
          stroke={chartTheme.series}
          strokeWidth={chartTheme.lineWidth}
          strokeLinejoin="round"
          strokeLinecap="round"
          dot={false}
          isAnimationActive={false}
        />
        {/* The latest real figure, marked and written out. */}
        <ReferenceDot
          x={last.label}
          y={last.value}
          r={chartTheme.dotRadius}
          fill={chartTheme.series}
          stroke={chartTheme.surface}
          strokeWidth={2}
          label={{
            value: formatValue(last.value),
            position: figureBelow ? "bottom" : "top",
            offset: figureBelow ? 16 : 10,
            dx: -34,
            fill: chartTheme.value,
            fontSize: chartTheme.valueSize,
            fontWeight: 600,
          }}
        />
      </ComposedChart>
      {projected && (
        <Legend
          label={`${title}: series`}
          items={[
            { label: seriesName, color: "accent", mark: "line" },
            { label: "Projection", color: "accent", mark: "dashed" },
            { label: "Likely range", color: "accent", mark: "band" },
          ]}
        />
      )}
    </figure>
  );
}
