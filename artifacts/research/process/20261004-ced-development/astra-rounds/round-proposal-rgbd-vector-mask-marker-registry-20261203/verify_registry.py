"""Check marker generations, replay frozen pixels, and qualify a fresh optical pair."""

import argparse
import fcntl
import hashlib
import json
import os
import resource
import sys
from contextlib import ExitStack
from dataclasses import asdict, fields
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
sys.path.insert(0, str(HERE.parent / "round-proposal-rgbd-vector-mask-loopback-egl-20261203"))
from verified_egl import LOCKS, egl_probe, loop, recorded  # noqa: E402

CACHE = loop.CACHE / "marker-registry"
PROCESS = HERE.parent.parent
ASSETS = ("scene_pose_marker_color_v2.xml", "scene.xml")
FILES = {
    "marker_v2": (
        "configs/research/ced_marker_registration_v2.yaml",
        "d009cd6b06b1a429b6c67429c6d4da4c8ea9c4bc0e5f50a81cab237e1d54f8e9",
    ),
    "marker_v3": (
        "configs/research/ced_marker_registration_v3.yaml",
        "9d5ccfe6c5461985bf6395d4a20e09bedc596c1e1869868774f07545ffff492a",
    ),
    "p5_v1": (
        "tests/fixtures/p5_marker_source_v1/registration.json",
        "3e9cf0c1d44116cec83d913e003b53ec8157d09acf36164078825ae6c836c5bc",
    ),
    "p5_v2": (
        "tests/fixtures/p5_marker_source_v2/registration.json",
        "11eb756766086569474d8f833038a4bffe6563adebf67fa64c136de3a814a1d0",
    ),
}


def registration(source, name):
    from cloud_edge_robot_arm.vision.marker_association import load_marker_registration

    file, digest = FILES[name]
    return load_marker_registration(source / file, expected_registry_sha256=digest, root=source)


def score(observation, register, active_asset=None):
    from cloud_edge_robot_arm.contracts.models import TaskTarget
    from cloud_edge_robot_arm.vision import marker_association as module

    ctx = module.marker_frame_context(
        observation,
        register,
        task_id="marker-generation-replay",
        task_target=TaskTarget(
            object_id="object", object_class="cube", target_region_id="target_region"
        ),
        instruction="pick the red cube and place it in the green target region",
        context_hash="1" * 64,
        role_bundle_hash="2" * 64,
        active_asset_sha256=active_asset or register.pose_marker.marked_asset_sha256,
        plan_version=1,
        command_seq=1,
    )
    result = module.replay_marker_target_development(observation, register, ctx)
    assert result.admission_status == "NOT_ADMITTED" and result.extent_complete is False
    semantic = {
        f.name: getattr(result, f.name)
        for f in fields(result)
        if f.name
        not in {
            "context_sha256",
            "registration_sha256",
            "support_masks",
            "region_hypotheses",
            "pose_estimate",
        }
    }
    for field in ("support_masks", "region_hypotheses"):
        semantic[field] = {
            name: hashlib.sha256(raw).hexdigest() for name, raw in getattr(result, field).items()
        }
    semantic["pose"] = asdict(result.pose_estimate) if result.pose_estimate else None
    return (
        json.loads(json.dumps(module._plain(semantic), default=str)),
        result.registration_sha256,
        result.context_sha256,
    )


