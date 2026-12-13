# How Requirements Are Written

A requirement is one sentence saying what the app must do. Every requirement in
`openspec/specs/` follows one format, so that each can be traced to the need behind it and
to the proof that it is met. The format is adapted from the NASA Systems Engineering
Handbook, Appendix C ("How to Write a Good Requirement").

- **Code:** `tools/checks/requirements.py` (requirement format), `tools/checks/docs.py`
  (document checks)
- **Runs:** on every commit attempt's test run and on every push, as part of `uv run pytest`
- **Tests:** `tests/test_requirements.py`, `tests/test_calculations_doc.py`,
  `tests/test_feature_docs.py`

## The format

```markdown
### Requirement: 4.2 Arithmetic is exact
The app SHALL add and subtract amounts of the same currency with 0 minor units of error.

**Rationale:** Whole numbers add up exactly.
**Traces to:** 4
**Verified by:** Test: `tests/test_money.py::test_sum_is_exact`

#### Scenario: Many small amounts
- **WHEN** 10 amounts of 0.10 US dollars are added
- **THEN** the total is exactly 100 minor units
```

| Part | Rule |
|---|---|
| Number | Starts the heading. Top-level needs are `1`, `2`, `3`. A requirement derived from a need takes its parent's number plus the next unused number: `4.1`, `4.2`, `4.2.1`. |
| Statement | One positive sentence with exactly one `SHALL`. Say what the app does; `SHALL NOT` is avoided because "the app does not do X" cannot be demonstrated. Every value carries a unit. |
| Rationale | One line, when the reason is not obvious from the statement. |
| Traces to | The numbers of the parents this requirement exists to satisfy, primary parent first. Top-level needs have no parent and no such line. |
| Verified by | How it is proven. One of the five methods below. |
| TBR | "To be resolved": present, with a target date, when something is not yet settled. Required whenever the method is `Gap`. |
| Scenario | At least one, as WHEN and THEN. Each scenario is a candidate test. |

## The five ways to verify

| Method | Meaning | What follows it |
|---|---|---|
| Test | An automated test proves it. | The test, as `` `path::name` ``. The check confirms that the test exists. |
| Analysis | Reasoning proves it, usually "all of its children are verified". | The reasoning. |
| Inspection | Someone looks at a setting. | The row name in "quotes", which must be a row in `docs/inspection-checklist.md`. |
| Demonstration | Someone does it and watches the result. | What is done; the result is recorded in the checklist. |
| Gap | Nothing verifies it yet. | What would verify it, plus a **TBR:** line. |

## Numbers are permanent

A number is never reused. When a requirement is removed, its number is added to
`openspec/retired-requirements.md`. This keeps old references (in tests, documents and commit
messages) pointing at the right thing.

## What the checks enforce

`tests/test_requirements.py` reads every spec in `openspec/specs/` and in changes that are
in progress, and fails when a requirement:

- has no number, or shares a number with another requirement, or reuses a retired number;
- has a statement with more or fewer than one `SHALL`;
- has no **Traces to:** line, lists a parent that does not exist, or lists its primary
  parent anywhere but first;
- has no **Verified by:** line, an unknown method, a test that does not exist, or an
  inspection row that is missing from the checklist;
- is a `Gap` with no **TBR:** line.

A change in progress that rewords a requirement (a `MODIFIED` requirement in its specs) is
checked in its new wording, in place of the main spec's, since the change's tests are written
to it. The main spec takes the new wording when the change is archived.

## The other standards

| Standard | Where it is described | Check |
|---|---|---|
| Calculations are documented | `docs/calculations.md` | `tests/test_calculations_doc.py` |
| Feature documents stay current | `docs/feature-docs.toml` | `tests/test_feature_docs.py` |
| Read-only by construction | `docs/read-only.md` | `tests/test_read_only.py` |
| Privacy guardrails | `docs/privacy.md` | `tests/test_privacy.py` |
| Profile data reaches disk only through the protected file | `docs/profile-protection.md` | `tests/test_protection.py` |
| Colours are OKLCH tokens with contrast checks, in one dark theme | `docs/style-guide.md` | `ui/src/tokens/tokens.test.ts`, `tests/test_visual_style.py` |
| The window program grants pages nothing and connects to this PC only | `docs/desktop-window.md` | `tests/test_window_rules.py` |
| The running window makes no connection to another computer | `docs/desktop-window.md` | `tests/test_window_e2e.py` |

## Keeping This Document Current

Update this document in the same change as any edit to `tools/checks/requirements.py`,
`tools/checks/docs.py` or the standards in `openspec/config.yaml`. The worked example above
must stay a requirement that passes the checks.
