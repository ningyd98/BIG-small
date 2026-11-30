"""Caller-owned, single-episode diagnostic evidence. No actuator or camera calls."""
from copy import deepcopy
from dataclasses import dataclass, field
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend


@dataclass
class TrainingTrace:
    identity: dict = field(default_factory=dict)
    states: list = field(default_factory=list)
    commands: list = field(default_factory=list)
    feedback: list = field(default_factory=list)
    terminal: dict = field(default_factory=dict)
    evidence_errors: list = field(default_factory=list)

    def bind(self, backend, role, case, episode_id):
        if self.identity:
            raise ValueError("fresh caller-owned training trace required")
        self.identity = dict(role=role, case=case, requested_episode=episode_id,
                             source="native_backend" if type(backend) is MuJoCoPhysicsBackend else "test_or_unverified_backend",
                             **self.clock(backend))
        self._first_command = len(backend.command_records)
        self._bound = False

    @staticmethod
    def clock(backend):
        return dict(episode_id=backend._episode_id, physics_step=backend.total_physics_steps,
                    sim_time_s=backend.get_sim_time())

    def capture(self, backend):
        clock = self.clock(backend)
        obs = backend.current_physics_observation()
        if any(getattr(obs, key) != value for key, value in clock.items()):
            raise ValueError("training evidence observation clock mismatch")
        names = ("joint_positions_rad", "joint_velocities_rad_s", "finger_positions_m",
                 "finger_velocities_m_s", "object_geom_position_m",
                 "object_geom_rotation_row_major", "contact_pairs", "tcp_position_m")
        if self.states and clock["physics_step"] != self.states[-1]["physics_step"] + 1:
            self.evidence_errors.append("observation grid discontinuity")
        self.states.append(dict(**clock, **{k: getattr(obs,k) for k in names}))

    def start_sampling(self, backend):
        self._bound = True
        self.commands.append(deepcopy(backend.command_records[-1]))
        self.capture(backend)

    def sample_wrapper(self, backend, sample):
        def tracked(target):
            event = dict(**self.clock(backend), outcome="started", frame_id=None)
            self.feedback.append(event)
            try:
                result = sample(target)
            except BaseException as error:
                event.update(outcome="rejected", reason=f"{type(error).__name__}:{error}")
                raise
            event.update(outcome="returned", target=result.position.model_dump())
            return result
        return tracked

    def finish(self, backend, session):
        # When a post-step guard throws, normal observe_step was never reached.
        # Preserve the primary failure even if a diagnostic read is unavailable.
        try:
            if self._bound and (not self.states or
                                self.states[-1]["physics_step"] != backend.total_physics_steps):
                self.capture(backend)
        except Exception as error:
            self.evidence_errors.append(f"{type(error).__name__}:{error}")
        try:
            self.commands.extend(backend.command_records[self._first_command:])
            self.terminal.update(**self.clock(backend), servo_reason=getattr(session,"terminal_reason",None))
        except Exception as error:
            self.evidence_errors.append(f"{type(error).__name__}:{error}")