def history(source, out):
    from cloud_edge_robot_arm.vision import observations

    assert Path(observations.__file__).resolve() == source / loop.OBSERVATIONS
    matrix = {}
    for name in FILES:
        try:
            entry = registration(source, name)
        except ValueError as exc:
            assert str(exc) == "registration source/asset binding unavailable"
            matrix[name] = False
        else:
            assert entry.sources_valid() and entry.admission_scope == "DEVELOPMENT_ONLY"
            matrix[name] = True
    is_current = source.name == "candidate"
    assert matrix == {
        "marker_v2": not is_current,
        "marker_v3": is_current,
        "p5_v1": not is_current,
        "p5_v2": is_current,
    }
    entry = registration(source, "marker_v3" if is_current else "marker_v2")
    prior = PROCESS / "t7b-pose-marker-motion-development/attempt-1/frames"
    history_files = [
        PROCESS / "t7b-pose-marker-color/actual-capture-640/frame/observation-full.json",
        prior / "INITIAL_SETTLED/observation-full.json",
        *sorted(prior.glob("AFTER_*/observation-full.json")),
    ]
    assert len(history_files) == 11
    compiled = []
    for index, path in enumerate(history_files):
        obs = observations.RGBDObservation.model_validate_json(path.read_bytes())
        values, association, context = score(obs, entry)
        assert values["status"] == ("OBSERVED_CANDIDATE" if index < 2 else "UNKNOWN")
        compiled.append(
            {
                "input_sha256": loop.sha(path),
                "semantics": values,
                "registration": association,
                "context": context,
            }
        )
    loop.write(
        out,
        {
            "matrix": matrix,
            "replay": compiled,
            "observations_sha256": loop.sha(source / loop.OBSERVATIONS),
        },
    )


def fresh_pair(out):
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession, save_captured_frame

    sys.addaudithook(loop.restrict_socket)
    out.mkdir(mode=0o700)
    rows = []
    with ExitStack() as guards:
        for path in LOCKS:
            lock = guards.enter_context(path.open("rb"))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for name, asset in zip(("marked", "unmarked"), ASSETS, strict=True):
            model = ROOT / "assets/robots/franka_panda" / asset
            config = SimulatorConfig(
                model_path=str(model),
                camera_width=640,
                camera_height=480,
                render_rgb=True,
                render_depth=True,
                domain_randomization=False,
                seed=0,
            )
            with MuJoCoCaptureSession(config) as session:
                ctx = egl_probe.current_fingerprint()
                frame = session.capture_with_instances()
                obs = frame.observation
                assert tuple(frame.pass_state_hashes) == (frame.physics_state_hash,) * 3
                assert (
                    session._backend.total_physics_steps == 0
                    and not session._backend.command_records
                )
                assert obs.scene_id == "S01_NORMAL_STATIC" and obs.sim_time_s == 0
                truth = session._backend._data.xpos[
                    session._backend._model.body("object").id
                ].tolist()
                folder = out / name
                folder.mkdir()
                save_captured_frame(frame, folder)
                (folder / "replay-observation.json").write_text(obs.model_dump_json())
                rows.append(
                    {
                        "slot": name,
                        "frame_sha256": obs.checksum_sha256,
                        "asset_sha256": loop.sha(model),
                        "state_sha256": frame.physics_state_hash,
                        "object_reference_m": truth,
                        "intrinsics": obs.intrinsics,
                        "camera_to_world": obs.camera_to_world,
                        "dims": [obs.width, obs.height],
                        "renderer": ctx,
                    }
                )
    for key in ("state_sha256", "object_reference_m", "intrinsics", "camera_to_world", "renderer"):
        assert rows[0][key] == rows[1][key], key
    loop.write(
        out / "capture.json",
        {
            "captures": rows,
            "steps": 0,
            "commands": 0,
            "cloud_requests": 0,
            "historical_settle_steps_repeated": 0,
        },
    )


def fresh_score(out):
    from cloud_edge_robot_arm.vision.observations import RGBDObservation
    from cloud_edge_robot_arm.vision.pose_markers import detect_pose_marker

    sys.addaudithook(loop.restrict_socket)
    registry = registration(ROOT, "marker_v3")
    raw = out / "fresh"
    capture = json.loads((raw / "capture.json").read_bytes())
    results = []
    for row in capture["captures"]:
        folder = raw / row["slot"]
        obs = RGBDObservation.model_validate_json((folder / "replay-observation.json").read_bytes())
        assert obs.checksum_sha256 == row["frame_sha256"] and (obs.width, obs.height) == (640, 480)
        result = detect_pose_marker(obs, registry.pose_marker)
        values, _, _ = score(obs, registry, row["asset_sha256"])
        results.append(
            {
                "slot": row["slot"],
                "detector_status": result.status,
                "marker_ids": result.observed_marker_ids,
                "association_status": values["status"],
                "reasons": values["reasons"],
                "files_sha256": {
                    p.name: loop.sha(p) for p in sorted(folder.iterdir()) if p.is_file()
                },
            }
        )
    assert (results[0]["detector_status"], results[0]["marker_ids"]) == ("OBSERVED", (7,))
    assert (results[1]["detector_status"], results[1]["marker_ids"]) == ("UNKNOWN", ())
    loop.write(
        out / "fresh-score.json",
        {
            "cases": results,
            "capture_sha256": loop.sha(raw / "capture.json"),
            "scope": "DEVELOPMENT_ONLY",
        },
    )


