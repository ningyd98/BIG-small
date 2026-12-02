"""Identify actual EGL rendering devices and compare one zero-step RGB-D capture."""

import argparse
import ctypes as c
import fcntl
import hashlib
import os
import re
import resource
import stat
import sys
import time
import zlib
from contextlib import ExitStack
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECOVERY = HERE.parent / "round-proposal-g3-target-motion-actuator-receipt-20261203"
SCORING = HERE.parent / "round-proposal-g3-motion-blind-key-order-20261203"
sys.path[:0] = [str(HERE), str(RECOVERY), str(SCORING)]
import motion_successor as prior  # noqa: E402

data, bridge, passive = prior.data, prior.bridge, prior.passive
EGL_PROBE = passive.read_egl()
PRIOR_RUN = data.CACHE / "g3-marked-family-target-motion-02"
RUN = data.CACHE / "g3-renderer-realtime-discrimination-01"
PLATFORM = (
    "MUJOCO_GL",
    "MUJOCO_EGL_DEVICE_ID",
    "LIBGL_ALWAYS_SOFTWARE",
    "GALLIUM_DRIVER",
    "MESA_LOADER_DRIVER_OVERRIDE",
    "__EGL_VENDOR_LIBRARY_FILENAMES",
)
FORCED = ("LIBGL_ALWAYS_SOFTWARE", "GALLIUM_DRIVER", "MESA_LOADER_DRIVER_OVERRIDE")
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera  # noqa: E402
from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession  # noqa: E402
from cloud_edge_robot_arm.vision.pose_markers import (  # noqa: E402
    PoseMarkerRegistration,
    detect_pose_marker,
)


def check_pins():
    plan = bridge.read(HERE / "plan.json")
    assert plan["author_model"] == "gpt-6.2-astra"
    for name, value in plan["inputs_sha256"].items():
        assert bridge.sha(data.ROOT / name) == value, name
    prior.source_pins()


def drm_node(node, pattern):
    name = Path(node).name
    if not re.fullmatch(pattern, name) or str(Path("/dev/dri") / name) != node:
        raise ValueError("unexpected DRM node path")
    path = Path(node)
    metadata = path.stat()
    if not stat.S_ISCHR(metadata.st_mode):
        raise ValueError("DRM node must be a character device")
    sysfs = Path("/sys/class/drm") / name
    device_number = f"{os.major(metadata.st_rdev)}:{os.minor(metadata.st_rdev)}"
    if (sysfs / "dev").read_text().strip() != device_number:
        raise ValueError("sysfs DRM device number differs")
    device = (sysfs / "device").resolve(strict=True)
    return {
        "path": str(path.resolve(strict=True)),
        "number": device_number,
        "bus": device.name,
        "vendor_id": (device / "vendor").read_text().strip(),
        "device_id": (device / "device").read_text().strip(),
        "driver": (device / "driver").resolve(strict=True).name,
    }


def inventory():
    rows, handles = EGL_PROBE.devices()
    enriched = []
    for row in rows:
        enriched.append(row | {"pci": None})
        if row["software"] or not row["drm_render_node"] or not row["drm_device"]:
            continue
        try:
            card = drm_node(row["drm_device"], r"card[0-9]+")
            render = drm_node(row["drm_render_node"], r"renderD[0-9]+")
            if card["bus"] != render["bus"]:
                raise ValueError("DRM card and render node disagree")
            enriched[-1]["pci"] = {"card": card, "render": render}
        except (OSError, ValueError) as error:
            enriched[-1]["device_error"] = f"{type(error).__name__}: {error}"
    return enriched, handles


def pick(rows, kind):
    if kind == "software":
        matching = [row for row in rows if row["software"]]
    else:
        matching = [
            row
            for row in rows
            if not row["software"]
            and "EGL_NV_device_cuda" in row["extensions"]
            and row["pci"] is not None
            and all(
                item["vendor_id"] == "0x10de"
                and item["device_id"] == "0x2705"
                and item["driver"] == "nvidia"
                for item in row["pci"].values()
            )
        ]
    if len(matching) != 1:
        raise ValueError(f"expected one verified {kind} EGL device, found {len(matching)}")
    return matching[0]


def environment(kind):
    if os.environ.get("MUJOCO_GL") != "egl":
        raise ValueError("the registered probe requires MuJoCo EGL")
    if kind == "hardware":
        if any(key in os.environ for key in FORCED):
            raise ValueError("forced software rendering is incompatible with the hardware probe")
    elif os.environ.get("LIBGL_ALWAYS_SOFTWARE") != "1":
        raise ValueError("software control requires LIBGL_ALWAYS_SOFTWARE=1")


