"""Refresh the real nominal Sol role on the current source without dispatching actions."""

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import UTC, datetime
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch

from scripts import probe_rgbd_roles as probe

from cloud_edge_robot_arm.model_control.secret_store import create_secret_store
from cloud_edge_robot_arm.model_control.service import ModelControlService
from cloud_edge_robot_arm.model_control.sqlite_repository import SQLiteModelProfileRepository
from cloud_edge_robot_arm.vision.role_models import cloud_request_settings, resolve_cloud_role

HERE = Path(__file__).resolve().parent
CACHE = Path("cache/research/proposal-all-tests-sol62-20261130")
OLD = CACHE / "live-sol62-role-01/role-probe-report.json"
OUTPUT = CACHE / "live-sol62-role-postfix-01"
CONFIG = Path("configs/research/ced_roles.yaml")
MAX_REQUESTS = 4
WINDOW_S = 120
GENERATION = {"reasoning_effort": "low", "max_completion_tokens": 4096}
GUARD = (
    HERE.parent
    / "round-proposal-b0-single-native-admission-20261202/sol-request-budget-candidate.py"
)


def load_local(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


transport = load_local("nominal_base_transport", GUARD)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


class NominalBudget(transport.SolRequestBudget):
    """Four sequential POST permits with the already checked transport boundary."""

    def __init__(self, deadline, **kwargs):
        super().__init__(GENERATION, **kwargs)
        self.deadline = deadline

    def _reserve(self, planner, path, body):
        if (
            planner.provider != "openai_compatible"
            or planner.model_name != transport.MODEL
            or planner.base_url != transport.BASE_URL
            or planner.allow_paid is not True
            or path != transport.PATH
            or body.get("model") != transport.MODEL
            or any(body.get(key) != value for key, value in self._generation.items())
        ):
            self._reject("REQUEST_PROFILE_NOT_ADMITTED")
        raw = json.dumps(body).encode()
        with self._lock:
            if time.monotonic() >= self.deadline:
                failure = "NOMINAL_SENDING_WINDOW_EXPIRED"
            elif self._active:
                failure = "REQUEST_ALREADY_IN_FLIGHT"
            elif len(self._created) >= MAX_REQUESTS:
                failure = "REQUEST_BUDGET_EXHAUSTED"
            else:
                permit = transport.RequestPermit(
                    len(self._created) + 1,
                    hashlib.sha256(raw).hexdigest(),
                )
                self._created.append(permit)
                self._active = True
                self._max_in_flight = 1
                return permit
        self._reject(failure)

    def _checked_request(
        self,
        original,
        connection,
        method,
        url,
        body=None,
        headers=None,
        *,
        encode_chunked=False,
    ):
        if time.monotonic() >= self.deadline:
            self._reject("NOMINAL_SENDING_WINDOW_EXPIRED")
        return super()._checked_request(
            original,
            connection,
            method,
            url,
            body,
            headers,
            encode_chunked=encode_chunked,
        )

    def _checked_send(self, original, connection, data):
        if time.monotonic() >= self.deadline:
            self._reject("NOMINAL_SENDING_WINDOW_EXPIRED")
        return super()._checked_send(original, connection, data)


def preflight():
    plan = read(HERE / "plan.json")
    for path, expected in plan["inputs_sha256"].items():
        assert digest(Path(path)) == expected, path
    settings, old = probe.read_role_config(CONFIG), read(OLD)
    assert settings["probe"]["warm_runs"] + 1 == MAX_REQUESTS
    assert (
        settings["probe"]["seed"] == 0 and settings["probe"]["scenario_id"] == "S01_NORMAL_STATIC"
    )
    assert old["request_settings"]["generation_parameters"] == GENERATION
    assert old["request_settings"]["timeout_s"] == 30.0
    assert probe.source_fingerprints() == old["bundle"]["cloud_snapshot"]["source_hashes"]
    assert (
        probe._hash_sources(settings["edge"]["source_paths"])
        == old["edge_snapshot"]["source_hashes"]
    )
    assert shutil.disk_usage(CACHE).free >= 2 * 1024**3
    assert (
        CACHE / "f20-runtime-mode-development-01/green-phase12-full/exit"
    ).read_text().strip() == "0"
    database = Path("data/model_control.db").resolve(strict=True)
    repository = SQLiteModelProfileRepository(database)
    service = ModelControlService(repository=repository, secret_store=create_secret_store(database))
    profile_id = repository.get_active_profile_id()
    assert profile_id
    profile = service.get_profile(profile_id)
    assert profile.enabled and profile.secret_present and profile.model_name == transport.MODEL
    cloud = settings["cloud"]
    planner, _ = resolve_cloud_role(
        service,
        profile_id,
        source_hashes=probe.source_fingerprints(),
        allow_paid=True,
        image_size=tuple(cloud["image_size"]),
        coordinate_system=cloud["coordinate_system"],
        grasp_profile=cloud["grasp_profile"],
        available_model_ids=cloud["available_model_ids"],
        expected_model_family=cloud["model_family"],
    )
    assert cloud_request_settings(planner) == old["request_settings"]
    previous = [
        {
            "serialized_sent_bytes": row["serialized_sent_bytes"],
            "serialized_received_bytes": row["serialized_received_bytes"],
            "usage": read(OLD.parent / f"attempt-{index:02d}/response.raw").get("usage"),
        }
        for index, row in enumerate(old["attempts"])
    ]
    return (
        plan,
        service,
        profile_id,
        {
            "historical_source_pins_verified": len(plan["inputs_sha256"]),
            "model": transport.MODEL,
            "profile_config_version": profile.config_version,
            "secret_present": True,
            "historical_usage_and_bytes": previous,
            "preflight_cloud_requests": 0,
            "monetary_cost": None,
        },
    )


def run():
    preflight_started = time.monotonic()
    plan, service, profile_id, ready = preflight()
    assert os.environ.get("MUJOCO_GL") == "egl"
    assert os.environ.get("LIBGL_ALWAYS_SOFTWARE") == "1"
    budget_check = read(CACHE / "live-sol62-role-postfix-budget-offline-01/verification.json")
    assert budget_check["all_passed"] and budget_check["actual_cloud_requests"] == 0
    assert budget_check["transport_sha256"] == digest(Path(__file__))
    from cloud_edge_robot_arm.vision import capture

    os.umask(0o077)
    OUTPUT.mkdir(mode=0o700)
    sidecar = OUTPUT / "supervisor"
    sidecar.mkdir(mode=0o700)
    write(
        sidecar / "started.json",
        ready
        | {
            "utc": datetime.now(UTC).isoformat(),
            "real_post_limit": MAX_REQUESTS,
            "total_sending_window_s": WINDOW_S,
            "launcher_sha256": digest(Path(__file__)),
        },
    )
    evidence, observed_episodes = [], set()
    base = capture.MuJoCoCaptureSession

    class ObservedCapture(base):
        def capture_with_instances(self):
            actual = super().capture_with_instances()
            backend = self._backend
            if backend.command_records or backend.total_physics_steps != 0:
                raise RuntimeError("nominal probe must remain at the reset boundary")
            assert actual.observation.scene_id == "S01_NORMAL_STATIC"
            observed_episodes.add(actual.observation.episode_id)
            assert len(observed_episodes) == 1 and None not in observed_episodes
            row = {
                "capture": len(evidence),
                "physics_steps": backend.total_physics_steps,
                "commands": 0,
                "frame_sha256": actual.observation.checksum_sha256,
                "physics_state_sha256": actual.physics_state_hash,
            }
            with (sidecar / "capture.jsonl").open("a") as stream:
                stream.write(json.dumps(row, sort_keys=True) + "\n")
            evidence.append(row)
            return actual

    def checkpoint(row):
        row["utc"] = datetime.now(UTC).isoformat()
        with (sidecar / "transport.jsonl").open("a") as stream:
            stream.write(json.dumps(row, sort_keys=True) + "\n")

    guard = NominalBudget(preflight_started + WINDOW_S, record_event=checkpoint)
    try:
        with guard.installed(), patch.object(capture, "MuJoCoCaptureSession", ObservedCapture):
            report = probe.run_probe(
                CONFIG,
                OUTPUT / "probe",
                service=service,
                profile_id=profile_id,
                execute=True,
                allow_paid=True,
            )
    finally:
        write(sidecar / "transport-terminal.json", guard.report())
    assert report.get("bundle_hash") == plan["derived_bundle_hash"]
    print(json.dumps({"status": report["status"], "observed_frames": len(evidence)}))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    args = parser.parse_args()
    if args.preflight:
        print(json.dumps(preflight()[3], sort_keys=True))
    else:
        raise SystemExit(run())
