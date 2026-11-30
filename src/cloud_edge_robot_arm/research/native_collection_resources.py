"""Construct native worker resources without initializing a model or issuing a contract."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from pathlib import Path

from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend


if TYPE_CHECKING:
    from cloud_edge_robot_arm.research.training_contract_digests import TrainingCommitments


@dataclass(frozen=True)
class NativeResources:
    backend: MuJoCoPhysicsBackend
    config: SimulatorConfig
    scenario: PhysicalScenarioConfig
    task_id: str
    plan_id: str
    training_protocol: dict | None = None
    commitments: TrainingCommitments | None = None

    execution_output: Path | None = None

    def compiler_role(self, recipe):
        from cloud_edge_robot_arm.research.native_calibration_collection import digest
        if self.training_protocol is None:
            return digest(recipe["role"])
        if self.commitments is None:
            raise ValueError("missing training commitments")
        return self.commitments.check_recipe(recipe)

    def require_execution_release(self, recipe):
        if self.training_protocol is not None:
            self.compiler_role(recipe)
            from . import training_execution_release
            if recipe.get("schema_version") == training_execution_release.SCHEMA:
                approved = training_execution_release.verify(recipe)
                if (self.training_protocol["training_resource_ledger_directory"] != approved["consumption_directory"]
                        or self.commitments.protocol_sha256 != approved["request_sha256"]):
                    raise ValueError("training release ledger or request differs from prepared slot")
                if self.execution_output is not None:
                    training_execution_release.verify_consumed(recipe, self.execution_output)
                return
            raise ValueError("issued training build is prepare-only; execution release required")


def select_native_resources(job, recipe, *, application_id, output):
    settings = recipe["settings"]
    config = dict(render_rgb=True, render_depth=True, physics_dt_s=1/240,
                  seed=job.seed, domain_randomization=False)
    if "registered_training_slot" not in settings:
        if job.run_id.startswith("train-supervised-fit:"):
            raise ValueError("fixed training job requires explicit issued slot")
        return NativeResources(MuJoCoPhysicsBackend(), SimulatorConfig(**config, model_path=settings["model_path"]),
            PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=job.seed),
            job.job_id, "collection-" + application_id)

    from scripts.graduation import g1_dual_asset, g1_dual_trials
    from scripts.graduation.g1_formal_runtime import check_tree
    from scripts.graduation.perception_io import pinned, sha

    slot = settings["registered_training_slot"]
    if slot not in ("fit-a", "fit-b"):
        raise ValueError("unregistered training slot")
    tree = Path(g1_dual_trials.__file__).resolve().parents[2]
    if tree.name != "runtime-source" or tree.parent.parent.name != "builds":
        raise ValueError("registered training factory requires issued runtime imports")
    private = tree.parents[2]
    candidate_receipt = settings.get("registered_training_derivation")
    if candidate_receipt is not None:
        from scripts.graduation.g1_training_candidate import candidate_sources
        candidate_lock, private, _, _ = candidate_sources(tree, candidate_receipt, slot)
    directory = private / "startup-protocols/train-supervised-fit"
    idx = pinned(directory/"index.json","f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125")
    entry, = (row for row in idx["cases"] if row["case"] == slot)
    from cloud_edge_robot_arm.research.training_contract_digests import bind_commitments, decode_parent
    protocol_bytes = (directory/entry["protocol_file"]).read_bytes()
    p = decode_parent(protocol_bytes, entry["sha256"])
    allocation_bytes = (private/"batches/train-supervised-fit"/slot/"allocation.json").read_bytes()
    allocation = decode_parent(allocation_bytes, p["allocation_sha256"])
    expected_protocol_sha = entry["sha256"]
    if "registered_training_execution_request" in settings:
        from scripts.graduation.g1_training_execution_contract import request_for_slot
        prepared, p, commitments, base_recipe = request_for_slot(
            tree, candidate_receipt, settings["registered_training_optical_batch"], slot)
        if settings["registered_training_execution_request"] != commitments.protocol_sha256:
            raise ValueError("training execution request digest differs")
        from .native_calibration_collection import TRAINING_MEASUREMENT_SCHEMA, action_horizons, canonical
        if recipe.get("schema_version") == TRAINING_MEASUREMENT_SCHEMA:
            from scripts.graduation.g1_training_endwing_recipe import materialize
            expected = materialize(tree, candidate_receipt, settings["registered_training_optical_batch"],
                                   slot, prepared, p, commitments, base_recipe)
            if canonical(recipe) != canonical(expected):
                raise ValueError("complete end-wing training recipe differs from preparation")
            if (canonical(recipe.get("actions")) != canonical(action_horizons(use_v2=True)[:2])
                    or type(settings.get("task_timeout_s")) is not int
                    or settings["task_timeout_s"] != p["training_wall_seconds"]
                    or settings.get("training_measurement_sha256") != prepared.measurement_sha256):
                raise ValueError("training measurement actions, deadline or identity differ")
        commitments.check_recipe(recipe)
        allocation = decode_parent(prepared.handoff.allocation_bytes, commitments.allocation_sha256)
        expected_protocol_sha = commitments.protocol_sha256
    else:
        commitments = bind_commitments(protocol_bytes, expected_protocol_sha, allocation_bytes, recipe)
    generation = p["runtime_build_sha256"]
    if candidate_receipt is None:
        expected_tree = private / "builds" / generation / "runtime-source"
        lock = pinned(expected_tree/"runtime-build.json", generation)
        if lock["schema"] != "g1.training.prepare-only-runtime.v1" or lock["dispatch_ready"] is not False:
            raise ValueError("foreign training preparation generation")
        check_tree(expected_tree, lock["runtime_files_sha256"])
    else:
        expected_tree, lock = tree, candidate_lock
    fixed = p["fixed"]
    if (tree != expected_tree or p["case"] != slot or p["action_scope"] != "APPROACH"
            or (job.run_id,job.scenario_id,job.seed,job.backend,job.manifest_id,job.reproducibility_hash) !=
            (fixed["run_id"],fixed["scene_id"],fixed["seed"],"MUJOCO",expected_protocol_sha,p["allocation_sha256"])):
        raise ValueError("fixed training job or runtime differs")
    geo = allocation["geometry"]
    asset = tree / geo["asset_path"]
    if (settings["model_path"] != geo["asset_path"] or sha(asset) != p["backend"]["asset_sha256"]
            or g1_dual_asset.ASSET_PATH != geo["asset_path"] or g1_dual_asset.ASSET_SHA != sha(asset)
            or sha(tree/"training/calibration/manifest.json") != p["calibration_sha256"]
            or Path(g1_dual_trials.__file__).resolve() != tree/p["backend"]["source"]
            or lock["runtime_files_sha256"][p["backend"]["source"]] != p["backend"]["source_sha256"]
            or recipe["assignments"] != [allocation["case"]] or recipe["geometry"] != geo
            or recipe["role"] != p["role"] or recipe["timeout_basis"] != "physics_steps"):
        raise ValueError("fixed training model, calibration or contract source differs")
    x,y,z = fixed["reset_fixture_center_m"]
    scenario = PhysicalScenarioConfig(scenario_id=fixed["scene_id"],seed=job.seed,object_pose=Pose(x=x,y=y,z=z),
        object_mass_kg=fixed["physical_object_mass_kg"],object_yaw_rad=fixed["yaw_rad"])
    camera = geo["camera"]
    config = SimulatorConfig(**config, model_path=str(asset), camera_width=camera["width"],camera_height=camera["height"])
    backend = g1_dual_trials.RegisteredAssemblyBackend(output, allocation["case"])
    return NativeResources(backend, config, scenario, fixed["task_id"], fixed["plan_id"], p, commitments,
                           None if application_id == "pre-claim" else output)
