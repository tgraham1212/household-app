// The arithmetic of the screen-fill check (requirements 7.20, 7.22 and 7.23; design Decision 3
// of the screen-fill-check change and Decision 6 of chart-growth-limits). The page reports where its content is; these functions,
// run outside the page, turn that into the figures the rules are judged on.

/** A rectangle in screen pixels, from the top left corner of the page. */
export interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}

/** The limits, written also in docs/style-guide.md under "Filling the window". */
export const LIMITS = {
  /** A chart is at least this share of its space's width (7.20). */
  chartWidth: 0.9,
  /** No empty rectangle under the header is larger than this share of the area (7.22). */
  empty: 0.2,
} as const;

/** The size of a square of the grid, in pixels. */
export const SQUARE = 8;

/**
 * The squares of an area that content covers. `area` is the part of the page judged: from
 * under the header to the foot of the window or the page. A square touched by any box is
 * used, even if the box covers only part of it.
 */
export function usedSquares(area: Box, boxes: readonly Box[], square = SQUARE): boolean[][] {
  const columns = Math.ceil(area.width / square);
  const rows = Math.ceil(area.height / square);
  const used = Array.from({ length: rows }, () => new Array<boolean>(columns).fill(false));
  for (const box of boxes) {
    if (box.width <= 0 || box.height <= 0) continue;
    const top = Math.max(0, Math.floor((box.y - area.y) / square));
    const bottom = Math.min(rows, Math.ceil((box.y + box.height - area.y) / square));
    const left = Math.max(0, Math.floor((box.x - area.x) / square));
    const right = Math.min(columns, Math.ceil((box.x + box.width - area.x) / square));
    for (let row = top; row < bottom; row++) {
      for (let column = left; column < right; column++) used[row][column] = true;
    }
  }
  return used;
}

/** The largest rectangle of unused squares, in squares, and the share of the grid it is. */
export interface Empty {
  row: number;
  column: number;
  rows: number;
  columns: number;
  share: number;
}

/**
 * The largest rectangle of unused squares. Rows are read from the top; for each row the
 * run of unused squares above each column is a bar, and the largest rectangle under the
 * bars is found with a stack. Of equal rectangles, the first found (highest, then
 * leftmost) is kept.
 */
export function largestEmpty(used: readonly (readonly boolean[])[]): Empty {
  const rows = used.length;
  const columns = rows > 0 ? used[0].length : 0;
  const heights = new Array<number>(columns).fill(0);
  let best: Empty = { row: 0, column: 0, rows: 0, columns: 0, share: 0 };
  let bestArea = 0;
  for (let row = 0; row < rows; row++) {
    for (let column = 0; column < columns; column++) {
      heights[column] = used[row][column] ? 0 : heights[column] + 1;
    }
    const stack: number[] = [];
    for (let column = 0; column <= columns; column++) {
      const height = column < columns ? heights[column] : 0;
      while (stack.length > 0 && heights[stack[stack.length - 1]] >= height) {
        const tall = heights[stack.pop() as number];
        const left = stack.length > 0 ? stack[stack.length - 1] + 1 : 0;
        const area = tall * (column - left);
        if (area > bestArea) {
          bestArea = area;
          best = { row: row - tall + 1, column: left, rows: tall, columns: column - left, share: 0 };
        }
      }
      stack.push(column);
    }
  }
  return { ...best, share: rows * columns > 0 ? bestArea / (rows * columns) : 0 };
}

/** How much two pieces of text must share to overlap (7.23): at least this many pixels
 * across and down, and down by at least this share of the smaller one's height. Less than
 * that, they only touch, as words side by side or lines one under another do. */
export const OVERLAP = { pixels: 3, heightShare: 0.2 } as const;

/** The pairs of boxes that overlap, by their places in the list, each pair in order. */
export function overlaps(boxes: readonly Box[]): [number, number][] {
  const pairs: [number, number][] = [];
  for (let first = 0; first < boxes.length; first++) {
    const a = boxes[first];
    for (let second = first + 1; second < boxes.length; second++) {
      const b = boxes[second];
      const across = Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x);
      const down = Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y);
      const smaller = Math.min(a.height, b.height);
      if (across >= OVERLAP.pixels && down >= OVERLAP.pixels && down >= OVERLAP.heightShare * smaller) {
        pairs.push([first, second]);
      }
    }
  }
  return pairs;
}

/** A chart's width as a share of its space's width (7.20). */
export function widthShare(chartWidth: number, spaceWidth: number): number {
  return spaceWidth > 0 ? chartWidth / spaceWidth : 0;
}

/** A share as a whole percentage, for messages. */
export function percent(share: number): string {
  return `${Math.round(share * 100)}%`;
}

/** How far a piece of text runs past the edge of its chart, in pixels, on its worst side;
 * 0 when it ends at the edge or inside (requirement 7.24). */
export function pastEdge(text: Box, chart: Box): number {
  return Math.max(
    0,
    chart.x - text.x,
    chart.y - text.y,
    text.x + text.width - (chart.x + chart.width),
    text.y + text.height - (chart.y + chart.height),
  );
}
