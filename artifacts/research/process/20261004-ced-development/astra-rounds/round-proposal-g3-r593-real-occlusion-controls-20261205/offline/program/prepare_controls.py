"""Freeze nine r593 passive captures before observing any pixels."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import random
import sys
import xml.etree.ElementTree as ET

from cloud_edge_robot_arm.research.r593_reset_recipe import load_r593_reset_recipe


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def save(path: Path, value) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def freeze(area: Path, code_commit: str) -> None:
    assert not (area / "seed-hits.txt").read_text()
    registration = area / "registry"
    registration.mkdir()
    recipe = load_r593_reset_recipe()
    baseline = recipe.model_xml.encode()
    layout = [
        (
            "A",
            1284729301,
            0.010,
            (0.12, 0.32, 0.83, 1.0),
            (0.035, -0.010),
            (0.0, 0.0),
            (2.0, 6.0),
            (3.0, 3.0),
        ),
        (
            "B",
            1284729302,
            0.020,
            (0.23, 0.23, 0.25, 1.0),
            (0.009, 0.035),
            (0.009, -0.008),
            (6.0, 2.25),
            (3.5, 3.0),
        ),
        (
            "C",
            1284729303,
            0.010,
            (0.9, 0.2, 0.15, 1.0),
            (-0.035, 0.006),
            (-0.012, 0.009),
            (2.0, 6.0),
            (3.5, 3.5),
        ),
    ]
    ids = [f"case-{n:02d}" for n in range(1, 10)]
    random.Random("r593-optics-counterfactual-20261205").shuffle(ids)
    yaw = recipe.object_yaw_rad
    c, s = math.cos(yaw), math.sin(yaw)
    dc = recipe.camera["position"]
    f = recipe.camera["height"] / (2 * math.tan(math.radians(recipe.camera["fovy_deg"]) / 2))
    bx, by, bz = recipe.object_xyz
    top = bz + recipe.cube_half_extent_m[2]
    cases = []
    for group, seed, separation, rgba, edge_xy, inside_xy, edge_px, inside_px in layout:
        for condition in ("CLEAR", "EDGE", "INTERIOR"):
            token = ids[len(cases)]
            model = baseline
            panel = None
            if condition != "CLEAR":
                dx, dy = edge_xy if condition == "EDGE" else inside_xy
                dims = edge_px if condition == "EDGE" else inside_px
                surface = top + separation
                perspective = (dc[2] - surface) / (dc[2] - top)
                gx = dc[0] + perspective * (bx + c * dx - s * dy - dc[0])
                gy = dc[1] + perspective * (by + s * dx + c * dy - dc[1])
                thickness = 0.0005
                center = [gx, gy, surface - thickness]
                size = [dim * (dc[2] - surface) / (2 * f) for dim in dims] + [thickness]
                q = [math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]
                panel = dict(
                    center_m=center,
                    half_extent_m=size,
                    quaternion_wxyz=q,
                    nominal_closer_m=separation,
                    rgba=rgba,
                    name="diagnostic_front_panel",
                )
                tree = ET.fromstring(baseline)
                world = tree.find("worldbody")
                geom = ET.SubElement(
                    world,
                    "geom",
                    name=panel["name"],
                    type="box",
                    pos=" ".join(map(str, center)),
                    size=" ".join(map(str, size)),
                    quat=" ".join(map(str, q)),
                    rgba=" ".join(map(str, rgba)),
                    contype="0",
                    conaffinity="0",
                    group="2",
                )
                model = ET.tostring(tree, encoding="utf-8")
                world.remove(geom)
                assert ET.tostring(tree, encoding="utf-8") == baseline
            filename = token + ".xml"
            path = registration / filename
            with path.open("xb") as stream:
                stream.write(model)
            cases.append(
                dict(
                    id=token,
                    condition=condition,
                    group=group,
                    geometry_ancestor="r593-normal-static-yaw-011-common-base",
                    seed=seed,
                    panel=panel,
                    compiled_xml=filename,
                    compiled_xml_sha256=sha(model),
                )
            )
    assert len(cases) == 9 and len({c["seed"] for c in cases}) == 3
    save(
        registration / "manifest.json",
        dict(
            scope="DEVELOPMENT_PASSIVE_PAIRED_OCCLUSION",
            source_commit=code_commit,
            runtime_model_sha256=recipe.compiled_xml_sha256,
            original_asset_sha256=recipe.marker.marked_asset_sha256,
            reset_config_sha256=recipe.config_sha256,
            stamp_steps=120,
            wall_seconds_per_case=120,
            max_case_bytes=536870912,
            camera=recipe.camera,
            cases=cases,
        ),
    )


if __name__ == "__main__":
    freeze(Path(sys.argv[1]), sys.argv[2])
