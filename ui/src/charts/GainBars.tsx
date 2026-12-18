// Each holding's gain since it was bought as one horizontal bar, largest first. A loss is
// drawn the other way from the zero line, in the loss colour (requirement 12.48). The
// figures are written beside the names, so the bars need no axis.

import styles from "./charts.module.css";
import { chartTheme, colorVar } from "./theme";

export interface GainBar {
  /** The holding's name on the chart. */
  label: string;
  /** In minor units; negative for a loss. */
  value: number;
}

export interface GainBarsProps {
  /** What the chart shows; read out by screen readers. */
  title: string;
  /** In the order to draw them, top first. */
  bars: readonly GainBar[];
  formatValue: (value: number) => string;
  width?: number;
  height?: number;
}

/** The room each row takes, at most. */
export const ROW_LIMIT = 34;
/** The room each row needs to be read. */
export const ROW_LEAST = 22;

const LABEL_WIDTH = 72;
const VALUE_WIDTH = 78;
const GAP = 10;

export function GainBars({ title, bars, formatValue, width = 560, height = 260 }: GainBarsProps) {
  const row = Math.min(ROW_LIMIT, height / Math.max(1, bars.length));
  const thickness = Math.max(4, Math.round(row * 0.5));
  const left = LABEL_WIDTH + VALUE_WIDTH + GAP;
  const room = Math.max(10, width - left - 4);
  const biggest = Math.max(0, ...bars.map(({ value }) => value));
  const deepest = Math.max(0, ...bars.map(({ value }) => -value));
  const scale = room / (biggest + deepest || 1);
  const zero = left + deepest * scale;
  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
        {bars.map(({ label, value }, index) => {
          const middle = row * index + row / 2;
          const length = Math.max(1, Math.abs(value) * scale);
          const loss = value < 0;
          return (
            <g key={label}>
              <text x={0} y={middle} dominantBaseline="central" fill={chartTheme.value} fontSize={chartTheme.labelSize}>
                {label}
              </text>
              <text
                x={LABEL_WIDTH + VALUE_WIDTH}
                y={middle}
                textAnchor="end"
                dominantBaseline="central"
                fill={colorVar(loss ? "loss" : "gain")}
                fontSize={chartTheme.labelSize}
              >
                {formatValue(value)}
              </text>
              <rect
                data-bar={label}
                data-direction={loss ? "loss" : "gain"}
                x={loss ? zero - length : zero}
                y={middle - thickness / 2}
                width={length}
                height={thickness}
                fill={colorVar(loss ? "loss" : "gain")}
              />
            </g>
          );
        })}
        {deepest > 0 && <line x1={zero} x2={zero} y1={0} y2={row * bars.length} stroke={chartTheme.axis} />}
      </svg>
    </figure>
  );
}
