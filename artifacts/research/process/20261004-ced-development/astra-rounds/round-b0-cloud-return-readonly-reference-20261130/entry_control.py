"""Exercise the unmodified native gate; replace every device/owner I/O with a recorder."""
import contextlib
import io
import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

with contextlib.redirect_stdout(io.StringIO()):
    import replay as r
from cloud_edge_robot_arm.vision.execution import DecisionAction, _EpisodeStopped, _VisualEpisode

events = []
class HistoricalClock(datetime):
    @classmethod
    def now(cls, tz=None):
        events.append("diagnostic_clock")
        return test_clock

def record(name, value=None):
    def call(*args, **kwargs):
        events.append(name)
        return value
    return call
state = r.RobotState.model_validate(r.source["online"]["robot_state"])
episode = SimpleNamespace(policy=SimpleNamespace(device_pipeline="OPENCV",
    role_binding=SimpleNamespace(bundle=SimpleNamespace(digest=lambda:r.original.role_bundle_hash))),
    observation=r.frame, robot=SimpleNamespace(get_state=record("state",state)),
    tracker=SimpleNamespace(facts=record("facts",r.source["online"]["visual_facts"])),
    check_active=record("active"), validate_role_boundary=record("role"),
    check_native_hard_stop=record("hard_stop"), worker_runtime=object(), records=[],
    worker_route=record("route",DecisionAction.STOP))
test_clock = r.clock
with patch("cloud_edge_robot_arm.vision.execution.datetime",HistoricalClock):
    try:
        _VisualEpisode.require_native_action_evidence(episode,r.original.contract,
            r.original.contract.steps[0],boundary="CLOUD_RETURN")
    except _EpisodeStopped as error:
        assert str(error) == "ACTION_EVIDENCE_UNKNOWN"
    else:
        raise AssertionError("gate unexpectedly returned")
(row,) = episode.records
assert row == r.gate
assert events == ["active","role","hard_stop","state","state","facts","diagnostic_clock","route"]
# A second legitimate CPU input maps to the same serialized gate row.
first_events = events.copy()
events.clear()
test_clock += timedelta(milliseconds=1)
altered_pose = state.tcp_pose.model_copy(update={"x": state.tcp_pose.x + 0.001})
episode.robot.get_state = record("state",state.model_copy(update={"tcp_pose":altered_pose}))
episode.records.clear()
with patch("cloud_edge_robot_arm.vision.execution.datetime", HistoricalClock):
    try:
        _VisualEpisode.require_native_action_evidence(episode,r.original.contract,
            r.original.contract.steps[0],boundary="CLOUD_RETURN")
    except _EpisodeStopped as error:
        assert str(error) == "ACTION_EVIDENCE_UNKNOWN"
    else:
        raise AssertionError("altered gate unexpectedly returned")
assert episode.records == [r.gate] and events == first_events
print(json.dumps({"scope":"CPU_GATE_WITH_ARCHIVED_ROUTE_SNAPSHOT",
    "alternate_tcp_x_change_m":0.001,"alternate_clock_change_s":0.001,"both_records_exactly_equal":True,"events":events,"route_clock_used_as_test_input_only":True},indent=2))
