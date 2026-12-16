// What moved net worth each month: the parts (saved, markets, home values) as
// bars above 0 for what was added and below 0 for what was taken away, and a
// short line at the month's net change. Answers "how much came from saving and
// how much from markets?" (13.25). Every part is named in the legend.

import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  Tooltip,
  XAxis,
  YAxis,
  type BarShapeProps,
} from "recharts";

import { Legend } from "../components/Legend";
import type { ColorToken } from "../tokens/tokens";
import styles from "./charts.module.css";
import { axisLine, axisTick, chartTheme, colorVar, monthTicks, roundTicks, shortMonth, tooltipStyle } from "./theme";

export interface MonthPart {
  name: string;
  color: ColorToken;
  /** One value a month, in the order of `days`, in minor units. */
  values: readonly number[];
}

export interface MonthPartsProps {
  title: string;
  /** Each month's end, as YYYY-MM-DD. */
  days: readonly string[];
  parts: MonthPart[];
  /** The month's net change, the sum of its parts. */
  change: readonly number[];
  formatTick: (value: number) => string;
  formatValue: (value: number) => string;
  width?: number;
  height?: number;
  /** Room on the right, to line the months up with a chart above. */
  right?: number;
}

const CHANGE = "Net change";
const CHANGE_COLOR = "text" as const;

// A part of a bar, a little short so the surface shows between neighbours.
// Recharts may give a bar below 0 a negative height; it is drawn the right way up.
function segment({ x, y, width, height, fill }: BarShapeProps) {
  const gap = chartTheme.segmentGap;
  const top = height < 0 ? y + height : y;
  const size = Math.abs(height);
  if (size === 0) return <g />;
  return (
    <rect x={x} y={top + gap / 2} width={width} height={Math.max(1, size - gap)} rx={chartTheme.segmentRadius} fill={fill} />
  );
}

/** The net change: a short line across the bars, at the month's total. A 2px ring in
 * the surface colour keeps it apart from the bars it crosses, whose colours it would not
 * reach 3 to 1 against. It is drawn as the dot of a line that is itself not drawn: a
 * line gives the pointer box only its figure, where a scatter would add the month. */
function changeMark({ cx, cy, index }: { cx?: number; cy?: number; index?: number }) {
  if (cx === undefined || cy === undefined) return <g key={index} />;
  const line = { x1: cx - 9, x2: cx + 9, y1: cy, y2: cy, strokeLinecap: "round" as const };
  return (
    <g key={index}>
      <line {...line} stroke={chartTheme.surface} strokeWidth={chartTheme.lineWidth + 4} />
      <line {...line} stroke={colorVar(CHANGE_COLOR)} strokeWidth={chartTheme.lineWidth} />
    </g>
  );
}

export function MonthParts({
  title,
  days,
  parts,
  change,
  formatTick,
  formatValue,
  width = 1180,
  height = 200,
  right = 20,
}: MonthPartsProps) {
  const rows = days.map((day, month) => ({
    day,
    ...Object.fromEntries(parts.map(({ name, values }) => [name, values[month]])),
    [CHANGE]: change[month],
  }));
  const lows = days.map((_, month) =>
    Math.min(change[month], parts.reduce((sum, { values }) => sum + Math.min(0, values[month]), 0)),
  );
  const highs = days.map((_, month) =>
    Math.max(change[month], parts.reduce((sum, { values }) => sum + Math.max(0, values[month]), 0)),
  );
  const ticks = roundTicks(Math.min(0, ...lows), Math.max(0, ...highs));

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <Legend
        label={`${title}: series`}
        items={[
          ...parts.map(({ name, color }) => ({ label: name, color })),
          { label: CHANGE, color: CHANGE_COLOR, mark: "line" as const },
        ]}
      />
      <ComposedChart
        width={width}
        height={height}
        data={rows}
        stackOffset="sign"
        margin={{ top: 10, right, bottom: 0, left: 8 }}
        barCategoryGap={chartTheme.columnGap}
        accessibilityLayer
      >
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis
          dataKey="day"
          ticks={monthTicks(days, 12)}
          tickFormatter={shortMonth}
          tick={axisTick}
          tickLine={false}
          axisLine={false}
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
        <ReferenceLine y={0} {...axisLine} />
        <Tooltip
          {...tooltipStyle}
          cursor={{ fill: chartTheme.grid }}
          isAnimationActive={false}
          labelFormatter={(day) => shortMonth(String(day))}
          formatter={(value) => formatValue(Number(value))}
        />
        {parts.map(({ name, color }) => (
          <Bar key={name} dataKey={name} stackId="parts" fill={colorVar(color)} shape={segment} isAnimationActive={false} />
        ))}
        <Line
          dataKey={CHANGE}
          name={CHANGE}
          stroke="none"
          dot={changeMark}
          activeDot={false}
          isAnimationActive={false}
        />
      </ComposedChart>
    </figure>
  );
}
