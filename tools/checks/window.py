"""Checks on the window program (the Rust project in window/).

Requirement 5.16: the page in the window is granted no access to this PC.
Requirement 2.9: the window program's own code connects to this PC only.
Requirement 2.12: the browser part is told to keep nothing typed into a form.

The checks read the window program's settings, its source and a committed
list of the packages built into it. They need neither Rust nor a build.

The committed list, window/packages.txt, is made by cargo (Rust's build tool):

    uv run python -m tools.checks.window --write

It exists because Cargo.lock alone would mislead: the lock file also names
packages that are only built on other systems (an HTTP library used on Linux,
for one), and only cargo can say which ones go into the Windows program.

Limits, stated plainly. These are text checks: they catch the ordinary way of
doing each thing, not a determined effort to hide it. The tests of the real
window (tests/test_window_e2e.py) check the behaviour itself.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

from tools.checks import ROOT, relative

WINDOW = ROOT / "window"
SRC_TAURI = WINDOW / "src-tauri"
PACKAGE_LIST = "packages.txt"
# The system the window program is built for.
TARGET = "x86_64-pc-windows-msvc"
WRITE_COMMAND = "uv run python -m tools.checks.window --write"

# -- the written lists ---------------------------------------------------------

# The packages the window program asks for by name. Adding one means adding it
# here too, in the same commit, with the reason in docs/desktop-window.md.
DIRECT_PACKAGES = {
    "dependencies": {
        "getrandom",
        "tauri",
        "tauri-plugin-single-instance",
        "tauri-plugin-window-state",
        "webview2-com",
        "win32job",
        "windows-core",
        "windows-sys",
    },
    "build-dependencies": {"tauri-build"},
}
# Tauri add-ons allowed in the built program. Every other tauri-plugin-* package
# is refused, because add-ons are how a Tauri program gains new abilities.
ADD_ONS = {"tauri-plugin", "tauri-plugin-single-instance", "tauri-plugin-window-state"}
# The one build tool the window folder installs through npm.
BUILD_TOOLS = {"@tauri-apps/cli"}

# Packages that can talk to other computers: web clients and servers, the
# encryption layer every outside service needs (TLS), look-up of site names,
# mail, file transfer and databases. None may be built into the window program.
#
# Not on the list, because Tauri itself needs them: tokio, mio and socket2.
# They hold plain socket code but no way to speak to a web service; the source
# check below keeps the program's own code from using them.
NETWORK_PACKAGES = {
    # web clients
    "attohttpc", "awc", "curl", "curl-sys", "h2", "h3", "hyper", "hyper-util", "isahc",
    "minreq", "reqwest", "surf", "ureq",
    # encryption layer (TLS) and newer transports
    "boring", "hyper-rustls", "hyper-tls", "native-tls", "openssl", "openssl-sys", "quinn",
    "quinn-proto", "rustls", "s2n-quic", "schannel", "tokio-native-tls", "tokio-rustls",
    # web sockets
    "tokio-tungstenite", "tungstenite", "websocket", "ws",
    # web servers
    "actix-web", "axum", "rocket", "tiny_http", "tonic", "warp",
    # look-up of site names
    "dns-lookup", "hickory-proto", "hickory-resolver", "trust-dns-proto", "trust-dns-resolver",
    # mail, remote log-in, file transfer
    "lettre", "russh", "ssh2", "suppaftp",
    # databases and message queues on other computers
    "lapin", "mongodb", "mysql", "postgres", "rdkafka", "redis", "sqlx", "tokio-postgres",
    # other socket toolkits
    "async-net", "async-std",
}  # fmt: skip

# -- reading the window program's source ---------------------------------------

THIS_PC = "127.0.0.1"
# The one source file allowed to hold socket code (it asks for a free port and
# sees whether the engine is answering).
SOCKET_FILE = "engine.rs"
_SOCKET_WORDS = re.compile(
    r"\b(std::net|TcpListener|TcpStream|UdpSocket|SocketAddr\w*|Ipv4Addr|Ipv6Addr|ToSocketAddrs)\b"
)
# Socket code that reaches past this PC, or goes around the standard library.
_OUTSIDE_SOCKET_WORDS = re.compile(
    r"\b(Ipv4Addr::new|Ipv6Addr|UNSPECIFIED|BROADCAST|ToSocketAddrs|UdpSocket"
    r"|tokio::net|socket2|mio)\b"
)
_URL = re.compile(r"\b[a-z][a-z0-9+.-]*://([^/\s'\"<>\\]*)", re.IGNORECASE)
_IPV4 = re.compile(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?![\w.])")
_HOST_NAME = re.compile(r"\blocalhost\b")
# In source, the address is written once and reused under this name.
_THIS_PC_NAMES = {THIS_PC, "{THIS_PC}"}

# Ways a Tauri program hands a page a function of the PC, or a permission.
_PAGE_ACCESS_WORDS = {
    "tauri::command": "marks a function that pages can call",
    "#[command": "marks a function that pages can call",
    "invoke_handler": "registers functions that pages can call",
    "generate_handler": "registers functions that pages can call",
    "add_capability": "grants pages a permission while the program runs",
    "CapabilityBuilder": "grants pages a permission while the program runs",
    "register_uri_scheme_protocol": "adds an address scheme that pages can call",
    "register_asynchronous_uri_scheme_protocol": "adds an address scheme that pages can call",
    "AppManifest": "declares functions that pages can be allowed to call",
    "InlinedPlugin": "declares functions that pages can be allowed to call",
    "open_devtools": "opens the browser part's developer tools",
}
# The browser part's two memories of forms, by the names of the settings that
# switch them, and the one file and function that switch them off.
FORM_MEMORIES = {
    "SetIsPasswordAutosaveEnabled": "saved passwords",
    "SetIsGeneralAutofillEnabled": "autofill",
}
FORMS_FILE = "forms.rs"
FORMS_CALL = "forms::remember_nothing("
_KEEPS_NOTHING = "The browser part keeps nothing that is typed (requirement 2.12)."
_NO_GRANTS = "The window program grants pages nothing (requirement 5.16)."
_THIS_PC_ONLY = "The window program's own code connects to this PC only (requirement 2.9)."


def _source_files(src_tauri: Path) -> list[Path]:
    """The window program's own Rust files (never the build folder)."""
    files = sorted((src_tauri / "src").rglob("*.rs"))
    build = src_tauri / "build.rs"
    return files + ([build] if build.is_file() else [])


