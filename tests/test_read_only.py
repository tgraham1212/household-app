"""Requirements 1.1 and 1.2: the app can read from financial services and nothing more."""

import pytest
from household import net
from household.allowed_hosts import ALLOWED_HOSTS, ALLOWED_POSTS
from household.sources.base import DataSource, HomeValueSource, IndexSource, PriceSource

from tools.checks import ENGINE, read_only


def test_source_interface_is_fetch_only():
    classes = read_only.source_classes()
    definitions = (DataSource, PriceSource, HomeValueSource, IndexSource)
    assert all(definition in classes for definition in definitions)
    names = {cls.__name__ for cls in classes}
    assert {"PlaidSource", "TiingoSource", "RentCastSource", "ZillowSource"} <= names, (
        "the sources built on them are found"
    )
    for cls in classes:
        assert read_only.non_fetch_operations(cls) == [], f"{cls.__name__} can do more than fetch"

    for definition in definitions:
        operations = [name for name in vars(definition) if not name.startswith("_")]
        assert operations, "the definition lists its operations"
        assert all(name.startswith("fetch_") for name in operations)


def test_home_value_source_check_names_a_non_fetch_operation():
    class Bidder(HomeValueSource):
        def fetch_value_estimate(self, address, details):
            return None

        def make_offer(self, address):
            return None

    assert read_only.non_fetch_operations(Bidder) == ["make_offer"]


def test_price_source_check_names_a_non_fetch_operation():
    class Pushy(PriceSource):
        def fetch_daily_prices(self, symbol, start, end):
            return []

        def place_order(self, symbol):
            return None

    assert read_only.non_fetch_operations(Pushy) == ["place_order"]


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


def test_engine_sends_read_requests_only():
    assert read_only.scan_requests(ENGINE) == []

    # The written list: 9 addresses, each with a reason, none of them dangerous.
    assert len(ALLOWED_POSTS) == 9
    assert read_only.scan_post_list(ALLOWED_POSTS, set(ALLOWED_HOSTS)) == []


def test_post_list_check_names_a_bad_address():
    hosts = {"production.plaid.com"}
    bad = {
        "https://production.plaid.com/item/remove": "tidy up",
        "https://production.plaid.com/transfer/create": "pay a bill",
        "https://production.plaid.com/investments/auth/get": "move holdings",
        "https://elsewhere.test/accounts/get": "another host",
        "https://production.plaid.com/accounts/get": " ",
    }
    findings = read_only.scan_post_list(bad, hosts)
    assert sum("may never be listed" in f for f in findings) == 3
    assert any("elsewhere.test" in f and "allow list" in f for f in findings)
    assert any("/accounts/get" in f and "no stated reason" in f for f in findings)


def test_post_is_refused_off_the_written_list(monkeypatch):
    sent = []
    monkeypatch.setattr(net, "send", lambda request, timeout: sent.append(request) or b"{}")

    refused = [
        # an unlisted address on the listed host
        ("https://production.plaid.com/item/remove", "written list"),
        ("https://production.plaid.com/accounts/get?extra=1", "written list"),
        # a listed path on another host
        ("https://api.example-bank.test/accounts/get", "allow list"),
        # no encryption
        ("http://production.plaid.com/accounts/get", "https"),
    ]
    for url, reason in refused:
        with pytest.raises(net.NetError, match=reason):
            net.post_listed(url, {"x": 1})
    assert sent == [], "a refused request never reaches the sender"

    assert net.post_listed("https://production.plaid.com/accounts/get", {"x": 1}) == b"{}"
    assert len(sent) == 1
    assert sent[0].get_method() == "POST"
    assert sent[0].data == b'{"x": 1}'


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


def test_request_check_guards_the_post_function(tmp_path):
    # A POST function that builds its request before checking the list.
    (tmp_path / "net.py").write_text(
        "import urllib.request\n"
        "def post_listed(url, body):\n"
        "    request = urllib.request.Request(url, data=body, method='POST')\n"
        "    return urllib.request.urlopen(request)\n"
        "def erase(url):\n"
        "    return urllib.request.Request(url, method='DELETE')\n"
    )
    findings = read_only.scan_requests(tmp_path)
    assert any("net.py:2" in f and "check_post" in f for f in findings)
    assert any("net.py:6" in f and "DELETE" in f for f in findings)
    assert not any("net.py:3" in f for f in findings), "POST is allowed inside post_listed"

    # The same function with the check first passes.
    (tmp_path / "net.py").write_text(
        "import urllib.request\n"
        "def post_listed(url, body):\n"
        "    check_post(url)\n"
        "    request = urllib.request.Request(url, data=body, method='POST')\n"
        "    return urllib.request.urlopen(request)\n"
    )
    assert read_only.scan_requests(tmp_path) == []


def test_wrapper_refuses_hosts_off_the_allow_list():
    with pytest.raises(net.NetError, match="allow list"):
        net.get("https://api.example-bank.test/accounts")
    with pytest.raises(net.NetError, match="https"):
        net.get("http://api.example-bank.test/accounts")


def test_lines_are_read_from_allowed_hosts_only(monkeypatch):
    # Refused before anything is asked: off the allow list, or not https.
    with pytest.raises(net.NetError, match="allow list"):
        net.get_lines("https://files.example-bank.test/values.csv")
    with pytest.raises(net.NetError, match="https"):
        net.get_lines("http://files.zillowstatic.com/research/public_csvs/values.csv")

    # A test that reads without a stand-in fails: conftest refuses the real hook.
    with pytest.raises(AssertionError, match="Tests never reach an outside service"):
        list(net.get_lines("https://files.zillowstatic.com/research/public_csvs/values.csv"))

    # With a stand-in, lines arrive one at a time, decoded and without their ends.
    asked = []

    def stand_in(request, timeout):
        asked.append((request.full_url, request.get_method()))
        yield b"\xef\xbb\xbfRegionName,2026-11-30\r\n"
        yield b'"00000",101.5\n'

    monkeypatch.setattr(net, "open_stream", stand_in)
    url = "https://files.zillowstatic.com/research/public_csvs/values.csv"
    assert list(net.get_lines(url)) == ["RegionName,2026-11-30", '"00000",101.5']
    assert asked == [(url, "GET")]
