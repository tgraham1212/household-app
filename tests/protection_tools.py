"""Shared by the tests of profile protection. Everything here is invented."""

from household.protection import locks

# Argon2id at its smallest, so that tests which open profiles many times stay quick.
# It reaches a profile only through an argument a test gives; the app has no such switch.
TEST_COST = locks.Cost(memory_kib=64, passes=1, lanes=1)
PASSWORD = "correct horse battery"
OTHER_PASSWORD = "staple the second one"
WRONG_PASSWORD = "not the password at all"


class Clock:
    """A clock that stands still until a test moves it."""

    def __init__(self, now: float = 1_800_000_000.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def add_account(profile, name):
    """Change an open profile: add one account. The change is saved to its file."""
    with profile.change() as connection:
        connection.execute(
            "INSERT INTO accounts (name, kind, currency) VALUES (?, 'checking', 'USD')", (name,)
        )


def account_names(profile):
    with profile.read() as connection:
        return [row["name"] for row in connection.execute("SELECT name FROM accounts ORDER BY id")]


def make_profile(store, name, *accounts, password=PASSWORD):
    """Create a profile holding the named accounts, and close it. Returns its recovery key."""
    profile, recovery_key = store.create(name, password)
    for account in accounts:
        add_account(profile, account)
    profile.close()
    return recovery_key


def sign_in(client, name, password=PASSWORD):
    return client.put("/api/profiles/open", json={"name": name, "password": password})
