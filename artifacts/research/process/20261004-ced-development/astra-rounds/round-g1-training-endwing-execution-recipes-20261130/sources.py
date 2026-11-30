import json,sys
from pathlib import Path
round_dir=Path(__file__).resolve().parent
prior=round_dir.parent/"round-g1-training-execution-schema-worker-20261130"
build=json.loads((prior/"build.json").read_bytes())
batch=json.loads((prior/"batch.json").read_bytes())["batch_sha256"]
root=Path("experiments/results/g1-training-execution-schema-worker-20261130").resolve()
tree=root/"builds"/build["generation"]/"runtime-source"
sys.path[:0]=[str(tree),str(tree/"src"),str(tree/"training/site")]
from cloud_edge_robot_arm.research import native_calibration_collection as nc
from cloud_edge_robot_arm.research import native_collection_grounding as grounding
from cloud_edge_robot_arm.vision.native_calibration import NativeGeometryRegistration,required_native_source_paths
from scripts.graduation.g1_training_execution_contract import request_for_slot
from scripts.graduation import g1_dual_asset as asset
