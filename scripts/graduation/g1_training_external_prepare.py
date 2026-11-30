"""External, reproducible optical preparation. No worker, lease or dispatch capability."""
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from scripts.graduation.g1_training_task_factory import PreparedTrainingTask
from scripts.graduation.g1_training_candidate import CandidateTrainingHandoff
from cloud_edge_robot_arm.research.training_measurement_contract import descriptor, measurement_digest


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def documents(parent, lock):
    allocation = json.loads(parent.handoff.allocation_bytes)
    protocol = json.loads(parent.protocol_bytes)
    generation = parent.handoff.candidate_sha256
    parent_allocation = digest(parent.handoff.allocation_bytes)
    parent_protocol = digest(parent.protocol_bytes)
    shared = dict(dispatch_ready=False, attempts_authorized=0, parent_allocation_sha256=parent_allocation,
                  parent_protocol_sha256=parent_protocol, parent_runtime_build_sha256=allocation["runtime_build_sha256"],
                  runtime_build_sha256=generation)
    inventory = lock["runtime_files_sha256"]
    effective = {name: inventory[name] for name in allocation["sources_sha256"]}
    allocation.update(shared, schema="g1.training.optical-prepare-allocation.v1",
                      case={**allocation["case"],"attempts":0}, sources_sha256=effective,runtime_source_inventory_sha256=generation)
    allocation_bytes = encode(allocation)
    protocol.update(shared, schema="g1.training.optical-prepare-protocol.v1",
                    allocation_sha256=digest(allocation_bytes),
                    parent_measurement_sha256=measurement_digest(descriptor(parent.protocol_bytes)))
    protocol["backend"] = {**protocol["backend"], "source_sha256":inventory[protocol["backend"]["source"]]}
    protocol_bytes = encode(protocol)
    return allocation_bytes,protocol_bytes,measurement_digest(descriptor(protocol_bytes))


@dataclass(frozen=True)
class OpticalHandoff(CandidateTrainingHandoff):
    def receipt(self):
        receipt = super().receipt()
        doc = json.loads(self.allocation_bytes)
        return {**receipt, "issuance_parent_generation":doc["parent_runtime_build_sha256"],
                "parent_allocation_sha256":doc["parent_allocation_sha256"], "attempts_authorized":0,
                "dispatch_ready":False}


@dataclass(frozen=True)
class OpticalPreparation(PreparedTrainingTask):
    def verify_job(self, job):
        raise ValueError("external optical preparation cannot authorize a worker job")


def read_external(parent, batch_sha):
    from scripts.graduation.perception_io import pinned
    from scripts.graduation.g1_training_clearance_factory import clearance_sources
    from scripts.graduation.g1_training_candidate import candidate_sources
    tree = parent.handoff.runtime_root
    slot = json.loads(parent.protocol_bytes)["case"]
    lock, _, _, _ = candidate_sources(tree,parent.handoff.derivation_sha256,slot)
    if not isinstance(batch_sha,str) or len(batch_sha)!=64 or any(c not in "0123456789abcdef" for c in batch_sha):
        raise ValueError("invalid external batch SHA")
    root = tree.parents[2]/"optical-preparations"
    index = pinned(root/(batch_sha+".json"),batch_sha)
    if (index["schema"]!="g1.training.optical-prepare-batch.v1" or index["dispatch_ready"] is not False
            or index["generation"]!=parent.handoff.candidate_sha256
            or index["derivation"]!=parent.handoff.derivation_sha256 or
            [row["slot"] for row in index["slots"]] != ["fit-a","fit-b"]):
        raise ValueError("foreign external batch or runtime")
    # Validate both members, including the member the current caller did not select.
    from scripts.graduation.g1_training_candidate import prepare_candidate
    selected=None
    for row in index["slots"]:
        other=parent if row["slot"]==slot else prepare_candidate(tree,parent.handoff.derivation_sha256,row["slot"])
        a,p,m=documents(other,lock)
        if row!={"slot":row["slot"],"allocation_sha256":digest(a),"protocol_sha256":digest(p),"measurement_sha256":m}:
            raise ValueError("external slot commitment differs")
        ap=root/(digest(a)+".json");pp=root/(digest(p)+".json")
        if ap.read_bytes()!=a or pp.read_bytes()!=p:
            raise ValueError("external preparation bytes differ")
        clearance_sources(tree,a,digest(a))
        if row["slot"]==slot:
            handoff=OpticalHandoff(tree,ap,a,batch_sha,parent.handoff.registration_sha256,
                                   parent.handoff.candidate_sha256,parent.handoff.derivation_sha256)
            selected=OpticalPreparation(p,pp,handoff).for_measurement(m)
    return selected
