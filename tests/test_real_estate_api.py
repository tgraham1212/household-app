"""Settings › Real estate's local-record requests (requirement 13.1; design Decision 8;
docs/local-api.md). Every address and figure is invented."""

import pytest
from conftest import enter
from protection_tools import PASSWORD, make_profile, sign_in

CABIN = {
    "name": "Cabin",
    "use": "second",
    "street": "12 Example Lane",
    "city": "Sampleton",
    "state": "vt",
    "zip": "00000",
    "value_source": "own",
    "own_value_minor": 24500000,
    "bought_in": "2026-03",
    "baths": "1.50",
}


@pytest.fixture
def owner(app, store):
    """Signed in to a profile holding a checking account (id 1) and a loan (id 2)."""
    profile, _ = store.create("home", PASSWORD)
    with profile.change() as connection:
        connection.execute(
            "INSERT INTO accounts (id, name, kind, currency) VALUES"
            " (1, 'Everyday', 'checking', 'USD'), (2, 'Home Loan', 'loan', 'USD')"
        )
        connection.execute(
            "INSERT INTO balances (account_id, on_date, current_minor, currency)"
            " VALUES (2, '2026-12-13', 18641100, 'USD')"
        )
    profile.close()
    client = enter(app)
    assert sign_in(client, "home").status_code == 200
    client.app_state = app.state
    return client


def _rows(client, query, *args):
    with client.app_state.sign_in.opened().read() as connection:
        return [dict(row) for row in connection.execute(query, args)]


def test_every_request_needs_an_open_profile(app, store):
    make_profile(store, "home")
    client = enter(app)
    for method, path, body in [
        ("post", "/api/properties", CABIN),
        ("put", "/api/properties/1", CABIN),
        ("delete", "/api/properties/1", None),
    ]:
        answer = getattr(client, method)(path, **({"json": body} if body else {}))
        assert answer.status_code == 423, f"{method} {path}"


def test_adding_changing_and_removing_a_property(owner):
    # Adding a second home: kept as the engine checked it, and still there after signing in again.
    added = owner.post("/api/properties", json=CABIN)
    assert added.status_code == 201
    cabin_id = added.json()["id"]
    assert owner.delete("/api/profiles/open").status_code == 200
    assert sign_in(owner, "home").status_code == 200
    (row,) = _rows(owner, "SELECT * FROM properties")
    assert row | {"id": cabin_id} == {
        "id": cabin_id,
        "name": "Cabin",
        "use": "second",
        "street": "12 Example Lane",
        "city": "Sampleton",
        "state": "VT",
        "zip": "00000",
        "beds": None,
        "baths": "1.5",
        "square_feet": None,
        "bought_in": "2026-03",
        "value_source": "own",
        "own_value_minor": 24500000,
        "loan_account_id": None,
        "currency": "USD",
    }

    # Changing it: a RentCast value and the loan linked.
    changed = CABIN | {"value_source": "rentcast", "own_value_minor": None, "loan_account_id": 2}
    assert owner.put(f"/api/properties/{cabin_id}", json=changed).status_code == 204
    (row,) = _rows(owner, "SELECT value_source, own_value_minor, loan_account_id FROM properties")
    assert row == {"value_source": "rentcast", "own_value_minor": None, "loan_account_id": 2}

    # Removing it takes its estimates and leaves the loan account as it was.
    with owner.app_state.sign_in.opened().change() as connection:
        connection.execute(
            "INSERT INTO home_estimates (property_id, on_date, address, value_minor, currency)"
            " VALUES (?, '2026-12-13', '12 Example Lane, Sampleton, VT 00000', 23800000, 'USD')",
            (cabin_id,),
        )
    loan_before = _rows(owner, "SELECT * FROM accounts WHERE id = 2")
    assert owner.delete(f"/api/properties/{cabin_id}").status_code == 204
    assert _rows(owner, "SELECT * FROM properties") == []
    assert _rows(owner, "SELECT * FROM home_estimates") == []
    assert _rows(owner, "SELECT * FROM accounts WHERE id = 2") == loan_before
    assert _rows(owner, "SELECT current_minor FROM balances") == [{"current_minor": 18641100}]


@pytest.mark.parametrize(
    ("change", "says"),
    [
        ({"zip": "1234"}, "A ZIP code has 5 digits."),
        ({"zip": "0000A"}, "A ZIP code has 5 digits."),
        ({"state": "Vermont"}, "A state is its 2-letter code, such as VT."),
        ({"use": "rental"}, "A property is a primary residence or a second home."),
        ({"value_source": "zestimate"}, "A value comes from a RentCast estimate or your own."),
        ({"own_value_minor": None}, "Your own value is needed."),
        ({"own_value_minor": 0}, "A value is more than 0."),
        ({"loan_account_id": 1}, "A property can be linked only to a loan account."),
        ({"loan_account_id": 99}, "A property can be linked only to a loan account."),
        ({"bought_in": "2026-13"}, "The month bought is written as YYYY-MM."),
        ({"beds": -1}, "Beds is a whole number of 0 or more."),
        ({"baths": "two"}, "Baths is a number, such as 2 or 2.5."),
        ({"name": "   "}, "A name is needed."),
        ({"street": ""}, "A street address is needed."),
        ({"beds": "3"}, "The request was not understood."),
    ],
)
def test_each_refusal(owner, change, says):
    for method, path in [("post", "/api/properties"), ("put", "/api/properties/{id}")]:
        if method == "put":
            kept = owner.post("/api/properties", json=CABIN).json()["id"]
            path = path.format(id=kept)
        before = _rows(owner, "SELECT * FROM properties")
        answer = getattr(owner, method)(path, json=CABIN | change)
        assert answer.status_code == 400, method
        assert answer.json()["detail"] == says
        assert _rows(owner, "SELECT * FROM properties") == before, "nothing is saved"


def test_a_missing_property(owner):
    assert owner.put("/api/properties/7", json=CABIN).status_code == 404
    answer = owner.delete("/api/properties/7")
    assert (answer.status_code, answer.json()["detail"]) == (404, "There is no such property.")
