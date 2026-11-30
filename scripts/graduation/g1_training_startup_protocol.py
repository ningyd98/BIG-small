"""Development-only protocol publisher and non-consuming training startup factory."""
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from scripts.graduation import g1_training_owner_issue as issue
from scripts.graduation.perception_io import pinned,sha

PLAN=issue.registry.ROUNDS/"round-g1-training-startup-protocol-20261130/plan.json"
PLAN_SHA="da0bc93107a726c44077ea450debf9394f10983bdf005be6a97c237a67bb6748"
OWNER_SOURCE=Path("scripts/graduation/g1_training_borrowed_owner.py")
FIELDS=Path("src/cloud_edge_robot_arm/research/native_collection_task_parameters.py")
RUNTIME=Path("scripts/graduation/g1_training_startup_runtime.py")


def _directory(repo):
    return repo/issue.registry.PRIVATE/"startup-protocols"/issue.LABEL


def _parents(repo,generation,registration,batch_sha,label):
    plan=pinned(repo/PLAN,PLAN_SHA)
    folder=repo/issue.registry.PRIVATE/"batches"/label
    issue.require(label==issue.LABEL,"foreign startup label")
    issue.require(batch_sha==plan["inputs"][str(issue.registry.PRIVATE/"batches"/label/"allocation.json")],
                  "unregistered parent batch")
    batch=pinned(folder/"allocation.json",batch_sha)
    issue.require(batch["runtime_build_sha256"]==generation and batch["registration_sha256"]==registration,
                  "foreign startup generation or owner")
    return plan,batch


def _prepare(repo,plan,batch,row,batch_sha,issued=None):
    h=issue.prepare_worker(repo,generation=batch["runtime_build_sha256"],registration=batch["registration_sha256"],
        label=batch["label"],calibration=batch["calibration_sha256"],batch_sha=batch_sha,case_id=row["id"],
        case_sha=row["allocation_sha256"])
    sources=plan["inputs"]
    template=next(k for k in sources if "train-radial30" in k)
    placement=next(k for k in sources if k.endswith("handoff-physics-preregistration.json"))
    file_digest=sha(repo/FIELDS)
    req=dict(allocation_path=str(h.allocation_path),allocation_sha256=row["allocation_sha256"],
             owner_module=str(repo/OWNER_SOURCE),owner_sha=sources[str(OWNER_SOURCE)],
             fields_module=str(repo/FIELDS),fields_sha=file_digest,template=str(repo/template),
             placement_source=str(repo/placement))
    if issued is not None:req["issued_protocol"]=str(issued)
    p=subprocess.run([sys.executable,"-I","-S","-B",str(repo/RUNTIME)],cwd=h.runtime_root,
                     input=json.dumps(req),text=True,capture_output=True)
    if p.returncode:raise ValueError("isolated startup preparation failed: "+p.stderr.strip())
    result=json.loads(p.stdout)
    return dict(result,schema="g1.development.training-startup.v1",case=row["id"],slot=row["slot"],
                allocation_sha256=row["allocation_sha256"],batch_sha256=batch_sha,
                registration_sha256=batch["registration_sha256"],calibration_sha256=batch["calibration_sha256"],
                startup_plan_sha256=PLAN_SHA,template_sha256=sources[template],placement_sha256=sources[placement],
                management_sources={str(k):sha(repo/k) for k in [OWNER_SOURCE,FIELDS,RUNTIME,Path(__file__).relative_to(repo)]}),h


def issue_protocols(repo,generation,registration,batch_sha,label):
    plan,batch=_parents(repo,generation,registration,batch_sha,label)
    files={};entries=[]
    for row in batch["cases"]:
        spec,_=_prepare(repo,plan,batch,row,batch_sha)
        name=row["id"]+"/protocol.json"
        files[name]=issue.encoded(spec)
        entries.append(dict(case=row["id"],slot=row["slot"],protocol_file=name,sha256=issue.digest(files[name])))
    files["index.json"]=issue.encoded(dict(schema="g1.training.startup-index.v1",cases=entries,
                    batch_sha256=batch_sha,registration_sha256=registration,runtime_build_sha256=generation))
    folder=_directory(repo)
    issue._publish(folder,files)
    issue._same_files(folder,files)
    return issue.digest(files["index.json"])


@dataclass(frozen=True)
class PreparedStartup:
    protocol_bytes: bytes
    protocol_path: Path
    handoff: issue.PreparedTrainingHandoff

    def compile_task(self,issued_at,deadline_at):
        """Compile the validated task body against supplied clock values; this does not sign an action."""
        from cloud_edge_robot_arm.contracts import TaskContract
        protocol=json.loads(self.protocol_bytes)
        return TaskContract(task_id=protocol['fixed']['task_id'],timestamp=issued_at,issued_at=issued_at,
                            valid_until=deadline_at,**protocol["contract_fields"])


def from_training_startup(repo,*,generation,registration,batch_sha,label,case,index_sha,protocol_sha):
    plan,batch=_parents(repo,generation,registration,batch_sha,label)
    issue.require(case in issue.registry.ORDER,"foreign startup case")
    folder=_directory(repo)
    index=pinned(folder/"index.json",index_sha)
    issue.require(index["runtime_build_sha256"]==generation and index["registration_sha256"]==registration
            and index["batch_sha256"]==batch_sha and [r["case"] for r in index["cases"]]==list(issue.registry.ORDER),
            "startup index parent or order differs")
    row,=[r for r in batch["cases"] if r["id"]==case]
    entry,=[r for r in index["cases"] if r["case"]==case]
    issue.require(entry==dict(case=case,slot=row["slot"],protocol_file=case+"/protocol.json",sha256=protocol_sha),
                  "cross-slot startup identity")
    path=folder/entry["protocol_file"]
    pinned(path,protocol_sha)
    expected,h=_prepare(repo,plan,batch,row,batch_sha,issued=path)
    data=path.read_bytes()
    issue.require(data==issue.encoded(expected) and issue.digest(data)==protocol_sha,"startup protocol differs")
    return PreparedStartup(data,path,h)
