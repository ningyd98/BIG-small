"""Zero-step callback controls with the registered MotionTarget type."""
from bench_reference import TerminalReference
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.mujoco.motion_controller import MotionTarget
from cloud_edge_robot_arm.simulation.mujoco.visual_servo import VisualServoSession
import math
p=Pose(x=.444,y=.004,z=.045)
target=MotionTarget(p,(0.,1.,0.,0.))
def test_reference():
    sample=[0,(p.x,p.y,p.z+.021),True,True]
    ref=TerminalReference(p,lambda:tuple(sample));session=VisualServoSession(ref)
    value=session.sample(target);assert value==target
    sample[:2]=[8,(p.x,p.y,p.z+.012)]
    value=session.sample(value);assert math.isclose(value.position.z,p.z+.0045)
    for i in range(1,18):
        sample[0]+=8
        value=session.sample(value)
        assert math.isclose(value.position.z,p.z+max(0,.0045-i*.01/30))
        assert value.orientation_wxyz==target.orientation_wxyz
    for invalid in [(sample[0]+1,sample[1],True,True),(sample[0]+8,sample[1],False,True),(sample[0]+8,sample[1],True,False),(sample[0]+8,(math.nan,0,0),True,True)]:
        sample[:]=invalid
        try:session.sample(value)
        except ValueError:pass
        else:raise AssertionError(invalid)
if __name__=='__main__':test_reference();print('PASS')
