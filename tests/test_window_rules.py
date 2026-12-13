"""Requirements 5.16, 2.9 and 2.12: the window program grants pages nothing, reaches this
PC only, and tells the browser part to keep nothing that is typed.

Each rule is run on the real window program, and then on a copy of it that has
been broken on purpose, to prove the rule can fail and names what is wrong.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tools.checks import DOCS, window

REQUIRE_WINDOW = "HOUSEHOLD_REQUIRE_WINDOW"


@pytest.fixture
def copy(tmp_path):
    """A copy of the window program's settings and source, free to be broken."""
    folder = tmp_path / "window"
    (folder / "src-tauri").mkdir(parents=True)
    for name in ("package.json", window.PACKAGE_LIST):
        shutil.copy(window.WINDOW / name, folder / name)
    for name in ("Cargo.toml", "Cargo.lock", "tauri.conf.json", "build.rs"):
        shutil.copy(window.SRC_TAURI / name, folder / "src-tauri" / name)
    shutil.copytree(window.SRC_TAURI / "src", folder / "src-tauri" / "src")
    return folder


def _settings(folder):
    return folder / "src-tauri" / "tauri.conf.json"


def _change(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{path.name} no longer holds {old!r}"
    path.write_text(text.replace(old, new), encoding="utf-8")


def _named(findings, *words):
    """True when one finding holds every word."""
    return any(all(word in finding for word in words) for finding in findings)


# -- the window program as it is -----------------------------------------------


def test_window_grants_the_page_nothing():
    assert window.scan_page_access() == []


def test_window_program_has_no_network_library():
    assert window.scan_packages() == []
    assert window.scan_addresses() == []


def test_window_switches_off_the_browser_parts_memory_of_forms():
    assert window.scan_form_memory() == []


def test_the_copy_starts_out_clean(copy):
    assert window.scan_page_access(copy / "src-tauri") == []
    assert window.scan_packages(copy) == []
    assert window.scan_addresses(copy / "src-tauri") == []
    assert window.scan_form_memory(copy / "src-tauri") == []


def test_package_list_is_what_cargo_builds():
    """The committed list is checked against cargo itself wherever Rust is installed."""
    if shutil.which("cargo") is None:
        if os.environ.get(REQUIRE_WINDOW) == "1":
            pytest.fail("cargo is not installed, so the package list cannot be checked.")
        pytest.skip("Rust (cargo) is not installed; the list is checked on the Window CI job.")
    _, committed = window.read_package_list(window.WINDOW)
    assert committed == window.built_packages(), (
        f"window/{window.PACKAGE_LIST} differs from what cargo builds. "
        f"Make it again with: {window.WRITE_COMMAND}"
    )


def test_documented_messages_are_the_programs_own_words():
    """docs/desktop-window.md lists what each failure message means; the wording must match."""
    source = (window.SRC_TAURI / "src" / "message.rs").read_text(encoding="utf-8")
    document = (DOCS / "desktop-window.md").read_text(encoding="utf-8")
    openings = [
        "Household could not find its app folder.",
        "Household could not find the engine's Python.",
        "Household could not find its screen.",
        "The Household engine did not start.",
        "The Household engine has stopped, so this window has nothing more to show.",
        "Household could not start.",
    ]
    for opening in openings:
        assert opening in source, f"the program no longer says: {opening}"
        assert f'"{opening}"' in document, f"docs/desktop-window.md does not list: {opening}"


# -- requirement 5.16 on broken copies -----------------------------------------


def test_a_permission_file_is_named(copy):
    grant = copy / "src-tauri" / "capabilities" / "default.json"
    grant.parent.mkdir()
    grant.write_text('{"identifier": "default", "windows": ["main"], "permissions": []}')

    findings = window.scan_page_access(copy / "src-tauri")

    assert _named(findings, "capabilities/default.json", "permission file")


def test_a_registered_command_is_named(copy):
    (copy / "src-tauri" / "src" / "extra.rs").write_text(
        "#[tauri::command]\n"
        "fn read_file(path: String) -> String {\n"
        "    std::fs::read_to_string(path).unwrap_or_default()\n"
        "}\n"
        "pub fn add(builder: tauri::Builder<tauri::Wry>) -> tauri::Builder<tauri::Wry> {\n"
        "    builder.invoke_handler(tauri::generate_handler![read_file])\n"
        "}\n"
    )

    findings = window.scan_page_access(copy / "src-tauri")

    assert _named(findings, "extra.rs:1", "tauri::command")
    assert _named(findings, "extra.rs:6", "invoke_handler")


def test_the_devtools_feature_is_named(copy):
    manifest = copy / "src-tauri" / "Cargo.toml"
    _change(
        manifest,
        'tauri = { version = "2", features = [] }',
        'tauri = { version = "2", features = ["devtools"] }',
    )

    findings = window.scan_page_access(copy / "src-tauri")

    assert _named(findings, "Cargo.toml", "tauri", "devtools")


def test_settings_that_grant_pages_access_are_named(copy):
    settings = json.loads(_settings(copy).read_text(encoding="utf-8"))
    settings["app"]["withGlobalTauri"] = True
    settings["app"]["windows"] = [{"label": "second", "url": "index.html"}]
    settings["app"]["security"]["capabilities"] = [
        {"identifier": "far", "remote": {"urls": ["http://127.0.0.1:*"]}, "permissions": []}
    ]
    _settings(copy).write_text(json.dumps(settings), encoding="utf-8")

    findings = window.scan_page_access(copy / "src-tauri")

    assert _named(findings, "tauri.conf.json", "withGlobalTauri")
    assert _named(findings, "tauri.conf.json", "app.windows")
    assert _named(findings, "tauri.conf.json", "app.security.capabilities")
    assert _named(findings, "tauri.conf.json", "'remote'")


# -- requirement 2.9 on broken copies ------------------------------------------


def test_a_networking_package_is_named(copy):
    manifest = copy / "src-tauri" / "Cargo.toml"
    _change(manifest, "[dependencies]\n", '[dependencies]\nreqwest = "0.12"\n')
    with (copy / window.PACKAGE_LIST).open("a", encoding="utf-8") as packages:
        packages.write("reqwest 0.12.9\ntauri-plugin-http 2.5.0\n")

    findings = window.scan_packages(copy)

    assert _named(findings, "Cargo.toml", "'reqwest'", "written list")
    assert _named(findings, window.PACKAGE_LIST, "'reqwest'", "contact other computers")
    assert _named(findings, window.PACKAGE_LIST, "'tauri-plugin-http'", "add-on")


def test_a_package_under_another_name_is_judged_by_its_real_name(copy):
    _change(
        copy / "src-tauri" / "Cargo.toml",
        "[dependencies]\n",
        '[dependencies]\ntauri-helper = { package = "ureq", version = "3" }\n',
    )

    assert _named(window.scan_packages(copy), "Cargo.toml", "'ureq'")


def test_a_changed_lock_file_makes_the_package_list_out_of_date(copy):
    with (copy / "src-tauri" / "Cargo.lock").open("a", encoding="utf-8") as lock:
        lock.write('\n[[package]]\nname = "reqwest"\nversion = "0.12.9"\n')

    findings = window.scan_packages(copy)

    assert _named(findings, window.PACKAGE_LIST, "out of date", window.WRITE_COMMAND)


def test_a_missing_package_list_is_named(copy):
    (copy / window.PACKAGE_LIST).unlink()

    assert _named(window.scan_packages(copy), window.PACKAGE_LIST, "missing")


def test_line_endings_do_not_change_the_lock_file_fingerprint(copy):
    lock = copy / "src-tauri" / "Cargo.lock"
    before = window.lock_fingerprint(copy / "src-tauri")
    lock.write_bytes(lock.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))

    assert window.lock_fingerprint(copy / "src-tauri") == before


