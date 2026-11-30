import json
from cloud_edge_robot_arm.research.native_collection_application import NativeCollectionApplication,_live
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend

def refused(f):
    try:f()
    except (TypeError,ValueError,RuntimeError) as e:return str(e)
    raise AssertionError("unexpected acceptance")

def absent_backend():
    b=MuJoCoPhysicsBackend()
    with b.enforce_execution_guard(lambda boundary:None):
        raise AssertionError("uninitialized backend accepted")
print(json.dumps(dict(live=refused(lambda:_live(object.__new__(NativeCollectionApplication))),
                      startup=refused(NativeCollectionApplication),backend=refused(absent_backend))))
