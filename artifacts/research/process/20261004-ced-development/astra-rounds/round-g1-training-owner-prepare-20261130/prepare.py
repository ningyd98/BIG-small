"""Read-only G1 training owner preparation. This process never imports a robot backend."""
import argparse
import ast
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "plan.json").read_bytes())
CONTROL = json.loads((HERE / "control-registration.json").read_bytes())
PINS = PLAN["inputs"] | CONTROL["inputs"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, description):
    if not condition:
        raise ValueError(description)


def one(suffix):
    paths = [Path(k) for k in PINS if k.endswith(suffix)]
    require(len(paths) == 1, suffix)
    return paths[0]


def load(path):
    return json.loads(path.read_bytes())


def bind_training(case, role, reg, registrations):
    require(role == "train" and case in ("fit-a", "fit-b") and reg["roles"][case] == role,
            "only registered bench training roles")
    r = reg["fresh_poses"][case]
    delta = [*r["bench_target_xy_error_mm"],r["bench_target_height_above_center_mm"]]
    endpoint = tuple(x + y / 1000 for x,y in zip(r["object_center_m"],delta,strict=True))
    require(registrations[case] == (r["seed"], endpoint), "training allocation endpoint differs")
    summary = load(one(f"/{case}/summary.json"))
    record, = [row for row in load(one(f"/{case}/actions.json")) if row["stage"]=="APPROACH"]
    require(summary["aim_m"] == list(endpoint) and summary["seed"] == r["seed"]
            and summary["role"] == role and summary["case"] == case
            and summary["registered_build"] == reg["frozen_runtime"].split("/")[-2]
            and summary["plan_sha256"] == reg["plan_sha256"] and record["success"]
            and tuple(record["details"]["target_pose"][k] for k in "xyz") == endpoint,
            "historical supervised action identity differs")
    return dict(case=case, role=role, seed=r["seed"], scenario="S01_NORMAL_STATIC",
                pose=r["object_center_m"], yaw_deg=r["yaw_deg"], endpoint=endpoint,
                original_approach=[record["start_step"],record["step"]],
                historical_feedback_count=record["servo_feedback_count"])


def source_contract(name, path, qualname, required):
    tree = ast.parse(path.read_bytes())
    node = tree
    for part in qualname.split("."):
        node, = [n for n in ast.iter_child_nodes(node) if getattr(n,"name",None)==part]
    body = ast.unparse(node)
    for expression in required:
        require(expression in body, name + ": missing " + expression)
    return dict(path=str(path), function=qualname, line=node.lineno,
                ast_sha256=hashlib.sha256(ast.dump(node).encode()).hexdigest())


