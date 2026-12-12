# The Style Guide

The style guide is the app's look, written down once and checked automatically. It has two
parts: the **tokens** (the named colours, typefaces, sizes and spacing every screen draws on)
and the **components** (the building blocks screens are assembled from). Screens never state
a colour of their own; they use the tokens' names, so the look can be checked in one place
and changed in one place.

- **Code:** `ui/src/tokens/tokens.ts` (the token list), `ui/src/tokens/checks.ts` (colour
  rules), `ui/src/tokens/generate.ts` and `ui/scripts/write-tokens.ts` (generated files),
  `ui/src/tokens/hex.ts` (tokens as plain colour values), `ui/src/tokens/icon.ts` (the app
  icon's drawing), `tools/checks/style.py` (checks on the screen's files),
  `ui/.storybook/main.ts` and `ui/.storybook/preview.ts` (the living style guide's settings),
  `ui/src/tokens/Tokens.stories.tsx` (the tokens page)
- **Runs:** the colour rules run with the screen's tests (`npm --prefix ui test`); the file
  checks run with the engine's tests (`uv run pytest`); both run on every push, and the
  style guide is built on every push (`.github/workflows/ci.yml`)
- **Tests:** `ui/src/tokens/tokens.test.ts`, `ui/src/stories.test.tsx`,
  `tests/test_visual_style.py`

## Opening the living style guide

```powershell
npm --prefix ui run storybook
```

This opens the guide in your browser at `http://127.0.0.1:6006`. It is built with Storybook,
the standard tool for this job. The list on the left has a **Tokens** page and one entry per
component; each entry shows the component with invented figures, and its **Controls** panel
lets you change what it is given and watch it respond. The **Accessibility** panel reports
problems such as a control with no spoken name.

The guide does not need the app or the engine, and it reads no profile. It stays on this PC
(requirement 7.16): it answers only on 127.0.0.1, sends no usage reports and does not check
for updates. To stop it, press Ctrl+C in the window where it is running.

Every entry is also drawn by the screen's tests, so a broken entry fails
`npm --prefix ui test` without anyone opening the guide.

**A notice you will see when it starts.** Storybook reads each component's types to fill in
its Controls panel. The project uses TypeScript 7.0, which does not yet offer the interface
Storybook needs for that, so Storybook prints a notice and falls back to an older reader
(the `react-docgen` package). The guide works normally. When TypeScript 7.1 is released,
update the `typescript` package and remove `react-docgen` from `ui/package.json`; the notice
then goes away.

## The look

The app has one theme, dark, called the Ledger look: a green-black page, warm paper-coloured
text, a straw-coloured accent, alternate table rows lightly banded, and an accountant's
double rule under totals. Headings are set in Zilla Slab and everything else in Encode Sans
Semi Condensed. Corners are square.

## Tokens

Every token lives in `ui/src/tokens/tokens.ts`.

| Kind | Examples | Used in a stylesheet as |
|---|---|---|
| Colour | `surface`, `text`, `accent`, `gain`, `loss`, `category-1` | `var(--color-surface)` |
| Typeface | `heading`, `body` | `var(--font-heading)` |
| Type size | `xs` (11 pixels) to `2xl` (30 pixels) | `var(--text-base)` |
| Spacing | steps `1` (2 pixels) to `8` (28 pixels) | `var(--space-4)` |

Colours are written in OKLCH: lightness (0 to 1), chroma (how vivid) and hue (0 to 360).
They are named by the job they do, not by how they look, so a light theme could later be
added as a second set of values for the same names.

Two files are produced from the list by `npm --prefix ui run tokens` and are committed:
`ui/src/tokens/tokens.css` (the tokens as CSS variables) and `ui/public/favicon.svg` (the
browser-tab icon). A test fails if either no longer matches the list, so after changing a
token, run that command.

Code that cannot read a stylesheet, such as a chart library that draws on a canvas, gets a
token as a plain colour value from `tokenHex()` in `ui/src/tokens/hex.ts`.

## The colour rules

| Rule | Requirement | Checked by |
|---|---|---|
| Screen files state no colour of their own | 7.1 | `tests/test_visual_style.py` |
| Every colour is an OKLCH value a standard (sRGB) screen can show | 7.2 | `ui/src/tokens/tokens.test.ts` |
| Text reaches 4.5:1 against every background it is used on | 7.3 | same |
| Chart marks and focus rings reach 3:1 | 7.4 | same |
| At most 8 category colours, in one fixed order | 7.5 | same |
| Neighbouring category colours stay apart for colour-blind readers | 7.6 | same |

The contrast rules know which colours are used together from the **pairings** list at the
bottom of `ui/src/tokens/tokens.ts`. Using a colour on a new background means adding that
combination to the list; the checks then cover it.

Gains are teal and losses red-orange, not green and red, because that pair stays apart for
the commonest form of colour blindness. A gain or loss always carries a sign as well.

## How to add or change a token

1. Edit `ui/src/tokens/tokens.ts`. For a colour, derive it from an existing hue where you can.
2. If a colour will sit on a background, add the combination to the pairings list.
3. Run `npm --prefix ui run tokens`, then `npm --prefix ui test`.

## How to fix a failed colour check

The failure names the token, the background and the measured ratio.

- **Contrast too low:** change the token's lightness (the first number) and keep its chroma
  and hue. On this dark theme, text and marks become more readable as lightness goes up.
- **Outside the sRGB range:** lower the chroma (the second number) until the check passes.
- **Category colours too alike for colour-blind readers:** move the lightness of one of the
  two apart from the other; a difference in lightness survives every form of colour blindness.

A change to a colour the owner has approved is shown to the owner before it is merged.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. The table of colour rules must match the requirements numbered 7.1 to 7.6 in the
`visual-style` spec.
