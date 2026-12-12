"""Requirement 6.3: every calculation module is documented in docs/calculations.md."""

from tools.checks import ENGINE, docs


def test_every_calculation_module_is_documented():
    modules = docs.calculation_modules()
    assert ENGINE / "money.py" in modules
    assert docs.calculation_findings(modules) == []


def test_check_names_an_undocumented_module(tmp_path):
    engine = tmp_path / "engine"
    (engine / "calculations").mkdir(parents=True)
    (engine / "calculations" / "__init__.py").write_text("")
    (engine / "calculations" / "savings_rate.py").write_text("def rate(): ...\n")
    document = tmp_path / "calculations.md"
    document.write_text("# Calculations\n")

    modules = docs.calculation_modules(engine, extra=())
    findings = docs.calculation_findings(modules, document)
    assert len(findings) == 1
    assert "savings_rate.py has no section" in findings[0]


def test_check_names_a_missing_entry(tmp_path):
    module = ENGINE / "money.py"
    document = tmp_path / "calculations.md"
    document.write_text(
        "## Calc 1: Money\n\n**Module:** `engine/household/money.py`\n**Formula:** x\n"
    )
    findings = docs.calculation_findings([module], document)
    assert any("**Assumptions:**" in finding for finding in findings)
