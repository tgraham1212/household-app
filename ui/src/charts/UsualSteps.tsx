// A usual month as steps from income down to what the cash grows by. Each row is
// named at its left and its amount written at its right; a bar sits between,
// each cost stepping in from the right end of what was left before it. Answers
// "where does a usual month's income go?" (14.10).

import type { ColorToken } from "../tokens/tokens";
import styles from "./charts.module.css";
import { chartTheme, colorVar } from "./theme";

export interface UsualStep {
  /** The row's name, such as "Everyday, essential". */
  label: string;
  /** The amount as written at the right of the row, with its sign. */
  text: string;
  /** Where the bar starts and ends, in the same units as the other rows. */
  span: readonly [from: number, to: number];
  /**
   * How the bar is drawn: `whole` is the income, filled; `part` is a cost, filled in its colour;
   * `subtotal` is what is left after the rows above, drawn as an outline and written in bold.
   */
  kind: "whole" | "part" | "subtotal";
  /** The colour of a part. */
  color?: ColorToken;
}

export interface UsualStepsProps {
  /** What the chart shows, read out by screen readers. */
  title: string;
  steps: readonly UsualStep[];
  width?: number;
}

const ROW = 29;

/** The chart's height for this many steps: it is as tall as its rows. */
export function stepsHeight(count: number): number {
  return count * ROW + 6;
}
const BAR = 21;
const LABEL_WIDTH = 196;
const VALUE_WIDTH = 74;
const WHOLE_OPACITY = 0.85;

export function UsualSteps({ title, steps, width = 700 }: UsualStepsProps) {
  const left = LABEL_WIDTH + 10;
  const right = width - VALUE_WIDTH - 10;
  const longest = Math.max(1, ...steps.map(({ span }) => Math.max(span[0], span[1])));
  const x = (value: number) => left + ((right - left) * value) / longest;
  const height = stepsHeight(steps.length);

  return (
    <figure className={`${styles.chart} figures`} aria-label={title}>
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label={title}>
        {[0.25, 0.5, 0.75, 1].map((share) => (
          <line
            key={share}
            x1={left + (right - left) * share}
            x2={left + (right - left) * share}
            y1={0}
            y2={height - 6}
            stroke={chartTheme.grid}
          />
        ))}
        {steps.map(({ label, text, span, kind, color }, row) => {
          const top = 4 + row * ROW;
          const middle = top + BAR / 2 + 4.5;
          const start = x(Math.min(span[0], span[1]));
          const size = Math.max(1, x(Math.max(span[0], span[1])) - start);
          const weight = kind === "part" ? 400 : 600;
          return (
            <g key={label}>
              <text x={LABEL_WIDTH} y={middle} textAnchor="end" fontSize={chartTheme.labelSize + 1} fontWeight={weight} fill={chartTheme.value}>
                {label}
              </text>
              {kind === "subtotal" ? (
                <rect x={start} y={top} width={size} height={BAR} fill="none" stroke={chartTheme.value} strokeWidth={1.5} />
              ) : (
                <rect
                  x={start}
                  y={top}
                  width={size}
                  height={BAR}
                  fill={kind === "whole" || !color ? chartTheme.value : colorVar(color)}
                  opacity={kind === "whole" ? WHOLE_OPACITY : undefined}
                />
              )}
              <text x={width - 4} y={middle} textAnchor="end" fontSize={chartTheme.labelSize + 1} fontWeight={weight} fill={chartTheme.value}>
                {text}
              </text>
              {/* The whole row answers the pointer, so a thin bar is easy to read. */}
              <rect x={0} y={top - 2} width={width} height={ROW} fill="transparent">
                <title>{`${label}: ${text}`}</title>
              </rect>
            </g>
          );
        })}
      </svg>
    </figure>
  );
}
