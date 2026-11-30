"""Both serializer commitments for the same issued training role and assignment."""
import hashlib
import json
from dataclasses import dataclass

from cloud_edge_robot_arm.research.native_calibration_collection import canonical, digest


def _unique(pairs):
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError("duplicate key in training contract")
        row[key] = value
    return row


def _require_json(value):
    if type(value) is dict:
        if any(type(key) is not str for key in value):
            raise ValueError("training contract requires JSON object keys")
        for item in value.values():
            _require_json(item)
    elif type(value) is list:
        for item in value:
            _require_json(item)
    elif value is not None and type(value) not in (str, int, float, bool):
        raise ValueError("training contract requires exact JSON values")


def decode_parent(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("training contract parent SHA256 differs")
    value = json.loads(data, object_pairs_hook=_unique)
    canonical(value)  # Reject NaN, infinity and numeric overflow even in unrelated fields.
    return value


@dataclass(frozen=True)
class TrainingCommitments:
    protocol_sha256: str
    allocation_sha256: str
    issued_role: str
    issued_assignment: str
    native_role: str
    native_assignment: str

    def check_recipe(self, recipe):
        roles = recipe["role"]
        assignments = recipe["assignments"]
        _require_json(roles)
        _require_json(assignments)
        if type(assignments) is not list or len(assignments) != 1 or (digest(roles), digest(assignments[0])) != (
                self.native_role, self.native_assignment):
            raise ValueError("native training contract fields differ")
        return self.native_role

    def check_original(self, original):
        if (original.role_bundle_hash, original.proposal_hash) != (self.native_role, self.native_assignment):
            raise ValueError("native original commitments differ")


def bind_commitments(protocol_bytes, protocol_sha, allocation_bytes, recipe):
    from scripts.graduation.dynamic_vision import digest as issued_digest

    p = decode_parent(protocol_bytes, protocol_sha)
    a = decode_parent(allocation_bytes, p["allocation_sha256"])
    role, assignment = p["role"], a["case"]
    _require_json(recipe["role"])
    _require_json(recipe["assignments"])
    if (p["case"] != assignment["id"] or p["runtime_build_sha256"] != a["runtime_build_sha256"]
            or p["registration_sha256"] != a["registration_sha256"]
            or p["calibration_sha256"] != a["calibration_sha256"]
            or canonical(recipe["role"]) != canonical(role)
            or canonical(recipe["assignments"]) != canonical([assignment])):
        raise ValueError("issued training contract fields differ")
    if (issued_digest(role), issued_digest(assignment)) != (p["role_sha256"], p["proposal_sha256"]):
        raise ValueError("issued training commitments differ")
    return TrainingCommitments(protocol_sha, p["allocation_sha256"], p["role_sha256"],
        p["proposal_sha256"], digest(role), digest(assignment))
