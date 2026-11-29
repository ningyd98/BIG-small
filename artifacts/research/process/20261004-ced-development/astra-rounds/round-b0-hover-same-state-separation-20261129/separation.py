"""Lower bounds on separation along world axes at the same native geom poses."""
import mujoco
import numpy as np


def enclosures(model, data, i):
    center = data.geom_xpos[i]
    rotation = data.geom_xmat[i].reshape(3, 3)
    if not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-12, rtol=0):
        raise ValueError("invalid geom rotation")
    offset, local_extent = np.split(model.geom_aabb[i], 2)
    box = (center + rotation @ offset, abs(rotation) @ local_extent)
    size = model.geom_size[i]
    kind = model.geom_type[i]
    if kind == mujoco.mjtGeom.mjGEOM_BOX:
        extent = abs(rotation) @ size
    elif kind == mujoco.mjtGeom.mjGEOM_CAPSULE:
        extent = size[0] + abs(rotation[:, 2]) * size[1]
    elif kind == mujoco.mjtGeom.mjGEOM_CYLINDER:
        extent = size[0] * np.linalg.norm(rotation[:, :2], axis=1) + size[1] * abs(rotation[:, 2])
    else:
        raise ValueError(f"unregistered geom type {kind}")
    return box, (center, extent)


def gaps(first, second):
    return [float(np.linalg.norm(np.maximum(0, abs(a-b)-ha-hb)))
            for (a,ha),(b,hb) in zip(first, second, strict=True)]
