"""Verify conservative identity and terminal-status reconstruction for interrupted pytest shards."""

from audit_shard import audit, console_events

FIRST = "tests/test_example.py::TestCase::test_row[alpha::beta]"
SECOND = "tests/test_example.py::test_followup"


def test_timeout_without_terminal_stays_unknown(tmp_path):
    (tmp_path / "pytest.txt").write_text(f"{FIRST} Timeout (0:02:00)!\nThread (active)\n")
    observed = audit(tmp_path, [FIRST], None)
    assert observed["junit_sha256"] is None
    assert observed["outcomes"][FIRST]["status"] == "UNKNOWN"


def test_detached_status_never_crosses_a_new_node_header():
    text = (
        f"{FIRST} Timeout (0:02:00)!\n"
        "Thread (active)\n"
        f"{SECOND} PASSED [100%]\n"
        "PASSED [ 50%]\n"
    )
    assert console_events(text, [FIRST, SECOND]) == {SECOND: [("PASSED", 3)]}


def test_detached_status_and_junit_parameter_identity_must_agree(tmp_path):
    (tmp_path / "pytest.txt").write_text(
        f"{FIRST} Timeout (0:02:00)!\nThread (active)\nPASSED [100%]\n"
    )
    (tmp_path / "junit.xml").write_text(
        '<testsuites><testsuite tests="1"><testcase classname="tests.test_example.TestCase" '
        'name="test_row[alpha::beta]"><failure /></testcase></testsuite></testsuites>'
    )
    evidence = audit(tmp_path, [FIRST], 1)["outcomes"][FIRST]
    assert evidence["status"] == "REQUIRES_REVIEW"
    assert evidence["stdout"] == [("PASSED", 3)] and evidence["junit"] == ["FAILED"]


def test_suite_exit_zero_is_not_a_per_node_pass(tmp_path):
    (tmp_path / "pytest.txt").write_text(f"{SECOND} PASSED [100%]\n")
    (tmp_path / "junit.xml").write_text(
        '<testsuites><testsuite tests="1"><testcase classname="tests.test_example" '
        'name="test_followup"/></testsuite></testsuites>'
    )
    result = audit(tmp_path, [FIRST, SECOND], 0)["outcomes"]
    assert result[FIRST]["status"] == "UNKNOWN"
    assert result[SECOND]["status"] == "PASSED"
