"""Check the sealed 0002 scene and exercise fault scheduling on fixed CPU data."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from xml.etree import ElementTree

from compare_motion import HERE, PLAN, digest, run_side


def probe(version):
    run_side(version)
    import numpy as np
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.simulation.models import PhysicalFault, PhysicalFaultType
    from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
    from cloud_edge_robot_arm.contracts import Pose

    config = SimulatorConfig.model_validate(PLAN["runtime_config"])
    scene = PLAN["frozen_scene"]
    model_path = Path(config.model_path).resolve()
    assert digest(model_path) == scene["asset_family_hash"]
    assert not any("file" in elem.attrib or elem.tag == "include" for elem in ElementTree.parse(model_path).iter())
    params = scene["scene_parameters"]["target"]
    def sample(contact):
        b = MuJoCoPhysicsBackend()
        b._total_physics_steps = PLAN["settle_steps"]
        dt = config.physics_dt_s
        b._model = SimpleNamespace(joint=lambda _: SimpleNamespace(id=0,dofadr=[0]),
                                   jnt_qposadr=[0],body_mass=[params["mass_kg"]],
                                   body=lambda _: SimpleNamespace(id=0),
                                   geom=lambda _: SimpleNamespace(friction=[params["friction"]]))
        b._data = SimpleNamespace(time=b.total_physics_steps * dt, qpos=np.zeros(7),
                                  qvel=np.zeros(6), qfrc_applied=np.zeros(6))
        b._set_free_body_pose("object", Pose(**dict(zip(("x","y","z"),params["position"],strict=True))))
        pose = b._data.qpos.tolist()
        parameters = PLAN["fault"]["parameters"]
        b.inject_fault(PhysicalFault(PhysicalFaultType.TARGET_MOTION,parameters))
        assert len(b.fault_records)==1
        forces = []
        while b._target_motion is not None:
            if contact and b.total_physics_steps == PLAN["settle_steps"] + 2:
                b._last_contacts = [SimpleNamespace(geom1="left_finger_geom",geom2="object_geom")]
            b._apply_target_motion()
            forces.append(b._data.qfrc_applied.tolist())
            assert b._data.qpos.tolist()==pose and len(forces)<=241
            b._total_physics_steps += 1
            b._data.time = b.total_physics_steps * dt
        assert forces[0][1] < 0 and all(x==0 for x in forces[-1])
        expected_step = 122 if contact else 360
        assert b.fault_records[-1]["physics_step"] == expected_step
        assert b.fault_records[-1]["reason"] == ("finger_contact" if contact else "scheduled_end")
        return {"start_pose_wxyz":pose, "records":b.fault_records, "force_at_start":forces[0],
                "force_at_close":forces[-1],"fixed_velocity_force_samples":len(forces),
                "forces_sha256":hashlib.sha256(np.asarray(forces,dtype="<f8").tobytes()).hexdigest()}
    return {"nominal":sample(False),"finger_contact":sample(True),"config":config.model_dump(mode="json"),
            "model_path":str(model_path),"xml_sha256":digest(model_path),"external_asset_references":[]}


if __name__ == "__main__":
    if len(sys.argv)==2:
        print(json.dumps(probe(sys.argv[1])))
    else:
        sides={v:json.loads(subprocess.check_output([sys.executable,"-B",__file__,v],text=True)) for v in ("v2","v3")}
        assert sides["v2"]==sides["v3"]
        print(json.dumps({"input_sha256":{f:digest(HERE/f) for f in ["plan.json","compare_fault.py","compare_motion.py","camera_fixture.py"]},
                          "cpu_only":True,"sides":sides},indent=2))
