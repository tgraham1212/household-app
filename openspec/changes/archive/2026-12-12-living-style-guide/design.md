# Design

## Context

See proposal.md for motivation. Facts found in the project that shape the approach:

- The screen (`ui/`) is React 19 + TypeScript 7, built with Vite 8 and tested with Vitest in
  a simulated browser (jsdom). It has one unstyled screen (`ui/src/App.tsx`), no stylesheet,
  and one test file. Node.js 22 is installed locally and used in CI.
- The colour standard in `openspec/config.yaml` already requires OKLCH colours and contrast
  ratios, and says the tokens and the contrast test arrive with this change. It still says
  "in light and dark modes".
- Project-standard checks are small Python modules in `tools/checks/` run by `tests/`. One of
  them (`tools/checks/ui.py`) already stops screen code from making its own network requests,
  but it reads only `.ts` and `.tsx` files, so a stylesheet could still name an outside font.
- `tests/test_requirements.py` reads the specs of changes in progress and fails while a named
  test or inspection row does not exist yet. That is expected between writing these specs and
  finishing the tasks; it must pass before the pull request is merged.
- The look was settled with the owner in five rounds of mock-ups, kept at
  https://claude.ai/artifact/4hkoZLdpqVqXhhtSMyruZh (private). Rounds 3 to 5 show the final
  look; the values below are taken from them so this document stands on its own.

## Goals / Non-Goals

**Goals:**

- One list of tokens that both stylesheets and code read, checked automatically.
- A small set of components that reproduce the approved Ledger look exactly.
- A catalogue the owner can open and browse without the engine running.
- The owner sees and uses the tools a professional team would use for this.

**Non-Goals:**

- Building the dashboard or the spending views. The mock-ups of those are the target for
  later changes; here they only show which components are needed first.
- Screenshot comparison tests (see Open Questions).
- A phone layout. The app targets a desktop window at least 1,100 pixels wide.

## Decisions

### 1. Tokens: one TypeScript list, with the stylesheet generated from it

