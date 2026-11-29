"""Offline-only verification of the inherited, unconsumed B0 slot."""
import ast
import hashlib
import json
import os
import subprocess
from pathlib import Path

import probe_scope as scope


def read(path):
    return json.loads(path.read_bytes())


def outside_audit(raw, names):
    nodes = ast.parse(raw).body
    selected = [i for i, node in enumerate(nodes) if getattr(node, "name", None) in names]
    assert len(selected) == len(names) and selected == list(range(selected[0], selected[-1] + 1))
    assert [nodes[i].name for i in selected] == names
    lines = raw.splitlines(keepends=True)
    return lines[:nodes[selected[0]].lineno - 1], lines[nodes[selected[-1]].end_lineno:]


def main():
    assert os.environ["OUTER_NAMESPACE"] != os.readlink("/proc/self/ns/net")
    assert {line.partition(":")[0].strip() for line in Path("/proc/net/dev").read_text().splitlines()[2:]} == {"lo"}
    plan, root = scope.PLAN, scope.ROOT
    revision = plan["reader_rebinding"]
    parent_file = root / revision["previous_plan"]
    parent = read(parent_file)
    assert scope.sha(parent_file) == revision["previous_plan_sha256"]
    for name, digest in revision["evidence_sha256"].items():
        assert scope.sha(root / name) == digest, name
    assert scope.PLAN_PATH.resolve() == Path(__file__).with_name("plan.json").resolve()
    reader = revision["allowed_file"]
    expected = parent | {key: plan[key] for key in ("registration_steps","reader_rebinding","execution_base")}
    expected["source_sha256"] = parent["source_sha256"] | {reader:revision["current_reader_sha256"]}
    assert expected == plan and scope.MAX_SENDS == 4
    assert sum(scope.sha(root / name) != digest for name,digest in parent["source_sha256"].items()) == 1
    for name, digest in revision["unchanged_entry_sha256"].items():
        assert scope.sha(parent_file.with_name(name)) == scope.sha(scope.HERE / name) == digest
    old = subprocess.check_output(["git","show",parent["execution_base"]+":"+reader],cwd=root)
    new = (root / reader).read_bytes()
    assert hashlib.sha256(old).hexdigest() == revision["previous_reader_sha256"]
    assert hashlib.sha256(new).hexdigest() == revision["current_reader_sha256"]
    assert outside_audit(old, ["_audit_ced_case"]) == outside_audit(new,revision["allowed_functions"])
    output = root / plan["current_nominal_real_output"]
    assert not os.path.lexists(output)
    history, report = scope.preflight_inputs()
    config = report["request_settings"]
    assert config == report["final_request_settings"] and config["model"] == plan["authorized_model_if_later_approved"]
    assert len(report["attempts"]) == 4
    active = read(root / plan["current_preflight_public"])
    for group in active["active_role_fingerprints"].values():
        for path, expected_digest in group.items():
            assert scope.sha(root / path) == expected_digest, path
    dry = root / "cache/research/raw/20261126-b0-role-preflight/current-wire-01/selection"
    results = read(dry / "results.json")
    assert scope.sha(dry / "assignments.json") == plan["dry_selection_sha256"]
    assert len(results) == 480 and all(x["status"] == "NOT_EXECUTED" and x["cloud_requests"] == 0 for x in results)
    assert not os.path.lexists(output) and not list(output.parent.glob("current-source-*"))
    return dict(plan_sha256=scope.sha(scope.PLAN_PATH), active_reader_sha256=scope.sha(root / reader),
                parent_mismatches=[reader], input_pins=len(plan["source_sha256"]),
                historical_files=len(read(root / plan["historical_manifest"])["files"]),
                historical_report_sha256=scope.sha(history / "role-probe-report.json"),
                current_role_files={role:len(group) for role,group in active["active_role_fingerprints"].items()},
                assignments_sha256=scope.sha(dry / "assignments.json"), not_executed=len(results),
                paid_startup=False, reservations=0, current_cloud_requests=0, exposures=0)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, indent=2))
