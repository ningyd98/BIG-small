"""Verify the assembled training source and compile its two unsigned deployment recipes."""

from __future__ import annotations

import argparse
import inspect
import json
import os
import sys
from functools import partial
from pathlib import Path

from build_worker import ENTRY, digest


def put(directory, data):
    directory.mkdir(parents=True, exist_ok=True)
    identifier = digest(data)
    path = directory / (identifier + ".json")
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError(f"committed input {identifier} has conflicting bytes") from None
    return identifier


def refuse(invoke, expected):
    try:
        invoke()
    except ValueError as failure:
        if str(failure) != expected:
            raise
        return str(failure)
    raise ValueError("the original authority gate accepted a prepare-only request")


def from_tree(tree, module):
    source = Path(module.__file__).resolve()
    if not source.is_relative_to(tree):
        raise ValueError(f"unexpected module outside the assembled runtime: {source}")
    return str(source.relative_to(tree))


def verify(tree, build, output):
    import entry_v2
    from cloud_edge_robot_arm.research.native_collection_resources import select_native_resources
    from scripts.graduation import g1_training_live_session
    from scripts.graduation.g1_formal_runtime import check_tree
    from scripts.graduation.g1_training_candidate import INDEX, PARENT, prepare_candidate
    from scripts.graduation.g1_training_endwing_recipe import compile_recipe
    from scripts.graduation.g1_training_execution_contract import prospective_job, request_for_slot
    from scripts.graduation.g1_training_external_prepare import documents, encode

    from cloud_edge_robot_arm.research import training_execution_release
    from cloud_edge_robot_arm.research.native_collection_application import _check_protocol_sources
    from cloud_edge_robot_arm.simulation.mujoco import (
        training_brake_binding,
        training_discrete_brake,
        training_reference_time_law,
        visual_servo,
    )

    manifest = (tree / "runtime-build.json").read_bytes()
    if digest(manifest) != build["generation"]:
        raise ValueError("working source differs from the built generation")
    lock = json.loads(manifest)
    inventory = lock["runtime_files_sha256"]
    check_tree(tree, inventory)
    components = [
        entry_v2,
        training_brake_binding,
        training_discrete_brake,
        training_reference_time_law,
        visual_servo,
        g1_training_live_session,
    ]
    modules = {}
    for module in components:
        name = from_tree(tree, module)
        module_sha = digest((tree / name).read_bytes())
        if inventory[name] != module_sha:
            raise ValueError(f"sha mismatch for actual worker source {name}")
        modules[name] = module_sha
    if (
        from_tree(tree, entry_v2) != ENTRY.as_posix()
        or entry_v2.TrainingController.__bases__ != (visual_servo.MuJoCoVisualServoController,)
        or entry_v2.DispatchBinding is not training_brake_binding.DispatchBinding
        or "binding.before_request"
        not in inspect.getsource(entry_v2.TrainingController._dispatch_joint_target)
        or "entry_v2.run_registered_approach"
        not in inspect.getsource(g1_training_live_session.run_bound_training_approach)
        or training_execution_release._OPERATOR_PUBLIC_KEY is not None
    ):
        raise ValueError("worker command source, chain or unsigned preparation identity differs")
    registration = (
        tree / "training/issuance/startup-protocols/train-supervised-fit/index.json"
    ).read_bytes()
    if digest(registration) != INDEX:
        raise ValueError("original registered slots changed")
    slots = ["fit-a", "fit-b"]
    private = tree.parents[2]
    derivation = put(
        private / "derivations",
        encode(
            {
                "schema": "g1.training.nonexecuting-derivation.v1",
                "candidate_sha256": build["generation"],
                "parent_sha256": PARENT,
                "index_sha256": INDEX,
                "slots": json.loads(registration)["cases"],
            }
        ),
    )
    batch_rows = []
    for slot in slots:
        allocation, protocol, measurement = documents(
            prepare_candidate(tree, derivation, slot), lock
        )
        batch_rows.append(
            {
                "slot": slot,
                "allocation_sha256": put(private / "optical-preparations", allocation),
                "protocol_sha256": put(private / "optical-preparations", protocol),
                "measurement_sha256": measurement,
            }
        )
    batch = put(
        private / "optical-preparations",
        encode(
            {
                "schema": "g1.training.optical-prepare-batch.v1",
                "dispatch_ready": False,
                "generation": build["generation"],
                "derivation": derivation,
                "slots": batch_rows,
            }
        ),
    )
    output.mkdir(mode=0o700)
    recipes = {}
    for slot in slots:
        recipe = compile_recipe(tree, derivation, batch, slot)
        _check_protocol_sources(recipe)
        job, _unsigned, _base = prospective_job(tree, recipe["settings"])
        resources = select_native_resources(
            job, recipe, application_id="pre-claim", output=output / slot
        )
        task, request, commitments, _base = request_for_slot(tree, derivation, batch, slot)
        if (
            recipe["authorization_in_recipe"] is not False
            or recipe["settings"]["timeout_expected_ms"] != [8000, 8000]
            or request["action_limits"]["APPROACH"]["physics_including_window"] != 1920
            or request["training_wall_seconds"] != 120
            or job.seed != entry_v2.REGISTRATIONS[slot][0]
            or json.loads(task.handoff.allocation_bytes)["sources_sha256"][ENTRY.as_posix()]
            != modules[ENTRY.as_posix()]
        ):
            raise ValueError(f"{slot} modifies a registered deadline, source binding or authority")
        refusal = refuse(
            partial(resources.require_execution_release, recipe),
            "no registered development training release authority",
        )
        recipe_bytes, request_bytes = encode(recipe), encode(request)
        if digest(request_bytes) != commitments.protocol_sha256:
            raise ValueError("compiled request differs from original commitment")
        (output / f"{slot}-recipe.json").write_bytes(recipe_bytes)
        (output / f"{slot}-request.json").write_bytes(request_bytes)
        recipes[slot] = {
            "seed": job.seed,
            "recipe_sha256": digest(recipe_bytes),
            "request_sha256": digest(request_bytes),
            "measurement_sha256": task.measurement_sha256,
            "release_refusal": refusal,
            "configuration_loaded": type(resources.backend).__name__,
            "prepared_resources": True,
        }
    return {
        "generation": build["generation"],
        "derivation": derivation,
        "optical_batch": batch,
        "loaded_modules": modules,
        "recipes": recipes,
        "operator_key_registered": False,
        "source_binding_verified": True,
        "private_recipe_root": str(output),
        "worker_training_runs": 0,
        "native_initializations": 0,
        "hardware_trials": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--build", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--isolated", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.build, args.plan, args.output = (
        path.resolve() for path in (args.build, args.plan, args.output)
    )
    build = json.loads(args.build.read_bytes())
    tree = Path(build["source_root"]).resolve()
    if not args.isolated:
        env = dict(os.environ) | {
            "PYTHONPATH": os.pathsep.join(
                [str(tree), str(tree / "src"), str(tree / "training/site")]
            ),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1",
        }
        os.chdir(tree)
        os.execve(
            sys.executable,
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--plan",
                str(args.plan),
                "--build",
                str(args.build),
                "--output",
                str(args.output),
                "--isolated",
            ],
            env,
        )
    entry = tree / ENTRY
    trace = entry.parent.parent / "round-g1-training-approach-dispatch-20261130"
    sys.path[:0] = [str(entry.parent), str(trace)]
    result = verify(tree, build, args.output.with_suffix(""))
    result["plan_sha256"] = digest(args.plan.read_bytes())
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