def prepare(case_names):
    for k,v in PINS.items():
        require(digest(Path(k))==v, "input changed: "+k)
    reg = load(one("/handoff-physics-preregistration.json"))
    build = Path(reg["frozen_runtime"])
    manifest = load(build / "runtime-build.json")
    require(digest(build/"runtime-build.json")==build.parent.name, "historical generation mismatch")
    entry = one("/training_entry.py")
    entry_tree = ast.parse(entry.read_bytes())
    regs, = [ast.literal_eval(n.value) for n in entry_tree.body if isinstance(n,ast.Assign)
             and any(isinstance(t,ast.Name) and t.id=="REGISTRATIONS" for t in n.targets)]
    jobs=[bind_training(c,"train",reg,regs) for c in case_names]
    comparison={}
    for file in [one("/backend.py"),one("/skill_robot.py"),one("/visual_servo.py"),
                 Path(reg["frozen_asset"]),one("/g1_complete_worker.py")]:
        frozen_sha = digest(build/file)
        require(manifest["runtime_files_sha256"][str(file)]==frozen_sha, "runtime member mismatch")
        comparison[str(file)]=dict(historical=frozen_sha,current=digest(file),same=frozen_sha==digest(file))
    receipt={}
    checks=[
        ("bench","/handoff-physics-native.py","execute",["VisualServoSession(lambda prev: prev","robot.approach("]),
        ("bench_backend","/brake-physics-replay.py","init",["native.MuJoCoPhysicsBackend()","scenario_id='S01_NORMAL_STATIC'"]),
        ("session","/dynamic_vision.py","Episode.execute",["self.admission(current, 'PRE'","self.capture(name + '/feedback')","measured = provider.update(fresh)","self.check_shield(fresh, 'FEEDBACK'","MotionTarget(measured, previous.orientation_wxyz)","self.executor.execute_attempt("]),
        ("shield","/g1_complete_worker.py","ClearanceEpisode.check_shield",["phase == 'FEEDBACK'","self.check_current("]),
        ("pre","/g1_complete_worker.py","ClearanceEpisode.admission",["phase == 'PRE'","self.check_current("]),
        ("optical_certificate","/g1_complete_worker.py","ClearanceEpisode.check_current",["native_reset_ids(","type(self.backend) is g1_dual_trials.RegisteredAssemblyBackend","self.backend.view == 'nominal'","self.certificate.check("]),
        ("clock","/g1_complete_worker.py","ClearanceEpisode.robot_observation",["joints.sim_time_s == frame.sim_time_s == backend.get_sim_time()","finger_velocities_m_s="]),
        ("synchronous_guard","/native_collection_application.py","NativeCollectionApplication._guard",["live = _live(self)","self.check_active()","state.collision_detected","live.checks.append(row)"]),
        ("guard_install","/native_collection_application.py","_collection_guard",["live.backend.enforce_execution_guard(callback","termination_scope=termination_scope"]),
        ("owner","/native_collection_application.py","NativeCollectionApplication.run_from_worker",["live.backend.reset(","with _collection_guard(live, self._guard","live.backend.capture_each_physics_step("]),
        ("entry","/training_entry.py","_registered",["callable(backend._execution_guard)","with robot.visual_servo(session)","robot.approach("]),
        ("reference","/visual_servo.py","MuJoCoVisualServoController._move_tcp",["reference is not None and (not np.array_equal(position, initial))","Cartesian reference endpoint changed"]),
    ]
    for name,suffix,qual,expressions in checks:
        receipt[name]=source_contract(name,one(suffix),qual,expressions)
    path=one("/cvfix-t01/allocation.json")
    allocation=load(path)
    batch=load(path.parent.parent/"allocation.json")
    row,=[r for r in batch["cases"] if r["id"]=="cvfix-t01"]
    require(row["allocation_sha256"]==digest(path) and allocation["case"]["claim_scope"]=="training",
            "foreign control allocation")
    cal=Path(allocation["calibration_directory"])/"manifest.json"
    generation=allocation["runtime_build_sha256"]
    ctrl_build=build.parent.parent/generation/"runtime-source/runtime-build.json"
    require(digest(ctrl_build)==generation and digest(cal)==allocation["calibration_sha256"],"control generation/calibration")
    start,end=load(one("/reset-observed.json"))
    require([start["phase"],end["phase"]]==["BEGIN","END"] and start["operation_id"]==end["operation_id"]
            and start["parameters"]==end["parameters"] and end["result"]["physics_dt_s"]==1/240
            and all(e["physics_step"]==e["sim_time_s"]==0 and e["kind"]=="RESET"
                    and e["error"] is None and e["error_type"] is None for e in (start,end)),"control reset")
    scene=end["parameters"]["requested"]["scenario_id"]
    # The optical binder is pure; no backend, collector, image or worker is imported.
    spec=importlib.util.spec_from_file_location("prepare_optical_identity",one("/g1_complete_cv_optical_identity.py"))
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    args=dict(allocation_sha256=digest(path),generation_sha256=generation,calibration_sha256=digest(cal),
              asset_sha256=digest(Path(reg["frozen_asset"])),reset_scene_id=scene,reset_episode_id=end["episode_id"])
    identity=module.bind_allocation(path.read_bytes(),**args)
    controls={}
    for name,query in [
        ("wrong_role",lambda:bind_training("fit-a","validation",reg,regs)),
        ("changed_hash",lambda:module.bind_allocation(path.read_bytes(),**(args|{"allocation_sha256":"0"*64}))),
        ("bench_scene",lambda:module.bind_allocation(path.read_bytes(),**(args|{"reset_scene_id":"S01_NORMAL_STATIC"}))),
        ("bench_generation",lambda:module.bind_allocation(path.read_bytes(),**(args|{"generation_sha256":build.parent.name}))),
        ("bench_registration_as_allocation",lambda:module.bind_allocation(one("/handoff-physics-preregistration.json").read_bytes(),
                     **(args|{"allocation_sha256":digest(one("/handoff-physics-preregistration.json"))}))),
    ]:
        try: query()
        except ValueError as error: controls[name]=str(error)
        else: raise AssertionError("negative control accepted: "+name)
    return dict(prepare_verified=True,dispatch_ready=False,first_missing="same-owner registered training allocation binding fit geometry, calibration, seed and generation",
                jobs=jobs,build_members=comparison,owner_source=receipt,controls=controls,
                optical_control=dict(case=identity.case_id,episode=end["episode_id"],scene=scene,seed=allocation["case"]["seed"],
                                     generation=generation,calibration=digest(cal),allocation=digest(path)),
                actual_dispatch_arguments=dict(role="train",case=list(case_names),backend=None,episode_id=None,session=None,trace=None))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--case",choices=["fit-a","fit-b"],action="append")
    parser.add_argument("--require-dispatch",action="store_true")
    args=parser.parse_args()
    report=prepare(args.case or ["fit-a","fit-b"])
    print(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True))
    sys.exit(3 if args.require_dispatch and not report["dispatch_ready"] else 0)
