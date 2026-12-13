"""Requirements 7.1, 7.14 and 7.16: the screen's colours, catalogue entries and settings.

The colour arithmetic itself (contrast, colour blindness) is tested in
ui/src/tokens/tokens.test.ts.
"""

import json

from tools.checks import style


def test_screen_colours_come_from_tokens():
    assert style.colour_findings() == []


def test_colour_check_names_a_stated_colour(tmp_path):
    (tmp_path / "tokens").mkdir()
    sheet = ":root { --color-text: oklch(0.94 0.02 95); }\n"
    (tmp_path / "tokens" / "tokens.css").write_text(sheet)
    (tmp_path / "Good.module.css").write_text(
        "/* a comment may mention #1a2b3c */\n"
        ".row { color: var(--color-text); white-space: nowrap; border: 1px solid transparent; }\n"
        ".mix { background: color-mix(in srgb, var(--color-accent) 15%, var(--color-surface)); }\n"
    )
    (tmp_path / "Good.tsx").write_text(
        'const colour = categoryColor(2);\n<path fill="currentColor" href="#top" />;\n'
    )
    (tmp_path / "Bad.module.css").write_text(
        ".a { color: #1a2b3c; }\n.b { background: rgb(0 0 0); }\n.c { border: 1px solid red; }\n"
    )
    (tmp_path / "Bad.tsx").write_text('<rect fill="white" />;\nconst c = "oklch(0.5 0.1 20)";\n')

    findings = style.colour_findings(tmp_path)

    assert [finding.split(": ")[0].split("/")[-1] for finding in findings] == [
        "Bad.module.css:1",
        "Bad.module.css:2",
        "Bad.module.css:3",
        "Bad.tsx:1",
        "Bad.tsx:2",
    ]
    assert "(#1a2b3c)" in findings[0]
    assert "(red)" in findings[2]
    assert "(white)" in findings[3]


def test_catalogue_stays_on_this_pc():
    assert style.catalogue_local_findings() == []


def test_catalogue_check_names_an_open_address_and_reporting(tmp_path):
    scripts = {"storybook": "storybook dev --host 0.0.0.0 --port 6006"}
    (tmp_path / "package.json").write_text(json.dumps({"scripts": scripts}))
    (tmp_path / ".storybook").mkdir()
    (tmp_path / ".storybook" / "main.ts").write_text("export default { core: {} };\n")

    findings = style.catalogue_local_findings(tmp_path)

    assert len(findings) == 2
    assert "--host 127.0.0.1" in findings[0]
    assert "disableTelemetry" in findings[1]


def test_every_component_has_a_catalogue_entry():
    assert style.catalogue_entry_findings() == []


def test_catalogue_check_names_a_component_without_an_entry(tmp_path):
    (tmp_path / "components").mkdir()
    (tmp_path / "charts").mkdir()
    for name in ("Shown.tsx", "Shown.stories.tsx", "Shown.test.tsx", "Hidden.tsx"):
        (tmp_path / "components" / name).write_text("export {};\n")
    (tmp_path / "charts" / "theme.ts").write_text("export {};\n")
    (tmp_path / "charts" / "Trend.tsx").write_text("export {};\n")

    findings = style.catalogue_entry_findings(tmp_path)

    assert len(findings) == 2
    assert "Hidden.tsx has no entry" in findings[0]
    assert "Add Hidden.stories.tsx" in findings[0]
    assert "Trend.tsx has no entry" in findings[1]


def test_catalogue_check_names_a_screen_without_an_entry(tmp_path):
    (tmp_path / "screens").mkdir()
    for name in ("SignInScreen.tsx", "SignInScreen.stories.tsx", "LockedScreen.tsx", "shared.tsx"):
        (tmp_path / "screens" / name).write_text("export {};\n")

    findings = style.catalogue_entry_findings(tmp_path)

    # A part the screens share is not a screen and needs no entry of its own.
    assert len(findings) == 1
    assert "LockedScreen.tsx has no entry" in findings[0]
