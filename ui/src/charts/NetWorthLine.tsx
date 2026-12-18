// Net worth at each month end as one line over a faint area. Answers "how has
// net worth moved?". When every figure is above 0 the axis starts at a round
// figure near the lowest one, not at 0, so the line is not flattened (13.27). Given the day
// every figure is known, the stretch before it, estimated, is dashed (13.28). The latest figure
// is written at the line's end, in room measured for it (7.25).

import { Area, CartesianGrid, ComposedChart, ReferenceDot, Tooltip, XAxis, YAxis } from "recharts";

import { formatDay } from "../format/dates";
import styles from "./charts.module.css";
import { axisLine, axisTick, chartTheme, monthTicks, roundTicks, shortMonth, tooltipStyle } from "./theme";

export interface NetWorthLineProps {
  /** What the chart shows; with one series this is what names it. */
  title: string;
  /** The month ends, as YYYY-MM-DD, the last being today. */
  days: readonly string[];
  /** Net worth at each day, in minor units. */
  values: readonly number[];
  /** Turns a value into the short text on the axis. */
  formatTick: (value: number) => string;
  /** Turns a value into the full text in the pointer box, and at the line's end unless
   * `formatLatest` is given. */
  formatValue: (value: number) => string;
  /** Turns the latest value into the text at the line's end, when it is written apart from
   * the pointer box's: shorter, without cents (7.25). */
  formatLatest?: (value: number) => string;
  width?: number;
  height?: number;
  /**
   * The day every balance is known from (13.28). The month ends before it, and the first one
   * on or after it, are drawn dashed, with a mark on that one. Leave out for no held stretch.
   */
  heldUntil?: string;
  /** The names still held at a month end, listed in the box that follows the pointer. */
  heldOn?: (day: string) => string[];
}

/** Where the held stretch ends: the place of the first month end on or after `heldUntil`, -1
 * when it is after them all (the whole line held), or null when nothing shown is held. */
export function heldEnd(days: readonly string[], heldUntil: string | undefined): number | null {
  if (heldUntil === undefined || days.length === 0) return null;
  const at = days.findIndex((day) => day >= heldUntil);
  return at === 0 ? null : at;
}

/** The value axis: near the figures when all are above 0, and through 0 otherwise. */
export function lineTicks(values: readonly number[]): number[] {
  if (values.length === 0) return roundTicks(0, 0);
  const low = Math.min(...values);
  const high = Math.max(...values);
  if (low > 0) {
    const ticks = roundTicks(low, high);
    if (ticks[0] > 0) return ticks;
    // The steps are wider than the lowest figure: start at its leading digit instead.
    const unit = 10 ** Math.floor(Math.log10(low));
    const first = Math.floor(low / unit) * unit;
    return [first, ...ticks.filter((tick) => tick > first)];
  }
  return roundTicks(Math.min(0, low), Math.max(0, high));
}

const AREA_OPACITY = 0.1;
const HELD_OPACITY = 0.05;
const LABEL_CHARACTER = 8; // a guess at a character's width, when the text cannot be measured
const LABEL_OFFSET = 10; // from the dot to the latest figure
const LABEL_MARGIN = 8; // the dot's own width, and a little to spare at the edge
const LABEL_WEIGHT = 600;

const SVG = "http://www.w3.org/2000/svg";

// A drawing kept aside to measure figures in: a text like the end label, in a drawing with the
// charts' class, so it has the page's font and its figures of equal width. A canvas cannot draw
// those, and would measure figures narrower than the chart draws them.
let measuring: SVGSVGElement | undefined;

function labelWidth(text: string): number | null {
  if (!measuring) {
    measuring = document.createElementNS(SVG, "svg");
    measuring.setAttribute("class", "figures");
    measuring.setAttribute("aria-hidden", "true");
    measuring.style.cssText = "position: absolute; visibility: hidden; width: 0; height: 0";
    const label = document.createElementNS(SVG, "text");
    label.setAttribute("font-size", String(chartTheme.valueSize));
    label.setAttribute("font-weight", String(LABEL_WEIGHT));
    measuring.append(label);
  }
  const label = measuring.firstElementChild as Partial<SVGTextElement> & Element;
  if (typeof label.getBBox !== "function") return null; // a page with no layout to measure with
  label.textContent = text;
  // In the page only while it is measured, so nothing else ever finds it.
  document.body.append(measuring);
  const width = label.getBBox().width;
  measuring.remove();
  return width;
}

