"""Frozen software-only raw records; no runtime, remote call or formal score."""
import json
from dataclasses import replace
from tests.test_research_assignments import scene_pool, frozen
from tests.test_research_statistics import records
from cloud_edge_robot_arm.research.assignments import build_assignments
from cloud_edge_robot_arm.research.metrics import compute_research_metrics
from cloud_edge_robot_arm.research.acceptance import evaluate_goals
from cloud_edge_robot_arm.datasets.rgbd.models import canonical_json

pool=scene_pool.__wrapped__()
protocol=frozen(pool)
assignments=build_assignments(protocol,("B0","JOINT"),scene_pool=pool)
templates={r.assignment.method_id:r for r in records(1)}
rows=[]
for a in assignments:
    x=templates[a.method_id]
    rows.append(replace(x,assignment=a,provenance=x.provenance.model_copy(update=dict(run_id=a.assignment_id,scene_group_id=a.group_id)),
                        outcome=replace(x.outcome,safety_assessment="SCOPED_NO_VIOLATION"),frozen_tcap_s=120))
j=next(i for i,x in enumerate(rows) if x.assignment.method_id=="JOINT")
a=rows[j].assignment
def mutate(name):
    result=rows[:]
    if name=="valid":return result
    if name=="reordered":return result[::-1]
    if name=="partial":
        result[j]=replace(rows[j],outcome=replace(rows[j].outcome,safety_assessment="PARTIAL"))
    elif name=="unknown_request":
        result[j]=replace(rows[j],costs=rows[j].costs.model_copy(update={"remote_model_requests":None}))
    elif name=="duplicate_physical":
        for i,x in enumerate(result):
            if x.assignment.group_id==a.group_id:
                sc=json.loads(x.assignment.scene_payload_json)
                sc['scene_parameters']=pool[1]["scene"]["scene_parameters"]
                result[i]=replace(x,assignment=replace(x.assignment,scene_payload_json=canonical_json(sc)))
    else:
        sc=json.loads(a.scene_payload_json)
        if name=="camera": sc['scene_parameters']['camera']='different'
        if name=="seed":sc['seed']+=3
        changes={"camera":dict(scene_payload_json=canonical_json(sc)),
                 "seed":dict(physics_seed=sc["seed"],scene_payload_json=canonical_json(sc)),
                 "foreign_protocol":dict(protocol_hash="1"*64),
                 "perturbation":dict(perturbation_json='{"noise_m":0.07}')}[name]
        result[j]=replace(rows[j],assignment=replace(a,**changes))
    return result
for name in ("valid","reordered","camera","perturbation","foreign_protocol","duplicate_physical","seed","partial","unknown_request"):
    try:
        metrics=compute_research_metrics(mutate(name),(),(),software_only=True)
        v=next(row for row in evaluate_goals(metrics,protocol,software_only=True) if row.goal_id=="G2")
        print(name,v.status,{k:e["denominator"] for k,e in metrics["effects"].items() if k in ("G2_REQUESTS","G2_SUCCESS","G2_SAFETY")},flush=True)
    except ValueError as exc:print(name,"REJECTED",str(exc),flush=True)
