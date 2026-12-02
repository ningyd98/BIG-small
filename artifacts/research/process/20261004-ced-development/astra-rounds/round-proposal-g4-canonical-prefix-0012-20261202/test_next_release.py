"""Check that the third frozen release can enter only its approved range."""

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
BATCH = HERE.parent / "round-proposal-g4-canonical-batch-0008-20261202"
sys.path.insert(0, str(BATCH))

from batch_permit import (  # noqa: E402
    AUTHORITY,
    BATCH_PLAN,
    BATCH_SHA256,
    admissible_output,
    admitted_row,
    load_permit,
    sha,
)
from run_batch import CACHE  # noqa: E402

PLAN = HERE / "plan.json"
DIGEST = "ada637c7e2f60ec628e4bf7d0826d1dfccfdc2b7dbc277e6b4a778f194972994"
PREVIOUS = HERE.parent / "round-proposal-g4-canonical-prefix-0011-20261202" / "plan.json"
PREVIOUS_SHA = "c987ea055f1a95cea4b0ba24e5203e6c3950f76c63295b6199c39c71aacc631a"


def test_all_three_bound_releases_and_prefix():
    for path, digest, start, output in (
        (BATCH_PLAN, BATCH_SHA256, "0008", "g4-canonical-offline-batch-0008-01"),
        (PREVIOUS, PREVIOUS_SHA, "0011", "g4-canonical-prefix-0011-01"),
        (PLAN, DIGEST, "0012", "g4-canonical-prefix-0012-01"),
    ):
        review = load_permit(path, digest, AUTHORITY)
        assert review["first_batch"][0]["id"] == f"recovery-{start}"
        assert admissible_output(path) == CACHE / output
    review = load_permit(PLAN, DIGEST, AUTHORITY)
    assert len(review["initial_status"]) == 11
    assert review["initial_status"]["recovery-0011"] == "FAILED"
    assert [row["id"] for row in review["first_batch"]] == [
        f"recovery-{i:04d}" for i in range(12, 16)
    ]


@pytest.mark.parametrize("name,ordinal", [("0011", 10), ("0013", 11), ("0016", 15)])
def test_only_permitted_path_and_ordinal(name, ordinal):
    review = load_permit(PLAN, DIGEST, AUTHORITY)
    output = admissible_output(PLAN)
    assert admitted_row(review, output, output / "recovery-0012", 11)["attempt"] == 1
    with pytest.raises(ValueError, match="admitted"):
        admitted_row(review, output, output / f"recovery-{name}", ordinal)
    with pytest.raises(ValueError, match="admitted"):
        admitted_row(review, output, admissible_output(PREVIOUS) / "recovery-0012", 11)


def test_self_approval_and_cross_release_digest_refused(tmp_path):
    copied = tmp_path / "plan.json"
    copied.write_bytes(PLAN.read_bytes())
    linked = tmp_path / "alias.json"
    linked.symlink_to(PLAN)
    for path, digest, authority in (
        (copied, sha(copied), AUTHORITY),
        (linked, DIGEST, AUTHORITY),
        (PLAN, PREVIOUS_SHA, AUTHORITY),
        (PREVIOUS, DIGEST, AUTHORITY),
        (PLAN, DIGEST, "wrong-h5"),
    ):
        with pytest.raises(ValueError):
            load_permit(path, digest, authority)
