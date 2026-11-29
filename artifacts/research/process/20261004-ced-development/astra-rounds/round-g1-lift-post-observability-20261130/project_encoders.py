"""Project only time-indexed robot encoders, with separate identities for each source."""
import ast
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE/"plan.json").read_bytes())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(path, pin):
    raw = Path(path).read_bytes()
    if sha(raw) != pin:
        raise ValueError(f"source drift: {path}")
    return raw


def report(round_name, name):
    p = HERE.parent/f"round-g1-{round_name}-20261129"/name
    return json.loads(checked(p,PLAN["reports_sha256"][str(p.relative_to(Path.cwd()))]))


def validate(packet, expected):
    for key in ("runtime","source_sha256","case","first","last"):
        if packet[key] != expected[key]:
            raise ValueError(key)
    for step,row in zip(range(packet["first"],packet["last"]+1),packet["rows"],strict=True):
        if set(row)!={"step","q","dq"} or step != row["step"]:
            raise ValueError("projection fields or clock")
        for key in ("q","dq"):
            values=np.asarray(row[key])
            if values.shape!=(9,) or not np.isfinite(values).all():
                raise ValueError("invalid nine-axis vector")


def project(path, pin, runtime, last):
    source=json.loads(checked(path,pin))
    expected={"runtime":runtime,"case":path.stem,"source_sha256":pin,"first":3064,"last":last}
    rows=[{k:row[k] for k in ("step","q","dq")} for row in source["rows"] if row["step"]<=last]
    packet={**expected,"rows":rows}
    validate(packet,expected)
    return packet,expected


def main():
    checked(HERE/"plan.md",PLAN["plan_md_sha256"])
    for section in ("reports_sha256","post_inputs_sha256","phase_inputs_sha256"):
        for path,pin in PLAN[section].items():
            checked(path,pin)
    manifests=report("hold-torsion-axes","manifest.json")
    runtime=Path(report("hold-torsion-axes","plan.json")["runtime"]).parent.name
    sources={Path(manifests["directory"])/(k+".json"):v for k,v in manifests["files"].items()
             if k in ("control","x_1_0.84","x_-1_0.84")}
    sources.update({Path(k):v for k,v in PLAN["phase_inputs_sha256"].items()})
    base,identity=project(next(p for p in sources if p.stem=="control"),manifests["files"]["control"],runtime,3184)
    summary={}
    def vec(rows,key):
        return np.asarray([r[key] for r in rows])
    for path,pin in sources.items():
        packet,_=project(path,pin,runtime,3184 if path.stem=="control" else 3128)
        rows=packet["rows"]
        delta={}
        for field in ("q","dq"):
            diff=np.abs(vec(rows,field)-vec(base["rows"][:len(rows)],field))
            delta[field]={"max_arm":float(diff[:,:7].max()),"max_finger":float(diff[:,7:].max()),
                          "arm_last":float(diff[-1,:7].max()),"finger_last":float(diff[-1,7:].max())}
        summary[path.stem]={"projection_sha256":sha(json.dumps(packet,sort_keys=True,allow_nan=False).encode()),
                            "source_sha256":pin,"end":rows[-1]["step"],"endpoints":len(rows),
                            "abs_difference_from_control":delta,"stable_certificate":"UNKNOWN"}
    bad_cases={"wrong_build":{**base,"runtime":"other"},"wrong_identity":{**base,"case":"other"},
               "missing_last":{**base,"rows":base["rows"][:-1]},
               "duplicate":{**base,"rows":[base["rows"][0],*base["rows"][:-1]]},
               "clock":{**base,"rows":[{**base["rows"][0],"step":0},*base["rows"][1:]]},
               "truth_field":{**base,"rows":[{**base["rows"][0],"object_velocity":[]},*base["rows"][1:]]}}
    rejected=[]
    for name,bad in bad_cases.items():
        try:
            validate(bad,identity)
        except ValueError:
            rejected.append(name)
        else:
            raise AssertionError(name)
    classes={}
    for file in PLAN["post_inputs_sha256"]:
        if file.endswith(("/contracts/models.py","/evidence/conditions.py")):
            for node in ast.parse(Path(file).read_bytes()).body:
                if isinstance(node,ast.ClassDef) and node.name in ("RobotState","OnlineEvidenceSnapshot"):
                    classes[node.name]=[x.target.id for x in node.body if isinstance(x,ast.AnnAssign)]
    assert set(classes)=={"RobotState","OnlineEvidenceSnapshot"}
    # Change of origin puts point A at zero; rotate the coordinate frame to align AB with x.
    def point_matrix(r):
        x,y,z=r
        skew=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
        return np.hstack((np.eye(3),-skew))
    two=np.vstack([point_matrix((0,0,0)),point_matrix((1,0,0))])
    spin=np.array([0,0,0,1,0,0])
    assert np.linalg.matrix_rank(two)==5 and np.all(two@spin==0)
    assert np.linalg.matrix_rank(np.vstack([two,point_matrix((0,1,0))]))==6
    return {"plan_sha256":sha((HERE/"plan.json").read_bytes()),"driver_sha256":sha(Path(__file__).read_bytes()),
            "native_projection_build":runtime,"online_build":next(Path(p).parents[1].name for p in PLAN["post_inputs_sha256"] if p.endswith("runtime-build.json")),
            "post_contract_fields":classes,"order":["seven arm joints (rad, rad/s)","two fingers (m, m/s)"],
            "projections":summary,"two_ideal_no_slip_points":{"rank":5,"null_mode_at_first_point":spin.tolist(),
                         "null_mode_point_velocities":(two@spin).tolist(),"noncollinear_third_point_rank":6},
            "negative_controls_rejected":rejected,"angular_speed_upper_bound":None,
            "encoder_resolution_or_error_bound_registered":False,"actual_budget":PLAN["actual_budget"]}


if __name__=="__main__":
    print(json.dumps(main(),ensure_ascii=False,indent=2))
