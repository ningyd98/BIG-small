"""Materialize the registered content address and exercise the original constructor only."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import os

HERE = Path(__file__).resolve().parent
REG = json.loads((HERE.parent / "registration.public.json").read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("private",type=Path)
    parser.add_argument("--cold", action="store_true")
    args = parser.parse_args()
    private = args.private.resolve()
    source = private / "runtime-source"
    generation = REG["runtime_build_sha256"]
    runtime = private / "builds" / generation / "runtime-source"
    lock = json.loads((source/"runtime-build.json").read_bytes())
    assert sha(source/"runtime-build.json") == generation
    if not args.cold:
        for name,h in {**lock["runtime_files_sha256"],"runtime-build.json":generation}.items():
            assert sha(source/name) == h
            target = runtime/name
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():
                assert sha(target)==h
            else:
                shutil.copyfile(source/name,target)
        env=dict(os.environ,PYTHONPATH=str(runtime)+":"+str(runtime/"src"))
        subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),str(private),"--cold"],
                       check=True,env=env,cwd=runtime)
        return
    from scripts.graduation import g1_complete_worker as worker
    from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
    from scripts.graduation.g1_complete_cv_payload_observation import frozen_red_geometry
    from scripts.graduation.perception_io import pinned
    p=private/"batch/b03-q"
    ac=pinned(p/"allocation.json",REG["allocation_sha256"])
    audit=json.loads((p/"instance/reset-observed.json").read_bytes())
    episode=audit[-1]["episode_id"]
    scene=ac["case"]["scene_id"]
    assert worker.native_reset_ids(audit,scene,episode)==(scene,episode)
    identity=bind_allocation((p/"allocation.json").read_bytes(),allocation_sha256=REG["allocation_sha256"],
          generation_sha256=generation,calibration_sha256=ac["calibration_sha256"],asset_sha256=ac["asset_sha256"],
          reset_scene_id=scene,reset_episode_id=episode)
    asset=runtime/ac["geometry"]["asset_path"]
    worker.check_tree(runtime,lock["runtime_files_sha256"],inherited=True)
    for bad in [lambda:pinned(runtime/"runtime-build.json","0"*64),lambda:frozen_red_geometry(source,asset)]:
        try: bad()
        except ValueError as exc: assert "SHA256 mismatch" in str(exc)
        else: raise AssertionError("incorrect generation accepted")
    # Reuse the original owner's measured setup record solely to reconstruct its initialization.
    inputs=json.loads((p/"instance/run.json").read_bytes())["development_environment"]
    assert "NVIDIA" in inputs["renderer"]
    assert worker.ROOT==runtime and ac["case"]["view"]=="nominal"
    cert=worker.LocalClearance(ac["geometry"],asset,Path(ac["calibration_directory"]),
        calibration_sha256=ac["calibration_sha256"],isolated_scene=True,optical_identity=identity)
    try:
        result=dict(registered_generation=generation,members=len(lock["runtime_files_sha256"]),
                    actual_parent=runtime.parent.name,old_parent=source.parent.name,
                    identity=episode,constructor_passed=True,wrong_parent_rejected=True,
                    wrong_digest_rejected=True,robot_raster_uninitialized=cert.robot_raster is None,
                    red_geometry_loaded=cert.red_geometry is not None,new_reset=0,new_exposure=0,new_physics=0)
    finally:
        cert.close()
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__": main()
