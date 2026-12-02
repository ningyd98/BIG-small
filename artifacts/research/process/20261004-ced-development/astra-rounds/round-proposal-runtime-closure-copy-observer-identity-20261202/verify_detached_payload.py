"""Check the second-copy regression and public decode semantics on archived inputs."""

import argparse
import copy
import hashlib
import json
import sys
from collections import UserDict
from pathlib import Path
from unittest.mock import patch

from cloud_edge_robot_arm.repositories.event_autonomy.visual_supervision import (
    VisualSupervisionRecord,
)
from cloud_edge_robot_arm.vision import local_temporal as codec

DATA = Path("cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01")


def fail_closed(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("the supervision codec check is offline")


def json_hash(document):
    return hashlib.sha256(
        json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def original_decode(payload):
    record = VisualSupervisionRecord.from_payload(payload)
    return json.loads(record.to_json())


def instrument_body(payload):
    original_object, original_copy = codec._object, codec._copy
    intermediate = []
    detached = []
    order = []
    copies = 0

    def observe_object(value, fields=None):
        result = original_object(value, fields)
        if value is payload and fields is None:
            assert result is not payload, "public input did not detach"
            intermediate.append(result)
            order.append("pre_detach")
        if intermediate and value is intermediate[0] and fields is codec.OUTER_FIELDS:
            detached.append(result["payload"])
            order.append("strict_root")
        return result

    def observe_copy(value):
        nonlocal copies
        if detached and value is detached[0]:
            copies += 1
        return original_copy(value)

    with (
        patch.object(codec, "_object", observe_object),
        patch.object(codec, "_copy", observe_copy),
    ):
        decoded = original_decode(payload)
    assert len(intermediate) == 1, "pre-detach count differs"
    assert len(detached) == 1, "strict-root count differs"
    assert order == ["pre_detach", "strict_root"], "decoding order differs"
    assert decoded == payload, "decoded payload differs"
    return {
        "pre_detach_matches": len(intermediate),
        "observed_order": order,
        "decoded_matches_input": True,
        "strict_root_copies_observed": len(detached),
        "repeated_body_copies": copies,
        "decoded_sha256": json_hash(decoded),
    }


def rejection(payload):
    try:
        original_decode(payload)
    except ValueError as error:
        return {"type": type(error).__name__, "message": str(error)}
    raise AssertionError("invalid supervision evidence was accepted")


def reusable_aliases(value):
    """Find a pair of small, equal, mutable dictionaries already in the valid input."""
    seen = {}

    def visit(parent, key, element):
        if isinstance(element, dict):
            if len(element) <= 3 and all(
                not isinstance(item, (dict, list)) for item in element.values()
            ):
                prior = seen.setdefault(json_hash(element), (parent, key, element))
                if prior[0] is not parent and prior[2] == element:
                    return prior, (parent, key, element)
            for child_key, child in element.items():
                match = visit(element, child_key, child)
                if match:
                    return match
        elif isinstance(element, list):
            for child_key, child in enumerate(element):
                match = visit(element, child_key, child)
                if match:
                    return match
        return None

    return visit(None, None, value)


def controls(early, late):
    clean = {"S0": json_hash(original_decode(early)), "S3": json_hash(original_decode(late))}
    assert clean == {"S0": json_hash(early), "S3": json_hash(late)}
    wrapped = copy.deepcopy(early)
    (parent_a, key_a, same), (parent_b, key_b, _) = reusable_aliases(wrapped)
    external = UserDict(same)
    parent_a[key_a] = parent_b[key_b] = external
    record = VisualSupervisionRecord.from_payload(wrapped)
    original = record.to_json()
    assert json.loads(original) == early
    external["later"] = "changed outside the codec"
    assert record.to_json() == original
    del external["later"]
    again = VisualSupervisionRecord.from_payload(wrapped)
    assert again.to_json() == original

    bad_inputs = {}
    for mode in ("non_object", "missing", "additional"):
        sample = copy.deepcopy(early)
        if mode == "non_object":
            sample["payload"] = []
        elif mode == "missing":
            del sample["payload"]["revision"]
        else:
            sample["payload"]["unexpected"] = None
        bad_inputs[mode] = rejection(sample)
    tampered = copy.deepcopy(late)
    last = tampered["payload"]["history"][-1]["request"]["payload"]
    original_hash = last["expected_record_hash"]
    last["expected_record_hash"] = ("0" if original_hash[0] != "0" else "1") + original_hash[1:]
    bad_inputs["prestate_tamper"] = rejection(tampered)
    return {
        "canonical_outputs": clean,
        "strict_failures": bad_inputs,
        "external_alias_remains_detached": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("structure", "controls"))
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sys.addaudithook(fail_closed)
    assert Path(codec.__file__).resolve().is_relative_to(args.archive.resolve())
    early = json.loads((DATA / "supervision-0.json").read_bytes())
    if args.mode == "structure":
        result = instrument_body(early)
    else:
        late = json.loads((DATA / "supervision-3.json").read_bytes())
        result = controls(early, late)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    if args.mode == "structure":
        assert result["repeated_body_copies"] == 0, "EXPECTED_RED_REPEATED_BODY_COPY"
