"""The owner's kind for each fund, and a fund split by share (requirements 12.60 to 12.62).

Planned by the fund-kinds change (#77); each test is written when it is built.
"""

import pytest

PLANNED = "planned in openspec/changes/fund-kinds, written when it is built"


def test_the_owner_sets_a_funds_kind():
    pytest.skip(PLANNED)


def test_a_split_fund_counts_by_its_shares():
    pytest.skip(PLANNED)


def test_a_split_must_add_up_to_100():
    pytest.skip(PLANNED)