def test_an_unlisted_or_loosely_versioned_build_tool_is_named(copy):
    tools = json.loads((copy / "package.json").read_text(encoding="utf-8"))
    tools["devDependencies"]["@tauri-apps/cli"] = "^2.13.0"
    tools["dependencies"] = {"@tauri-apps/api": "2.9.0"}
    (copy / "package.json").write_text(json.dumps(tools), encoding="utf-8")

    findings = window.scan_packages(copy)

    assert _named(findings, "package.json", "@tauri-apps/cli", "exact version")
    assert _named(findings, "package.json", "@tauri-apps/api", "written list")


def test_an_outside_address_is_named_with_file_and_line(copy):
    (copy / "src-tauri" / "src" / "extra.rs").write_text(
        "// Sends a note home.\n"
        'const HOME: &str = "https://updates.example.invalid/report";\n'
        'const OTHER_PC: &str = "192.168.1.20";\n'
        'const BY_NAME: &str = "localhost";\n'
    )
    settings = json.loads(_settings(copy).read_text(encoding="utf-8"))
    settings["app"]["security"]["csp"] = "connect-src https://api.example.invalid"
    _settings(copy).write_text(json.dumps(settings, indent=2), encoding="utf-8")

    findings = window.scan_addresses(copy / "src-tauri")

    assert _named(findings, "extra.rs:2", "https://updates.example.invalid")
    assert _named(findings, "extra.rs:3", "192.168.1.20")
    assert _named(findings, "extra.rs:4", "localhost")
    assert _named(findings, "tauri.conf.json:", "https://api.example.invalid")


