// Requirement 7.18: a refusal is said in words with a mark, not by colour alone.

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { Notice } from "./Notice";

afterEach(cleanup);

test("a notice is announced, with its message and what to do next", () => {
  render(<Notice message="That password does not open the home profile.">You can try again in 8 seconds.</Notice>);

  const notice = screen.getByRole("alert");
  expect(notice.textContent).toContain("That password does not open the home profile.");
  expect(notice.textContent).toContain("You can try again in 8 seconds.");
});

test("a notice carries a mark that is not colour alone", () => {
  render(<Notice message="The two passwords are not the same." />);

  const mark = screen.getByRole("alert").querySelector('[aria-hidden="true"]');
  expect(mark?.textContent).toBe("!");
});
