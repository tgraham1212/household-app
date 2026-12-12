# Tasks

## 1. Branch and packages

- [x] 1.1 Create the branch `living-style-guide` from an up-to-date `main` and commit this change's planning files to it; verify `git branch --show-current` prints `living-style-guide` and `git status` is clean
- [x] 1.2 In `ui/`, install `recharts`, `culori`, `@fontsource/zilla-slab` and `@fontsource/encode-sans-semi-condensed`, and as development packages Storybook 11 with its React + Vite setup, its documentation and accessibility add-ons, and the types for `culori`; verify `npm --prefix ui ci`, `npm --prefix ui test` and `npm --prefix ui run build` all exit 0 and the lock file is updated
- [x] 1.3 Add `ui/storybook-static/` to `.gitignore`; verify `git check-ignore ui/storybook-static/index.html` reports it ignored, and that `docs/privacy.md` (which describes `.gitignore`) is still accurate

## 2. Tokens and colour checks

- [x] 2.1 Write `ui/src/tokens/tokens.ts` with the colours, typefaces, sizes, spacing and pairings of design Decision 2, converting the 7 category colours to OKLCH values that reproduce their hex values; verify a test shows each category token converts back to its listed hex value
- [x] 2.2 Write `ui/src/tokens/tokens.test.ts` with the five tests named in requirements 7.2 to 7.6; verify all pass, and that each fails when its token is temporarily changed (a text colour darkened, a category colour pushed outside sRGB, two neighbouring category colours made alike, a ninth category added)
- [x] 2.3 Add the `npm run tokens` script that writes `ui/src/tokens/tokens.css` and `ui/public/favicon.svg` from the token list, the helper that returns a token as a hex colour, and a test that the committed files match the list; verify the test passes and fails after a hand edit to `tokens.css`
- [x] 2.4 Add `tools/checks/style.py` with the colours-come-from-tokens check and `tests/test_visual_style.py::test_screen_colours_come_from_tokens`, plus a test that runs the check on a broken sample; verify both pass and the sample's finding names the file and line
- [x] 2.5 Reword the colour standard in `openspec/config.yaml` per design Decision 3 and update the colour row in `docs/requirements.md`; verify `openspec list --json` prints no parse warning and `uv run pytest tests/test_feature_docs.py` passes

## 3. The catalogue (Storybook)

- [x] 3.1 Set up Storybook in `ui/.storybook/` with usage reporting switched off, and add the `storybook` command (address fixed to 127.0.0.1) and the `build-storybook` command to `ui/package.json`; verify `npm --prefix ui run build-storybook` exits 0
- [x] 3.2 Add the catalogue-stays-on-this-PC check to `tools/checks/style.py` with `tests/test_visual_style.py::test_catalogue_stays_on_this_pc` and a broken-sample test; verify both pass
- [x] 3.3 Add the tokens page (colour swatches with measured contrast, type sizes, spacing) generated from the token list, and `ui/src/stories.test.tsx` with the test `every catalogue entry draws without error`; verify the test passes and the page shows every colour token
- [x] 3.4 Add a "Build the style guide" step to `.github/workflows/ci.yml` after "Build the screen"; verify the same command exits 0 locally and that `docs/privacy.md` (which describes the workflow) is still accurate
- [x] 3.5 Write `docs/style-guide.md` (what the guide is, how to open it, how to add a token, how to fix a failed colour check), register it in `docs/feature-docs.toml` with the token, check and Storybook settings files, and add the style guide command to `README.md`; verify `uv run pytest tests/test_feature_docs.py` passes and the documented command runs as written

## 4. Typefaces and outside resources

- [x] 4.1 Add `ui/src/base.css` (page background, text colour, typefaces, equal-width figure class) and load it, the tokens and the font weights of design Decision 2 from `ui/src/main.tsx`; verify `npm --prefix ui run build` puts font files in `ui/dist/` and `npm --prefix ui test` still passes
- [x] 4.2 Widen `tools/checks/ui.py` to stylesheets, `ui/index.html` and `ui/.storybook/`, and add `tests/test_app_shell.py::test_ui_loads_no_outside_resources` with a broken-sample test (a stylesheet naming an outside font address); verify both pass
- [x] 4.3 Point `ui/index.html` at the generated `favicon.svg`; verify the built page names the icon by a relative path

## 5. Figures

