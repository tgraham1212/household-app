"""Requirements 6.1 and 6.2: every requirement follows one format, with a permanent number."""

from tools.checks import requirements as checks

GOOD = """
## ADDED Requirements

### Requirement: 9 A need
The app SHALL do something useful.

**Verified by:** Analysis: every requirement numbered 9.x is verified.

#### Scenario: Example
- **WHEN** something happens
- **THEN** something useful follows

### Requirement: 9.1 A derived requirement
The app SHALL do one part of it.

**Rationale:** Because the need says so.
**Traces to:** 9
**Verified by:** Demonstration: it is shown working.

#### Scenario: Example
- **WHEN** something happens
- **THEN** the part is done
"""


def _findings(text, **options):
    return checks.format_findings(checks.parse(text, "sample.md", delta=True), **options)


def test_requirement_format():
    requirements = checks.load()
    assert len(requirements) >= 30, "the project's specs were found"
    assert checks.format_findings(requirements) == []


def test_ids_unique_and_never_reused():
    requirements = checks.load()
    assert checks.id_findings(requirements, checks.retired_ids()) == []


def test_format_check_accepts_a_good_spec():
    assert _findings(GOOD) == []


def test_format_check_reports_each_kind_of_problem():
    def broken(old, new):
        assert old in GOOD
        return _findings(GOOD.replace(old, new))

    assert (
        "no **Verified by:** line"
        in broken("**Verified by:** Demonstration: it is shown working.", "")[0]
    )
    assert "no **Traces to:** line" in broken("**Traces to:** 9\n", "")[0]
    assert "does not exist" in broken("**Traces to:** 9\n", "**Traces to:** 9, 8\n")[0]
    assert "primary parent 9 first" in broken("**Traces to:** 9\n", "**Traces to:** 9.1, 9\n")[0]
    assert "2 SHALL" in broken("SHALL do one part", "SHALL try and SHALL do one part")[0]
    assert "no number" in broken("9.1 A derived", "A derived")[0]
    assert "unknown verification method" in broken("Demonstration: it", "Hope: it")[0]
    assert "needs a **TBR:**" in broken("Demonstration: it", "Gap: it")[0]

    missing_test = broken("Demonstration: it is shown working.", "Test: `tests/nope.py::test_x`")
    assert "tests/nope.py::test_x, which does not exist" in missing_test[0]

    missing_row = broken("Demonstration: it is shown working.", 'Inspection: row "No such row".')
    assert "inspection row 'No such row'" in missing_row[0]


def test_id_check_reports_duplicates_and_retired_numbers():
    doubled = checks.parse(GOOD + GOOD.replace("## ADDED Requirements", ""), "sample.md", True)
    assert any("9.1 is used twice" in finding for finding in checks.id_findings(doubled, set()))

    once = checks.parse(GOOD, "sample.md", True)
    assert any("retired number 9.1" in f for f in checks.id_findings(once, {"9.1"}))


def test_delta_specs_count_added_requirements_only():
    modified = GOOD.replace("## ADDED Requirements", "## MODIFIED Requirements")
    assert checks.parse(modified, "sample.md", delta=True) == []
    assert len(checks.parse(modified, "sample.md", delta=False)) == 2


def test_a_modified_requirement_is_checked_in_the_changes_wording(tmp_path):
    main = tmp_path / "specs" / "sample" / "spec.md"
    change = tmp_path / "changes" / "reword" / "specs" / "sample" / "spec.md"
    main.parent.mkdir(parents=True)
    change.parent.mkdir(parents=True)
    main.write_text(GOOD.replace("## ADDED Requirements", "## Requirements"), encoding="utf-8")
    reworded = GOOD.split("### Requirement: 9.1")[1].replace("do one part", "do one part well")
    change.write_text(f"## MODIFIED Requirements\n\n### Requirement: 9.1{reworded}", "utf-8")

    loaded = {r.ident: r for r in checks.load(tmp_path)}
    assert len(checks.load(tmp_path)) == 2, "the change's 9.1 stands in for the main one"
    assert "one part well" in loaded["9.1"].statement
    assert loaded["9.1"].source.endswith("changes/reword/specs/sample/spec.md")
    assert "one part well" not in loaded["9"].statement
