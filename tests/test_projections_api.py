"""The projections' requests, against the demo profile (docs/projections.md,
docs/local-api.md)."""

import pytest
from conftest import enter
from household import demo, net
from protection_tools import make_profile, sign_in

DEFAULTS = {
    "return_low": "4.5",
    "return_expected": "7.5",
    "return_high": "9.5",
    "raise": "3.5",
    "inflation": "2.5",
    "left_over": "cash",
}


@pytest.fixture
def shown(app, store, double):
    """Signed in to the demo profile, with Plaid's stand-in counting requests."""
    demo.build(store)
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    client.double = double
    return client


def test_assumptions_need_an_open_profile(app, store):
    make_profile(store, "home")
    client = enter(app)
    assert client.get("/api/settings/assumptions").status_code == 423
    assert client.put("/api/settings/assumptions", json={"defaults": True}).status_code == 423


def test_assumptions(shown):
    # They start at the defaults, and the answer carries the defaults too.
    answer = shown.get("/api/settings/assumptions")
    assert answer.status_code == 200 and answer.headers["cache-control"] == "no-store"
    assert answer.json() == {**DEFAULTS, "defaults": DEFAULTS}

    # The accepted values: returns from -20 to 30, raises from -10 to 20, inflation 0 to 20.
    edges = {
        "return_low": "-20",
        "return_expected": "7.5",
        "return_high": "30",
        "raise": "-10",
        "inflation": "20",
        "left_over": "investments",
    }
    kept = shown.put("/api/settings/assumptions", json=edges)
    assert kept.status_code == 200 and kept.json() == {**edges, "defaults": DEFAULTS}
    outside = [
        ("return_low", -20.01),
        ("return_high", 30.01),
        ("raise", -10.5),
        ("raise", 20.5),
        ("inflation", -0.01),
        ("inflation", 21),
    ]
    for name, value in outside:
        refused = shown.put("/api/settings/assumptions", json={name: value})
        assert refused.status_code == 400, (name, value)
        assert refused.json()["detail"], "a plain message"
    # Nothing was changed by the refusals.
    assert shown.get("/api/settings/assumptions").json() == {**edges, "defaults": DEFAULTS}

    # Changed and kept: the expected return 6.5 is kept in the open profile, whether sent as
    # a number or as text, and as exact text.
    shown.put("/api/settings/assumptions", json={"defaults": True})
    for sent in (6.5, "6.5"):
        kept = shown.put("/api/settings/assumptions", json={"return_expected": sent})
        assert kept.status_code == 200 and kept.json()["return_expected"] == "6.5"
    assert shown.get("/api/settings/assumptions").json()["return_expected"] == "6.5"

    # More than 2 decimal places, text that is not a number, and a wrong place for the money.
    for value in (6.555, "6.555", "six"):
        body = {"return_expected": value}
        assert shown.put("/api/settings/assumptions", json=body).status_code == 400
    assert shown.put("/api/settings/assumptions", json={"left_over": "gold"}).status_code == 400

    # Out of order: the low return above the expected is refused and says so.
    refused = shown.put("/api/settings/assumptions", json={"return_low": 8})
    assert refused.status_code == 400
    assert "low return must not be above the expected" in refused.json()["detail"]
    refused = shown.put("/api/settings/assumptions", json={"return_high": 6})
    assert refused.status_code == 400
    assert shown.get("/api/settings/assumptions").json()["return_low"] == "4.5"

    # Defaults put back, and the tax rates are unchanged.
    shown.put("/api/settings/tax-rates", json={"income": 30, "long_term": 20, "state": 6})
    shown.put("/api/settings/assumptions", json={"return_high": 12, "left_over": "investments"})
    back = shown.put("/api/settings/assumptions", json={"defaults": True})
    assert back.status_code == 200 and back.json() == {**DEFAULTS, "defaults": DEFAULTS}
    rates = shown.get("/api/settings/tax-rates").json()
    assert (rates["income"], rates["long_term"], rates["state"]) == ("30", "20", "6")

    # The tax rates' own defaults do not touch the assumptions either.
    shown.put("/api/settings/assumptions", json={"inflation": 3})
    shown.put("/api/settings/tax-rates", json={"defaults": True})
    assert shown.get("/api/settings/assumptions").json()["inflation"] == "3"
    assert shown.double.requests == []


def test_a_category_changes_through_the_request(shown):
    found = shown.get("/api/categories").json()["groups"]
    pets = next(group for group in found if group["name"] == "Pets")
    vet = next(c for c in pets["categories"] if c["name"] == "Vet")
    assert (vet["essential"], vet["everyday"]) == (True, False)

    assert shown.put(f"/api/categories/{vet['id']}", json={"essential": False}).status_code == 204
    assert shown.put(f"/api/categories/{vet['id']}", json={"everyday": True}).status_code == 204
    again = shown.get("/api/categories").json()["groups"]
    kept = next(c for g in again for c in g["categories"] if c["id"] == vet["id"])
    assert (kept["essential"], kept["everyday"]) == (False, True)
    assert shown.put("/api/categories/9999", json={"essential": True}).status_code == 404


def _held(folder):
    """Every file in the data folder with its bytes."""
    files = [path for path in folder.rglob("*") if path.is_file()]
    return {path.relative_to(folder): path.read_bytes() for path in files}


def test_projections_stay_local(app, store, data_dir, monkeypatch):
    # Requirement 14.20: both views are worked out on the PC from the open profile; nothing is
    # written and nothing outside the PC is contacted.
    tried = []

    def refuse(request, timeout):
        tried.append(request.full_url)
        raise AssertionError(f"The projections tried to contact {request.full_url}.")

    monkeypatch.setattr(net, "send", refuse)
    monkeypatch.setattr(net, "open_stream", refuse)
    demo.build(store)
    client = enter(app)
    assert sign_in(client, demo.DEMO_NAME, demo.DEMO_PASSWORD).status_code == 200
    before = _held(data_dir)

    answers = []
    for path in ("/api/projections/monthly", "/api/projections/long-term") * 2:
        answer = client.get(path)
        assert answer.status_code == 200, answer.text
        assert answer.headers["cache-control"] == "no-store"
        answers.append(answer.json())

    # Asked twice, each view answers the same: nothing it worked out was kept to change it.
    assert answers[0] == answers[2] and answers[1] == answers[3]
    assert answers[0]["usual"] is not None and len(answers[1]["points"]) == 21
    assert _held(data_dir) == before, "the projections wrote to the data folder"
    assert tried == []
