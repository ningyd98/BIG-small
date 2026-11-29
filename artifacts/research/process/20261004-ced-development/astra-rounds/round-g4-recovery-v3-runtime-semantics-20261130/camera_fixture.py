"""Fixed CPU arrays for archived camera, calibration and transport paths."""
import base64
from dataclasses import replace
from datetime import UTC, datetime
from hashlib import sha256
from types import SimpleNamespace

import numpy as np


def compare_camera(version):
    from cloud_edge_robot_arm.simulation.mujoco import camera
    from cloud_edge_robot_arm.vision.observations import RGBDObservation, observation_from_sensor_frame

    height, width = 240, 320
    rgb = np.arange(height * width * 3, dtype=np.uint8).reshape(height, width, 3)
    depth = np.full((height, width), 0.75, dtype=np.float32)
    depth[0, :4] = [np.nan, 0, 10, -0.1]
    segments = np.zeros((height, width, 2), dtype=np.int32)
    segments[5:10, :, :] = [7, 5]
    passes = []

    class Renderer:
        mode = "rgb"

        def disable_depth_rendering(self):
            self.mode = "rgb"

        def disable_segmentation_rendering(self):
            self.mode = "rgb"

        def enable_depth_rendering(self):
            self.mode = "depth"

        def enable_segmentation_rendering(self):
            self.mode = "instances"

        def update_scene(self, data, camera):
            passes.append("update")

        def render(self):
            passes.append(self.mode)
            return {"rgb": rgb, "depth": depth, "instances": segments}[self.mode]

    def unexpected_noise(*args, **kwargs):
        raise AssertionError("zero noise requested a draw")

    model = SimpleNamespace(camera=lambda name: SimpleNamespace(id=0),
                            vis=SimpleNamespace(global_=SimpleNamespace(offwidth=0, offheight=0),
                                                map=SimpleNamespace(znear=.01, zfar=10.)),
                            stat=SimpleNamespace(extent=1.), cam_fovy=[45.])
    sdk = SimpleNamespace(Renderer=lambda *a, **k: Renderer(),
                          mjtObj=SimpleNamespace(mjOBJ_GEOM=5), mj_id2name=lambda *a: "sample")
    data = SimpleNamespace(time=1., qpos=[], qvel=[], act=[], ctrl=[],
                           cam_xpos=np.array([[.35, 0., 1.4]]), cam_xmat=np.eye(3).reshape(1, 9))
    sensor = camera.MuJoCoRGBDCamera(sdk, model, width=width, height=height)
    def sample():
        return sensor._capture(data, rng=SimpleNamespace(normal=unexpected_noise),
                               noise_std_m=0., scene_id="fixture", episode_id="fixture",
                               include_instances=True)
    frame, ids, labels, hashes = sample()
    frame = replace(frame, frame_id="fixed", captured_at=datetime(2026, 1, 1, tzinfo=UTC))
    obs = observation_from_sensor_frame(frame, source="mujoco_camera")
    fields = obs.model_dump(mode="json")
    for _ in range(2):
        assert RGBDObservation.model_validate(fields).model_dump(mode="json") == fields
    def channel(name):
        return sha256(base64.b64decode(fields[name], validate=True)).hexdigest()
    result = {"passes": passes.copy(), "depth_rng_draws": 0, "checksum": obs.checksum_sha256,
              "calibration": frame.calibration_version, "rgb_png": channel("rgb_png_base64"),
              "depth_f32": channel("depth_float32_base64"), "valid_mask": channel("valid_mask_base64"),
              "valid_count": sum(frame.valid_mask), "instance_ids": sha256(np.asarray(ids, dtype="<i4").tobytes()).hexdigest(),
              "labels": labels, "physics_state_hashes": hashes}
    if version == "v3":
        sensor._depth_source = camera.DepthSource.COLOR_BUFFER
        camera.read_color_depth = lambda *args: np.full_like(depth, .8)
        alternate = sample()[0]
        assert alternate.calibration_version != frame.calibration_version and alternate.depth != frame.depth
    return result
