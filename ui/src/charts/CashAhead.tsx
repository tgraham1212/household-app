// Cash over the months ahead as one line from today, with a dashed line at a level to
// stay above (3 months of essentials) and a ringed dot on each month with bills paid less
// often than monthly, sized by their total. The bills are named only in the box that
// follows the pointer. Answers "will the cash cover what is coming?" (14.10, 14.21).

import { CartesianGrid, ComposedChart, Line, ReferenceDot, ReferenceLine, Tooltip, XAxis, YAxis } from "recharts";

import styles from "./charts.module.css";
import { endLabelRoom } from "./NetWorthLine";
import { MINUS } from "../format/money";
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

const Y_AXIS_WIDTH = 52;
const LEFT = 8;

/** The smallest and largest radius of a month's dot: its area grows with the bills' total. */
export const DOT_RADIUS = { smallest: 4, spread: 5 } as const;

/** A month's dot: 4 pixels, plus up to 5 by the square root of its share of the largest. */
export function billDotRadius(total: number, largest: number): number {
  if (largest <= 0) return DOT_RADIUS.smallest;
  return DOT_RADIUS.smallest + DOT_RADIUS.spread * Math.sqrt(Math.max(0, total) / largest);
}

const billsTotal = (bills: CashPoint["bills"]) => bills.reduce((sum, { amount }) => sum + amount, 0);

/** The box that follows the pointer: the month, its cash, and the bills beyond the usual. */
export function CashTip({ point, formatValue }: { point: CashPoint | undefined; formatValue: (value: number) => string }) {
  if (!point) return null;
  const out = (amount: number) => `${MINUS}${formatValue(amount)}`;
  return (
    <div style={tooltipStyle.contentStyle}>
      <div style={tooltipStyle.labelStyle}>{point.label}</div>
      <div style={tooltipStyle.itemStyle}>Cash: {formatValue(point.value)}</div>
      {point.bills.length > 0 && (
        <>
          {point.bills.map(({ name, amount }, index) => (
            <div key={`${name} ${index}`} style={tooltipStyle.itemStyle}>
              {name}: {out(amount)}
            </div>
          ))}
          <div style={{ ...tooltipStyle.itemStyle, fontWeight: 600 }}>Beyond the usual month: {out(billsTotal(point.bills))}</div>
        </>
      )}
    </div>
  );
}

export function CashAhead({ title, points, level, formatTick, formatValue, width = 500, height = 230 }: CashAheadProps) {
  const rows = points.map(({ label, value }) => ({ label, value }));
  const last = points[points.length - 1];
  const ticks = roundTicks(0, Math.max(...points.map(({ value }) => value), level?.value ?? 0), 3);
  const endText = formatValue(last?.value ?? 0);
  const right = endLabelRoom(endText);
  const billed = points.filter(({ bills }) => bills.length > 0);
  const largest = Math.max(0, ...billed.map(({ bills }) => billsTotal(bills)));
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
          cursor={{ stroke: chartTheme.axis }}
          isAnimationActive={false}
          content={({ active, label }) =>
            active ? <CashTip point={points.find((point) => point.label === label)} formatValue={formatValue} /> : null
          }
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
            r={billDotRadius(billsTotal(bills), largest)}
            fill={chartTheme.surface}
            stroke={chartTheme.value}
            strokeWidth={2}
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
