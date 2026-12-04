"""Cold verification for a single r593 MOVE_ABOVE group, with no issuance authority."""

from __future__ import annotations

import math
import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from typing import Any

from cloud_edge_robot_arm.research.native_calibration_collection import (
    digest,
    fresh_directory,
    load_json,
    regular,
    save_exclusive,
)
from cloud_edge_robot_arm.research.native_full_horizon_originals import (
    _Audit,
    _path,
    _require,
    _same,
    _sha_file,
)
from cloud_edge_robot_arm.research.native_r593_action_collection import (
    COMPLETION,
    EXPLICIT_BOUNDARIES,
    read_r593_action_protocol,
)


class _R593Audit(_Audit):
    action_count = 1
    terminal_placement_check = False
    completion_criteria = COMPLETION
    action_boundary_limit = EXPLICIT_BOUNDARIES

    def source(self) -> None:
        super().source()
        registration = self.protocol["reset_registration"]
        _same(
            _sha_file(_path(self.directory, "compiled-model.xml")),
            registration["compiled_xml_sha256"],
            "original compiled model changed",
        )
        state = self.raw["reset"]["physics_state"]
        _same(
            state["object_position_m"],
            registration["object_xyz"],
            "actual reset translation differs from registration",
        )
        yaw = registration["object_yaw_rad"]
        cosine, sine = math.cos(yaw), math.sin(yaw)
        expected = (cosine, -sine, 0, sine, cosine, 0, 0, 0, 1)
        _require(
            all(
                math.isclose(value, wanted, abs_tol=1e-9, rel_tol=0)
                for value, wanted in zip(
                    state["object_geom_rotation_row_major"], expected, strict=True
                )
            ),
            "actual reset orientation differs from registration",
        )
        scenario = self.raw["reset_metadata"]["scenario"]
        _same(
            scenario["object_quaternion_wxyz"],
            registration["object_quaternion_wxyz"],
            "actual reset recipe differs from registration",
        )

    def displacement(self) -> dict[str, Any]:
        [action] = self.actions
        [span] = self.raw["actions"]
        _same(action["skill"], "MOVE_ABOVE", "unexpected dispatched action")
        goal = span["executed_step_payload"]["parameters"]["target_pose"]
        target = tuple(goal[axis] for axis in "xyz")
        dispatch, returned, terminal = (
            action["dispatch_step"],
            action["controller_return_step"],
            action["terminal_step"],
        )
        start = self.states[dispatch]["tcp_position_m"]
        returned_pose = self.states[returned]["tcp_position_m"]
        end = self.states[terminal]["tcp_position_m"]
        _require(
            dispatch == 120 and dispatch < returned <= terminal == 2040,
            "no observed control progress within the registered action window",
        )
        span_commands = [
            row["command_payload"]
            for row in self.raw["commands"]
            if row["parent_interval_id"] == span["interval_id"]
        ]
        _require(
            len(span_commands) >= 2
            and span_commands[-1]["type"] == "hold_current_joints"
            and all(command["type"] == "joint_target" for command in span_commands[:-1])
            and all(command["accepted"] is True for command in span_commands),
            "no original accepted MOVE_ABOVE controller commands",
        )
        tolerance = 0.02  # Original tcp_at_resolved_target condition.
        _require(
            math.dist(start, target) > tolerance
            and math.dist(start, returned_pose) > 0
            and math.dist(returned_pose, target) <= tolerance
            and math.dist(end, target) <= tolerance,
            "MOVE_ABOVE lacks observable motion to the original grounded endpoint",
        )
        return dict(
            **action,
            accepted_commands=len(span_commands),
            tcp_motion_at_return_m=math.dist(start, returned_pose),
            tcp_motion_at_terminal_m=math.dist(start, end),
            tcp_error_at_return_m=math.dist(returned_pose, target),
            tcp_error_at_terminal_m=math.dist(end, target),
        )

    def repository_terminal(self) -> str:
        """Read the closed SQLite family in a private copy without writing original files."""
        database = regular(self.root / "runtime.db")
        members = [database]
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = database.with_name(database.name + suffix)
            if sidecar.exists() or sidecar.is_symlink():
                members.append(regular(sidecar))
        before = {member.name: _sha_file(member) for member in members}
        with tempfile.TemporaryDirectory(prefix="r593-cold-") as scratch:
            for member in members:
                shutil.copyfile(member, Path(scratch) / member.name)
            copy = Path(scratch) / database.name
            with closing(sqlite3.connect(copy.as_uri() + "?mode=ro", uri=True)) as connection:
                connection.execute("PRAGMA query_only=ON")
                connection.row_factory = sqlite3.Row
                _same(
                    connection.execute("PRAGMA quick_check").fetchone()[0],
                    "ok",
                    "original SQLite family invalid",
                )
                [job] = connection.execute("SELECT * FROM simulation_jobs")
                [attempt] = connection.execute("SELECT * FROM simulation_job_attempts")
                [lease] = connection.execute("SELECT * FROM simulation_job_leases")
        _same(before, {m.name: _sha_file(m) for m in members}, "original SQLite family changed")
        owner = self.identity.owner_identity
        for row in (job, attempt, lease):
            _same(row["job_id"], owner.job_id, "another SQLite job supplied terminal evidence")
            _same(row["worker_id"], owner.worker_id, "another worker supplied terminal evidence")
        for row in (job, attempt):
            _same(row["run_id"], owner.run_id, "another run supplied terminal evidence")
            _same(row["attempt"], owner.attempt, "another attempt supplied terminal evidence")
        _same(lease["lease_id"], owner.lease_id, "another lease supplied terminal evidence")
        _same(job["seed"], self.assignment["seed"], "SQLite seed changed")
        _same(job["manifest_id"], self.protocol["schema_version"], "SQLite recipe changed")
        _same(job["source_tree_hash"], self.protocol["source_generation"], "SQLite source changed")
        result = load_json(regular(self.root / "collection-result.json"))
        worker = result["worker_snapshot"]
        _require(
            job["status"] == attempt["result"] == "SUCCEEDED"
            and job["max_attempts"] == 1
            and attempt["ended_at"]
            and lease["released_at"],
            "actual SQLite worker, attempt or lease failed to close",
        )
        _require(
            len(worker["leases"]) == 1 and worker["leases"][0]["released_at"],
            "source owner did not record the actual released lease",
        )
        _same(worker["leases"][0]["lease_id"], owner.lease_id, "source lease receipt changed")
        return digest(before)


