"""Read a prepare-only derived tree using an external, content-addressed receipt."""
import re
from pathlib import Path
from dataclasses import dataclass

from scripts.graduation.g1_training_owner_issue import PreparedTrainingHandoff

from scripts.graduation.g1_formal_runtime import check_tree
from scripts.graduation.perception_io import pinned, sha

PARENT = "4a1576203e6082968d4e5e140df3996e41235c84e1276a545017e96fff971065"
INDEX = "f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125"


def candidate_sources(tree, receipt_sha, slot):
    tree = Path(tree).resolve()
    if tree.name != "runtime-source" or tree.parent.parent.name != "builds" or slot not in ("fit-a","fit-b"):
        raise ValueError("candidate tree or role differs")
    if (type(receipt_sha) is not str or not re.fullmatch("[0-9a-f]{64}", receipt_sha)
            or Path(__file__).resolve() != tree/"scripts/graduation/g1_training_candidate.py"):
        raise ValueError("candidate receipt or imported runtime differs")
    receipt = pinned(tree.parents[2]/"derivations"/(receipt_sha+".json"), receipt_sha)
    generation = tree.parent.name
    lock = pinned(tree/"runtime-build.json", generation)
    source = tree/"training/issuance"
    index = pinned(source/"startup-protocols/train-supervised-fit/index.json", INDEX)
    if (receipt["schema"] != "g1.training.nonexecuting-derivation.v1"
            or receipt["candidate_sha256"] != generation or receipt["parent_sha256"] != PARENT
            or receipt["index_sha256"] != INDEX or receipt["slots"] != index["cases"]
            or lock["schema"] != "g1.training.single-runtime-candidate.v1"
            or lock["parent_runtime_build_sha256"] != PARENT or lock["dispatch_ready"] is not False):
        raise ValueError("candidate derivation, release boundary or slot order differs")
    check_tree(tree, lock["runtime_files_sha256"])
    pinned(source/"parent-runtime-build.json", PARENT)
    if index["runtime_build_sha256"] != PARENT:
        raise ValueError("issuance belongs to a different parent")
    registration = pinned(source/"registration.json", index["registration_sha256"])
    batch = pinned(source/"batches/train-supervised-fit/allocation.json", index["batch_sha256"])
    entry, = (r for r in index["cases"] if r["case"] == slot)
    relative = source/"startup-protocols/train-supervised-fit"/entry["protocol_file"]
    protocol = pinned(relative, entry["sha256"])
    row, = (r for r in batch["cases"] if r["id"] == slot)
    if (row["slot"] != entry["slot"] or protocol["case"] != slot
            or protocol["allocation_sha256"] != row["allocation_sha256"]
            or protocol["batch_sha256"] != index["batch_sha256"]
            or protocol["registration_sha256"] != index["registration_sha256"]
            or protocol["runtime_build_sha256"] != PARENT or registration["runtime_build_sha256"] != PARENT
            or sha(tree/"training/calibration/manifest.json") != registration["calibration_sha256"]):
        raise ValueError("candidate training parents differ")
    allocation_path = source/"batches/train-supervised-fit"/row["allocation_file"]
    pinned(allocation_path, row["allocation_sha256"])
    return lock, source, relative, allocation_path


@dataclass(frozen=True)
class CandidateTrainingHandoff(PreparedTrainingHandoff):
    candidate_sha256: str
    derivation_sha256: str

    def receipt(self):
        parent = super().receipt()
        return {**parent, "issuance_parent_generation": parent["generation"],
                "generation": self.candidate_sha256, "derivation_sha256": self.derivation_sha256,
                "dispatch_ready": False}


def prepare_candidate(tree, receipt_sha, slot, *, optical_batch_sha256=None):
    from scripts.graduation.g1_training_task_factory import PreparedTrainingTask
    _, source, protocol, allocation = candidate_sources(tree,receipt_sha,slot)
    index = pinned(source/"startup-protocols/train-supervised-fit/index.json", INDEX)
    handoff = CandidateTrainingHandoff(Path(tree).resolve(), allocation, allocation.read_bytes(),
                                      index["batch_sha256"], index["registration_sha256"],
                                      Path(tree).resolve().parent.name, receipt_sha)
    prepared = PreparedTrainingTask(protocol.read_bytes(), protocol, handoff)
    if optical_batch_sha256 is not None:
        from scripts.graduation.g1_training_external_prepare import read_external
        return read_external(prepared, optical_batch_sha256)
    return prepared
