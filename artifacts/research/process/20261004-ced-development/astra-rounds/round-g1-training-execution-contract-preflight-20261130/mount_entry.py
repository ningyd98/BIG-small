"""Deploy a native-owner-aware V2 from its exact historical source; recording remains unchanged."""
def mount(data):
    s=data.decode()
    def once(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError("unexpected original V2 source: "+a)
        s=s.replace(a,b)
    once('    if isinstance(backend, MuJoCoPhysicsBackend):\n        raise ValueError("training owner not registered for physical dispatch")',
         '''    native_robot = None
    if isinstance(backend, MuJoCoPhysicsBackend):
        from scripts.graduation.g1_training_live_session import verified_v2_robot
        native_robot = verified_v2_robot(backend, role, case, episode_id, session, read_exposure)''')
    once('result = _registered(backend, role, case, episode_id, session, trace, read_exposure)',
         'result = _registered(backend, role, case, episode_id, session, trace, read_exposure, native_robot)')
    once('def _registered(backend, role, case, episode_id, session, trace, read_exposure):',
         'def _registered(backend, role, case, episode_id, session, trace, read_exposure, native_robot):')
    once('    robot = _TrainingRobot(backend)\n    robot.reference = TrainingReference','    reference = TrainingReference')
    for attr in ('endpoint','session','start_step','start_time'):once('    robot.reference.'+attr,'    reference.'+attr)
    once('        with robot.visual_servo(session):',
         '''        if native_robot is not None:
            # The original SkillExecutor and optical session already own this robot.
            return native_robot._move("APPROACH", Pose(**dict(zip("xyz", endpoint))), timeout_ms=10000,
                                      tcp_velocity=.15, acceleration=.5, details={"object_id":"object"},
                                      servo_controller=TrainingController(backend, reference))
        robot = _TrainingRobot(backend)
        robot.reference = reference
        with robot.visual_servo(session):''')
    return s.encode()
