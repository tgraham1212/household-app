// One figure per period as columns, the latest in the accent colour, against
// a dashed line for the usual level. Answers "is this period out of the
// ordinary?".

import {
  Bar,
  BarChart,
  CartesianGrid,
  ReferenceLine,
  Tooltip,
  XAxis,
  YAxis,
  type BarShapeProps,
} from "recharts";

import { Legend } from "../components/Legend";
import styles from "./charts.module.css";
import { axisLine, axisTick, chartTheme, roundTicks, tooltipStyle } from "./theme";

export interface ColumnsAgainstUsualProps {
  /** What the chart shows; this names its one series. */
  title: string;
  /** The periods along the bottom, such as months. */
  labels: readonly string[];
  /** One value per period. The last is the latest. */
  values: number[];
  /** The usual level to compare against; null draws no usual line. */
  usual: number | null;
  /** Turns a value into the short text on the axis and beside the usual line. */
  formatTick: (value: number) => string;
  /** Turns a value into the full text in the pointer box. */
  formatValue: (value: number) => string;
  width?: number;
  height?: number;
}

// A column with rounded top corners.
function columnPath(x: number, y: number, width: number, height: number): string {
  const r = Math.max(0, Math.min(chartTheme.columnRadius, width / 2, height));
  const base = y + height;
  return (
    `M${x},${base} V${y + r} Q${x},${y} ${x + r},${y} ` +
    `H${x + width - r} Q${x + width},${y} ${x + width},${y + r} V${base} Z`
  );
}

export function ColumnsAgainstUsual({
  title,
  labels,
  values,
  usual,
  formatTick,
  formatValue,
  width = 420,
  height = 190,
}: ColumnsAgainstUsualProps) {
  const rows = labels.map((label, period) => ({ label, value: values[period] }));
  const latest = rows.length - 1;
  const ticks = roundTicks(0, Math.max(usual ?? 0, ...values), 2);

  const column = ({ x, y, width: w, height: h, index }: BarShapeProps) => (
    <path d={columnPath(x, y, w, h)} fill={index === latest ? chartTheme.series : chartTheme.muted} />
  );

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <BarChart
        width={width}
        height={height}
        data={rows}
        margin={{ top: 16, right: 64, bottom: 0, left: 8 }}
        barCategoryGap={chartTheme.columnGap}
        accessibilityLayer
      >
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis dataKey="label" tick={axisTick} tickLine={false} axisLine={axisLine} tickMargin={6} />
        <YAxis
          width={52}
          tick={axisTick}
          tickLine={false}
          axisLine={false}
          ticks={ticks}
          domain={[0, ticks[ticks.length - 1]]}
          tickFormatter={formatTick}
        />
        <Tooltip
          {...tooltipStyle}
          cursor={{ fill: chartTheme.grid }}
          isAnimationActive={false}
          formatter={(value) => formatValue(Number(value))}
        />
        <Bar dataKey="value" name={title} shape={column} maxBarSize={24} isAnimationActive={false} />
        {/* Drawn after the columns, so the line crosses in front of them. */}
        {usual !== null && (
          <ReferenceLine
            y={usual}
            stroke={chartTheme.label}
            strokeWidth={chartTheme.referenceWidth}
            strokeDasharray={chartTheme.referenceDash}
            label={{
              value: `usual ${formatTick(usual)}`,
              position: "right",
              fill: chartTheme.label,
              fontSize: chartTheme.labelSize,
            }}
          />
        )}
      </BarChart>
      <Legend
        label={`${title}: key`}
        items={[
          { label: labels[latest], color: "accent" },
          { label: "Earlier months", color: "mark-muted" },
          ...(usual !== null ? [{ label: "Usual month", color: "text-quiet", mark: "dashed" } as const] : []),
        ]}
      />
    </figure>
  );
}