def _program_lines(path: Path) -> tuple[list[tuple[int, str]], list[str]]:
    """The numbered lines that are built into the program, and findings about the rest.

    A file's unit tests are not built into the program, so they may name
    outside addresses (to prove they are refused). To keep that from becoming
    a hiding place, the tests must be one `mod tests` block that ends the file.
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    numbered = list(enumerate(lines, start=1))
    starts = [i for i, line in enumerate(lines) if line.strip() == "#[cfg(test)]"]
    if not starts:
        return numbered, []
    start = starts[0]
    after = lines[start + 1 :]
    closing = next((i for i, line in enumerate(after) if line.rstrip() == "}"), None)
    tidy = (
        len(starts) == 1
        and after[:1] == ["mod tests {"]
        and closing is not None
        and not any(line.strip() for line in after[closing + 1 :])
    )
    if tidy:
        return numbered[:start], []
    return numbered, [
        f"{relative(path)}:{start + 1}: the unit tests must be one `mod tests` block at the "
        "end of the file, with no code after it, so the checks can tell tests from the program."
    ]


def _tables(document: dict, name: str) -> list[tuple[str, dict]]:
    """Every table called `name` in a Cargo.toml, including per-system ones."""
    found = [(name, document.get(name, {}))]
    for system, tables in document.get("target", {}).items():
        found.append((f"target.{system}.{name}", tables.get(name, {})))
    return [(label, table) for label, table in found if table]


# -- requirement 5.16 ----------------------------------------------------------


def scan_page_access(src_tauri: Path = SRC_TAURI) -> list[str]:
    """Findings for anything that would give a page in the window a function of the PC."""
    findings = []

    for folder in ("capabilities", "permissions"):
        for path in sorted((src_tauri / folder).rglob("*")):
            if path.is_file():
                findings.append(f"{relative(path)}: is a permission file for pages. {_NO_GRANTS}")

    settings_path = src_tauri / "tauri.conf.json"
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    where = relative(settings_path)
    app = settings.get("app", {})
    if app.get("windows"):
        findings.append(
            f"{where}: lists a window under app.windows. The code opens the one window, "
            "so that its address rules always apply."
        )
    if app.get("withGlobalTauri"):
        findings.append(
            f"{where}: switches on app.withGlobalTauri, which hands every page Tauri's "
            f"script. {_NO_GRANTS}"
        )
    if app.get("security", {}).get("capabilities"):
        findings.append(f"{where}: lists permissions under app.security.capabilities. {_NO_GRANTS}")

    def remote_entries(value, trail=""):
        if isinstance(value, dict):
            for key, inner in value.items():
                if key == "remote":
                    yield f"{trail}{key}"
                yield from remote_entries(inner, f"{trail}{key}.")
        elif isinstance(value, list):
            for inner in value:
                yield from remote_entries(inner, trail)

    for entry in remote_entries(settings):
        findings.append(
            f"{where}: has a 'remote' entry ({entry}) granting pages access. {_NO_GRANTS}"
        )

    for path in _source_files(src_tauri):
        lines, problems = _program_lines(path)
        findings += problems
        for number, line in lines:
            for word, meaning in _PAGE_ACCESS_WORDS.items():
                if word in line:
                    findings.append(
                        f"{relative(path)}:{number}: '{word}' {meaning}. {_NO_GRANTS}"
                    )

    manifest_path = src_tauri / "Cargo.toml"
    manifest = tomllib.loads(manifest_path.read_text(encoding="utf-8"))
    for kind in ("dependencies", "build-dependencies"):
        for label, table in _tables(manifest, kind):
            for name, spec in table.items():
                if isinstance(spec, dict) and "devtools" in spec.get("features", []):
                    findings.append(
                        f"{relative(manifest_path)}: [{label}] {name} switches on the 'devtools' "
                        "feature. The browser part's developer tools stay off in the window."
                    )
    return findings


# -- requirement 2.9: packages -------------------------------------------------


def lock_fingerprint(src_tauri: Path) -> str:
    """A fingerprint of Cargo.lock that is the same whatever line endings git gave it."""
    text = (src_tauri / "Cargo.lock").read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(text).hexdigest()


def read_package_list(window: Path) -> tuple[str, list[tuple[str, str]]]:
    """The fingerprint and the (name, version) pairs written in the committed list."""
    fingerprint, packages = "", []
    for line in (window / PACKAGE_LIST).read_text(encoding="utf-8").splitlines():
        if line.startswith("# Cargo.lock sha256:"):
            fingerprint = line.split(":", 1)[1].strip()
        elif line.strip() and not line.startswith("#"):
            name, version = line.split()
            packages.append((name, version))
    return fingerprint, packages


def scan_packages(window: Path = WINDOW) -> list[str]:
    """Findings for a package off the written lists, or one that can reach other computers."""
    findings = []
    src_tauri = window / "src-tauri"

    manifest_path = src_tauri / "Cargo.toml"
    manifest = tomllib.loads(manifest_path.read_text(encoding="utf-8"))
    for kind in ("dependencies", "build-dependencies", "dev-dependencies"):
        allowed = DIRECT_PACKAGES.get(kind, set())
        for label, table in _tables(manifest, kind):
            for name, spec in table.items():
                # A package can be given another name here; judge it by its real one.
                real = spec.get("package", name) if isinstance(spec, dict) else name
                if real not in allowed:
                    findings.append(
                        f"{relative(manifest_path)}: [{label}] names the package '{real}', which "
                        "is not on the written list (DIRECT_PACKAGES in tools/checks/window.py)."
                    )

    tools_path = window / "package.json"
    tools = json.loads(tools_path.read_text(encoding="utf-8"))
    for kind in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        for name, version in tools.get(kind, {}).items():
            if name not in BUILD_TOOLS:
                findings.append(
                    f"{relative(tools_path)}: names the package '{name}', which is not on the "
                    "written list (BUILD_TOOLS in tools/checks/window.py)."
                )
            elif not re.fullmatch(r"\d+\.\d+\.\d+", version):
                findings.append(
                    f"{relative(tools_path)}: '{name}' is set to '{version}'. "
                    "Name one exact version, such as 2.13.0."
                )

    list_path = window / PACKAGE_LIST
    if not list_path.is_file():
        return findings + [f"{relative(list_path)} is missing. Make it with: {WRITE_COMMAND}"]
    fingerprint, packages = read_package_list(window)
    if fingerprint != lock_fingerprint(src_tauri):
        findings.append(
            f"{relative(list_path)}: is out of date; {relative(src_tauri / 'Cargo.lock')} has "
            f"changed since it was made. Make it again with: {WRITE_COMMAND}"
        )
    for name, version in packages:
        if name in NETWORK_PACKAGES:
            findings.append(
                f"{relative(list_path)}: the package '{name}' {version}, which can contact other "
                f"computers, is built into the window program. {_THIS_PC_ONLY}"
            )
        if name.startswith("tauri-plugin") and name not in ADD_ONS:
            findings.append(
                f"{relative(list_path)}: the Tauri add-on '{name}' {version} is built into the "
                "window program and is not on the written list (ADD_ONS in tools/checks/window.py)."
            )
    return findings


# -- requirement 2.9: addresses and socket code --------------------------------


def scan_addresses(src_tauri: Path = SRC_TAURI) -> list[str]:
    """Findings for an address other than this PC's, and for socket code in the wrong place."""
    findings = []

    def outside_addresses(line: str) -> list[str]:
        named = []
        for address in _URL.finditer(line):
            host = address.group(1).rsplit("@", 1)[-1].split(":")[0]
            if host not in _THIS_PC_NAMES:
                named.append(address.group(0))
        rest = _URL.sub("", line)
        named += [found for found in _IPV4.findall(rest) if found != THIS_PC]
        return named + _HOST_NAME.findall(rest)

    for path in (
        src_tauri / "Cargo.toml",
        src_tauri / "tauri.conf.json",
        src_tauri.parent / "package.json",
    ):
        if not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for address in outside_addresses(line):
                findings.append(
                    f"{relative(path)}:{number}: names the address '{address}'. {_THIS_PC_ONLY}"
                )

    for path in _source_files(src_tauri):
        lines, problems = _program_lines(path)
        findings += problems
        socket_file = path.name == SOCKET_FILE
        for number, line in lines:
            where = f"{relative(path)}:{number}"
            for address in outside_addresses(line):
                findings.append(f"{where}: names the address '{address}'. {_THIS_PC_ONLY}")
            if line.lstrip().startswith("//"):
                continue
            if not socket_file and _SOCKET_WORDS.search(line):
                findings.append(
                    f"{where}: uses socket code ('{_SOCKET_WORDS.search(line).group(1)}'). "
                    f"Only src/{SOCKET_FILE} may, and only for this PC's own address."
                )
            outside = _OUTSIDE_SOCKET_WORDS.search(line)
            if outside:
                findings.append(
                    f"{where}: uses '{outside.group(1)}', socket code that is not tied to "
                    f"this PC's own address. {_THIS_PC_ONLY}"
                )
    return findings


