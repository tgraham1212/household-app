// How many months of essential spending the cash would cover, as a bar against
// the usual range of 3 to 6 months. The scale grows in steps of 3 months when the
// figure is past its end, so a large cushion is never cut short.

import styles from "./charts.module.css";
import { chartTheme } from "./theme";

export interface CushionBarProps {
  /** Months of essential spending the cash covers. */
  months: number;
  /** The usual range, in months. */
  usual?: readonly [from: number, to: number];
  /** Turns a number of months into text, such as "7.2 months". */
  formatMonths: (months: number) => string;
  width?: number;
}

const BAR_TOP = 22;
const BAR_HEIGHT = 12;
const SIDE = 10;

/** The end of the scale: 9 months, or the next multiple of 3 past the figure. */
export function cushionScale(months: number, usualEnd: number): number {
  return Math.max(Math.ceil((usualEnd * 1.5) / 3) * 3, Math.ceil(months / 3) * 3);
}

export function CushionBar({ months, usual = [3, 6], formatMonths, width = 500 }: CushionBarProps) {
  const end = cushionScale(months, usual[1]);
  const x = (value: number) => SIDE + ((width - 2 * SIDE) * value) / end;
  // About 9 labels at most: every 3 months, then every 6, 9 and so on.
  const step = 3 * Math.max(1, Math.ceil(end / 3 / 9));
  const ticks = Array.from({ length: Math.floor(end / step) + 1 }, (_, index) => index * step);
  const name = `Cash covers ${months} months of essential spending; the usual range is ${usual[0]} to ${usual[1]}`;

  return (
    <figure className={`${styles.chart} figures`} aria-label={name}>
      <svg width={width} height={58} viewBox={`0 0 ${width} 58`} role="img" aria-label={name}>
        <rect x={x(0)} y={BAR_TOP} width={x(end) - x(0)} height={BAR_HEIGHT} fill={chartTheme.grid} />
        <rect x={x(usual[0])} y={BAR_TOP} width={x(usual[1]) - x(usual[0])} height={BAR_HEIGHT} fill={chartTheme.muted} opacity={0.55}>
          <title>{`Usual range: ${usual[0]} to ${usual[1]} months`}</title>
        </rect>
        <rect x={x(0)} y={BAR_TOP} width={Math.max(1, x(months) - x(0))} height={BAR_HEIGHT} fill={chartTheme.series}>
          <title>{`Cash covers ${formatMonths(months)} of essential spending`}</title>
        </rect>
        <text x={(x(usual[0]) + x(usual[1])) / 2} y={14} textAnchor="middle" fontSize={chartTheme.labelSize} fill={chartTheme.label}>
          {`usual ${usual[0]} to ${usual[1]} months`}
        </text>
        {ticks.map((tick) => (
          <text key={tick} x={x(tick)} y={52} textAnchor="middle" fontSize={chartTheme.labelSize} fill={chartTheme.label}>
            {tick}
          </text>
        ))}
      </svg>
    </figure>
  );
}