/** The room on the right for the latest figure, written past the line's end: its width as the
 * chart draws it, measured, plus the offset and a margin (7.25). Where it cannot be measured, a
 * guess per character. A chart drawn under this one can take the same room so that their
 * months line up. */
export function endLabelRoom(text: string): number {
  const width = labelWidth(text);
  if (width === null) return Math.ceil(text.length * LABEL_CHARACTER) + 24;
  return Math.ceil(width) + LABEL_OFFSET + LABEL_MARGIN;
}

export function NetWorthLine({
  title,
  days,
  values,
  formatTick,
  formatValue,
  formatLatest,
  width = 1180,
  height = 260,
  heldUntil,
  heldOn,
}: NetWorthLineProps) {
  const end = heldEnd(days, heldUntil);
  const solidFrom = end === null ? 0 : end === -1 ? days.length : end;
  const heldTo = end === null ? -1 : end === -1 ? days.length - 1 : end;
  // Two series that share the point where they meet, so the line has no gap.
  const rows = days.map((day, index) => ({
    day,
    value: index >= solidFrom ? values[index] : null,
    held: index <= heldTo ? values[index] : null,
  }));
  const markAt = end !== null && end > 0 ? end : null;
  const ticks = lineTicks(values);
  const lastDay = days[days.length - 1];
  const lastValue = values[values.length - 1];
  const latest = lastDay === undefined ? "" : (formatLatest ?? formatValue)(lastValue);
  const room = lastDay === undefined ? 20 : endLabelRoom(latest);

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <ComposedChart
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
          allowDataOverflow
          tick={axisTick}
          tickLine={false}
          axisLine={false}
          tickFormatter={formatTick}
        />
        <Tooltip
          cursor={{ stroke: chartTheme.axis }}
          isAnimationActive={false}
          content={({ active, label }) => {
            if (!active) return null;
            const day = String(label);
            const at = days.indexOf(day);
            if (at < 0) return null;
            const names = at <= heldTo && at !== markAt ? (heldOn?.(day) ?? []) : [];
            return (
              <div style={tooltipStyle.contentStyle}>
                <div style={tooltipStyle.labelStyle}>{shortMonth(day)}</div>
                <div style={tooltipStyle.itemStyle}>
                  {title}: {formatValue(values[at])}
                </div>
                {names.length > 0 && (
                  <>
                    <div style={{ ...tooltipStyle.labelStyle, marginTop: 6 }}>Estimated before the first known figures</div>
                    {names.map((name) => (
                      <div key={name} style={tooltipStyle.itemStyle}>
                        {name}
                      </div>
                    ))}
                  </>
                )}
              </div>
            );
          }}
        />
        {heldTo >= 0 && (
          <Area
            dataKey="held"
            name={`${title}, held`}
            baseValue={ticks[0]}
            stroke={chartTheme.series}
            strokeWidth={chartTheme.lineWidth}
            strokeDasharray={chartTheme.referenceDash}
            strokeLinejoin="round"
            fill={chartTheme.series}
            fillOpacity={HELD_OPACITY}
            dot={false}
            activeDot={false}
            isAnimationActive={false}
          />
        )}
        {solidFrom < days.length && (
          <Area
            dataKey="value"
            name={title}
            baseValue={ticks[0]}
            stroke={chartTheme.series}
            strokeWidth={chartTheme.lineWidth}
            strokeLinejoin="round"
            fill={chartTheme.series}
            fillOpacity={AREA_OPACITY}
            dot={false}
            isAnimationActive={false}
          />
        )}
        {markAt !== null && heldUntil !== undefined && (
          <ReferenceDot
            x={days[markAt]}
            y={values[markAt]}
            r={3}
            fill={chartTheme.surface}
            stroke={chartTheme.label}
            strokeWidth={1.5}
            label={{
              value: `every figure known from ${formatDay(heldUntil)}`,
              position: "top",
              offset: 10,
              fill: chartTheme.label,
              fontSize: chartTheme.labelSize,
            }}
          />
        )}
        {lastDay !== undefined && (
          <ReferenceDot
            x={lastDay}
            y={lastValue}
            r={4}
            fill={chartTheme.series}
            stroke={chartTheme.surface}
            strokeWidth={2}
            label={{
              value: latest,
              position: "right",
              offset: LABEL_OFFSET,
              fill: chartTheme.value,
              fontSize: chartTheme.valueSize,
              fontWeight: LABEL_WEIGHT,
            }}
          />
        )}
      </ComposedChart>
    </figure>
  );
}