def selected(kind, registered):
    environment(kind)
    rows, handles = inventory()
    choice = pick(rows, kind)
    frozen = pick(registered["devices"], kind)
    if choice != frozen or os.environ.get("MUJOCO_EGL_DEVICE_ID") != str(choice["ordinal"]):
        raise ValueError("runtime EGL selection differs from the registered device")
    return choice, handles[choice["ordinal"]]


def vendor_checks(kind, fields):
    if kind == "hardware":
        if (
            "nvidia" not in fields["gl_vendor"].lower()
            or "nvidia" not in fields["egl_vendor"].lower()
            or any(
                token in fields["renderer"].lower()
                for token in ("llvmpipe", "softpipe", "swrast", "software")
            )
        ):
            raise ValueError("effective hardware EGL renderer is not the registered NVIDIA driver")
    elif "llvmpipe" not in fields["renderer"].lower():
        raise ValueError("software renderer is outside the frozen llvmpipe control")


def current_fingerprint(kind, registered):
    from OpenGL import GL

    device, handle = selected(kind, registered)
    api = EGL_PROBE.egl()
    api.eglGetCurrentDisplay.restype = c.c_void_p
    display = api.eglGetCurrentDisplay()
    if not display:
        raise ValueError("no live MuJoCo EGL display")
    query = EGL_PROBE.extension(
        api, "eglQueryDisplayAttribEXT", c.c_uint, c.c_void_p, c.c_int, c.POINTER(c.c_ssize_t)
    )
    bound = c.c_ssize_t()
    if not query(display, 0x322C, c.byref(bound)) or bound.value != handle:
        raise ValueError("MuJoCo EGL display bound to a different device")
    api.eglQueryString.restype = c.c_char_p
    api.eglQueryString.argtypes = [c.c_void_p, c.c_int]
    fields = {
        "renderer": GL.glGetString(GL.GL_RENDERER).decode(),
        "gl_vendor": GL.glGetString(GL.GL_VENDOR).decode(),
        "gl_version": GL.glGetString(GL.GL_VERSION).decode(),
        "egl_vendor": api.eglQueryString(display, 0x3053).decode(),
        "egl_version": api.eglQueryString(display, 0x3054).decode(),
    }
    vendor_checks(kind, fields)
    libraries = sorted(
        {
            line[line.index("/") :]
            for line in Path("/proc/self/maps").read_text().splitlines()
            if "/" in line
            and any(
                name in line
                for name in (
                    "libEGL",
                    "libGLdispatch",
                    "libgallium",
                    "swrast",
                    "libnvidia-egl",
                    "libnvidia-glcore",
                )
            )
        }
    )
    return {"device": device, "same_egl_device": True, **fields, "libraries": libraries}


def expect_refusal(callback):
    try:
        callback()
    except ValueError:
        return True
    raise AssertionError("incorrect EGL selection accepted")


def controls():
    from unittest.mock import patch

    match = {"vendor_id": "0x10de", "device_id": "0x2705", "driver": "nvidia"}
    row = {
        "ordinal": 0,
        "software": False,
        "extensions": ["EGL_NV_device_cuda"],
        "pci": {"card": match, "render": match},
    }
    assert pick([row], "hardware") == row
    with patch.dict(os.environ, {"MUJOCO_GL": "egl", "LIBGL_ALWAYS_SOFTWARE": "1"}, clear=True):
        bad_env = expect_refusal(lambda: environment("hardware"))
    return {
        "ambiguous_hardware_refused": expect_refusal(
            lambda: pick([row, row | {"ordinal": 1}], "hardware")
        ),
        "incorrect_pci_refused": expect_refusal(
            lambda: pick([row | {"pci": {"render": match | {"device_id": "0x0000"}}}], "hardware")
        ),
        "missing_extension_refused": expect_refusal(
            lambda: pick([row | {"extensions": []}], "hardware")
        ),
        "missing_drm_nodes_refused": expect_refusal(
            lambda: pick([row | {"pci": None}], "hardware")
        ),
        "llvmpipe_hardware_fallback_refused": expect_refusal(
            lambda: vendor_checks(
                "hardware", {"renderer": "llvmpipe", "gl_vendor": "NVIDIA", "egl_vendor": "NVIDIA"}
            )
        ),
        "software_environment_with_hardware_refused": bad_env,
    }