- [x] 5.1 Write `ui/src/format/money.ts` and `ui/src/format/money.test.ts` with the tests `formats from whole minor units` and `whole-unit form rounds half away from zero`, covering every scenario of requirements 4.4 and 4.5 and the refusal of a fractional number; verify the tests pass
- [x] 5.2 Add `tests/test_money.py::test_screen_currency_digits_match_engine`, comparing the screen's list of currency decimal places with the engine's; verify it passes and fails when one list is changed
- [x] 5.3 Add a "Calc 2: Whole-unit display" section to `docs/calculations.md` (module `ui/src/format/money.ts`, the rounding rule, why a column can differ from its total by 1 or 2 units); verify `uv run pytest tests/test_calculations_doc.py` passes
- [x] 5.4 Build `Money` with its catalogue entry and `Money.test.tsx` (`figures use equal-width digits`, `whole-unit figures carry the exact amount`); verify the tests pass
- [x] 5.5 Build `Change` with its catalogue entry and `Change.test.tsx` (`a gain or loss carries a sign as well as a colour`), covering the gain, loss and no-change scenarios of requirement 7.7; verify the test passes

## 6. Components

- [x] 6.1 Add the every-component-has-an-entry check to `tools/checks/style.py` with `tests/test_visual_style.py::test_every_component_has_a_catalogue_entry` and a broken-sample test; verify both pass
- [x] 6.2 Build `AppIcon` from the drawing in design Decision 6, with an entry showing it at 16, 24, 32, 48 and 64 pixels; verify the generated `favicon.svg` uses the same drawing and the entry matches round 5 of the mock-ups, cut B
- [x] 6.3 Build `AppHeader` with entries for "no sections", "Spending, Year grid" and "no profile open", and `AppHeader.test.tsx` with the tests `shows icon, name, open profile and read-only label` and `marks the current section and the current view`; verify the tests pass and the entry matches "Menu B" in the mock-ups
- [x] 6.4 Build `Panel` and `MonthStepper` with entries and tests (the stepper reports "previous" and "next" presses and its buttons have spoken names); verify the tests pass
- [x] 6.5 Build `DataTable` with entries for a table with a total, without a total and with a selected row, and `DataTable.test.tsx` with the test `the total row is set apart as a total`; verify the test passes
- [x] 6.6 Build `Legend` with an entry showing all 7 category colours in order and a test that names and colours stay paired; verify the test passes
- [x] 6.7 Add each component to the list in `docs/style-guide.md` and to its registration in `docs/feature-docs.toml`; verify `uv run pytest tests/test_feature_docs.py tests/test_visual_style.py` passes

## 7. Charts

- [x] 7.1 Write the chart theme in `ui/src/charts/` (colours, type and line weights from the tokens); verify `tests/test_visual_style.py::test_screen_colours_come_from_tokens` still passes with the chart files present
- [x] 7.2 Build the three example charts of design Decision 6 (trend with projection band, stacked columns with legend, columns against a dashed "usual" line) with entries using the figures in `ui/src/fixtures/`, and `charts.test.tsx` with the test `every series is named in words`; verify the test passes and `every catalogue entry draws without error` still passes
- [x] 7.3 Add a "Charts" part to `docs/style-guide.md` (which chart suits which question, the candlestick plan from design Decision 7) and register the chart files; verify `uv run pytest tests/test_feature_docs.py` passes

## 8. The status screen and owner review

- [x] 8.1 Apply the look to `ui/src/App.tsx` per design Decision 11 (header with no sections, version and profile in a panel); verify `ui/src/App.test.tsx` passes unchanged and `uv run household` shows the styled screen with the demo profile
- [x] 8.2 Add the rows "Keyboard focus ring" and "Style guide opens with one command" to `docs/inspection-checklist.md`; verify `uv run pytest tests/test_requirements.py` passes
- [ ] 8.3 Demonstrate requirement 7.15 with the owner: run `npm --prefix ui run storybook`, confirm the guide opens within 60 seconds and lists the tokens and every component, and record the date and result in `docs/inspection-checklist.md`
- [x] 8.4 Inspect requirement 7.12 in the open guide: press Tab through the header entry and the month stepper, confirm each control shows the focus ring, and record the date and result in `docs/inspection-checklist.md`
- [ ] 8.5 Ask the owner to compare the catalogue with rounds 3 to 5 of the mock-ups and note any difference; verify each noted difference is fixed or recorded in `docs/style-guide.md` as accepted

## 9. Integration check

- [x] 9.1 Run `uv run ruff check`, `uv run pytest`, `npm --prefix ui test`, `npm --prefix ui run build` and `npm --prefix ui run build-storybook`; verify all exit 0, including the named-test-exists check for every requirement of this change
- [ ] 9.2 With the PC's network disconnected, start the app with `uv run household` and open the built screen; verify it appears in its typefaces with its icon (requirement 5.7, second scenario)
- [ ] 9.3 Run `openspec validate living-style-guide --strict`, push the branch and open the pull request; verify the CI run is green and record it in the "CI run on pull request" row of `docs/inspection-checklist.md`

## Workflow follow-up

- Merge the pull request once the owner approves, then archive the change.
- Next change on the roadmap: `desktop-window`. `profile-protection` (encryption and backup) must be archived before any change that imports real data.
- Candlestick charts are decided in `investments-and-trades`: TradingView Lightweight Charts first, ECharts if more is needed.
