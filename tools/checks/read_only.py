"""Checks that the engine can only read from financial services.

Requirement 1.1: data sources expose fetch operations only.
Requirement 1.2: outside services are sent GET requests, or a POST to an address on
the written list, and nothing else.
Requirement 2.6: outside hosts are limited to the allow list.
"""

from __future__ import annotations

import ast
import importlib
import inspect
import pkgutil
import re
from pathlib import Path
from urllib.parse import urlsplit

from tools.checks import relative

# Libraries that can open a connection to another computer.
NETWORK_MODULES = {
    "aiohttp",
    "ftplib",
    "http.client",
    "httpx",
    "requests",
    "smtplib",
    "socket",
    "ssl",
    "urllib.request",
    "urllib3",
    "websocket",
    "websockets",
    "xmlrpc.client",
}
# The only engine file allowed to import one of them.
NETWORK_WRAPPER = "net.py"
CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
# Arguments that attach a body to a request, which turns a read into a write.
BODY_ARGUMENTS = {"data", "json", "files", "content"}
# The one function in the wrapper that may send a POST, and the check it must
# call before it builds the request.
POST_FUNCTION = "post_listed"
POST_CHECK = "check_post"
# Addresses that may never be put on the written list: they remove a login,
# move money or move holdings.
NEVER_POST_EXACT = {"/item/remove"}
NEVER_POST_UNDER = ("/transfer", "/payment_initiation", "/processor", "/investments/auth")
LOCAL_HOSTS = {"127.0.0.1", "localhost"}
_URL = re.compile(r"https?://([^/\s:'\"<>{}]+)")


# -- requirement 1.1 -----------------------------------------------------------


def non_fetch_operations(cls: type) -> list[str]:
    """Public operations of a data source whose names do not begin with fetch_."""
    return sorted(
        name
        for name, member in inspect.getmembers(cls)
        if not name.startswith("_") and callable(member) and not name.startswith("fetch_")
    )


def source_classes() -> list[type]:
    """The source definitions (accounts, prices, home values, home value index) and every
    engine class built on them."""
    import household.sources as package
    from household.sources.base import DataSource, HomeValueSource, IndexSource, PriceSource

    for module in pkgutil.walk_packages(package.__path__, package.__name__ + "."):
        importlib.import_module(module.name)

    definitions = [DataSource, PriceSource, HomeValueSource, IndexSource]
    found, queue = list(definitions), list(definitions)
    while queue:
        for child in queue.pop().__subclasses__():
            if child not in found:
                found.append(child)
                queue.append(child)
    # Classes defined outside the engine (test samples) are not part of the app.
    return [cls for cls in found if cls.__module__.startswith("household.")]


# -- requirements 1.2 and 2.6 --------------------------------------------------


def _imported_modules(tree: ast.AST) -> list[tuple[str, int]]:
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [(alias.name, node.lineno) for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append((node.module, node.lineno))
            names += [(f"{node.module}.{alias.name}", node.lineno) for alias in node.names]
    return names


def _is_network(module: str) -> bool:
    return any(module == name or module.startswith(name + ".") for name in NETWORK_MODULES)


def _wrapper_findings(tree: ast.AST, where: str) -> list[str]:
    """Findings inside the networking wrapper itself."""
    findings = []
    post_functions = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == POST_FUNCTION
    ]
    inside_post = {id(node) for function in post_functions for node in ast.walk(function)}
    for node in ast.walk(tree):
        allowed_here = id(node) in inside_post
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            method = node.value.upper()
            if method in CHANGING_METHODS and not (method == "POST" and allowed_here):
                findings.append(
                    f"{where}:{node.lineno}: names the changing request method "
                    f"'{node.value}'. Only GET, and POST inside {POST_FUNCTION}, are allowed."
                )
        elif isinstance(node, ast.Call):
            called = node.func.attr if isinstance(node.func, ast.Attribute) else ""
            if called.upper() in CHANGING_METHODS:
                findings.append(
                    f"{where}:{node.lineno}: calls '.{called}(...)', a changing "
                    f"request. Only GET, and POST inside {POST_FUNCTION}, are allowed."
                )
            for keyword in node.keywords:
                if keyword.arg in BODY_ARGUMENTS and not allowed_here:
                    findings.append(
                        f"{where}:{node.lineno}: sends a request body ('{keyword.arg}='). "
                        f"Only {POST_FUNCTION} may send one."
                    )
    for function in post_functions:
        checks = [
            node.lineno
            for node in ast.walk(function)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == POST_CHECK
        ]
        builds = [
            node.lineno
            for node in ast.walk(function)
            if (isinstance(node, ast.Constant) and node.value == "POST")
            or (
                isinstance(node, ast.Call)
                and any(keyword.arg in BODY_ARGUMENTS for keyword in node.keywords)
            )
        ]
        if not checks or (builds and min(checks) >= min(builds)):
            findings.append(
                f"{where}:{function.lineno}: {POST_FUNCTION} must call {POST_CHECK} "
                "before it builds the request."
            )
    return findings


def scan_post_list(allowed_posts: dict[str, str], allowed_hosts: set[str]) -> list[str]:
    """Findings for the written list of POST addresses itself."""
    findings = []
    for address, reason in allowed_posts.items():
        parts = urlsplit(address)
        if parts.scheme != "https" or parts.query or parts.fragment:
            findings.append(f"{address}: a listed address is https, with no query.")
        if parts.hostname not in allowed_hosts:
            findings.append(
                f"{address}: its host '{parts.hostname}' is not on the allow list of hosts."
            )
        if not (isinstance(reason, str) and reason.strip()):
            findings.append(f"{address}: has no stated reason.")
        path = parts.path
        if path in NEVER_POST_EXACT or any(
            path == root or path.startswith(root + "/") for root in NEVER_POST_UNDER
        ):
            findings.append(
                f"{address}: this address can remove a login, move money or move "
                "holdings, and may never be listed."
            )
    return findings


def scan_requests(engine_dir: Path, wrapper: str = NETWORK_WRAPPER) -> list[str]:
    """Findings for code that could send anything but a read request."""
    findings = []
    for path in sorted(engine_dir.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        where = relative(path)
        network_imports = [(m, line) for m, line in _imported_modules(tree) if _is_network(m)]
        if not network_imports:
            continue
        if path.relative_to(engine_dir).as_posix() != wrapper:
            for module, line in network_imports:
                findings.append(
                    f"{where}:{line}: imports the networking library '{module}'. "
                    f"Only {wrapper} may contact outside services."
                )
            continue
        findings += _wrapper_findings(tree, where)
    return findings


def scan_hosts(engine_dir: Path, allowed: set[str]) -> list[str]:
    """Findings for outside hosts named in engine code but missing from the allow list."""
    findings = []
    for path in sorted(engine_dir.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for host in _URL.findall(node.value):
                    if host not in allowed and host not in LOCAL_HOSTS:
                        findings.append(
                            f"{relative(path)}:{node.lineno}: names the outside host '{host}', "
                            "which is not in engine/household/allowed_hosts.py."
                        )
    return findings