def acquire_locks(stack):
    for path in bridge.LOCKS:
        lock = stack.enter_context(path.open("rb"))
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)


def boot():
    previous = bridge.read(PRIOR_RUN / "registration.json")
    _old, xml = passive.expected_registration()
    config = passive.SimulatorConfig(
        model_path=str(bridge.MARKED),
        physics_dt_s=data.DT,
        camera_width=320,
        camera_height=240,
        render_rgb=True,
        render_depth=True,
        domain_randomization=False,
        seed=previous["scenario"]["seed"],
    )
    scenario = previous["scenario"]
    reset = passive.PhysicalScenarioConfig(
        **(
            scenario
            | {
                name: passive.Pose(**scenario[name])
                for name in ("object_pose", "target_region_pose")
            }
        )
    )
    return previous, xml, config, reset


def zero(kind, registered, output):
    assert Path.cwd() == data.TREE
    output.mkdir(mode=0o700)
    bridge.write(
        output / "started.json",
        {
            "kind": kind,
            "pins_sha256": bridge.sha(HERE / "plan.json"),
            "environment": {name: os.environ.get(name) for name in PLATFORM},
        },
    )
    selected(kind, registered)
    previous, xml, config, scenario = boot()
    with ExitStack() as stack:
        acquire_locks(stack)
        engine = passive.MuJoCoPhysicsBackend()
        stack.callback(engine.shutdown)
        engine.initialize(config, model_xml=xml)
        engine.reset(scenario)
        before = MuJoCoRGBDCamera._physics_state_hash(engine._data)
        assert engine.get_sim_time() == 0 and engine.total_physics_steps == 0
        assert not engine.command_records and not engine.fault_records
        assert engine._mjspec_xml_sha256 == previous["compiled_overlay_sha256"]
        capture = stack.enter_context(MuJoCoCaptureSession(config, backend=engine))
        start, cpu = time.monotonic_ns(), time.thread_time_ns()
        frame = capture.capture_with_instances()
        performance = {
            "wall_ns": time.monotonic_ns() - start,
            "thread_cpu_ns": time.thread_time_ns() - cpu,
        }
        fingerprint = current_fingerprint(kind, registered)
        observed = frame.observation
        data.frame_checks(observed, 0, engine._episode_id, previous["camera"])
        assert observation_state(engine, frame, before)
        if passive.safety(engine.current_physics_observation()):
            raise ValueError("hard safety event in registered static state")
        folder = output / "blind"
        folder.mkdir(mode=0o700)
        data.write_blind(folder, observed)
        instances = np.asarray(frame.instance_ids, dtype="<i4").tobytes()
        (output / "instances.z").write_bytes(zlib.compress(instances, 1))
        marker = engine._model.geom(data.MARKER_GEOM)
        bridge.write(
            output / "result.json",
            {
                "renderer": fingerprint,
                "scope": "ZERO_STEP_EGL_COMPARISON",
                "state_sha256": before,
                "state": data.state_data(engine),
                "pass_sha256": frame.pass_state_hashes,
                "cam": previous["camera"],
                "sim_s": engine.get_sim_time(),
                "steps": engine.total_physics_steps,
                "commands": len(engine.command_records),
                "cloud": 0,
                "faults": len(engine.fault_records),
                "asset_sha256": bridge.sha(bridge.MARKED),
                "xml_sha256": engine._mjspec_xml_sha256,
                "frame_checksum": observed.checksum_sha256,
                "instance_labels": frame.instance_labels,
                "instances_sha256": hashlib.sha256(instances).hexdigest(),
                "capture": performance,
                "marker_center_m": engine._data.geom_xpos[marker.id].tolist(),
                "files_sha256": {
                    str(path.relative_to(output)): bridge.sha(path)
                    for path in (
                        *sorted(folder.iterdir()),
                        output / "instances.z",
                    )
                },
            },
        )


def observation_state(engine, frame, before):
    return (
        engine.get_sim_time() == 0
        and engine.total_physics_steps == 0
        and not engine.command_records
        and not engine.fault_records
        and frame.physics_state_hash == before == MuJoCoRGBDCamera._physics_state_hash(engine._data)
        and tuple(frame.pass_state_hashes) == (before,) * 3
    )


