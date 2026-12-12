"""Requirements 1.1 and 1.2: the app can read from financial services and nothing more."""

import pytest
from household import net
from household.sources.base import DataSource

from tools.checks import ENGINE, read_only


def test_source_interface_is_fetch_only():
    classes = read_only.source_classes()
    assert DataSource in classes
    for cls in classes:
        assert read_only.non_fetch_operations(cls) == [], f"{cls.__name__} can do more than fetch"

    operations = [name for name in vars(DataSource) if not name.startswith("_")]
    assert operations, "the definition lists its operations"
    assert all(name.startswith("fetch_") for name in operations)


def test_source_check_names_a_non_fetch_operation():
    class Risky(DataSource):
        def fetch_accounts(self):
            return []

        def fetch_balances(self):
            return []

        def fetch_transactions(self, start, end):
            return []

        def transfer(self, amount):
            return None

    assert read_only.non_fetch_operations(Risky) == ["transfer"]


def test_engine_sends_get_requests_only():
    assert read_only.scan_requests(ENGINE) == []


def test_request_check_names_file_and_line(tmp_path):
    (tmp_path / "net.py").write_text(
        "import urllib.request\n"
        "def pay(url):\n"
        "    request = urllib.request.Request(url, data=b'x', method='POST')\n"
        "    return urllib.request.urlopen(request)\n"
    )
    (tmp_path / "sneaky.py").write_text("import httpx\nhttpx.post('https://bank.test/pay')\n")

    findings = read_only.scan_requests(tmp_path)

    assert any("net.py:3" in f and "POST" in f for f in findings)
    assert any("net.py:3" in f and "request body" in f for f in findings)
    assert any("sneaky.py:1" in f and "httpx" in f for f in findings)


def test_wrapper_refuses_hosts_off_the_allow_list():
    with pytest.raises(net.NetError, match="allow list"):
        net.get("https://api.example-bank.test/accounts")
    with pytest.raises(net.NetError, match="https"):
        net.get("http://api.example-bank.test/accounts")
