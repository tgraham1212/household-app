"""Requirements 13.20 to 13.23: a loan's payment split, schedule and past balances (Calc 15)."""

from household.calculations import loans

# The mortgage of requirement 13.20: 186,411.00 at 3.25%, 191 payments from January 2027 to
# November 2042, on the 2nd of each month, with a next payment of 1,650.00.
MORTGAGE = loans.Loan("3.25", 165000, "2027-01-02", "2042-11-02")
OWED = 18641100
# The same mortgage from a lender that gives no maturity date: it began as 300,000.00 over
# 30 years (requirement 13.20's second scenario).
NO_END = loans.Loan("3.25", 165000, "2027-01-02", None, original_minor=30000000, term_months=360)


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

    # No maturity date given: the lender's payment from the original terms, paid off in
    # January 2042 after 181 payments.
    assert loans.principal_and_interest(NO_END, OWED) == 130562
    assert len(loans.payment_days(NO_END, OWED)) == 181
    assert loans.paid_off(NO_END, OWED) == "2042-01"
    # A maturity date given wins over the original terms.
    both = loans.Loan("3.25", 165000, "2027-01-02", "2042-11-02", 30000000, 360)
    assert loans.principal_and_interest(both, OWED) == 125136
    # Neither a maturity date nor both original terms: not known.
    for partial in (
        loans.Loan("3.25", 165000, "2027-01-02", None, original_minor=30000000),
        loans.Loan("3.25", 165000, "2027-01-02", None, term_months=360),
        loans.Loan(None, 165000, "2027-01-02", None, 30000000, 360),
    ):
        assert loans.principal_and_interest(partial, OWED) is None
        assert loans.paid_off(partial, OWED) is None
    # Original terms that do not fit the balance: 10,000.00 over 30 years pays 43.52 a
    # month, less than a month's interest of 504.86.
    small = loans.Loan("3.25", 165000, "2027-01-02", None, 1000000, 360)
    assert loans.principal_and_interest(small, OWED) is None
    assert loans.paid_off(small, OWED) is None
    # At a rate of 0, the original amount shared evenly over the term: 1,000.00 a month,
    # so 10,500.00 takes 11 payments.
    free_terms = loans.Loan("0", None, "2027-01-31", None, 1200000, 12)
    assert loans.principal_and_interest(free_terms, 1050000) == 100000
    assert loans.paid_off(free_terms, 1050000) == "2027-11"


# -- requirement 13.21 ----------------------------------------------------------


def test_escrow():
    assert loans.escrow(MORTGAGE, 125136) == 39864
    assert loans.escrow(NO_END, 130562) == 34438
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

    # No maturity date given: the lender's payment runs it down to January 2042.
    years = loans.schedule(NO_END, OWED)
    assert [year["year"] for year in years] == list(range(2027, 2043))
    assert years[0] == {"year": 2027, "principal_minor": 975353, "interest_minor": 591391}
    assert years[-1] == {"year": 2042, "principal_minor": 97998, "interest_minor": 265}
    assert sum(year["principal_minor"] for year in years) == OWED, "the last payment clears it"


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

    # No maturity date given: worked back with the lender's payment.
    lender = loans.principal_and_interest(NO_END, OWED)
    assert loans.past_balance(NO_END, OWED, "2026-12-13", "2026-11-30", lender) == 18720959