def zero_read(folder, marker):
    receipt = bridge.read(folder / "result.json")
    assert receipt["scope"] == "ZERO_STEP_EGL_COMPARISON"
    assert (
        receipt["steps"]
        == receipt["commands"]
        == receipt["cloud"]
        == receipt["faults"]
        == receipt["sim_s"]
        == 0
    )
    for name, digest in receipt["files_sha256"].items():
        assert bridge.sha(folder / name) == digest
    obs = data.read_blind(folder / "blind")
    assert obs.checksum_sha256 == receipt["frame_checksum"]
    assert receipt["pass_sha256"] == [receipt["state_sha256"]] * 3
    ids = data.read_instances(folder / "instances.z")
    assert hashlib.sha256(ids.tobytes()).hexdigest() == receipt["instances_sha256"]
    labels = {
        int(key)
        for key, name in receipt["instance_labels"].items()
        if name.startswith("pose_marker_")
    }
    pixels = np.isin(ids, list(labels))
    result = detect_pose_marker(obs, PoseMarkerRegistration(**marker))
    if result.status != "OBSERVED" or result.observed_marker_ids != (7,):
        raise ValueError(f"zero-step ground image failed the original marker gate: {result.reason}")
    corners = np.asarray(result.ordered_corners_px)
    for point in (*corners, corners.mean(axis=0)):
        x, y = np.rint(point).astype(int)
        if not pixels[y - 1 : y + 2, x - 1 : x + 2].any():
            raise ValueError("zero-step marker points lack matching instance evidence")
    rgb = np.asarray(Image.open(folder / "blind/rgb.png").convert("RGB"))
    depths = np.frombuffer((folder / "blind/depth.f32").read_bytes(), dtype="<f4").reshape(240, 320)
    mask = np.frombuffer(obs.valid_mask_bytes(), dtype=np.uint8).reshape(240, 320) > 0
    metric_error = float(
        np.linalg.norm(np.asarray(result.marker_center_world_m) - receipt["marker_center_m"])
    )
    return receipt, rgb, depths, mask, pixels, metric_error


def compare(software, hardware):
    marker = bridge.read(PRIOR_RUN / "registration.json")["marker"]
    a, b = zero_read(software, marker), zero_read(hardware, marker)
    for key in (
        "cam",
        "sim_s",
        "state",
        "state_sha256",
        "xml_sha256",
        "asset_sha256",
        "marker_center_m",
    ):
        assert a[0][key] == b[0][key], key
    vendor_checks("software", a[0]["renderer"])
    vendor_checks("hardware", b[0]["renderer"])
    assert a[0]["renderer"]["same_egl_device"] and b[0]["renderer"]["same_egl_device"]
    common = a[3] & b[3]
    assert common.any()
    deviations = np.abs(a[2][common] - b[2][common])
    intersection = int((a[4] & b[4]).sum())
    union = int((a[4] | b[4]).sum())
    if not intersection:
        raise ValueError("registered marker instances do not overlap across renderers")
    return {
        "software_receipt_sha256": bridge.sha(software / "result.json"),
        "hardware_receipt_sha256": bridge.sha(hardware / "result.json"),
        "software_renderer": a[0]["renderer"],
        "hardware_renderer": b[0]["renderer"],
        "rgb_exact_pixel_fraction": float(np.all(a[1] == b[1], axis=2).mean()),
        "depth_mask_different_pixels": int((a[3] ^ b[3]).sum()),
        "common_valid_depth_pixels": int(common.sum()),
        "common_abs_depth_error_p50_p95_max_m": np.percentile(deviations, [50, 95, 100]).tolist(),
        "marker_pixels": [int(a[4].sum()), int(b[4].sum())],
        "marker_instance_iou": intersection / union,
        "software_and_hardware_marker_center_error_m": [a[5], b[5]],
        "marker_id": 7,
        "same_state_calibration": True,
        "scope": "ZERO_STEP_EGL_COMPARISON",
        "passed": True,
    }


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("enumerate", "controls", "zero", "compare"))
    parser.add_argument("--device", choices=("software", "hardware"))
    parser.add_argument("--registration", type=Path)
    parser.add_argument("--software", type=Path)
    parser.add_argument("--hardware", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    check_pins()
    if args.stage == "enumerate":
        bridge.write(args.out, {"devices": inventory()[0], "os": os.uname().release})
    elif args.stage == "controls":
        bridge.write(args.out, controls())
    elif args.stage == "zero":
        zero(args.device, bridge.read(args.registration), args.out)
    else:
        bridge.write(args.out, compare(args.software, args.hardware))


if __name__ == "__main__":
    main()
