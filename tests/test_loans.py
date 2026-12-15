"""Requirements 13.20 to 13.23: a loan's payment split, schedule and past balances (Calc 15)."""

from household.calculations import loans

# The mortgage of requirement 13.20: 186,411.00 at 3.25%, 191 payments from January 2027 to
# November 2042, on the 2nd of each month, with a next payment of 1,650.00.
MORTGAGE = loans.Loan("3.25", 165000, "2027-01-02", "2042-11-02")
OWED = 18641100


# -- requirement 13.20 ----------------------------------------------------------


def test_principal_and_interest():
    assert len(loans.payment_days(MORTGAGE)) == 191
    assert loans.principal_and_interest(MORTGAGE, OWED) == 125136

    # No rate, or no maturity date: not known.
    assert (
        loans.principal_and_interest(loans.Loan(None, 165000, "2027-01-02", "2042-11-02"), OWED)
        is None
    )
    assert (
        loans.principal_and_interest(loans.Loan("3.25", 165000, "2027-01-02", None), OWED) is None
    )
    assert loans.principal_and_interest(MORTGAGE, None) is None

    # At a rate of 0, the balance shared evenly over the payments left.
    free = loans.Loan("0", None, "2027-01-31", "2027-12-31")
    assert loans.principal_and_interest(free, 1200000) == 100000


# -- requirement 13.21 ----------------------------------------------------------


def test_escrow():
    assert loans.escrow(MORTGAGE, 125136) == 39864
    no_escrow = loans.Loan("3.25", 125136, "2027-01-02", "2042-11-02")
    assert loans.escrow(no_escrow, 125136) is None


# -- requirement 13.22 ----------------------------------------------------------


def test_yearly_schedule():
    years = loans.schedule(MORTGAGE, OWED)
    assert [year["year"] for year in years] == list(range(2027, 2043))
    assert years[0] == {"year": 2027, "principal_minor": 909262, "interest_minor": 592370}
    assert years[-1] == {"year": 2042, "principal_minor": 1354486, "interest_minor": 22111}
    assert sum(year["principal_minor"] for year in years) == OWED, "the last payment clears it"
    assert loans.paid_off(MORTGAGE) == "2042-11"
    assert loans.schedule(loans.Loan(None, 165000, "2027-01-02", "2042-11-02"), OWED) == []


# -- requirement 13.23 ----------------------------------------------------------


def test_past_balance():
    payment = loans.principal_and_interest(MORTGAGE, OWED)

    # One payment back: the payment of 2 December is undone.
    assert loans.past_balance(MORTGAGE, OWED, "2026-12-13", "2026-11-30", payment) == 18715548
    # No payment day between the two: the recorded balance.
    assert loans.past_balance(MORTGAGE, OWED, "2026-12-13", "2026-12-05", payment) == OWED

    # Principal and interest not known: the first recorded balance.
    unknown = loans.Loan(None, 165000, "2027-01-02", "2042-11-02")
    assert loans.past_balance(unknown, OWED, "2026-12-13", "2025-06-30", None) == OWED

    # A payment day of the 31st falls on the 30th in a 30-day month.
    late = loans.Loan("6", None, "2027-01-31", "2030-12-31")
    assert "2027-04-30" in {day.isoformat() for day in loans.payment_days(late)}
    late_payment = loans.principal_and_interest(late, 1000000)
    assert loans.past_balance(late, 1000000, "2027-05-05", "2027-04-29", late_payment) == 1018393
    assert loans.past_balance(late, 1000000, "2027-05-05", "2027-04-30", late_payment) == 1000000
