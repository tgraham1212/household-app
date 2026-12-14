// Each trade as a dot: how long it was held against its return, its area in
// proportion to the amount paid, coloured by the kind of account. A dashed
// line at 365 days divides short term from long term. Answers "which trades
// worked, and did holding longer help?".

import { CartesianGrid, ReferenceLine, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis } from "recharts";

import { Legend } from "../components/Legend";
import type { ColorToken } from "../tokens/tokens";
import styles from "./charts.module.css";
import { axisLine, axisTick, chartTheme, colorVar, roundTicks, tooltipStyle } from "./theme";

export interface TradeDot {
  /** What the dot is labelled with: the symbol, or the name when there is none. */
  label: string;
  /** Which group of the legend it belongs to, such as "Brokerage". */
  group: string;
  days: number;
  /** The return in percent. */
  percent: number;
  /** The amount paid, in minor units: the dot's area follows it. */
  paid: number;
  /** The lines of the pointer box: account, return, days held and gain. */
  details: string[];
}

export interface TradeDotsProps {
  title: string;
  dots: TradeDot[];
  /** The groups in the legend's order, each with its colour. */
  groups: { name: string; color: ColorToken }[];
  /** Turns a return in percent into the short text on the axis. */
  formatPercent: (value: number) => string;
  width?: number;
  height?: number;
}

const LONG_TERM_DAYS = 365;
// The dot's area in square pixels, from the smallest amount paid to the largest.
const AREA: [number, number] = [60, 420];

interface Shown {
  cx?: number;
  cy?: number;
  size?: number;
  payload?: TradeDot;
}

export function TradeDots({ title, dots, groups, formatPercent, width = 700, height = 420 }: TradeDotsProps) {
  const percents = dots.map((dot) => dot.percent);
  const yTicks = roundTicks(Math.min(0, ...percents), Math.max(0, ...percents));
  const xTicks = roundTicks(0, Math.max(LONG_TERM_DAYS + 30, ...dots.map((dot) => dot.days)), 6);
  const paid = dots.map((dot) => dot.paid);

  // A dot of the group's colour with a ring of the surface, and its symbol beside it.
  const shape = (color: ColorToken) =>
    function Dot({ cx = 0, cy = 0, size = AREA[0], payload }: Shown) {
      const radius = Math.sqrt(size / Math.PI);
      return (
        <g data-trade={payload?.label}>
          <circle cx={cx} cy={cy} r={radius} fill={colorVar(color)} stroke={chartTheme.surface} strokeWidth={2} />
          <text
            x={cx + radius + 4}
            y={cy}
            dominantBaseline="middle"
            fontSize={chartTheme.labelSize}
            fill={chartTheme.value}
          >
            {payload?.label}
          </text>
          <title>{payload ? [payload.label, ...payload.details].join(", ") : ""}</title>
        </g>
      );
    };

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <Legend label={`${title}: series`} items={groups.map(({ name, color }) => ({ label: name, color }))} />
      <ScatterChart width={width} height={height} margin={{ top: 22, right: 28, bottom: 18, left: 8 }}>
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis
          type="number"
          dataKey="days"
          name="Days held"
          ticks={xTicks}
          domain={[0, xTicks[xTicks.length - 1]]}
          tick={axisTick}
          tickLine={false}
          axisLine={axisLine}
          tickMargin={6}
          label={{ value: "days held", position: "insideBottom", offset: -14, fill: chartTheme.label, fontSize: chartTheme.labelSize }}
        />
        <YAxis
          type="number"
          dataKey="percent"
          name="Return"
          width={56}
          ticks={yTicks}
          domain={[yTicks[0], yTicks[yTicks.length - 1]]}
          tick={axisTick}
          tickLine={false}
          axisLine={false}
          tickFormatter={formatPercent}
        />
        <ZAxis type="number" dataKey="paid" range={AREA} domain={[Math.min(...paid), Math.max(...paid)]} />
        <ReferenceLine y={0} stroke={chartTheme.axis} />
        <ReferenceLine
          x={LONG_TERM_DAYS}
          stroke={chartTheme.label}
          strokeWidth={1}
          strokeDasharray="3 3"
          label={{
            value: "short term | long term",
            position: "top",
            fill: chartTheme.label,
            fontSize: chartTheme.labelSize,
          }}
        />
        <Tooltip
          {...tooltipStyle}
          cursor={false}
          isAnimationActive={false}
          content={({ active, payload }) => {
            const dot = active ? (payload?.[0]?.payload as TradeDot | undefined) : undefined;
            if (!dot) return null;
            return (
              <div style={tooltipStyle.contentStyle}>
                <div style={tooltipStyle.labelStyle}>{dot.label}</div>
                {dot.details.map((line) => (
                  <div key={line} style={tooltipStyle.itemStyle}>
                    {line}
                  </div>
                ))}
              </div>
            );
          }}
        />
        {groups.map(({ name, color }) => (
          <Scatter
            key={name}
            name={name}
            data={dots.filter((dot) => dot.group === name)}
            fill={colorVar(color)}
            shape={shape(color)}
            isAnimationActive={false}
          />
        ))}
      </ScatterChart>
    </figure>
  );
}