def role_read(out):
    from scripts import probe_rgbd_roles as probe

    from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence

    assert probe.ROOT == ROOT
    proof = verify_role_probe_evidence(loop.CACHE / "nominal/probe")
    fresh = proof["report"]
    assert proof["available"] and proof["scope"] == "NOMINAL_PROBE_ONLY"
    assert (
        fresh["bundle_hash"] == "c52d3d19a6d75ce5ad7f2bf8f30b44bde4546ff4862f9ecf46fd5101f356ee1c"
    )
    hashes = (
        fresh["bundle"]["cloud_snapshot"]["source_hashes"],
        fresh["edge_snapshot"]["source_hashes"],
        fresh["device_source_hashes"],
    )
    assert tuple(map(len, hashes)) == (15, 5, 13)
    assert all(loop.sha(ROOT / path) == value for group in hashes for path, value in group.items())
    loop.write(
        out,
        {
            "bundle_hash": fresh["bundle_hash"],
            "verified": True,
            "source_counts": [15, 5, 13],
            "actual_cloud_requests": 0,
        },
    )


def sandboxed(out, parent, scratch):
    assert (
        os.environ["BIGSMALL_VLM_ALLOW_PAID_CALL"] == "false"
        and os.environ["LIBGL_ALWAYS_SOFTWARE"] == "1"
    )
    assert "EGL_PLATFORM" not in os.environ and "__EGL_VENDOR_LIBRARY_FILENAMES" not in os.environ
    out.mkdir(mode=0o700)
    loop.write(out / "preflight.json", loop.preflight(parent))
    env = dict(os.environ)
    recorded(
        out, "inventory", [sys.executable, "-I", "-B", egl_probe.__file__, "enumerate"], env, 20
    )
    (software,) = [
        row
        for row in json.loads((out / "inventory.stdout").read_bytes())["devices"]
        if row["software"]
    ]
    env["MUJOCO_EGL_DEVICE_ID"] = str(software["ordinal"])
    recorded(out, "context", [sys.executable, "-I", "-B", egl_probe.__file__, "context"], env, 20)
    recorded(
        out,
        "fresh",
        [sys.executable, "-B", str(Path(__file__)), "camera", "--out", str(out / "fresh")],
        env,
        35,
    )
    recorded(
        out,
        "cold",
        [sys.executable, "-B", str(Path(__file__)), "score", "--out", str(out)],
        env,
        35,
    )
    os.environ["MUJOCO_EGL_DEVICE_ID"] = env["MUJOCO_EGL_DEVICE_ID"]
    nodes = (loop.CACHE / "loopback-01/all/expected-nodeids.txt").read_text().splitlines()
    assert len(nodes) == len(set(nodes)) == 283
    return loop.run_pytest(out / "all-283", nodes, nodes, scratch, 300)


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("history", "camera", "score", "role", "sandboxed"))
    parser.add_argument("--source", type=Path)
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--parent")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.stage == "history":
        sys.addaudithook(loop.restrict_socket)
        sys.path[:0] = [str(args.source / "src"), str(args.source)]
        return history(args.source, args.out)
    if args.stage == "camera":
        return fresh_pair(args.out)
    if args.stage == "score":
        return fresh_score(args.out)
    if args.stage == "role":
        sys.path.insert(0, str(ROOT))
        sys.addaudithook(loop.restrict_socket)
        return role_read(args.out)
    return sandboxed(args.out, args.parent, args.scratch)


if __name__ == "__main__":
    raise SystemExit(main())
