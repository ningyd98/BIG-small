"""Cold read the committed encoder projection digest before opening physical labels."""
import json
import math
from pathlib import Path
import subprocess
import sys

from project_encoders import HERE, PLAN, checked, report, sha


def main():
    frozen=(HERE/"blind.public.json").read_bytes()
    reproduced=subprocess.check_output([sys.executable,"-B",str(HERE/"project_encoders.py")])
    assert frozen==reproduced
    blind=json.loads(frozen)
    post_dir=HERE.parent/"round-g1-t01-lift-post-evidence-20261129"
    post=json.loads(subprocess.check_output([sys.executable,"-B",str(post_dir/"read_post.py")]))
    assert post==report("t01-lift-post-evidence","post.public.json")
    assert post["step"]==3184 and not post["preview_execution_allowed"]
    windows={}
    phase=report("torsion-shutter-phase","result.public.json")["intervals"]
    axes=report("hold-torsion-axes","manifest.json")
    for name,projection in blind["projections"].items():
        is_control=name=="control"
        end=projection["end"]
        path=Path(axes["directory"] if name in axes["files"] else
                  next(Path(p).parent for p in PLAN["phase_inputs_sha256"]))/(name+".json")
        trace=json.loads(checked(path,projection["source_sha256"]))
        start=3064 if is_control else 3120
        rows=[r for r in trace["rows"] if start<=r["step"]<=end]
        assert [r["step"] for r in rows]==list(range(start,end+1))
        speeds=[(math.hypot(*r["object_velocity"][:3]), math.hypot(*r["object_velocity"][3:])) for r in rows]
        fast=[r["step"] for r,(v,w) in zip(rows,speeds,strict=True) if v>.02 or w>.5]
        if name in phase:
            assert phase[name][0]["fast"]==fast
        windows[name]={"interval":[start,end],"fast_steps":fast,"peak_linear_m_s":max(v for v,w in speeds),
                       "peak_angular_rad_s":max(w for v,w in speeds),"old_alarm_at_3128":phase[name][0]["alarm"] if name in phase else None,
                       "blind_certificate":projection["stable_certificate"]}
    assert not windows["control"]["fast_steps"] and all(windows[k]["fast_steps"] for k in phase)
    assert not windows["x_1_offset_7"]["old_alarm_at_3128"]
    dropout=[]
    for row in report("finger-dropout-solver","result.public.json")["rows"]:
        case=row["cases"]["release_second_half"]
        assert case["side_positive"]==[True,True] and case["contacts"]==[[True,True],[False,False]]
        dropout.append({"step":row["step"],"equivalent_N":case["equivalent_N"]})
    return {"sealed_projection_sha256":sha(frozen),"score_driver_sha256":sha(Path(__file__).read_bytes()),
            "optical_post":post,"native_pixel_label_windows":windows,"half_step_dropout_archive":dropout,
            "decision":"NO_POSITIVE_STABILITY_CERTIFICATE","new_formal_or_native_runs":0}


if __name__=="__main__":
    print(json.dumps(main(),indent=2,ensure_ascii=False))
