"""Requirement 6.6: a push straight to main is refused on the owner's PC."""

from tools.hooks import no_push_to_main as hook


def test_push_to_main_is_refused():
    message = hook.decide("refs/heads/main", main_exists_on_remote=True)
    assert message is not None
    assert "pull request" in message


def test_first_push_that_creates_main_is_allowed():
    assert hook.decide("refs/heads/main", main_exists_on_remote=False) is None


def test_push_to_a_branch_is_allowed():
    assert hook.decide("refs/heads/living-style-guide", main_exists_on_remote=True) is None
    assert hook.decide(None, main_exists_on_remote=True) is None
