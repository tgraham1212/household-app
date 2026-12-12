"""Requirement 6.4: feature documents are registered and cite files that exist."""

from tools.checks import docs

CLOSING = "\n## Keeping This Document Current\n\nUpdate it with the code.\n"


def _project(tmp_path, document, registry):
    folder = tmp_path / "docs"
    folder.mkdir()
    (tmp_path / "engine").mkdir()
    (tmp_path / "engine" / "real.py").write_text("")
    (folder / "feature.md").write_text(document)
    (folder / "feature-docs.toml").write_text(registry)
    return docs.feature_doc_findings(folder, tmp_path)


def test_docs_registered_and_paths_exist():
    assert docs.feature_doc_findings() == []


def test_check_accepts_a_registered_document(tmp_path):
    registry = '[docs."feature.md"]\ncode = ["engine/real.py"]\n'
    assert _project(tmp_path, "See `engine/real.py`." + CLOSING, registry) == []


def test_check_names_an_unregistered_document(tmp_path):
    findings = _project(tmp_path, "Text." + CLOSING, "exempt = []\n")
    assert findings == ["docs/feature.md is not registered in docs/feature-docs.toml."]


def test_check_names_a_cited_path_that_does_not_exist(tmp_path):
    registry = '[docs."feature.md"]\ncode = ["engine/real.py"]\n'
    findings = _project(tmp_path, "See `engine/gone.py::thing`." + CLOSING, registry)
    assert findings == ["docs/feature.md cites engine/gone.py, which does not exist."]


def test_check_accepts_a_cited_path_that_a_build_makes(tmp_path):
    # A fresh copy of the project, as on GitHub, holds no build output.
    registry = '[docs."feature.md"]\ncode = ["engine/real.py"]\n'
    document = (
        "The build makes `window/src-tauri/target/release/Household.exe` "
        "in `window/src-tauri/target/`."
    )
    assert _project(tmp_path, document + CLOSING, registry) == []


def test_check_names_a_registered_file_that_does_not_exist(tmp_path):
    registry = '[docs."feature.md"]\ncode = ["engine/gone.py"]\n'
    findings = _project(tmp_path, "Text." + CLOSING, registry)
    assert findings == ["docs/feature.md is registered with engine/gone.py, which does not exist."]


def test_check_requires_the_closing_section(tmp_path):
    registry = '[docs."feature.md"]\ncode = ["engine/real.py"]\n'
    findings = _project(tmp_path, "Text.", registry)
    assert "Keeping This Document Current" in findings[0]
