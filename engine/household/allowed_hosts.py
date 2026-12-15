"""Outside hosts the app may contact (requirement 2.6), and the exact
addresses it may send a POST to (requirement 1.2).

A change that needs an outside host adds it here, with the reason, and the
checks in tests/test_privacy.py and tests/test_read_only.py compare the code
against these lists.
"""

# host name -> why the app contacts it
ALLOWED_HOSTS: dict[str, str] = {
    "production.plaid.com": (
        "Plaid, the service that reads the owner's accounts at their banks and brokers"
    ),
    "api.tiingo.com": (
        "Tiingo, the service that gives end-of-day market prices for the symbols held and "
        "the S&P 500; it is sent symbols and dates only, with GET requests"
    ),
    "api.rentcast.io": (
        "RentCast, the service that estimates a home's value; it is sent the address of a "
        "property the owner added, with a GET request, at most 10 times a month"
    ),
    "files.zillowstatic.com": (
        "Zillow's public research files of typical home values by ZIP code and metro area; "
        "the whole national file is downloaded with a GET request and nothing is sent"
    ),
}

_PLAID = "https://production.plaid.com"

# exact address -> why the app sends a POST to it. Plaid uses POST for every
# call, including pure reads, so the address is what tells a read from a
# change. Nothing that moves money, moves holdings or removes a login may be
# added: tools/checks/read_only.py holds a "never" list and fails on one.
ALLOWED_POSTS: dict[str, str] = {
    f"{_PLAID}/link/token/create": (
        "Starts Plaid's linking page for a new connection or a renewal"
    ),
    f"{_PLAID}/link/token/get": "Asks whether the linking page was finished",
    f"{_PLAID}/item/public_token/exchange": ("Turns a finished link into the login's access token"),
    f"{_PLAID}/item/get": "Reads a login's state, products and permission date",
    f"{_PLAID}/accounts/get": "Reads accounts and balances",
    f"{_PLAID}/transactions/sync": "Reads new, changed and withdrawn transactions",
    f"{_PLAID}/investments/holdings/get": "Reads positions and securities",
    f"{_PLAID}/investments/transactions/get": "Reads investment activity",
    f"{_PLAID}/liabilities/get": "Reads card and loan details",
}