def scan_form_memory(src_tauri: Path = SRC_TAURI) -> list[str]:
    """Findings when the browser part's memories of forms are not switched off."""
    findings = []
    switched_off: set[str] = set()
    called = False
    for path in _source_files(src_tauri):
        lines, _ = _program_lines(path)
        for number, line in lines:
            if line.lstrip().startswith("//"):
                continue
            called = called or (path.name == "main.rs" and FORMS_CALL in line)
            for setting, memory in FORM_MEMORIES.items():
                if setting not in line:
                    continue
                if f"{setting}(false)" in line and path.name == FORMS_FILE:
                    switched_off.add(setting)
                else:
                    findings.append(
                        f"{relative(path)}:{number}: sets {setting} to something other than "
                        f"false, or outside src/{FORMS_FILE}; {memory} must stay off. "
                        f"{_KEEPS_NOTHING}"
                    )
    forms = src_tauri / "src" / FORMS_FILE
    for setting, memory in FORM_MEMORIES.items():
        if setting not in switched_off:
            findings.append(
                f"{relative(forms)}: does not switch off {memory} with {setting}(false). "
                f"{_KEEPS_NOTHING}"
            )
    if not called:
        findings.append(
            f"{relative(src_tauri / 'src' / 'main.rs')}: does not call {FORMS_CALL}...) before "
            f"the window is shown. {_KEEPS_NOTHING}"
        )
    return findings


