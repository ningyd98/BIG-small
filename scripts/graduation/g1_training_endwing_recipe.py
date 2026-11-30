"""Compile the unsigned worker recipe from this tree's prepared end-wing allocation."""
import json
from pathlib import Path

from cloud_edge_robot_arm.research import native_calibration_collection as nc
from cloud_edge_robot_arm.research import native_collection_grounding as grounding
from cloud_edge_robot_arm.vision.native_calibration import NativeGeometryRegistration
from scripts.graduation import g1_dual_asset as asset
from scripts.graduation.g1_training_clearance_factory import clearance_sources
from scripts.graduation.g1_training_execution_contract import request_for_slot

POLICY_FIELDS = (
    "grasp_profile", "grasp_profile_base_asset_sha256", "dt_rational", "settle_steps",
    "ordinary_max_age_ns", "max_attempts", "guard_event_limit", "rss_bytes", "raw_bytes",
    "free_disk_min_bytes", "admission_version",
)


def compile_recipe(tree, derivation, batch, slot):
    prepared, request, commits, base = request_for_slot(tree,derivation,batch,slot)
    return materialize(tree, derivation, batch, slot, prepared, request, commits, base)


def materialize(tree, derivation, batch, slot, prepared, request, commits, base):
    tree=Path(tree).resolve()
    allocation=json.loads(prepared.handoff.allocation_bytes)
    generation,model,cal=clearance_sources(tree,prepared.handoff.allocation_bytes,commits.allocation_sha256)
    inventory=json.loads((tree/"runtime-build.json").read_bytes())["runtime_files_sha256"]
    geometry=base["geometry"]
    asset.check_source_binding(geometry,inventory)
    registration=NativeGeometryRegistration(geometry)
    registration.validate_asset(tree)
    if registration.marker_family_id!=asset.FAMILY or geometry!=grounding.geometry_registration(marker_family_id=asset.FAMILY):
        raise ValueError("mounted optical registration and prepared geometry differ")
    template=nc._registered_collection_protocol_v2()
    policy={k:template["settings"][k] for k in POLICY_FIELDS}
    if inventory[nc.BASE_ASSET]!=policy["grasp_profile_base_asset_sha256"]:
        raise ValueError("calibrated gripper base asset differs")
    task_time=request["training_wall_seconds"]
    limits=request["training_resource_limits"]
    settings={**policy,"schema_version":nc.TRAINING_MEASUREMENT_SCHEMA,"scope":"DEVELOPMENT_TRAINING_MEASUREMENT",
              "model_path":str(model.relative_to(tree)),"marked_asset_sha256":allocation["asset_sha256"],
              "marker_family":asset.FAMILY,"camera_width":geometry["camera"]["width"],"camera_height":geometry["camera"]["height"],
              "timeout_expected_ms":[8000,8000],"task_timeout_s":task_time,
              "released_assignment":slot,"registered_training_slot":slot,"registered_training_derivation":derivation,
              "registered_training_optical_batch":batch,"registered_training_execution_request":commits.protocol_sha256,
              "training_measurement_sha256":prepared.measurement_sha256}
    return {**base,"scope":settings["scope"],"schema_version":nc.TRAINING_MEASUREMENT_SCHEMA,"settings":settings,
            "marker_family":asset.FAMILY,"runtime_build_sha256":generation,"source_generation":nc.digest(inventory),"source_hashes":inventory,
            "actions":nc.action_horizons(use_v2=True)[:2],"physical_budget":limits["physics"],
            "render_pass_budget":limits["render"],"capture_attempt_budget":limits["capture"],
            "region_policy":grounding.registered_nominal_region_policy_v1(inventory),
            "release_reference":grounding.release_reference_registration(inventory,geometry),
            "sampling":template["sampling"],"admission":template["admission"],
            "training_stage_limits":request["training_stage_limits"],"training_resource_limits":limits,
            "calibration_directory":str(cal.relative_to(tree)),"calibration_sha256":allocation["calibration_sha256"],
            "authorization_in_recipe":False}
