"""Clock-independent fields shared by native V2 and training startup preparation."""
from cloud_edge_robot_arm.contracts import (
    ControlMode, FailurePolicy, SafetyConstraints, SkillName, TaskStep, TaskTarget,
)


def collection_task_parameters_v2(horizons, *, use_physics_timeout):
    return dict(
        plan_version=1,
        command_seq=1,
        control_mode=ControlMode.PERIODIC_CLOUD_SUPERVISION,
        user_instruction="Move the red block to the green region.",
        scene_version=0,
        expected_scene_version=0,
        task_target=TaskTarget(
            object_id="object", object_class="cube", target_region_id="target_region"
        ),
        steps=[
            TaskStep(
                step_id=f"step-{i + 1}",
                skill=SkillName(row["skill"]),
                expected_duration_ms=row["original_timeout_ms"],
                timeout_ms=row["original_timeout_ms"],
                retry_limit=0,
                metadata={"horizon": row["horizon"]} if use_physics_timeout else None,
            )
            for i, row in enumerate(horizons)
        ],
        safety_constraints=SafetyConstraints(
            max_joint_velocity=3.0,
            max_tcp_velocity=0.15,
            minimum_safe_height=0.0,
            workspace_id="mujoco-t7-v1",
            collision_check_required=True,
        ),
        failure_policy=FailurePolicy(
            local_retry_limit=0,
            on_timeout="STOP",
            on_safety_rejection="STOP",
            on_network_loss="STOP",
        ),
        completion_criteria=["object_placed", "placement_stable"],
        metadata={"timeout_basis": "PHYSICS_STEPS"} if use_physics_timeout else None,
    )
