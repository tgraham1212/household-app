# Proposal

## Why

The app has a working skeleton but no appearance: its one screen is deliberately unstyled, and
the project's colour standard names tokens and a contrast test that do not exist yet. Deciding
the look once, before the first real screen, means every later screen is assembled from the
same checked parts instead of being styled one at a time and corrected afterwards.

The look itself was chosen by the owner over five rounds of mock-ups (the "Ledger" look), so
this change builds what was chosen; it does not reopen those choices.

## What Changes

- Add a **living style guide**: a browsable catalogue (Storybook) that shows every colour,
  type size and component of the app with invented data, opened on the owner's PC with one
  command.
- Add **design tokens**: one named list of the app's colours (defined in OKLCH), typefaces,
  type sizes and spacing. Screens use the names, never raw values. The same list is readable
  by stylesheets and by code, so a chart library that draws on a canvas can use it later.
- Add **automated colour checks**: text contrast of at least 4.5:1, chart marks and focus
  rings at least 3:1, every colour displayable on a standard screen, and category colours
  that stay distinguishable for colour-blind readers.
- Add the **core components** the next changes need, in the Ledger look: the app header (app
  icon, name, two-level menu, profile and read-only label), section panel, data table with a
  double-ruled total row, money and gain/loss figures, legend, month stepper, and a chart
  theme with three example charts (Recharts).
- Add the **app icon** (a house standing on an accountant's double rule) as a drawing the
  screen and the browser tab both use.
- **Bundle the two typefaces** (Zilla Slab and Encode Sans Semi Condensed) inside the app, and
  add a check that the screen loads nothing from an outside address.
- **Apply the look to the existing status screen**, so the running app shows the header, icon
  and colours. Its content (name, version, open profile) is unchanged.
- **Amend the colour standard** in `openspec/config.yaml`: the app has one theme, dark. The
  words "in light and dark modes" are replaced; tokens are named by role so a light theme can
  be added later without touching the components.

Out of scope: real feature screens (the dashboard and the six spending views shown in the
mock-ups arrive with their own changes), a light theme, the desktop window and its icon file,
candlestick charts (planned for the `investments-and-trades` change; see design.md), and any
real data.

## Capabilities

### New Capabilities

- `visual-style`: the app's look and the living style guide: tokens, colour and contrast
  rules, how figures are shown, the core components and their catalogue.

### Modified Capabilities

- `needs`: adds need 7, one clear and consistent look, which the `visual-style` requirements
  trace to.
- `app-shell`: adds a requirement that the screen loads its fonts, styles and scripts from
  the app's own files only.
- `money-representation`: adds a requirement for how the screen shows an amount, including
  the whole-unit form used in dense tables.

## Impact

- **New code:** `ui/src/tokens/` (tokens and their tests), `ui/src/components/` and
  `ui/src/charts/` (components, each with a catalogue entry and a test), `ui/src/format/`
  (money and change formatting), `ui/.storybook/` (catalogue settings), `ui/public/` (icon),
  `tools/checks/style.py` and `tests/test_visual_style.py` (project-standard checks),
  `docs/style-guide.md`.
- **Changed files:** `ui/src/App.tsx` and `ui/src/main.tsx` (the look applied),
  `ui/index.html` (icon), `ui/package.json` and its lock file, `tools/checks/ui.py`
  (outside-address check widened to stylesheets and pages), `.github/workflows/ci.yml`
  (builds the catalogue), `openspec/config.yaml` (colour standard), `docs/requirements.md`,
  `docs/calculations.md`, `docs/feature-docs.toml`, `docs/inspection-checklist.md`,
  `README.md`.
- **New packages (all open-source, installed from npm, used on this PC only):** Storybook
  (catalogue), Recharts (charts), culori (colour arithmetic for the checks and for code that
  needs a colour as a plain value), and the Fontsource packages for the two typefaces.
- **External systems:** none at run time. Storybook's anonymous usage reporting is switched
  off, and its preview server is limited to this PC.
- **Data:** invented sample figures only, written into the catalogue entries. No profile
  data is read by the catalogue.
