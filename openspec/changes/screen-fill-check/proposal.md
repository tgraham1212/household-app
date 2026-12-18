# Proposal

## Why

The owner has found charts drawn too small, and screens left mostly empty, several times
(GitHub issues #19, #20, #22, #23, #24). On 2026-12-17 every screen of a fresh demo was
measured at three window sizes:

- 1280 × 800, the size the window opens at;
- 1920 × 1080;
- about 2,500 × 1,350, the owner's own: a 4K screen at 150% scaling, with the window
  close to maximized.

Two causes showed up:

- **Charts drawn at a fixed width.** The older screens draw their charts at a set number of
  pixels, so a wider window only adds empty space beside them:
  - Overview's Net worth (760) and Spending by month (560);
  - Year grid (1040), By category (1040) and Income (1100);
  - Calendar's "Added up by day" (420).

  At the owner's size, the Overview's Net worth chart uses 54% of its space's width, and
  Spending by month 56%. The newer screens measure their space and fill it.
- **Charts drawn at a fixed height.** Every chart keeps the same height in any window. On
  the owner's window, even screens that look right leave the bottom third empty:
  Performance, for example, has 31% of the screen empty below its content.

Nothing stops either problem from coming back. The owner asked for an automatic check that
fails when it does (issue #21, decided 2026-12-14). On 2026-12-17 the owner chose that
charts should grow taller with the window, not only wider.

This is the first change of the epic "Screens that fill the window" (#51). The screens
that have too little on them need mock-ups first, so they come in a later change.

## What Changes

- **A screen-fill check.** An automatic test opens the demo in a real browser at two
  window sizes: 1280 × 800, and 2560 × 1440 for the owner's screen. It visits every view
  of the five tabs, in each of the view's periods and its Table and Charts choices. It
  fails when:
  - a chart is narrower than 90% of the space it is given;
  - an area under the header larger than 20% of the screen is left empty.

  It runs on every push, with the other checks.
- **A list of known gaps.** The screens that fail today and are waiting for mock-ups are
  written in a list, each with the issue that will fix it. The check passes them while
  they are on the list, and fails when a listed screen starts to pass, so the list only
  shrinks. The epic ends with the list empty.
- **Every chart fills its space's width.** The 6 fixed-width charts measure their space,
  as the newer screens' charts already do (#19 and #20 for the Overview).
- **Each screen's main chart grows taller with the window.** It takes the height that is
  left once the screen's figures and tables are drawn. It is never shorter than it is
  today, so the window at its first size looks as it does now.
- **The limits are written in the style guide** (`docs/style-guide.md`), next to the chart
  rules.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `visual-style`: three requirements are added.
  - 7.20: every chart fills its space's width.
  - 7.21: a screen's main chart grows with the window's height.
  - 7.22: no screen leaves a large area empty, checked at two window sizes, with the list
    of known gaps.
- `project-standards`: 6.5 adds the screen-fill check to the checks run on every push and
  pull request.

## Impact

- **Screen (`ui/`):**
  - A new chart box, `ui/src/charts/ChartBox.tsx`, replaces `ui/src/charts/useSize.ts`: it
    measures the space's width and the height it may grow to.
  - The screens that draw fixed-size charts start using it: Overview, Year grid,
    By category, Income and Calendar.
  - The screens that already measure their charts gain the growing height: Performance,
    Trades, Holdings, Net worth, Debts, Monthly and Long term.
- **New tool:** Playwright (Microsoft's browser-testing tool) is added to `ui/` as a
  development package. On the PC it drives the Edge that is already installed, so no
  browser is downloaded. The check starts the engine with a fresh demo in a temporary
  folder, never the owner's data folder.
- **CI:** the Checks job runs the screen-fill check on its Windows machine, after building
  the screen.
- **Docs:**
  - `docs/style-guide.md`: the limits and how to read a failure;
  - `docs/inspection-checklist.md`, if a row needs a demonstration.
- **Not changed:**
  - Settings screens, and the screens shown before a profile is open: forms and lists,
    where space around them is expected.
  - No data, figures or engine behaviour change.
