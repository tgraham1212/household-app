// A holding's price over time, with a dot at each buy and a dashed line at the
// average price paid. Answers "how does what I paid compare with the price?".

import { CartesianGrid, ComposedChart, Line, ReferenceDot, ReferenceLine, Tooltip, XAxis, YAxis } from "recharts";

import { Legend } from "../components/Legend";
import styles from "./charts.module.css";
import { axisLine, axisTick, chartTheme, colorVar, monthTicks, roundTicks, shortMonth, tooltipStyle } from "./theme";

export interface PricePoint {
  /** YYYY-MM-DD. */
  day: string;
  close: number;
}

export interface PriceBuy {
  day: string;
  price: number;
  /** What the pointer box says about the buy, such as "40 shares in Brokerage". */
  what: string;
}

export interface PriceChartProps {
  title: string;
  prices: PricePoint[];
  buys: PriceBuy[];
  /** The average price paid, or null when it is not known. */
  average: number | null;
  /** Turns a price into the short text on the axis. */
  formatTick: (value: number) => string;
  /** Turns a price into the full text written on the chart. */
  formatValue: (value: number) => string;
  width?: number;
  height?: number;
}

const PRICE = "text" as const;
const BUY = "category-2" as const;
const AVERAGE = "accent" as const;

export function PriceChart({
  title,
  prices,
  buys,
  average,
  formatTick,
  formatValue,
  width = 560,
  height = 230,
}: PriceChartProps) {
  const days = prices.map((point) => point.day);
  const levels = [...prices.map((point) => point.close), ...buys.map((buy) => buy.price)];
  if (average !== null) levels.push(average);
  // The price axis does not start at zero: what matters is the price against what was paid.
  const ticks = roundTicks(Math.min(...levels), Math.max(...levels), 3);
  const last = prices[prices.length - 1];
  // A buy is marked on the day it was made; a day without a close takes the next close's place.
  const placed = buys.map((buy) => ({ ...buy, at: days.find((day) => day >= buy.day) ?? days[days.length - 1] }));

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <ComposedChart
        width={width}
        height={height}
        data={prices}
        margin={{ top: 14, right: 110, bottom: 0, left: 4 }}
        accessibilityLayer
      >
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis
          dataKey="day"
          ticks={monthTicks(days, 5)}
          tickFormatter={shortMonth}
          tick={axisTick}
          tickLine={false}
          axisLine={axisLine}
          tickMargin={6}
        />
        <YAxis
          width={52}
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
          formatter={(value) => formatValue(Number(value))}
        />
        {average !== null && (
          <ReferenceLine
            y={average}
            stroke={colorVar(AVERAGE)}
            strokeWidth={chartTheme.referenceWidth}
            strokeDasharray={chartTheme.referenceDash}
            label={{
              value: `your average ${formatValue(average)}`,
              position: "right",
              fill: chartTheme.label,
              fontSize: chartTheme.labelSize + 1,
            }}
          />
        )}
        <Line
          dataKey="close"
          name="Price"
          stroke={colorVar(PRICE)}
          strokeWidth={chartTheme.lineWidth}
          strokeLinejoin="round"
          dot={false}
          isAnimationActive={false}
        />
        {placed.map((buy) => (
          <ReferenceDot
            key={`${buy.day} ${buy.what}`}
            x={buy.at}
            y={buy.price}
            r={chartTheme.dotRadius}
            fill={colorVar(BUY)}
            stroke={chartTheme.surface}
            strokeWidth={2}
            shape={(props: { cx?: number; cy?: number }) => (
              <g data-buy={buy.day}>
                <circle
                  cx={props.cx}
                  cy={props.cy}
                  r={chartTheme.dotRadius}
                  fill={colorVar(BUY)}
                  stroke={chartTheme.surface}
                  strokeWidth={2}
                />
                <title>{`Bought ${buy.what} at ${formatValue(buy.price)}`}</title>
              </g>
            )}
          />
        ))}
        {last && (
          <ReferenceDot
            x={last.day}
            y={last.close}
            r={0}
            label={{
              value: `${formatValue(last.close)} now`,
              position: "right",
              offset: 10,
              fill: chartTheme.value,
              fontSize: chartTheme.valueSize,
              fontWeight: 600,
            }}
          />
        )}
      </ComposedChart>
      <Legend
        label={`${title}: series`}
        items={[
          { label: "Price", color: PRICE, mark: "line" },
          { label: "A buy", color: BUY, mark: "dot" },
          ...(average !== null ? [{ label: "Average paid", color: AVERAGE, mark: "dashed" as const }] : []),
        ]}
      />
    </figure>
  );
}