# -- the committed package list ------------------------------------------------


def built_packages(src_tauri: Path = SRC_TAURI) -> list[tuple[str, str]]:
    """Ask cargo which packages are built into the Windows program. Needs Rust installed."""
    answer = subprocess.run(
        [
            "cargo", "metadata", "--format-version", "1", "--locked",
            "--filter-platform", TARGET,
            "--manifest-path", str(src_tauri / "Cargo.toml"),
        ],  # fmt: skip
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    described = json.loads(answer.stdout)
    nodes = {node["id"]: node for node in described["resolve"]["nodes"]}
    named = {package["id"]: package for package in described["packages"]}
    root = described["resolve"]["root"]
    # Follow what the program and its build script need; leave out packages
    # used only by the unit tests.
    reached, queue = set(), [root]
    while queue:
        current = queue.pop()
        if current in reached:
            continue
        reached.add(current)
        for needed in nodes[current]["deps"]:
            if any(kind["kind"] in (None, "build") for kind in needed["dep_kinds"]):
                queue.append(needed["pkg"])
    reached.discard(root)
    return sorted((named[i]["name"], named[i]["version"]) for i in reached)


def package_list_text(src_tauri: Path, packages: list[tuple[str, str]]) -> str:
    lines = [
        "# The packages built into the window program on Windows, as cargo reports them.",
        f"# Made by: {WRITE_COMMAND}",
        "# Do not edit by hand. tests/test_window_rules.py checks it; see docs/desktop-window.md.",
        f"# Cargo.lock sha256: {lock_fingerprint(src_tauri)}",
    ]
    lines += [f"{name} {version}" for name, version in packages]
    return "\n".join(lines) + "\n"


def write_package_list(window: Path = WINDOW) -> int:
    src_tauri = window / "src-tauri"
    packages = built_packages(src_tauri)
    (window / PACKAGE_LIST).write_text(
        package_list_text(src_tauri, packages), encoding="utf-8", newline="\n"
    )
    return len(packages)


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        print(f"Wrote {write_package_list()} packages to window/{PACKAGE_LIST}.")
    else:
        found = scan_page_access() + scan_packages() + scan_addresses() + scan_form_memory()
        print("\n".join(found) or "The window program meets its rules.")
        sys.exit(1 if found else 0)
