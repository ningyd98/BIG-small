"""Run the visual failure exit with a real MuJoCo backend and a software upstream refusal."""

import argparse
import fcntl
import json
import os
import sys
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

    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig
    from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
    from cloud_edge_robot_arm.vision import execution
    from cloud_edge_robot_arm.vision.owner_registration import freeze_original_visual_plan
    from tests import test_visual_raw_recorder_v3 as fixtures

    output.mkdir(mode=0o700)
    backend = MuJoCoPhysicsBackend()
    config = SimulatorConfig(
        seed=2026120508,
        render_rgb=True,
        render_depth=True,
        domain_randomization=False,
    )
    try:
        backend.initialize(config)
        backend.reset(PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=config.seed))
        with patch.object(fixtures, "software_backend", return_value=backend):
            recorder, _, capture, executor, identity, original = fixtures.recorder_fixture(output)
        policy = SimpleNamespace(raw_recorder=recorder, output_dir=output)
        run = SimpleNamespace(
            policy=policy, supervision=None, wait_clock=None, records=[], calls=0, count=0, actions=0,
        )

        def refuse():
            raise execution._EpisodeStopped("OFFLINE_TEST_INJECTED_UPSTREAM_REFUSAL")

        run.run_online = refuse
        with capture, recorder:
            backend.reset(PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=config.seed))
            owner = replace(original.identity, episode_id=backend._episode_id)
            original = freeze_original_visual_plan(**{**original.freeze_inputs(), "identity": owner})
            identity = replace(identity, episode_id=backend._episode_id, owner_identity=owner)
            recorder.bind_source(identity, original)
            with recorder.purpose("SETTLE"):
                backend.step(steps=120)
            observation = recorder.capture()
            renderer = egl.current_fingerprint()
            with patch.object(execution, "_VisualEpisode", return_value=run):
                outcome = execution.run_visual_episode(
                    SimpleNamespace(cost_ledger=None), executor._robot, capture, policy,
                )
            assert outcome.executed_actions == 0 and backend.total_physics_steps == 120
            assert backend.estop_engaged
            assert [row["type"] for row in backend.command_records] == [
                "hold_current_joints", "emergency_stop",
            ]
            report = recorder.flush()
            (output / "diagnostic.json").write_text(
                json.dumps(
                    {
                        "scope": "REAL_MUJOCO_STOP_WITH_SOFTWARE_UPSTREAM_REFUSAL",
                        "scenario": "S01_NORMAL_STATIC",
                        "seed": config.seed,
                        "renderer": renderer["renderer"],
                        "camera_sha256": observation.checksum_sha256,
                        "actual_backend_steps": backend.total_physics_steps,
                        "actual_estop": backend.estop_engaged,
                        "outcome": asdict(outcome),
                        "raw_report": report,
                    },
                    sort_keys=True,
                    indent=2,
                ) + "\n"
            )
    finally:
        backend.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    def deny_network(event, _args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            raise RuntimeError("offline diagnosis does not permit network calls")

    sys.addaudithook(deny_network)
    with ExitStack() as locks:
        for name in RENDERER_LOCKS:
            lock = locks.enter_context((args.workspace / name).open("rb"))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args.output, select_renderer(args.workspace))