`ui/src/tokens/tokens.ts` is the single source. Each colour is written as three OKLCH numbers
(lightness, chroma, hue). A small script (`npm run tokens`) writes two files from it:
`ui/src/tokens/tokens.css` (the same values as CSS variables such as `--color-text`) and
`ui/public/favicon.svg` (the icon in the app's colours). Both generated files are committed,
and a test fails if either is out of step with the list.

Components use the CSS variables. Code that needs a colour as a plain value (a chart library
that draws on a canvas, the favicon) calls one helper that returns the token as a hex colour.

*Why:* one list means the contrast checks test the very values the screen uses.
*Alternatives:* (a) Style Dictionary with a tokens file in the W3C design-token format: the
industry tool when tokens feed several platforms (web, iOS, Android); more machinery than one
web screen needs, and it can be adopted later because the token names would not change.
(b) Hand-written CSS variables only: simplest, but code could not read them without a browser
and the checks would have to parse CSS.

### 2. Token values (the Ledger look)

Colours are named by the job they do, not by how they look.

| Token | OKLCH (L, C, H) | Hex | Job |
|---|---|---|---|
| `surface` | 0.165, 0.014, 165 | `#09100d` | page and panel background |
| `surface-band` | 0.205, 0.018, 165 | `#0f1a15` | alternate table rows, tiles, strips |
| `surface-selected` | `surface` with 15% of `accent` mixed in | computed once | selected row or cell |
| `rule-hair` | 0.29, 0.018, 165 | `#232e29` | hairlines, control outlines at rest |
| `rule-grid` | 0.26, 0.016, 165 | `#1d2722` | chart grid lines |
| `rule-axis` | 0.44, 0.02, 165 | `#495650` | table header rule, chart axis |
| `text` | 0.94, 0.02, 95 | `#efebdd` | main text; also the "paper" fill of the current tab |
| `text-quiet` | 0.76, 0.025, 130 | `#acb5a4` | secondary text, column headings |
| `accent` | 0.86, 0.085, 92 | `#e5d090` | icon, current-view underline, focus ring, main chart series |
| `gain` | 0.86, 0.10, 175 | `#85e7cd` | increases |
| `loss` | 0.70, 0.16, 32 | `#f1735c` | decreases |
| `mark-muted` | 0.52, 0.025, 165 | `#5c6e65` | reference lines, "usual" bars |
| `diverge-cool` | 0.78, 0.10, 235 | `#74c2ee` | below-usual shading |
| `diverge-warm` | 0.76, 0.13, 55 | `#f0995b` | above-usual shading |
| `category-1` to `category-7` | converted from the hex values | `#4078b0`, `#32ada7`, `#9b6824`, `#158eab`, `#9a8532`, `#93527f`, `#d6827c` | chart categories, in this fixed order |

Cell shading mixes between 10% and 40% of a diverging colour into `surface`; 40% is the
"strongest shading" in requirement 7.3. Gain and loss are teal and red-orange, not green and
red, because that pair stays apart for the commonest form of colour blindness.

Other tokens: typefaces `font-heading` (Zilla Slab, weights 500 and 600) and `font-body`
(Encode Sans Semi Condensed, weights 400, 500 and 600); type sizes 11, 12, 13 (base), 14, 18,
24 and 30 pixels; spacing steps 2, 4, 6, 8, 12, 18, 22 and 28 pixels; corner radius 0.

The token list also holds the **pairings**: which text and mark colours are used on which
backgrounds. The contrast tests walk that list, so adding a new combination means adding one
line and the check covers it. All pairings were measured during planning with the same
library the tests will use, and all pass (lowest text ratio 4.92:1, `loss` on
`surface-selected`; lowest mark ratio 3.19:1, `category-6` on `surface-band`; lowest
colour-blind difference 9.9, categories 5 and 6 under tritanopia).

### 3. One theme, dark, with room for a second

Tokens are named by role, and components never mention a colour by value, so a light theme
would be a second set of values for the same names. Nothing else is built for it now. The
colour standard in `openspec/config.yaml` is reworded to: one theme (dark); 4.5:1 for text
and 3:1 for chart marks and focus rings on every background they are used on; the tokens'
location and the names of the checks.

### 4. Styling: CSS Modules and CSS variables

Each component has its own small stylesheet (`Name.module.css`) whose class names cannot
collide with another component's. Vite supports this with no added package.

*Alternatives:* Tailwind CSS (very widely used, fast for conventional layouts; the Ledger look
is specific enough that most of it would be custom values anyway, and plain CSS is the better
thing to learn first); CSS-in-JS libraries (add run-time cost and are falling out of favour).

### 5. Typefaces: bundled with Fontsource

`@fontsource/zilla-slab` and `@fontsource/encode-sans-semi-condensed` are installed from npm
and only the weights in Decision 2 are imported, so Vite copies those font files into the
built app. Both typefaces are under the SIL Open Font Licence, which allows bundling. Figures
set in the body typeface use equal-width digits; large heading figures in Zilla Slab do not,
because its equal-width digits look loosely spaced at display sizes.

### 6. Components

All in `ui/src/components/`, each as `Name.tsx`, `Name.module.css`, `Name.stories.tsx` and
`Name.test.tsx`.

| Component | What it is |
|---|---|
| `AppIcon` | The house on the total line: roof, chimney and door standing on a double rule. Drawn on a 32-unit grid in one colour: roof `M4 14.5 L16 4.5 L28 14.5` as a 3-unit round-ended stroke; chimney `M21 4 H25 V12 L21 8.67 Z`; door a 6 by 6 square at (13, 16); rules 24 by 2 at (4, 24) and (4, 28). |
| `AppHeader` | Icon and "Household" in Zilla Slab on the left; beside them the sections as index tabs standing on a double rule (current tab filled in the `text` colour with `surface`-coloured lettering); profile name and "read-only" on the right. Below the rule, the current section's views as a plain row, the current one underlined in `accent`, with room on the right for controls. With no sections it shows only the top line. |
| `Panel` | A titled block opened by a 2-pixel rule in the `text` colour, with a heading in Zilla Slab and an optional note on the right. |
| `DataTable` | A real HTML table: quiet column headings over an axis rule, banded rows, right-aligned figures, an optional selected row, and an optional total row closed by a double rule. |
| `Money` | An amount from minor units and currency, in full or whole-unit form (Decision 9). |
| `Change` | A signed percentage with an up or down arrow, in the gain or loss colour. |
| `Legend` | Colour swatches with names, for charts. |
| `MonthStepper` | Previous and next buttons around a month name. It reports the button pressed; it holds no data. |

Charts live in `ui/src/charts/`: a shared theme (colours, type and line weights from the
tokens) and three examples that later screens will reuse: a trend line with a projection
band, stacked columns by category with a legend, and columns against a dashed "usual" line.

A catalogue page for the tokens themselves (colour swatches with their measured contrast,
type sizes, spacing) is generated from the token list, so it cannot drift from it.

### 7. Charts: Recharts now, a path for price charts later

Recharts draws in SVG, so marks take their colours straight from the CSS variables, and it is
the most widely used React charting library.

*Alternatives:* visx (full control, far more code per chart); Observable Plot (concise, but
not made for React); ECharts (largest feature set, heavy, draws on a canvas).

**Candlestick charts** are not part of Recharts and are out of scope here. The plan, agreed
with the owner, is to add TradingView Lightweight Charts for price charts only, in the
`investments-and-trades` change, and to move to ECharts instead if those screens turn out to
need more than it offers. Both draw on a canvas, which is why Decision 1 gives code a way to
read tokens as plain colour values. The licence terms of Lightweight Charts (it asks for a
TradingView credit) are to be confirmed in that change.

### 8. The catalogue: Storybook

Storybook 11 with its React + Vite setup, plus its documentation and accessibility add-ons.
Each component's `.stories.tsx` file is its entry, written with invented figures kept in
`ui/src/fixtures/`. Entries never call the engine.

- `npm --prefix ui run storybook` opens the catalogue. The command fixes the address to
  127.0.0.1, and Storybook's anonymous usage reporting is switched off in its settings
  (requirement 7.16).
- CI builds the catalogue on every push, so an entry that no longer compiles fails the run.
  The built catalogue (`ui/storybook-static/`) is ignored by git.
- The existing Vitest run also draws every entry (Storybook calls this "portable stories"),
  so a broken entry fails `npm test` without needing a real browser.

*Alternatives:* a hand-made catalogue page (no tooling to learn, but no isolation, controls
or accessibility panel, and the owner asked to learn the standard tool); Storybook's own test
runner in a real browser (more faithful, but adds a browser download to CI; see Open
Questions); Chromatic (a hosted screenshot service; rejected because it uploads pictures of
the app to an outside company).

### 9. Figures on the screen

`ui/src/format/money.ts` turns minor units and a currency into text with whole-number
arithmetic only, and refuses a number that is not whole. It uses a true minus sign. Its list
of currencies that do not use 2 decimal places mirrors the engine's, and a check compares the
two lists.

Dense tables show whole currency units, rounded half away from zero, with the exact amount
as the figure's tooltip (requirement 4.5). A total row rounds the exact total, so a column of
rounded figures can differ from its rounded total by 1 or 2 units; the tooltip always shows
the exact amounts. This rounding is documented as a new section, "Calc 2", in
`docs/calculations.md`.

`Change` formats a percentage to 1 decimal place and decides the sign after rounding, so a
change that rounds to 0.0 shows no sign and no colour.

### 10. Checks

| Check | Where | What it does |
|---|---|---|
| Contrast, sRGB range, category rules | `ui/src/tokens/tokens.test.ts` (Vitest, using the `culori` colour library) | Requirements 7.2 to 7.6, plus "generated files match the token list" |
| Colours come from tokens | `tools/checks/style.py`, run by `tests/test_visual_style.py` | Fails on a colour value (hex, `rgb()`, `hsl()`, `oklch()`, a named colour) in any file under `ui/src/` outside `ui/src/tokens/` |
| Every component has an entry | same | Fails when a file in `ui/src/components/` or `ui/src/charts/` has no `.stories.tsx` beside it |
| Catalogue stays on this PC | same | Reads the `storybook` command and settings |
| No outside resources | `tools/checks/ui.py`, run by `tests/test_app_shell.py` | Widened to stylesheets, `ui/index.html` and `ui/.storybook/`: fails on a font, stylesheet, script or image at an outside address |

Each Python check is also run against a deliberately broken sample, as the existing checks
are, to prove it can fail.

### 11. The status screen wears the look

`ui/src/main.tsx` loads the tokens, the typefaces and a small base stylesheet. `App.tsx`
shows `AppHeader` with no sections and the open profile's name, and the version and profile
inside a `Panel`. What it says is unchanged, so `ui/src/App.test.tsx` keeps passing as
written. The section tabs appear in the running app when the first section exists.

### 12. Documents

- New `docs/style-guide.md` (registered in `docs/feature-docs.toml`): what the style guide
  is, how to open it, how to add a token or component, and how to fix a failed contrast check.
- `docs/requirements.md`: the colour row of "The other standards" names the real checks.
- `docs/calculations.md`: Calc 2, whole-unit display.
- `docs/inspection-checklist.md`: rows "Keyboard focus ring" and "Style guide opens with one
  command".
- `README.md`: the style guide command.

## Risks / Trade-offs

- [Storybook 11 is recent and its setup steps may differ from older guides] → Follow its
  current install guide at the time; the tasks verify the result (opens, builds, entries
  draw), not the steps.
- [Charts need a real size to draw, and jsdom has none] → Chart entries use fixed sizes, so
  they draw in tests as they do in the catalogue.
- [A colour check fails after a later change] → The standard already says how to fix it:
  change lightness, keep hue and chroma. A visible change to an approved colour is shown to
  the owner first.
- [Two lists of currency decimal places, engine and screen] → A check compares them.
- [More packages to keep updated] → All are pinned by the lock file; none runs in the
  finished app except Recharts, culori (one small helper) and the font files.
- [jsdom cannot see real colours or focus rings] → Contrast is computed from the tokens
  instead, and the focus ring is verified by inspection (requirement 7.12).
- [The requirement-format check fails until the named tests exist] → Expected while the
  change is in progress; the last task confirms the whole suite is green before merging.

## Migration Plan

The work happens on a branch named `living-style-guide` and merges through one pull request
once CI is green. Nothing is migrated: no stored data changes. Rolling back is reverting the
merge; the status screen then returns to its unstyled form.

## Open Questions

- Whether to add screenshot comparison tests (a real browser draws each entry and compares it
  with a stored picture). Useful once real screens exist; it would run locally or in CI, never
  through an outside service.
- Whether the exact amount behind a whole-unit figure should also be reachable by keyboard,
  not only by pointing. Decided when the first dense table screen is built.
