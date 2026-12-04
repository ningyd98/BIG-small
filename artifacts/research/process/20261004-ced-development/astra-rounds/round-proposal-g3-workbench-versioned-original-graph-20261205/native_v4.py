"""Run the visual failure exit with a real MuJoCo backend and a software upstream refusal."""

import argparse
import fcntl
import json
import os
import sys
from hashlib import sha256
from contextlib import ExitStack
from dataclasses import asdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

RESEARCH = Path("artifacts/research/process/20261004-ced-development")
RENDERER_LOCKS = (
    Path("cache/worktrees/harness-candidate-v10-phase2-20261121")
    / "experiments/results/g1-visibility-pose-repair-20261124/egl.lock",
    RESEARCH / "astra-repair-execution/R07/producer/renderer.lock",
)


def select_renderer(workspace):
    source = RESEARCH / "astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py"
    spec = spec_from_file_location("verified_egl_probe", workspace / source)
    egl = module_from_spec(spec)
    spec.loader.exec_module(egl)
    (device,) = [row for row in egl.devices()[0] if row["software"]]
    os.environ["MUJOCO_GL"] = "egl"
    os.environ["MUJOCO_EGL_DEVICE_ID"] = str(device["ordinal"])
    egl.selected_software()
    return egl


def run(output, egl):
    from dataclasses import replace

    from cloud_edge_robot_arm.research.raw_episode_v4 import (
        RawV4Registration,
        V4_SOURCE_PATHS,
        verify_raw_episode_v4,
    )
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig
    from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
    from cloud_edge_robot_arm.vision import execution
    from cloud_edge_robot_arm.vision.raw_recorder_v3 import (
        RECORDER_SOURCE_PATHS,
        _digest,
        _plain,
    )
    from cloud_edge_robot_arm.vision.owner_registration import freeze_original_visual_plan
    from tests import test_visual_raw_recorder_v3 as fixtures

    output.mkdir(mode=0o700)
    backend = MuJoCoPhysicsBackend(witness_original_source=True)
    config = SimulatorConfig(
        seed=2026120524,
        render_rgb=True,
        render_depth=True,
        domain_randomization=False,
    )
    scenario = PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=config.seed)
    registered = {
        "config": _plain(config),
        "scenario": _plain(scenario),
        "asset_hash": sha256(Path(config.model_path).read_bytes()).hexdigest(),
    }
    pins = {
        name: sha256(Path(name).read_bytes()).hexdigest()
        for name in RECORDER_SOURCE_PATHS | V4_SOURCE_PATHS
    }
    registration = RawV4Registration(
        _digest(pins),
        "g3-stop-2026120524",
        "g3-stop-frozen-s01",
        "SOFTWARE_ONLY",
        _digest(registered["scenario"]),
        registered["asset_hash"],
        _digest(registered["config"]),
        pins,
    )
    with (output / "graph-registration.json").open("x") as receipt:
        json.dump(registration.to_payload(), receipt, sort_keys=True)
    try:
        backend.initialize(config)
        backend.reset(scenario)
        with patch.object(fixtures, "software_backend", return_value=backend):
            recorder, _, capture, executor, identity, original = fixtures.recorder_fixture(
                output,
                raw_v4_registration=registration,
            )
        policy = SimpleNamespace(raw_recorder=recorder, output_dir=output)
        run = SimpleNamespace(
            policy=policy, supervision=None, wait_clock=None, records=[], calls=0, count=0, actions=0,
        )

        def refuse():
            raise execution._EpisodeStopped("OFFLINE_TEST_INJECTED_UPSTREAM_REFUSAL")

        run.run_online = refuse
        with capture, recorder:
            backend.reset(scenario)
            owner = replace(original.identity, episode_id=backend._episode_id)
            original = freeze_original_visual_plan(**{**original.freeze_inputs(), "identity": owner})
            metadata = recorder._reset_metadata
            assert metadata is not None
            assignment = {"scenario": metadata["scenario"], "allocation": "g3-stop-2026120524"}
            identity = replace(
                identity,
                attempt_id="g3-stop-2026120524",
                assignment_id="g3-stop-frozen-s01",
                assignment_hash=_digest(assignment),
                episode_id=backend._episode_id,
                owner_identity=owner,
                scene_hash=_digest(metadata["scenario"]),
                asset_hash=metadata["asset_hash"],
                config_hash=_digest(metadata["config"]),
                clock_domain_id=recorder._clock_domain_id,
            )
            recorder.bind_source(identity, original)
            with recorder.purpose("SETTLE"):
                backend.step(steps=120)
            observation = recorder.capture()
            renderer = egl.current_fingerprint()
            stop_reads = []
            foreground = execution._safe_stop_with_evidence
            read = backend.current_physics_observation

            def counted_read():
                stop_reads.append(backend.total_physics_steps)
                return read()

            def counted_stop(*args):
                with patch.object(backend, "current_physics_observation", counted_read):
                    return foreground(*args)

            with (
                patch.object(execution, "_VisualEpisode", return_value=run),
                patch.object(execution, "_safe_stop_with_evidence", counted_stop),
            ):
                outcome = execution.run_visual_episode(
                    SimpleNamespace(cost_ledger=None), executor._robot, capture, policy,
                )
            assert outcome.executed_actions == 0 and backend.total_physics_steps == 120
            assert backend.estop_engaged
            assert [row["type"] for row in backend.command_records] == [
                "hold_current_joints", "emergency_stop",
            ]
            report = recorder.flush()
            assert recorder.raw_v4_publication_error is None, recorder.raw_v4_publication_error
            assert dict(recorder.source_hashes) == pins
            assert stop_reads == [120, 120]
            graph = verify_raw_episode_v4(
                recorder.directory,
                expected_registration=registration,
                source_root=recorder.source_root,
            )
            assert graph["status"] == "COMPLETE", graph
            assert graph["terminal_variant"] == "SAFE_STOP_LATCH"
            (output / "diagnostic.json").write_text(
                json.dumps(
                    {
                        "scope": "REAL_MUJOCO_RAW_GRAPH_WITH_SOFTWARE_UPSTREAM_REFUSAL",
                        "scenario": "S01_NORMAL_STATIC",
                        "seed": config.seed,
                        "renderer": renderer["renderer"],
                        "camera_sha256": observation.checksum_sha256,
                        "actual_backend_steps": backend.total_physics_steps,
                        "actual_estop": backend.estop_engaged,
                        "outcome": asdict(outcome),
                        "raw_report": report,
                        "graph_v4": graph,
                        "existing_stop_physics_observation_steps": stop_reads,
                    },
                    sort_keys=True,
                    indent=2,
                ) + "\n"
            )
    finally:
        backend.shutdown()
        witness = backend._original_source_witness
        assert witness is not None
        with (output / "owner-exit.json").open("x") as receipt:
            json.dump(
                {"lifecycle_entries": witness.phase,
                 "attempted_faults": witness.attempted_faults,
                 "provenance_violations": witness.provenance_violations},
                receipt, sort_keys=True,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    def deny_network(event, _args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            raise RuntimeError("offline diagnosis does not permit network calls")

    sys.addaudithook(deny_network)
    from ctypes import CDLL, c_uint32, c_int, c_char_p, c_void_p
    import errno
    import socket

    policy = CDLL("libseccomp.so.2", use_errno=True)
    policy.seccomp_init.argtypes = [c_uint32]
    policy.seccomp_init.restype = c_void_p
    policy.seccomp_syscall_resolve_name.argtypes = [c_char_p]
    policy.seccomp_syscall_resolve_name.restype = c_int
    policy.seccomp_rule_add.argtypes = [c_void_p, c_uint32, c_int, c_uint32]
    policy.seccomp_load.argtypes = [c_void_p]
    policy.seccomp_release.argtypes = [c_void_p]
    filters = policy.seccomp_init(0x7FFF0000)  # SCMP_ACT_ALLOW
    assert filters
    try:
        for syscall in (b"socket", b"connect", b"sendto", b"sendmsg", b"sendmmsg", b"io_uring_setup"):
            number = policy.seccomp_syscall_resolve_name(syscall)
            assert number >= 0
            assert policy.seccomp_rule_add(filters, 0x00050000 | errno.EPERM, number, 0) == 0
        assert policy.seccomp_load(filters) == 0
    finally:
        policy.seccomp_release(filters)
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM):
            raise RuntimeError("network syscall was not denied")
    except PermissionError as error:
        assert error.errno == errno.EPERM
    with ExitStack() as locks:
        for name in RENDERER_LOCKS:
            lock = locks.enter_context((args.workspace / name).open("rb"))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args.output, select_renderer(args.workspace))
