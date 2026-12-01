"""Check exact-match diagnostics and that the reference cannot advance the native RNG."""

from types import SimpleNamespace

import numpy as np
import pytest
from reference_probe import predicate_results, replay_generators, require_parity, rng_digest


def test_detached_random_stream_replays_one_draw_and_never_advances_live_state():
    source = np.random.default_rng(24112501)
    witness, replay = replay_generators(source)
    prior = rng_digest(source)
    measured = witness.normal(0, 0.001, 400)
    assert rng_digest(source) == prior
    exact = replay.normal(0, 0.001, 400)
    assert measured.astype("<f4").tobytes() == exact.astype("<f4").tobytes()
    assert rng_digest(replay) == rng_digest(witness)
    another = witness.normal(0, 0.001, 400)
    assert another.astype("<f4").tobytes() != exact.astype("<f4").tobytes()
    assert rng_digest(source) == prior


@pytest.fixture
def sensor():
    values = {
        "episode_id": "isolated-episode",
        "scene_id": "fixture",
        "sim_time_s": 0.5,
        "calibration_version": "rigid-camera",
        "intrinsics": (100, 100, 1, 1),
        "camera_to_world": (1, 0, 0, 0) * 4,
        "width": 2,
        "height": 2,
    }
    frame_type = SimpleNamespace(**values)
    channels = {"rgb.u8": bytes(range(12)), "depth.f32": b"\xff" * 16, "valid.u8": b"\x01" * 4}
    return frame_type, channels


def test_exact_sensor_without_truth_in_the_online_object_matches(sensor):
    frame, channels = sensor
    assert not set(vars(frame)) & {"instances", "oracle", "physics"}
    checks = predicate_results(
        frame, frame, [4] * 4, {4: "object_geom"}, ["same"] * 3, "RGB", channels, channels
    )
    assert len(checks) == 17
    require_parity(checks)


@pytest.mark.parametrize(
    ("field", "mismatch", "flag"),
    [
        ("episode_id", "other", "episode"),
        ("scene_id", "other", "scene"),
        ("sim_time_s", 0.6, "sim_time"),
        ("calibration_version", "other", "calibration"),
        ("intrinsics", (1, 1, 1, 1), "intrinsics"),
        ("camera_to_world", (0,) * 16, "transform"),
        ("width", 3, "dimensions"),
    ],
)
def test_each_identity_and_camera_mismatch_blocks_reference(sensor, field, mismatch, flag):
    source, channels = sensor
    altered = SimpleNamespace(**{**vars(source), field: mismatch})
    checks = predicate_results(
        source,
        altered,
        [4] * 4,
        {4: "object_geom"},
        ["same"] * 3,
        "RGB",
        channels,
        channels,
    )
    assert checks[flag] is False
    with pytest.raises(ValueError, match=flag):
        require_parity(checks)


@pytest.mark.parametrize(
    ("channel", "flag"),
    [("rgb.u8", "rgb_bytes"), ("depth.f32", "depth_bytes"), ("valid.u8", "mask_bytes")],
)
def test_single_byte_difference_cannot_be_rounded_away(sensor, channel, flag):
    source, channels = sensor
    altered = {**channels, channel: b"\x00" + channels[channel][1:]}
    if altered[channel] == channels[channel]:
        altered[channel] = b"\x01" + channels[channel][1:]
    checks = predicate_results(
        source,
        source,
        [4] * 4,
        {4: "object_geom"},
        ["same"] * 3,
        "RGB",
        channels,
        altered,
    )
    assert checks[flag] is False
    with pytest.raises(ValueError, match=flag):
        require_parity(checks)


@pytest.mark.parametrize(
    "flag",
    [
        "same_physical_state",
        "same_held_tick",
        "held_render_state",
        "native_frame_cache_unchanged",
        "no_control_writes",
        "cloned_prior_state",
        "replay_reaches_native_rng",
        "live_rng_unchanged",
        "rng_isolation",
        "three_physical_render_passes",
        "instance_ids",
    ],
)
def test_any_raw_observation_or_random_state_mismatch_blocks_publication(flag):
    checks = {"other": True, flag: False}
    with pytest.raises(ValueError, match=flag):
        require_parity(checks)
