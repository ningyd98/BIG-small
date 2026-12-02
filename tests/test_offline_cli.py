"""Regression checks for the installed package's offline demo entry point."""

import json
import subprocess
import sys

import pytest

from cloud_edge_robot_arm.cli import main


def test_demo_reports_software_contract_and_lifecycle(capsys):
    assert main(["demo"]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    result = json.loads(output.out)
    assert result["scope"] == "offline_software_demo"
    assert result["task_id"] == "bigsmall-offline-demo"
    assert result["steps"] == 10
    assert result["contract_round_trip"] is True
    assert result["states"] == ["CREATED", "VALIDATING", "READY", "EXECUTING", "COMPLETED"]
    assert result["invalid_transition"] == "INVALID_STATE_TRANSITION"
    assert result["replay_sequences"] == {"0": [1, 2], "1": [2], "2": []}


@pytest.mark.parametrize("arguments", [[], ["unknown"], ["demo", "--unknown"]])
def test_rejects_missing_or_unknown_command_arguments(arguments, capsys):
    with pytest.raises(SystemExit) as error:
        main(arguments)
    assert error.value.code == 2
    output = capsys.readouterr()
    assert not output.out and "usage:" in output.err


@pytest.mark.parametrize("arguments", [["--help"], ["demo", "--help"]])
def test_help_documents_demo(arguments, capsys):
    with pytest.raises(SystemExit) as exit_signal:
        main(arguments)
    assert exit_signal.value.code == 0
    assert "demo" in capsys.readouterr().out


def test_python_module_uses_same_entry(capsys):
    assert main(["demo"]) == 0
    expected = json.loads(capsys.readouterr().out)
    child = subprocess.run(
        [sys.executable, "-B", "-m", "cloud_edge_robot_arm", "demo"],
        capture_output=True,
        check=True,
        text=True,
    )
    assert child.stderr == "" and json.loads(child.stdout) == expected
