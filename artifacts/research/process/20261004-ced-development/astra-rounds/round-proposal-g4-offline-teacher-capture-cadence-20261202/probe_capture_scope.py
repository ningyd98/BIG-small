"""Check camera-scope exit, failure, and cached frame behavior on real EGL."""

import fcntl
import json
import signal
from contextlib import ExitStack
from unittest.mock import patch

from probe_teacher import (
    FROZEN,
    GL,
    NESTED,
    ROOT,
    MuJoCoCaptureSession,
    MuJoCoRGBDCamera,
    SimulatorConfig,
    _scene,
    config_for_probe,
)


class Aborted(BaseException):
    pass


def verify_scope(backend):
    original = MuJoCoRGBDCamera._capture
    cache_updates = []

    def capture(camera, *args, **kwargs):
        frame = original(camera, *args, **kwargs)
        cache_updates.append(backend.total_physics_steps)
        return frame

    with patch.object(MuJoCoRGBDCamera, "_capture", capture):
        enter = backend.total_physics_steps
        previous = backend.get_sensor_frame()
        with backend.sensor_capture_on_demand():
            step = backend.step(steps=1)
            assert step.sensor_frame is previous and step.sensor_frame.sim_time_s < step.sim_time_s
            assert not cache_updates
        assert cache_updates == [enter + 1]
        assert backend.get_sensor_frame().sim_time_s == backend.get_sim_time()

        thrown = Aborted("existing failure")
        try:
            with backend.sensor_capture_on_demand():
                backend.step(steps=1)
                raise thrown
        except Aborted as error:
            assert error is thrown
        assert cache_updates == [enter + 1] and not backend._sensor_capture_on_demand
        assert backend.get_sensor_frame().sim_time_s < backend.get_sim_time()

        def alarm(*_ignored):
            raise Aborted("live alarm")

        handler = signal.signal(signal.SIGALRM, alarm)
        try:
            try:
                with backend.sensor_capture_on_demand():
                    signal.setitimer(signal.ITIMER_REAL, 0.01)
                    signal.pause()
                    raise AssertionError("alarm did not interrupt the scope")
            except Aborted as error:
                assert str(error) == "live alarm"
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, handler)
        assert cache_updates == [enter + 1] and not backend._sensor_capture_on_demand

        with backend.sensor_capture_on_demand():
            try:
                with backend.sensor_capture_on_demand():
                    raise AssertionError("overlapping scope entered")
            except RuntimeError as error:
                assert str(error) == "on-demand sensor scope already active"
            assert backend._sensor_capture_on_demand
        assert cache_updates == [enter + 1, enter + 2]
        backend.step(steps=1)
        assert cache_updates == [enter + 1, enter + 2, enter + 3]
        assert backend.get_sensor_frame().sim_time_s == backend.get_sim_time()
    return {
        "normal_scope_exit_refreshes_once": True,
        "exception_preserves_original_and_skips_exit_refresh": True,
        "real_alarm_skips_exit_refresh": True,
        "nested_scope_refused_with_outer_scope_intact": True,
        "cached_step_frame_stale_in_scope": True,
        "default_step_refresh_restored": True,
        "canonical_allocations": 0,
        "native_steps_after_initialize": backend.total_physics_steps,
    }


def run():
    assert FROZEN.is_dir()
    row, _, plan = config_for_probe()
    leases = (
        NESTED / "experiments/results/g1-visibility-pose-repair-20261124/egl.lock",
        ROOT
        / "artifacts/research/process/20261004-ced-development/astra-repair-execution"
        / "R07/producer/renderer.lock",
    )
    with ExitStack() as locks:
        for path in leases:
            handle = locks.enter_context(path.open("rb"))
            fcntl.flock(handle, fcntl.LOCK_EX)
        with MuJoCoCaptureSession(SimulatorConfig(**plan["config"])) as session:
            session.apply_scene(_scene(row))
            backend = session._backend
            backend.step(steps=1)
            backend._camera._renderer._gl_context.make_current()
            renderer = GL.glGetString(GL.GL_RENDERER).decode()
            assert "llvmpipe" in renderer.lower()
            return verify_scope(backend) | {"renderer": renderer}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
