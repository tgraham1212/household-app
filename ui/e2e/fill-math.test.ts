// The screen-fill check's arithmetic, on grids small enough to work out by hand
// (requirements 7.20, 7.22, 7.23 and 7.24).

import { describe, expect, it } from "vitest";
import { largestEmpty, overlaps, pastEdge, usedSquares, widthShare } from "./fill-math";

const grid = (rows: string[]) => rows.map((row) => [...row].map((square) => square === "#"));

describe("the largest empty rectangle", () => {
  it("is the whole of an empty grid", () => {
    const empty = largestEmpty(grid(["....", "....", "...."]));
    expect(empty).toEqual({ row: 0, column: 0, rows: 3, columns: 4, share: 1 });
  });

  it("is nothing in a full grid", () => {
    expect(largestEmpty(grid(["##", "##"])).share).toBe(0);
  });

  it("is the corner an L shape leaves", () => {
    const empty = largestEmpty(grid(["#...", "#...", "#...", "####"]));
    expect(empty).toEqual({ row: 0, column: 1, rows: 3, columns: 3, share: 9 / 16 });
  });

  it("is the top row when one square in the middle is used", () => {
    const empty = largestEmpty(grid(["...", ".#.", "..."]));
    expect(empty).toEqual({ row: 0, column: 0, rows: 1, columns: 3, share: 3 / 9 });
  });

  it("is the empty foot of a screen under its content", () => {
    const empty = largestEmpty(grid(["####", "#..#", "....", "...."]));
    expect(empty).toEqual({ row: 2, column: 0, rows: 2, columns: 4, share: 8 / 16 });
  });
});

describe("the used squares", () => {
  const area = { x: 0, y: 100, width: 32, height: 24 }; // 4 squares across, 3 down

  it("are every square a box touches, even in part", () => {
    const used = usedSquares(area, [{ x: 4, y: 104, width: 8, height: 2 }]);
    expect(used).toEqual(grid(["##..", "....", "...."]));
  });

  it("leave out anything above or outside the area", () => {
    const used = usedSquares(area, [
      { x: 0, y: 0, width: 32, height: 90 },
      { x: 40, y: 110, width: 10, height: 10 },
      { x: 24, y: 116, width: 0, height: 10 },
    ]);
    expect(used).toEqual(grid(["....", "....", "...."]));
  });
});

describe("a chart's share of its space", () => {
  it("is its width over its space's width", () => {
    expect(widthShare(760, 1408)).toBeCloseTo(0.54, 2);
    expect(widthShare(1209, 1209)).toBe(1);
    expect(widthShare(100, 0)).toBe(0);
  });
});

describe("overlapping text", () => {
  const word = (x: number, y: number, width = 40, height = 16) => ({ x, y, width, height });

  it("leaves out words side by side on a line", () => {
    expect(overlaps([word(0, 0), word(40, 0), word(81, 0)])).toEqual([]);
  });

  it("leaves out a line directly under another, even when their boxes share a pixel or two", () => {
    expect(overlaps([word(0, 0), word(0, 16), word(0, 30)])).toEqual([]);
  });

  it("finds two labels that cross", () => {
    expect(overlaps([word(0, 0), word(100, 0), word(20, 6)])).toEqual([[0, 2]]);
  });

  it("finds a label inside another's box", () => {
    expect(overlaps([word(0, 0, 200, 40), word(50, 10)])).toEqual([[0, 1]]);
  });

  it("needs 3 pixels across and down", () => {
    // 2 pixels across: they touch. 3 pixels across and 8 down: they overlap.
    expect(overlaps([word(0, 0), word(38, 8)])).toEqual([]);
    expect(overlaps([word(0, 0), word(37, 8)])).toEqual([[0, 1]]);
  });

  it("needs the shared height to be at least 20% of the smaller box's height", () => {
    // Boxes 16 tall share 3 pixels down (19%): they touch. 4 pixels (25%): they overlap.
    expect(overlaps([word(0, 0), word(10, 13)])).toEqual([]);
    expect(overlaps([word(0, 0), word(10, 12)])).toEqual([[0, 1]]);
  });
});

describe("text past the edge of its chart", () => {
  const chart = { x: 100, y: 50, width: 400, height: 200 };

  it("measures how far a figure runs past the right edge", () => {
    // "$44,854.5…": the figure starts at 460 and is 64 wide, so it ends at 524, 24 past 500.
    expect(pastEdge({ x: 460, y: 60, width: 64, height: 14 }, chart)).toBe(24);
  });

  it("passes text that ends at the edge or inside", () => {
    expect(pastEdge({ x: 436, y: 60, width: 64, height: 14 }, chart)).toBe(0);
    expect(pastEdge({ x: 100, y: 50, width: 10, height: 10 }, chart)).toBe(0);
  });

  it("measures each side", () => {
    expect(pastEdge({ x: 90, y: 60, width: 30, height: 14 }, chart)).toBe(10);
    expect(pastEdge({ x: 200, y: 245, width: 30, height: 14 }, chart)).toBe(9);
  });
});
