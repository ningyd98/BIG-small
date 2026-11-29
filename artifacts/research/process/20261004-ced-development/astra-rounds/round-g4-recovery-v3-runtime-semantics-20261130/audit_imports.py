"""Bind project code actually entered below selected frozen recovery methods on CPU."""
import json
from pathlib import Path
import subprocess
import sys

from compare_motion import HERE, PLAN, digest

ENTRY_POINTS = {
    "cloud_edge_robot_arm.datasets.rgbd.teacher": {"run_teacher_episode"},
    "cloud_edge_robot_arm.simulation.mujoco.skill_robot": {"MuJoCoSkillRobot.lift"},
    "cloud_edge_robot_arm.simulation.mujoco.backend": {
        "MuJoCoPhysicsBackend.inject_fault", "MuJoCoPhysicsBackend._apply_target_motion"},
    "cloud_edge_robot_arm.simulation.mujoco.camera": {"MuJoCoRGBDCamera._capture"},
}


def audit(version, role):
    from compare_lift import probe as lift
    from compare_fault import probe as fault
    from read_teacher import read_side as teacher

    protocol = Path(PLAN[version + "_protocol"])
    generation = json.loads((protocol/"generation.json").read_bytes())
    archive = protocol/"source-archive"
    counts = {}
    roots = {}
    active = []
    def profile(frame, event, arg):
        if event == "call":
            module = frame.f_globals.get("__name__", "")
            symbol = frame.f_code.co_qualname
            if symbol in ENTRY_POINTS.get(module, ()):
                active.append(frame)
                key = (module, symbol)
                roots[key] = roots.get(key, 0) + 1
            if active and module.startswith("cloud_edge_robot_arm"):
                origin = frame.f_globals.get("__file__")
                if origin is None:
                    raise ValueError(f"no source for {module}.{symbol}")
                key = (module, origin, symbol)
                counts[key] = counts.get(key, 0) + 1
        elif event == "return" and active and frame is active[-1]:
            active.pop()
    sys.setprofile(profile)
    try:
        {"lift":lift,"fault":fault,"teacher":teacher}[role](version)
    finally:
        sys.setprofile(None)
    assert roots and not active
    modules = {}
    for (name, origin, symbol), calls in sorted(counts.items()):
        if name not in modules:
            path = Path(origin).resolve()
            base = archive if path.is_relative_to(archive) else Path.cwd()
            key = path.relative_to(base).as_posix()
            sha = digest(path)
            pin = generation["source_hashes"].get(key)
            if pin is not None:
                assert pin == sha
            modules[name] = {"origin":str(path),"sha256":sha,"runtime_pin":pin is not None,
                             "plan_pin":PLAN["source_files_sha256"].get(key)==sha,"calls":{}}
        assert Path(origin).resolve() == Path(modules[name]["origin"])
        modules[name]["calls"][symbol] = calls
    return {"active_project_sources":modules,"entry_calls":{f"{m}.{s}":n for (m,s),n in roots.items()}}


if __name__ == "__main__":
    if len(sys.argv)==3:
        print(json.dumps(audit(*sys.argv[1:])))
    else:
        rows = {}
        for v in ("v2","v3"):
            rows[v] = {role:json.loads(subprocess.check_output(
                [sys.executable,"-B",__file__,v,role],text=True)) for role in ("lift","fault","teacher")}
        timing = rows["v3"]["lift"]["active_project_sources"]["cloud_edge_robot_arm.research.native_action_timing"]
        assert not timing["runtime_pin"] and timing["plan_pin"] and timing["calls"]["timed"]>0
        assert all(not Path(PLAN["future_development_only"][key]).exists() for key in ("allocation","output"))
        print(json.dumps({"plan_sha256":digest(HERE/"plan.json"),"driver_sha256":digest(Path(__file__)),
                          "cases":rows,"actual_authorized":False},indent=2))
