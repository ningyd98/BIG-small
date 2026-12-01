"""Exercise the development recovery boundary without a simulator or transport."""

from datetime import UTC, datetime, timedelta

import pytest
from run_pair import PairRefusal, RequestBudget, require_age


def test_cloud_and_local_age_are_independent():
    t = datetime(2026, 12, 1, tzinfo=UTC)
    require_age(t, t + timedelta(seconds=10), 10, "cloud")
    with pytest.raises(PairRefusal, match="cloud"):
        require_age(t, t + timedelta(seconds=10, microseconds=1), 10, "cloud")
    with pytest.raises(PairRefusal, match="local"):
        require_age(t, t + timedelta(seconds=6), 5, "local")
    with pytest.raises(PairRefusal):
        require_age(t, t - timedelta(microseconds=1), 10, "future")


def test_each_arm_consumes_at_most_one_attempt_and_preserves_its_slot():
    budget = RequestBudget()
    budget.claim("LOCAL")
    with pytest.raises(PairRefusal, match="REQUEST_BUDGET"):
        budget.claim("LOCAL")
    budget.claim("FULL_REMAINING")
    with pytest.raises(PairRefusal, match="REQUEST_BUDGET"):
        budget.claim("FULL_REMAINING")
    with pytest.raises(PairRefusal, match="REQUEST_BUDGET"):
        budget.claim("OTHER")
