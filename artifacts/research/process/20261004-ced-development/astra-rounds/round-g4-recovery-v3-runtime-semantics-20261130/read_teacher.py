"""Feed sealed 0001 inputs through both archived T5 recorders, without a device."""
from contextlib import contextmanager
from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from compare_motion import HERE, PLAN, digest, run_side

RAW = Path(PLAN["future_development_only"]["allocation"]).parents[2] / "raw/recovery-0001/attempt-1"


def read_side(version):
    run_side(version)
    from cloud_edge_robot_arm.datasets.rgbd import teacher

    result_path = RAW / "result.json"
    key = next(name for name in PLAN["source_files_sha256"] if name.endswith("/attempt-1/result.json"))
    assert digest(result_path) == PLAN["source_files_sha256"][key]
    pins = json.loads(result_path.read_bytes())["payload_hashes"]
    def read(name):
        assert digest(RAW / name) == pins[name]
        return json.loads((RAW / name).read_bytes())
    scene = teacher.SceneSpec.model_validate(read("execution-plan.json")["row"]["scene"])
    frames = read("teacher-frames.json")
    actions = read("action-events.json")
    terminal = read("physical-terminal.json")
    positions = read("backend-commands.json")
    rows_path = RAW / "raw-observations.jsonl"
    assert digest(rows_path) == pins[rows_path.name]
    with rows_path.open() as handle:
        rows = [SimpleNamespace(**json.loads(line)) for line in handle]
    assert all(index == row.physics_step for index, row in enumerate(rows))
    actuator_path, journal_path = (RAW / name for name in ("raw-actuators.jsonl","raw-step-journal.jsonl"))
    for path in (actuator_path, journal_path):
        assert digest(path) == pins[path.name]
    with actuator_path.open() as actuator_file, journal_path.open() as journal:
        def expect(seq, kind, payload):
            assert json.loads(next(journal)) == {"kind":kind,"record_seq":seq,"payload":payload}
        expect(1,"PHYSICS",vars(rows[0]))
        for step, row in enumerate(rows[1:], start=1):
            actuator = json.loads(next(actuator_file))
            assert actuator["physics_step"] == step and actuator["sim_time_s"] == rows[step-1].sim_time_s
            assert actuator["episode_id"] == row.episode_id
            expect(2*step,"ACTUATOR_PRE",actuator)
            expect(2*step+1,"PHYSICS",vars(row))
        assert not actuator_file.readline() and not journal.readline()
    assert [cmd["command_seq"] for cmd in positions] == list(range(1,len(positions)+1))
    start = terminal["recovery_start_step"]
    fields = {"model_path": "assets/robots/franka_panda/scene.xml", "physics_dt_s": PLAN["runtime_config"]["physics_dt_s"]}
    backend = SimpleNamespace(_episode_id=rows[start].episode_id, _scenario=SimpleNamespace(scenario_id=scene.group_id),
                              _config=SimpleNamespace(**fields), total_physics_steps=start, command_records=[],
                              _in_observer_callback=False, _require_not_in_observer_callback=lambda: None)
    backend.current_physics_observation = lambda: rows[backend.total_physics_steps]
    backend.get_sim_time = lambda: rows[backend.total_physics_steps].sim_time_s
    @contextmanager
    def observe(callback):
        backend.callback = callback
        try:
            yield
        finally:
            backend.callback = None
    backend.observe_physics_steps = observe
    index = 0
    log = []
    def play(name, args, kwargs):
        nonlocal index
        event = actions[index]
        assert event["result"]["action_type"] == name
        assert event["start_step"] == backend.total_physics_steps
        assert event["command_seq_start"] == len(backend.command_records) + 1
        if "resolved_target" in kwargs:
            assert kwargs["resolved_target"].model_dump() == event["result"]["details"]["target_pose"]
        log.append(["action", name, list(args),
                    {k:v.model_dump() if hasattr(v, "model_dump") else v for k,v in kwargs.items()}])
        for step in range(event["start_step"] + 1, event["end_step"] + 1):
            backend.total_physics_steps = step
            backend.callback(rows[step])
        backend.command_records.extend(positions[event["command_seq_start"]-1:event["command_seq_end"]-1])
        index += 1
        return teacher.ActionResult.model_validate(event["result"])

    robot = SimpleNamespace(_backend=backend)
    for name in ["move_above", "approach", "grasp", "lift", "move_to_region", "place", "release"]:
        setattr(robot, name, lambda *a, _name=name, **kw: play(_name.upper(), a, kw))
    teacher._dwell = lambda robot, seconds, purpose: play("OBSERVE", (seconds,purpose), {})
    def capture(_):
        data = frames[index-1]["next_observation"] if index else frames[0]["observation"]
        log.append(["capture_read", backend.total_physics_steps, data["checksum_sha256"]])
        assert data["sim_time_s"] == backend.get_sim_time()
        return teacher.RGBDObservation.model_validate(data)
    teacher._capture = capture
    recorder = teacher.EpisodeRecorder()
    checkpoints = []
    kwargs = {"execution_checkpoint": checkpoints.append} if version == "v3" else {}
    observed = []
    physical = []
    outcome = teacher.run_teacher_episode(scene, robot, recorder, settle_steps=0, physical_observer=lambda row: physical.append(row.physics_step),
                                         action_observer=observed.append, **kwargs)
    assert observed == actions
    assert physical == list(range(start,len(rows)))
    assert [frame.model_dump(mode="json") for frame in recorder.frames] == frames
    assert not recorder.unframed_actions and getattr(recorder,"pending_observation", None) is None
    assert json.loads(json.dumps(asdict(outcome))) == terminal["independent_t5_outcome"]
    if version == "v3":
        assert checkpoints == ["BEFORE_CAPTURE","AFTER_CAPTURE"] + [
            "BEFORE_ACTION","AFTER_ACTION","BEFORE_CAPTURE","AFTER_CAPTURE"] * len(actions)
    origins = {}
    for module in [teacher, sys.modules[teacher.ActionResult.__module__],
                   sys.modules[teacher.SceneSpec.__module__], sys.modules[teacher.evaluate_episode.__module__]]:
        path = Path(module.__file__).resolve()
        origins[module.__name__] = {"path":str(path),"sha256":digest(path)}
    assert Path(teacher.__file__).resolve().is_relative_to(Path(PLAN[version+"_protocol"])/"source-archive")
    return {"project_imports":origins,"checkpoints":checkpoints,"calls":log,"physical_rows":len(physical), "verified_pre_post_pairs":len(rows)-1,
            "archive_payloads":{k:pins[k] for k in ["execution-plan.json","teacher-frames.json","action-events.json",
                             "physical-terminal.json","backend-commands.json",rows_path.name,actuator_path.name,journal_path.name]},
            "outcome":asdict(outcome),"recorded_frames":len(recorder.frames),"observed_actions":len(observed)}


if __name__ == "__main__":
    if len(sys.argv)==2:
        print(json.dumps(read_side(sys.argv[1])))
    else:
        sides = {ver: json.loads(subprocess.check_output([sys.executable,"-B",__file__,ver],text=True))
                 for ver in ("v2","v3")}
        for key in ["calls","physical_rows","archive_payloads","outcome","recorded_frames","observed_actions"]:
            assert sides["v2"][key] == sides["v3"][key]
        print(json.dumps({"source":"archived recovery-0001 attempt-1", "driver_sha256":digest(Path(__file__)),
                          "plan_sha256":digest(HERE/"plan.json"),"sides":sides},ensure_ascii=False,indent=2))
