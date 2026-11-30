"""Run a registered, single-use B03 prefix through the frozen native owner."""
import math
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scripts.graduation import g1_complete_worker as worker
from scripts.graduation.perception_io import ROOT, pinned, read, sha, write
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera

RAW = ROOT.parent
REPO = RAW.parents[2]
PUBLIC = REPO / "artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-b03-q-normal-prefix-20261130"
DIR = RAW / "batch"
ID = "b03-q"
RELEASE = "g1-b03-q-normal-prefix-20261130"
Stop = worker.native.ComponentStopped


def permitted_step(current, count, grasp):
    limit = min(2400, grasp + 8) if grasp is not None else 2400
    return 0 < count and current + count <= limit


class Prefix(worker.ClearanceEpisode):
    def __init__(self, *args):
        super().__init__(*args)
        self.grasp = None
        self.held = False
        self.resets = 0
        reset, advance = self.backend.reset, self.backend.step

        def assigned_reset(scenario):
            if self.resets:
                raise Stop("second reset forbidden")
            self.resets += 1
            reset(scenario)
            self.backend._rng = np.random.default_rng(731700)

        def bounded_step(steps=1):
            if not permitted_step(self.backend.total_physics_steps, steps, self.grasp):
                raise Stop("registered prefix physics cutoff")
            return advance(steps)

        self.backend.reset = assigned_reset
        self.backend.step = bounded_step

    def capture(self, label):
        frame = super().capture(label)
        if label == "GRASP/POST":
            robot = self.payload_samples[-1]["robot"]
            self.grasp = robot["previous_native_return_step"]
            self.held = (
                robot["previous_native_successful_skill"] == "GRASP"
                and self.grasp == self.backend.total_physics_steps
                and robot["last_accepted_gripper_open"] is False
                and self.payload_samples[-1]["evidence"]["relation"] == "held"
            )
            if not self.held:
                raise Stop("registered GRASP/POST held required")
        return frame

    def execute(self, index):
        if index > 3 or (index == 3 and (not self.held or self.report["actions"][2]["status"] != "PASS")):
            raise Stop("disallowed stage or missing GRASP qualification")
        return super().execute(index)

    def check_current(self, frame, skill, target, phase):
        super().check_current(frame, skill, target, phase)
        if skill == "LIFT":
            result = self.events[-1]["evidence"].get("payload_observation", {})
            if result.get("relation") != "held":
                raise Stop("current LIFT held qualification missing")
            if self.grasp is None or self.backend.total_physics_steps >= self.grasp + 8:
                raise Stop("registered prefix terminal feedback")


def main(mode):
    reg = read(PUBLIC / "registration.public.json")
    plan = pinned(PUBLIC / "plan.json", reg["plan_sha256"])
    for filename, h in plan["input_sha256"].items():
        assert sha(REPO / filename) == h
    lock = pinned(ROOT / "runtime-build.json", reg["runtime_build_sha256"])
    worker.check_tree(ROOT, lock["runtime_files_sha256"], inherited=True)
    batch = pinned(DIR / "allocation.json", reg["batch_sha256"])
    row, = batch["cases"]
    assert (row["id"], row["slot"], row["attempts"], row["seed"], row["reset_fixture_center_m"],row["yaw_rad"]) == (ID,1,1,731683,[.4462,.00855,.035],math.radians(-1.49))
    assert batch["release"] == RELEASE and row["allocation_sha256"] == reg["allocation_sha256"]
    alloc, _ = worker.g1_visibility_trials.load_case(DIR,batch,row)
    pinned(Path(alloc["calibration_directory"])/"manifest.json", alloc["calibration_sha256"])
    capturer = worker.g1_dual_trials.g1_mount_trials
    capturer.project_imports(lock)
    for current,count,grasp,want in [(10,8,10,True),(18,1,10,False),(17,2,10,False),(2399,2,None,False)]:
        assert permitted_step(current,count,grasp) is want
    if mode == "preflight":
        print("preflight verified: unclaimed, zero resets")
        return
    if mode != "run":
        raise ValueError("expected preflight or run")
    assert not (DIR / ID / "attempt.json").exists()
    events, samples, failures, owners = [], [], [], []
    cameras = 0
    def create(*args):
        owner = Prefix(*args, measured, events, False, samples)
        owners.append(owner)
        return owner

    def reserve():
        return worker.g1_visibility_trials.reserve_attempt(DIR / ID / "attempt.json",dict(attempt=1,case=ID,**reg))

    original = MuJoCoRGBDCamera._capture
    def limited_camera(*args, **kwargs):
        nonlocal cameras
        if cameras >= 400:
            raise Stop("registered camera request cap")
        cameras += 1
        return original(*args,**kwargs)

    with worker.g1_dual_trials.exclusive_egl(REPO / worker.trials.OLD), worker.bind_scene(row["scene_id"]), worker.g1_visibility_runtime.log_measurements() as measured, worker.observe_sample_failures(failures), patch.object(MuJoCoRGBDCamera,"_capture",limited_camera):
        try:
            capturer.capture(PUBLIC/"plan.json",DIR,reg["batch_sha256"],ID,context=lambda *_:(batch,lock),
                             case_reader=worker.g1_visibility_trials.load_case,episode_factory=create,before_start=reserve)
        finally:
            if (DIR/ID/"attempt.json").exists():
                write(RAW/"owner-evidence.json",dict(events=events,samples=samples,failures=failures,
                      requests=cameras,resets=sum(x.resets for x in owners),grasp=[x.grasp for x in owners],
                      measurements=measured,claim_sha256=sha(DIR/ID/"attempt.json")))

if __name__ == "__main__":
    main(sys.argv[1])
