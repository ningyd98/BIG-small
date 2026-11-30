"""Run production archived-report entry on fully synthetic persisted rows and pool."""
from dataclasses import asdict,replace
from pathlib import Path
import json,tempfile
from tests.test_research_assignments import scene_pool
from tests.test_research_statistics import records
from cloud_edge_robot_arm.datasets.rgbd.models import canonical_json,content_digest
from cloud_edge_robot_arm.research.acceptance import CORE_METHODS,analyze_research_runs
from cloud_edge_robot_arm.research.assignments import build_assignments
from cloud_edge_robot_arm.research.protocol import FrozenProtocol,ProtocolSpec

pool=scene_pool.__wrapped__()
spec=ProtocolSpec(selected_n=600,tcap_s=120,pool_hashes={"formal":content_digest(pool)},model_snapshot_hash="a"*64,
    method_hashes={m:content_digest(m) for m in CORE_METHODS},initial_protocol_hash="b"*64,opportunity_hash="c"*64,recovery_fault_manifest_hash="d"*64)
f=FrozenProtocol(spec=spec,stage="FINAL",content_hash=content_digest({"spec":spec.model_dump(mode="json"),"stage":"FINAL"}))
assigned=build_assignments(f,CORE_METHODS,scene_pool=pool)
template={r.assignment.method_id:r for r in records(1)}
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); pro=root/"protocol";pro.mkdir();runs=root/"runs";runs.mkdir()
    (pro/"protocol.json").write_text(f.model_dump_json());(runs/"pools.json").write_text(canonical_json({"formal":pool}))
    original=dict(schema_version="ced.assignments.v1",protocol_hash=f.content_hash,assignments=[asdict(a) for a in assigned])
    def manifest(m): (runs/"assignments.json").write_text(canonical_json(dict(m,content_hash=content_digest(m))))
    manifest(original);lines=[]
    for a in assigned:
        x=template.get(a.method_id,template["B0"])
        row=replace(x,assignment=a,frozen_tcap_s=120,outcome=replace(x.outcome,safety_assessment="SCOPED_NO_VIOLATION"),
                    provenance=x.provenance.model_copy(update={"run_id":a.assignment_id,"scene_group_id":a.group_id}))
        lines.append(canonical_json(row.to_payload(protocol=f)))
    i=next(i for i,a in enumerate(assigned) if a.method_id=="JOINT")
    for case in ("valid","rehashed_record","rehashed_manifest"):
        if case=="rehashed_record":
            payload=json.loads(lines[i]);payload.pop("content_hash");payload["assignment"]["perturbation_json"]='{"fault_seed":70001}'
            lines[i]=canonical_json(dict(payload,content_hash=content_digest(payload)))
        if case=="rehashed_manifest":
            changed=json.loads(canonical_json(original));changed["assignments"][i]["perturbation_json"]='{"fault_seed":70001}';manifest(changed)
        (runs/"records.jsonl").write_text("\n".join(lines)+"\n")
        out=root/case
        result=analyze_research_runs(runs,pro,out,software_only=True)
        metrics=json.loads((out/"metrics.json").read_text())
        print(case,result["status"],metrics.get("coverage_status"),metrics.get("main_paired_group_denominator"),
              result.get("reasons",result.get("blocking_reasons")),flush=True)
        assert (metrics.get("coverage_status")=="COMPLETE")==(case=="valid")
