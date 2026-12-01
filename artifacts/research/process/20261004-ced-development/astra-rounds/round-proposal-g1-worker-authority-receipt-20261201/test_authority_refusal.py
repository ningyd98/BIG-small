"""The verifier reports only the exact production authority failure."""

import sys
from pathlib import Path

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "round-proposal-g1-worker-brake-activation-20261201"),
)
from verify_worker import refuse  # noqa: E402

EXPECTED = "no registered development training release authority"


def throw(error):
    raise error


def test_expected_runtime_error_is_reported():
    assert refuse(lambda: throw(ValueError(EXPECTED)), EXPECTED) == EXPECTED


@pytest.mark.parametrize(
    "error", [ValueError(EXPECTED + " suffix"), ValueError("prepare-only"), OSError(EXPECTED)]
)
def test_other_failures_cannot_be_counted_as_expected(error):
    with pytest.raises(type(error)) as raised:
        refuse(lambda: throw(error), EXPECTED)
    assert raised.value is error


def test_unexpected_acceptance_fails():
    with pytest.raises(ValueError, match="accepted a prepare-only request"):
        refuse(lambda: None, EXPECTED)