def verify_r593_action(protocol: Path, *, output: Path) -> dict[str, Any]:
    """Verify the prespecified first slot and retain unrun groups in the denominator."""
    registered = read_r593_action_protocol(protocol)
    paths = protocol / "claims"
    rows = [
        dict(assignment_id=item["assignment_id"], status="NOT_RUN")
        for item in registered["assignments"]
    ]
    if paths.exists() or paths.is_symlink():
        released = registered["assignments"][0]
        claim_name = released["assignment_id"] + ".json"
        _require(
            not paths.is_symlink() and {path.name for path in paths.iterdir()} == {claim_name},
            "foreign or duplicate r593 teacher claim",
        )
        claim = load_json(regular(paths / claim_name))
        _same(claim["assignment_id"], released["assignment_id"], "r593 claim identity changed")
        _same(claim["protocol_sha256"], digest(registered), "r593 claim protocol changed")
        root = Path(claim["output"])
        audit = _R593Audit(registered, released, root)
        try:
            startup = load_json(regular(root / "startup.json"))
            _same(claim["application_id"], startup["application_id"], "r593 claim owner changed")
            for phase in (
                "inventory",
                "source",
                "physics",
                "operations",
                "geometry",
                "horizons",
                "admissions",
                "lifecycle",
            ):
                getattr(audit, phase)()
            measured = audit.displacement()
            database = audit.repository_terminal()
            rows[0].update(
                status="VERIFIED_MOVE_ABOVE",
                measured=measured,
                source_database_inventory_sha256=database,
                physical_steps=len(audit.states) - 1,
                reconstructed_frames=audit.reconstructed,
                raw_inventory_sha256=audit.manifest["inventory_sha256"],
                maximum_frame_geometry_error_m=max(audit.geometry_errors),
                retained_unknown_conditions=sorted(audit.unknown),
            )
        except (
            ValueError,
            TypeError,
            KeyError,
            OSError,
            IndexError,
            AttributeError,
            ArithmeticError,
            sqlite3.Error,
        ) as error:
            rows[0].update(status="COLLECTION_PARTIAL", reason=f"{type(error).__name__}:{error}")

    destination = fresh_directory(output)
    status = rows[0]["status"]
    result = dict(
        assigned_groups=len(rows),
        verified_groups=int(status == "VERIFIED_MOVE_ABOVE"),
        status=status,
        independent_group_count=int(status == "VERIFIED_MOVE_ABOVE"),
        native_qualification="UNKNOWN",
        execution_admitted=False,
        future_wall_bound=None,
        placement="NOT_RUN",
    )
    save_exclusive(destination / "groups.json", rows)
    save_exclusive(destination / "diagnostics.json", result)
    return dict(output=str(destination), **result)
