"""Recording-only tests of the causal worker command boundary."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from build_worker import load_binding_for_tests

MODULE = load_binding_for_tests(Path(__file__).resolve().parent)
DispatchBinding = MODULE.DispatchBinding


class RecordedBackend:
    def __init__(self):
        self._episode_id = "recorded-fit-a"
        self.total_physics_steps = 856
        self._actuator_delay_steps = 0
        self._pending_joint_targets = []
        self.estop_engaged = False
        self._command_records = []
        self.append("hold_current_joints", np.zeros(7))

    def get_sim_time(self):
        return self.total_physics_steps / 240

    @property
    def next_command_sequence(self):
        return len(self._command_records) + 1

    def append(self, kind, target, *, accepted=True, applied=None):
        positions = target.tolist()
        self._command_records.append(
            {
                "type": kind,
                "episode_id": self._episode_id,
                "physics_step": self.total_physics_steps,
                "sim_time_s": self.get_sim_time(),
                "command_seq": self.next_command_sequence,
                "accepted": accepted,
                "after_emergency_stop": False,
                "reason": "",
                "target_positions_rad": positions,
                "applied_target_positions_rad": positions if applied is None else applied.tolist(),
            }
        )


def setup():
    backend = RecordedBackend()
    trace = SimpleNamespace(states=[], feedback=[], terminal={})
    session = SimpleNamespace(records=[])
    binding = DispatchBinding(backend, trace, session, backend._command_records[-1])
    return backend, trace, session, binding


def feedback_at(backend, trace, session, binding, tick, distance, *, registered=True):
    backend.total_physics_steps = 856 + tick
    clock = {
        "episode_id": backend._episode_id,
        "physics_step": backend.total_physics_steps,
        "sim_time_s": backend.get_sim_time(),
    }
    target = np.array([0.447, 0.0, 0.045])
    pose = dict(zip("xyz", target.tolist(), strict=True))
    trace.states.append(clock | {"tcp_position_m": target + [0, 0, distance]})
    trace.feedback.append(
        clock | {"frame_id": f"fixture-{tick}", "target": pose, "outcome": "returned"}
    )
    binding.note_feedback(tick, target)
    if registered:
        session.records.append(clock | {"target_pose": pose})


def dispatch_at(backend, binding, tick, nominal, *, terminal=False, accepted=True, altered=None):
    backend.total_physics_steps = 856 + tick
    candidate = binding.propose(tick, nominal)
    before = binding.before_request(candidate, terminal)
    backend.append("joint_target", candidate, accepted=accepted, applied=altered)
    binding.accept_request(before)
    return candidate


def test_original_hold_seeds_tick_zero_without_dispatched_duplicate():
    backend, trace, session, binding = setup()
    feedback_at(backend, trace, session, binding, 0, 0.019)
    assert len(backend._command_records) == 1
    assert binding.accepted.last_tick == 0
    dispatch_at(backend, binding, 5, np.full(7, 0.001))
    assert binding.accepted.last_tick == 5
    assert [row["physics_step"] for row in backend._command_records] == [856, 861]


def test_feedback_latches_after_original_session_acceptance_and_reads_applied_target():
    backend, trace, session, binding = setup()
    feedback_at(backend, trace, session, binding, 0, 0.018)
    dispatch_at(backend, binding, 5, np.full(7, 0.001))
    feedback_at(backend, trace, session, binding, 8, 0.016)
    assert binding.brake.trigger_tick is None
    command = dispatch_at(backend, binding, 10, np.full(7, 0.002))
    assert binding.brake.trigger_tick == 8 and binding.brake.brake_tick == 10
    np.testing.assert_allclose(command, np.full(7, 0.00127662037037037), atol=1e-14, rtol=0)
    assert binding.trace.terminal["causal_brake"]["dispatch"][-1]["applied"] == command.tolist()


def test_missing_confirmation_refuses_before_low_level_command():
    backend, trace, session, binding = setup()
    feedback_at(backend, trace, session, binding, 0, 0.015, registered=False)
    with pytest.raises(ValueError):
        dispatch_at(backend, binding, 5, np.full(7, 0.002))
    assert len(backend._command_records) == 1 and binding.brake.trigger_tick is None


@pytest.mark.parametrize("accepted,altered", [(False, None), (True, 0.1)])
def test_unexpected_applied_target_cannot_advance_history(accepted, altered):
    backend, trace, session, binding = setup()
    feedback_at(backend, trace, session, binding, 0, 0.019)
    value = np.full(7, altered) if altered is not None else None
    with pytest.raises(ValueError):
        dispatch_at(backend, binding, 5, np.full(7, 0.002), accepted=accepted, altered=value)
    assert binding.accepted.last_tick == 0


def test_terminal_path_preserves_an_accepted_record():
    backend, trace, session, binding = setup()
    feedback_at(backend, trace, session, binding, 0, 0.019)
    dispatch_at(backend, binding, 5, np.zeros(7), terminal=True)
    assert trace.terminal["causal_brake"]["dispatch"][0]["terminal"] is True


def test_wrong_episode_at_dispatch_does_not_touch_actuator():
    backend, trace, session, binding = setup()
    feedback_at(backend, trace, session, binding, 0, 0.019)
    backend._episode_id = "other-fixture"
    with pytest.raises(ValueError):
        dispatch_at(backend, binding, 5, np.zeros(7))
    assert len(backend._command_records) == 1
