"""Assemble a hash-checked development worker with the training-only brake overlay."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
BRAKE = HERE.parent / "round-proposal-g1-native-brake-binding-20261201/brake.py"
PACKAGE = Path("src/cloud_edge_robot_arm/simulation/mujoco")
ENTRY = (
    HERE.parent.relative_to(ROOT) / "round-g1-training-visual-reference-update-20261130/entry_v2.py"
)
SERVO = PACKAGE / "visual_servo.py"
PARENT = "59772a83e91693b82529b3f650a93b039f5b0f86f5616b096e202444e92e3c62"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def module_from(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError(f"module source is unavailable: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_binding_for_tests(round_folder):
    prefix = "cloud_edge_robot_arm.simulation.mujoco"
    module_from(BRAKE, f"{prefix}.training_discrete_brake")
    return module_from(
        round_folder / "training_brake_binding.py", f"{prefix}.training_brake_binding"
    )


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"expected one occurrence of pinned source segment: {old[:90]!r}")
    return source.replace(old, new)


def patch_servo(source):
    source = replace_once(
        source,
        "    def _approach_reference(self):\n",
        """    def _dispatch_joint_target(
        self, command: JointCommand, *, terminal: bool = False
    ) -> None:
        self.backend.apply_joint_targets(command)

    def _approach_reference(self):
""",
    )
    source = replace_once(
        source,
        "                            backend.apply_joint_targets(JointCommand(\n"
        "                                positions=command.tolist(), "
        "max_velocity=max_joint_velocity_rad_s,\n"
        "                            ))",
        "                            self._dispatch_joint_target(JointCommand(\n"
        "                                positions=command.tolist(), "
        "max_velocity=max_joint_velocity_rad_s,\n"
        "                            ), terminal=True)",
    )
    return replace_once(
        source,
        "                    backend.apply_joint_targets(JointCommand(\n",
        "                    self._dispatch_joint_target(JointCommand(\n",
    )


def patch_entry(source):
    source = replace_once(
        source,
        "from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend\n",
        """from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.training_brake_binding import DispatchBinding
from cloud_edge_robot_arm.simulation.mujoco.training_reference_time_law import (
    joint_target as retime_reference,
)
""",
    )
    source = replace_once(
        source,
        "        return self.nodes[min(elapsed // 5, len(self.nodes) - 1)]\n",
        """        nominal = self._nominal_joint_target(elapsed, control_steps)
        return self.brake_binding.propose(elapsed, nominal)

    @retime_reference
    def _nominal_joint_target(self, elapsed, control_steps):
        return self.nodes[min(elapsed // control_steps, len(self.nodes) - 1)]
""",
    )
    source = replace_once(
        source,
        "            correct_suffix(reference, position, elapsed, command, velocity)\n",
        """            correct_suffix(reference, position, elapsed, command, velocity)
        reference.brake_binding.note_feedback(elapsed, position)

    def _dispatch_joint_target(self, command, *, terminal=False):
        binding = self.reference.brake_binding
        prepared = binding.before_request(command.positions, terminal)
        super()._dispatch_joint_target(command, terminal=terminal)
        binding.accept_request(prepared)
""",
    )
    return replace_once(
        source,
        "    trace.start_sampling(backend)\n",
        "    reference.brake_binding = DispatchBinding(backend, trace, session, last)\n"
        "    trace.start_sampling(backend)\n",
    )


def checked_inputs(plan, candidate):
    for key, expected in plan["local_readonly_inputs_sha256"].items():
        root = ROOT if (ROOT / key).is_file() else candidate
        if digest((root / key).read_bytes()) != expected:
            raise ValueError(f"changed fixed source {key}")
    selected = {}
    for key, pin in plan["git_inputs"].items():
        entry = f"{pin['commit']}:{key}"
        raw = subprocess.check_output(["git", "show", entry], cwd=ROOT)
        blob = subprocess.check_output(["git", "rev-parse", entry], cwd=ROOT, text=True).strip()
        if blob != pin["git_blob"] or digest(raw) != pin["sha256"]:
            raise ValueError(f"changed historical Git source {key}")
        selected[key] = raw
    return selected


def overlay(parent, fixed):
    (time_law,) = (data for key, data in fixed.items() if key.endswith("/reference.py"))
    changes = {
        ENTRY.as_posix(): patch_entry((parent / ENTRY).read_text()).encode(),
        SERVO.as_posix(): patch_servo((parent / SERVO).read_text()).encode(),
        (PACKAGE / "training_discrete_brake.py").as_posix(): BRAKE.read_bytes(),
        (PACKAGE / "training_brake_binding.py").as_posix(): (
            HERE / "training_brake_binding.py"
        ).read_bytes(),
        (PACKAGE / "training_reference_time_law.py").as_posix(): time_law,
    }
    for name, raw in changes.items():
        compile(raw, name, "exec")
    return changes


def assemble(args):
    candidate = args.candidate.resolve()
    private = args.private.resolve()
    plan = json.loads(args.plan.read_bytes())
    fixed = checked_inputs(plan, candidate)
    (parent,) = (
        (candidate / key).parent
        for key in plan["local_readonly_inputs_sha256"]
        if PARENT in key and key.endswith("/runtime-build.json")
    )
    manifest = (parent / "runtime-build.json").read_bytes()
    if digest(manifest) != PARENT:
        raise ValueError("base worker generation differs")
    pinned = json.loads(manifest)
    sys.path[:0] = [str(candidate), str(candidate / "src")]
    from scripts.graduation.g1_formal_runtime import check_tree
    from scripts.graduation.g1_visibility_runtime import assemble_build

    check_tree(parent, pinned["runtime_files_sha256"])
    changes = overlay(parent, fixed)
    updated = {name: digest(raw) for name, raw in changes.items()}
    inventory = pinned["runtime_files_sha256"] | updated
    generation = assemble_build(
        private,
        parent,
        changes,
        pinned | {"assembly_input_sha256": PARENT, "runtime_files_sha256": inventory},
    )
    tree = private / "builds" / generation / "runtime-source"
    check_tree(tree, inventory)
    if digest((tree / "runtime-build.json").read_bytes()) != generation:
        raise ValueError("new worker generation identity differs")
    return {
        "generation": generation,
        "parent_generation": PARENT,
        "source_count": len(inventory),
        "source_root": str(tree),
        "changed_sha256": updated,
        "dispatch_ready": False,
        "hardware_or_paid_calls": 0,
        "native_training_attempts": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--private", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = assemble(args)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
