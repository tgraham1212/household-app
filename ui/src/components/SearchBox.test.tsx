import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { SEARCH_PAUSE_MS, SearchBox } from "./SearchBox";

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

const box = () => screen.getByRole("searchbox", { name: "Search transactions" }) as HTMLInputElement;

test("the text is told 300 ms after the last key, once", () => {
  const onSearch = vi.fn();
  render(<SearchBox label="Search transactions" placeholder="Search descriptions and amounts" value="" onSearch={onSearch} />);

  expect(SEARCH_PAUSE_MS).toBe(300);
  fireEvent.change(box(), { target: { value: "mar" } });
  act(() => vi.advanceTimersByTime(200));
  fireEvent.change(box(), { target: { value: "market" } });
  act(() => vi.advanceTimersByTime(299));
  expect(onSearch).not.toHaveBeenCalled();
  act(() => vi.advanceTimersByTime(1));
  expect(onSearch.mock.calls).toEqual([["market"]]);
  expect(box().placeholder).toBe("Search descriptions and amounts");
});

test("Enter tells the text at once, and Escape empties the box", () => {
  const onSearch = vi.fn();
  render(<SearchBox label="Search transactions" placeholder="Search" value="" onSearch={onSearch} />);

  fireEvent.change(box(), { target: { value: "48.33" } });
  fireEvent.keyDown(box(), { key: "Enter" });
  expect(onSearch.mock.calls).toEqual([["48.33"]]);

  fireEvent.keyDown(box(), { key: "Escape" });
  expect(box().value).toBe("");
  expect(onSearch.mock.calls).toEqual([["48.33"], [""]]);
  act(() => vi.advanceTimersByTime(1000));
  expect(onSearch).toHaveBeenCalledTimes(2);
});

test("the same text is not told twice", () => {
  const onSearch = vi.fn();
  render(<SearchBox label="Search transactions" placeholder="Search" value="market" onSearch={onSearch} />);

  fireEvent.change(box(), { target: { value: "market " } });
  act(() => vi.advanceTimersByTime(300));
  fireEvent.keyDown(box(), { key: "Enter" });
  expect(onSearch).not.toHaveBeenCalled();
});

test("a value changed from outside, such as Clear all, shows in the box", () => {
  const { rerender } = render(<SearchBox label="Search transactions" placeholder="Search" value="market" onSearch={() => {}} />);
  expect(box().value).toBe("market");

  rerender(<SearchBox label="Search transactions" placeholder="Search" value="" onSearch={() => {}} />);
  expect(box().value).toBe("");
});

test("the browser is asked not to remember or correct what is typed", () => {
  render(<SearchBox label="Search transactions" placeholder="Search" value="" onSearch={() => {}} />);

  expect(box().getAttribute("autocomplete")).toBe("off");
  expect(box().getAttribute("spellcheck")).toBe("false");
  expect(box().maxLength).toBe(100);
});