def test_socket_code_outside_its_one_file_is_named(copy):
    (copy / "src-tauri" / "src" / "extra.rs").write_text(
        "use std::net::TcpStream;\n"
        "pub fn call() -> bool {\n"
        '    TcpStream::connect("127.0.0.1:80").is_ok()\n'
        "}\n"
    )

    findings = window.scan_addresses(copy / "src-tauri")

    assert _named(findings, "extra.rs:1", "socket code")
    assert _named(findings, "extra.rs:3", "socket code")


def test_socket_code_that_reaches_past_this_pc_is_named(copy):
    engine = copy / "src-tauri" / "src" / "engine.rs"
    _change(
        engine,
        "TcpListener::bind((Ipv4Addr::LOCALHOST, 0))",
        "TcpListener::bind((Ipv4Addr::UNSPECIFIED, 0))",
    )

    findings = window.scan_addresses(copy / "src-tauri")

    assert _named(findings, "engine.rs:", "UNSPECIFIED")


def test_code_hidden_after_the_unit_tests_is_named(copy):
    address = copy / "src-tauri" / "src" / "address.rs"
    with address.open("a", encoding="utf-8") as source:
        source.write('\npub const ELSEWHERE: &str = "https://example.invalid/";\n')

    findings = window.scan_addresses(copy / "src-tauri")

    assert _named(findings, "address.rs:", "end of the file")
    assert _named(findings, "address.rs:", "https://example.invalid")


# -- the browser part's memory of forms (requirement 2.12) ----------------------


def test_a_form_memory_left_on_is_named(copy):
    forms = copy / "src-tauri" / "src" / "forms.rs"
    _change(forms, "SetIsGeneralAutofillEnabled(false)", "SetIsGeneralAutofillEnabled(true)")

    findings = window.scan_form_memory(copy / "src-tauri")

    assert _named(findings, "forms.rs:", "SetIsGeneralAutofillEnabled", "autofill must stay off")
    assert not _named(findings, "saved passwords")


def test_a_form_memory_that_is_not_switched_off_is_named(copy):
    forms = copy / "src-tauri" / "src" / "forms.rs"
    _change(forms, "                settings.SetIsPasswordAutosaveEnabled(false)?;\n", "")

    findings = window.scan_form_memory(copy / "src-tauri")

    assert _named(findings, "forms.rs", "does not switch off saved passwords")


