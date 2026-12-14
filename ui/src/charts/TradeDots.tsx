// Each trade as a dot: how long it was held against its return, its area in
// proportion to the amount paid, coloured by the kind of account. A dashed
// line at 365 days divides short term from long term. Answers "which trades
// worked, and did holding longer help?". Each dot is named beside it where the
// name has room; where dots crowd, the larger dot keeps its name and the
// others are named in their pointer box.

import {
  CartesianGrid,
  ReferenceLine,
  Scatter,
  ScatterChart,
  Tooltip,
  usePlotArea,
  useXAxisScale,
  useYAxisScale,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";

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

/** A dot to name: its centre and radius in pixels, and how much it weighs when dots crowd. */
export interface LabelPoint {
  label: string;
  x: number;
  y: number;
  r: number;
  weight: number;
}

export interface PlacedLabel {
  x: number;
  y: number;
  anchor: "start" | "end";
}

interface Box {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

const LABEL_GAP = 4; // between a dot and its name, in pixels
const CHARACTER = 6.6; // the width of a character of the labels, near enough
const LINE = 14; // the height of a label

const overlaps = (a: Box, b: Box) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
const touchesCircle = (box: Box, x: number, y: number, r: number) => {
  const nearestX = Math.max(box.left, Math.min(x, box.right));
  const nearestY = Math.max(box.top, Math.min(y, box.bottom));
  return (nearestX - x) ** 2 + (nearestY - y) ** 2 < r * r;
};

/**
 * Where each dot's name goes: to the right of the dot, or else to its left, so
 * long as it stays inside the plot and clear of every other name and dot.
 * The heaviest dots are named first; a name with no room is left out (null).
 */
export function placeLabels(points: LabelPoint[], plot: { x: number; y: number; width: number; height: number }): (PlacedLabel | null)[] {
  const placed: (PlacedLabel | null)[] = points.map(() => null);
  const taken: Box[] = [];
  const order = points.map((point, index) => ({ point, index })).sort((a, b) => b.point.weight - a.point.weight);
  for (const { point, index } of order) {
    const width = point.label.length * CHARACTER;
    const top = point.y - LINE / 2;
    const tries: [PlacedLabel, Box][] = (["start", "end"] as const).map((anchor) => {
      const x = anchor === "start" ? point.x + point.r + LABEL_GAP : point.x - point.r - LABEL_GAP;
      const left = anchor === "start" ? x : x - width;
      return [{ x, y: point.y, anchor }, { left, top, right: left + width, bottom: top + LINE }];
    });
    for (const [label, box] of tries) {
      const inside = box.left >= plot.x && box.right <= plot.x + plot.width && box.top >= plot.y && box.bottom <= plot.y + plot.height;
      const clear =
        !taken.some((other) => overlaps(box, other)) &&
        !points.some((other, at) => at !== index && touchesCircle(box, other.x, other.y, other.r));
      if (inside && clear) {
        placed[index] = label;
        taken.push(box);
        break;
      }
    }
  }
  return placed;
}

/** A dot's area in square pixels: the amount paid, from the least to the most, mapped onto AREA. */
const areaOf = (paid: number, least: number, most: number) =>
  most === least ? (AREA[0] + AREA[1]) / 2 : AREA[0] + ((paid - least) / (most - least)) * (AREA[1] - AREA[0]);

// The dots' names, placed so that none overlaps another name or dot.
function DotLabels({ dots }: { dots: TradeDot[] }) {
  const plot = usePlotArea();
  const xScale = useXAxisScale();
  const yScale = useYAxisScale();
  if (!plot || !xScale || !yScale) return null;
  const paid = dots.map((dot) => dot.paid);
  const [least, most] = [Math.min(...paid), Math.max(...paid)];
  const points = dots.map((dot) => ({
    label: dot.label,
    x: Number(xScale(dot.days)),
    y: Number(yScale(dot.percent)),
    r: Math.sqrt(areaOf(dot.paid, least, most) / Math.PI) + 1,
    weight: dot.paid,
  }));
  const placed = placeLabels(points, plot);
  return (
    <g>
      {placed.map((label, index) =>
        label ? (
          <text
            key={index}
            data-label={dots[index].label}
            x={label.x}
            y={label.y}
            textAnchor={label.anchor}
            dominantBaseline="middle"
            fontSize={chartTheme.labelSize}
            fill={chartTheme.value}
          >
            {dots[index].label}
          </text>
        ) : null,
      )}
    </g>
  );
}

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

  // A dot of the group's colour with a ring of the surface.
  const shape = (color: ColorToken) =>
    function Dot({ cx = 0, cy = 0, size = AREA[0], payload }: Shown) {
      const radius = Math.sqrt(size / Math.PI);
      return (
        <g data-trade={payload?.label}>
          <circle cx={cx} cy={cy} r={radius} fill={colorVar(color)} stroke={chartTheme.surface} strokeWidth={2} />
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
        <DotLabels dots={dots} />
      </ScatterChart>
    </figure>
  );
}
