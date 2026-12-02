"""Cold-read the source-load runs, original admissions, and syscall receipts."""

import argparse
import ast
import io
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
sys.path.insert(0, str(HERE))
from sealed_python import REQUIRED_SEALS, sha  # noqa: E402

CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
RUN = CACHE / "b0-sealed-import-runtime-03"
RESUME = CACHE / "b0-sealed-import-resume-01"
SOURCE_PREFIXES = ("src/cloud_edge_robot_arm/", "scripts/")
OPEN_PATH = re.compile(rb'\bopen(?:at2?)?\((?:AT_FDCWD, )?("(?:\\.|[^"\\])*")')


def read(path):
    return json.loads(path.read_bytes())


def trace_sources(path, root):
    decoded = Counter()
    for line in path.read_bytes().splitlines():
        match = OPEN_PATH.search(line)
        if match is None:
            continue
        raw = ast.literal_eval("b" + match[1].decode("ascii"))
        target = Path(raw.decode("utf-8", errors="surrogateescape"))
        if target.is_relative_to(root):
            target = target.relative_to(root)
        name = target.as_posix()
        if name.startswith(SOURCE_PREFIXES) and target.suffix == ".py":
            decoded[name] += 1
    return decoded


def module_map(receipt, manifest, sealed):
    verified = {}
    for row in receipt["modules"].values():
        name, digest = row["member"], row["source_sha256"]
        assert manifest[name] == digest and name not in verified
        if sealed:
            assert row["origin"].endswith("/" + name) and row["origin"].startswith("sealed://")
        verified[name] = digest
    return verified


