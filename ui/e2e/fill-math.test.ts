// The screen-fill check's arithmetic, on grids small enough to work out by hand
// (requirements 7.20 and 7.22).

import { describe, expect, it } from "vitest";
import { largestEmpty, usedSquares, widthShare } from "./fill-math";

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
