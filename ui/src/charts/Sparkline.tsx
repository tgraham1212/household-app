// A small line of a few values, drawn beside a figure or in a table row (design Decision 7 of
// fuller-views). It stays under 60 pixels tall, so the screen-fill check treats it as a mark,
// not a chart (requirement 7.21). The values need no axis: only their direction matters.

import styles from "./Sparkline.module.css";

export function Sparkline({ values }: { values: number[] }) {
  if (values.length < 2) return null;
  const low = Math.min(...values);
  const high = Math.max(...values);
  const span = high - low || 1;
  const points = values.map((value, index) => {
    const x = 3 + (index * 58) / (values.length - 1);
    const y = 19 - ((value - low) * 15) / span;
    return [x, y] as const;
  });
  const [lastX, lastY] = points[points.length - 1];
  return (
    <svg className={styles.spark} viewBox="0 0 64 22" aria-hidden="true">
      <polyline points={points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ")} />
      <circle cx={lastX} cy={lastY} r={2.5} />
    </svg>
  );
}