def verified_runs():
    plan = read(HERE / "plan.json")
    manifest = plan["candidate_python_file_sha256"]
    archive = (RUN / "archive-a.zip").read_bytes()
    assert archive == (RUN / "archive-b.zip").read_bytes()
    archive_digest = sha(archive)
    with zipfile.ZipFile(io.BytesIO(archive)) as bits:
        assert bits.namelist() == sorted(manifest)
        for entry in bits.infolist():
            assert entry.compress_type == zipfile.ZIP_STORED
            assert sha(bits.read(entry.filename)) == manifest[entry.filename]
    assert len(manifest) == 570

    supervisor = read(RESUME / "summary.json")
    assert supervisor["archive_sha256"] == archive_digest
    assert len(supervisor["stage_exit"]) == 12 and set(supervisor["stage_exit"].values()) == {0}
    assert supervisor["original_normal_and_logical_baseline_reused"]
    starts = set()
    for path in sorted(RESUME.glob("*.json")):
        if path.name == "summary.json":
            continue
        row = read(path)
        assert row["status"]["exit"] == 0
        starts.add(row["status"]["pid"])
        for filename, digest in row["files"].items():
            assert sha((RUN / filename).read_bytes()) == digest
    assert len(starts) == 12

    rows = {
        name: read(RUN / f"{name}.json")
        for name in (
            "plain-a",
            "plain-b",
            "logical-a",
            "logical-b",
            "logical-native",
            "mutated-plain",
            "mutated-sealed",
        )
    }
    for left, right in (("plain-a", "plain-b"), ("logical-a", "logical-b")):
        assert rows[left]["stable"] == rows[right]["stable"], (left, right)
    plain, sealed, native = (rows[x]["stable"] for x in ("plain-a", "logical-a", "logical-native"))
    for field in ("role_bundle_sha256", "compiled_xml_sha256", "scenario_sha256"):
        assert plain[field] == sealed[field] == native[field]
    plain_files = module_map(plain, manifest, sealed=False)
    sealed_files = module_map(sealed, manifest, sealed=True)
    native_files = module_map(native, manifest, sealed=True)
    assert plain_files == sealed_files and not (sealed_files.keys() - native_files.keys())
    assert sealed["loader_audited"] and native["loader_audited"]
    assert native["native_readonly"] == {
        "historical_inputs_checked": 182,
        "native_task_started": False,
        "worker_sources": 53,
    }
    for row in rows.values():
        stable = row["stable"]
        assert (
            stable["cloud_requests"]
            == stable["physical_steps"]
            == stable["commands"]
            == stable["jobs"]
            == 0
        )
        assert stable["role_validator"] and stable["worker_source_count"] == 53
        if stable["loader_audited"]:
            assert stable["archive_seals"] == REQUIRED_SEALS

    modified_plain, modified_sealed = (
        rows[x]["stable"] for x in ("mutated-plain", "mutated-sealed")
    )
    rejection = "current source bytes differ from registered source"
    assert (
        modified_plain["worker_guard_refusal"]
        == modified_sealed["worker_guard_refusal"]
        == rejection
    )
    assert (
        modified_plain["pilot_disk_replacement_visible"]
        and not modified_sealed["pilot_disk_replacement_visible"]
    )
    assert module_map(modified_sealed, manifest, sealed=True) == sealed_files
    replacement = read(RUN / "replacement.json")
    pilot_path = "src/cloud_edge_robot_arm/research/pilot_worker.py"
    assert (
        modified_plain["modules"]["cloud_edge_robot_arm.research.pilot_worker"]["source_sha256"]
        == replacement["new"]
    )
    assert (
        replacement["old"] == native_files[pilot_path] and replacement["old"] != replacement["new"]
    )

    honest = read(RUN / "honest-verifier-diagnostic.json")
    assert not honest["available"] and honest["scope"] == "NOMINAL_PROBE_ONLY"
    trace = RUN / "logical-native.open.trace"
    disk_sources = trace_sources(trace, Path(plan["candidate"]))
    assert len(disk_sources) >= 53
    external_scripts = sorted(
        Path(path).relative_to(ROOT).as_posix()
        for path in native["external_python_files"]
        if path.startswith(str(ROOT / "artifacts/research") + "/") and path.endswith(".py")
    )
    assert external_scripts
    runtime_controls = read(RUN / "control-runtime.json")
    assert all(
        runtime_controls[name]
        for name in (
            "late_and_reload_sealed",
            "third_party_shadow_ignored",
            "package_resource_requires_explicit_support",
        )
    )
    return {
        "project_source_files_in_archive": len(manifest),
        "archive_bytes": len(archive),
        "archive_sha256": archive_digest,
        "archive_seals": REQUIRED_SEALS,
        "core_module_count": len(sealed_files),
        "native_preflight_module_count": len(native_files),
        "native_preflight": native["native_readonly"],
        "native_preflight_external_research_scripts": external_scripts,
        "native_project_disk_source_read_attempts": sum(disk_sources.values()),
        "native_project_disk_source_paths": len(disk_sources),
        "native_syscall_trace_sha256": sha(trace.read_bytes()),
        "ordinary_role_sources": sealed["roots"]["ambient_role_sizes"],
        "plain_and_sealed_outputs_match": True,
        "compiled_xml_sha256": sealed["compiled_xml_sha256"],
        "scenario_sha256": sealed["scenario_sha256"],
        "native_seed_reused_for_offline_inputs": sealed["scene_seed_for_offline_inputs"],
        "ordinary_source_guard_rejects_mutation": True,
        "replacement": {key: replacement[key] for key in ("old", "new")},
        "honest_virtual_path": honest,
        "control_runtime": runtime_controls,
        "control_fail_closed": {
            label: read(RUN / f"control-{label}.json")
            for label in (
                "preloaded",
                "bad-source",
                "descriptor",
                "wrong-generation",
                "missing-member",
            )
        },
        "resumed_independent_processes": len(starts),
        "formal_b0_added": 0,
        "physical_steps": 0,
        "cloud_requests": 0,
        "core_timings": {
            name: {
                key: value for key, value in rows[name]["timing"].items() if key != "module_wall_ns"
            }
            for name in ("plain-a", "plain-b", "logical-a", "logical-b")
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()
    result = verified_runs()
    with arguments.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