def test_a_form_memory_switched_back_on_elsewhere_is_named(copy):
    (copy / "src-tauri" / "src" / "extra.rs").write_text(
        "pub fn undo(settings: &Settings) {\n"
        "    let _ = settings.SetIsPasswordAutosaveEnabled(true);\n"
        "}\n"
    )

    findings = window.scan_form_memory(copy / "src-tauri")

    assert _named(findings, "extra.rs:2", "SetIsPasswordAutosaveEnabled")


def test_a_window_shown_without_the_switch_off_is_named(copy):
    main = copy / "src-tauri" / "src" / "main.rs"
    _change(main, "forms::remember_nothing(&window)", "Ok::<(), String>(())")

    findings = window.scan_form_memory(copy / "src-tauri")

    assert _named(findings, "main.rs", "does not call forms::remember_nothing(")


# -- the Start menu entry (requirement 5.12) ------------------------------------

SHORTCUT_SCRIPT = window.WINDOW.parent / "tools" / "window_shortcut.ps1"
PROGRAM = window.SRC_TAURI / "target" / "release" / "Household.exe"

_READ_ENTRY = (
    "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:SHORTCUT_TO_READ); "
    "$s.TargetPath; $s.WorkingDirectory; $s.IconLocation"
)


def _powershell(*arguments, **settings):
    return subprocess.run(  # noqa: S603 - a fixed program, with arguments this test made
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", *arguments],  # noqa: S607
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
        env={**os.environ, **settings},
    )


def _shortcut(folder, *switches):
    return _powershell("-File", str(SHORTCUT_SCRIPT), "-Folder", str(folder), *switches)


def test_shortcut_points_at_the_window_program(tmp_path):
    """The entry is made in a throwaway folder, read back, and removed again."""
    if sys.platform != "win32":
        pytest.skip("The Start menu entry is a Windows shortcut.")
    if not PROGRAM.is_file():
        problem = "The window program is not built. Build it with: npm --prefix window run build"
        if os.environ.get(REQUIRE_WINDOW) == "1":
            pytest.fail(problem)
        pytest.skip(problem)
    folder = tmp_path / "start menu"
    project = window.WINDOW.parent

    made = _shortcut(folder, "-Desktop")
    assert made.returncode == 0, made.stdout + made.stderr
    entries = [folder / "Household.lnk", folder / "Desktop" / "Household.lnk"]
    for entry in entries:
        assert entry.is_file(), f"{entry} was not created"
        read = _powershell("-Command", _READ_ENTRY, SHORTCUT_TO_READ=str(entry))
        assert read.returncode == 0, read.stdout + read.stderr
        target, working_folder, icon = read.stdout.splitlines()
        assert Path(target) == PROGRAM
        assert Path(working_folder) == project
        assert icon == f"{PROGRAM},0"

    removed = _shortcut(folder, "-Remove")
    assert removed.returncode == 0, removed.stdout + removed.stderr
    assert list(folder.iterdir()) == []


def test_shortcut_is_not_made_before_the_program_is_built(tmp_path):
    """Without a built program the script says how to build it and creates nothing."""
    if sys.platform != "win32":
        pytest.skip("The Start menu entry is a Windows shortcut.")
    copy_of_tools = tmp_path / "project" / "tools"
    copy_of_tools.mkdir(parents=True)
    shutil.copy(SHORTCUT_SCRIPT, copy_of_tools / SHORTCUT_SCRIPT.name)
    folder = tmp_path / "start menu"

    result = _powershell(
        "-File", str(copy_of_tools / SHORTCUT_SCRIPT.name), "-Folder", str(folder)
    )

    assert result.returncode == 1
    assert "npm --prefix window run build" in result.stdout
    assert not folder.exists()
