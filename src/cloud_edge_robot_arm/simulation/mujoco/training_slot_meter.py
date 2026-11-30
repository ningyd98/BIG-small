"""Owner-thread, single-use development resource accounting. Confers no release."""
from functools import wraps
import math
import os
from threading import get_ident
from time import monotonic


class TrainingSlotMeter:
    def __init__(self, slot, limits, check_owner):
        if slot not in ("fit-a", "fit-b") or set(limits) != {"reset", "physics", "capture", "render"}:
            raise ValueError("invalid training slot or limits")
        if limits["reset"] != 1 or any(type(v) is not int or v < 0 for v in limits.values()):
            raise ValueError("invalid training resource limits")
        self.slot = slot
        self._limits = dict(limits)
        self._counts = dict.fromkeys(limits, 0)
        self._returned = dict.fromkeys(limits, 0)
        self._reservations = {}
        self._batch = False
        self._owner = check_owner
        self._thread = get_ident()
        self._pid = os.getpid()
        self._stages = None
        self._deadline = None
        self._measurement_skill = None
        self._measurement_timeout = None
        self._measurement_physics_end = None
        self._journal = None
        self._journal_error = None
        self.stop_reason = None
        self._window_end = None
        self._prefix_started = False
        self._approach_start = None
        self._last_feedback = None

    @classmethod
    def for_job(cls, protocol, commitments, settings, job, worker, fencing, model_path, check_owner, *, enforce_stages=False):
        from pathlib import Path
        from .training_slot_journal import TrainingSlotJournal

        check_owner()
        slot = settings["registered_training_slot"]
        if (protocol["case"] != slot or job.reproducibility_hash != protocol["allocation_sha256"]
                or (job.manifest_id, job.reproducibility_hash) != (commitments.protocol_sha256, commitments.allocation_sha256)
                or job.run_id != protocol["fixed"]["run_id"] or job.max_attempts != 1
                or fencing is None or tuple(fencing[:5]) != (
                    job.job_id, job.run_id, worker.worker_id, job.lease_id, 1)):
            raise ValueError("registered allocation or live fencing differs")
        tree = next((p for p in Path(model_path).resolve().parents if p.name == "runtime-source"), None)
        if tree is None:
            raise ValueError("registered runtime root missing")
        identity = dict(slot=slot, allocation_sha256=job.reproducibility_hash,
                        protocol_sha256=job.manifest_id, runtime_generation=tree.parent.name,
                        parent_generation=protocol.get("parent_runtime_build_sha256",protocol["runtime_build_sha256"]),
                        derivation=settings.get("registered_training_derivation"),
                        job=job.job_id, run=job.run_id, worker=worker.worker_id,
                        lease=job.lease_id, attempt=1, acquired_at=str(fencing[5]))
        meter = cls(slot, protocol["training_resource_limits"], check_owner)
        if enforce_stages:
            meter.bind_stages(protocol["training_stage_limits"], protocol["training_wall_seconds"])
            mode = protocol.get("training_debit_mode", "per_operation_v1")
            if mode not in ("stage_reserve_v2", "per_operation_v1"):
                raise ValueError("unknown training accounting format")
            meter._batch = mode == "stage_reserve_v2"
            identity["debit_mode"] = mode
            identity.update(stage_limits=meter._stages.limits, wall_seconds=meter._stages.wall_seconds)
        meter._journal = TrainingSlotJournal.begin(protocol["training_resource_ledger_directory"],
                                                   identity, meter._limits)
        return meter

    def bind_stages(self, stage_limits, wall_seconds):
        from .training_stage_budget import TrainingStageBudget
        if self._stages is not None or self.stop_reason is not None or any(self._counts.values()):
            raise ValueError("already used training meter")
        self._stages = TrainingStageBudget(stage_limits, self._limits, wall_seconds)
        self._deadline = monotonic() + wall_seconds

    def enter_stage(self, phase):
        if self._stages is not None:
            self.check()
            try:
                self._stages.advance(phase)
            except ValueError:
                self.reject("training stage order changed")

    def receipt(self):
        return dict(slot=self.slot, limits=self._limits.copy(), used=self._counts.copy(),
                    returned=self._returned.copy(), reserved={k:v.copy() for k,v in self._reservations.items()},
                    stages=None if self._stages is None else {k:v.copy() for k,v in self._stages.used.items()},
                    stop=self.stop_reason, window_end=self._window_end, journal_error=self._journal_error)

    def stop(self, reason):
        if self.stop_reason is None:
            self.stop_reason = reason
            if self._stages is not None:
                self._stages.advance("exit")
        if self._journal is None or self._pid != os.getpid() or self._thread != get_ident():
            return
        journal, self._journal = self._journal, None
        try:
            if self._journal_error is None:
                details = dict(reason=self.stop_reason, used=self._counts.copy())
                if self._batch:
                    details.update(returned=self._returned.copy(), reserved=self._reservations.copy())
                journal.append("stop", **details)
        except (OSError, RuntimeError) as exc:
            self._journal_error = str(exc)
        finally:
            try:
                journal.close()
            except OSError as exc:
                self._journal_error = str(exc)

    def reject(self, reason):
        self.stop(reason)
        raise RuntimeError(reason)

    def check_time(self):
        if self._measurement_timeout is not None and monotonic() >= self._measurement_timeout:
            self.reject("training measurement action deadline expired")
        if self._deadline is not None and monotonic() >= self._deadline:
            self.reject("training wall deadline expired")

    def check(self):
        if self.stop_reason is not None:
            raise RuntimeError(self.stop_reason)
        if self._pid != os.getpid():
            raise RuntimeError("training owner process changed")
        if self._thread != get_ident():
            self.reject("training owner thread changed")
        self.check_time()
        try:
            self._owner()
        except BaseException:
            self.stop("training ownership lost")
            raise

    def take(self, kind):
        self.check()
        if kind == "physics":
            self.check_motion()
        if self._stages is not None and not self._stages.available(kind):
            self.reject("training stage exhausted: " + self._stages.phase + "/" + kind)
        if self._counts[kind] >= self._limits[kind]:
            self.reject("training resource exhausted: " + kind)
        if self._journal is not None:
            try:
                phase = self._stages.phase if self._stages is not None else (
                    "prefix" if self._approach_start is None else "approach")
                if self._batch:
                    if phase not in self._reservations:
                        reservation = self._stages.limits[phase].copy()
                        self._journal.append("reserve", phase=phase, limits=reservation)
                        self._reservations[phase] = reservation
                    self._journal.append("attempt", sync=False, kind=kind, phase=phase, used=self._counts[kind]+1)
                else:
                    self._journal.append("debit", kind=kind, used=self._counts[kind]+1, phase=phase)
            except BaseException as exc:
                self._journal_error = str(exc)
                self.stop("training debit not confirmed")
                raise
        self._counts[kind] += 1
        if self._stages is not None:
            self._stages.used[self._stages.phase][kind] += 1

        return self._counts[kind]

    def returned(self, kind, attempt):
        self._returned[kind] += 1
        if self._batch and self._journal is not None:
            try:
                self._journal.append("return", sync=False, kind=kind, attempt=attempt)
            except BaseException as exc:
                self._journal_error = str(exc)
                self.stop("training return record incomplete")
                raise

    def before_command(self):
        self.check()
        if self._counts["physics"] >= self._limits["physics"]:
            self.reject("training resource exhausted: physics")
        if self._window_end is not None and self._counts["physics"] >= self._window_end:
            self.reject("first training window complete")

    def check_motion(self):
        self.before_command()
        if self._measurement_physics_end is not None and self._counts["physics"] >= self._measurement_physics_end:
            self.reject("training measurement action physics ceiling reached")
        if self._stages is not None and not self._stages.available("physics"):
            self.reject("training stage exhausted: " + self._stages.phase + "/physics")
        if self._approach_start is not None and (
            self._last_feedback is None or self._counts["physics"] >= self._last_feedback + 8
        ):
            self.reject("missing current accepted training feedback")

    def bind_measurement_action(self, rule):
        self.check()
        name = rule["skill"]
        if (self._stages is None or self._stages.phase != name.lower() or self._measurement_skill == name
                or rule["outer_ms"] != 8000 or rule["physics_limit"] != {"MOVE_ABOVE":960,"APPROACH":1920}.get(name)):
            self.reject("training measurement stage or original limit differs")
        self._measurement_skill = name
        self._measurement_timeout = monotonic() + rule["outer_ms"] / 1000
        self._measurement_physics_end = self._counts["physics"] + rule["physics_limit"]

    def enter_skill(self, name):
        self.before_command()
        expected = "APPROACH" if self._prefix_started else "MOVE_ABOVE"
        if name != expected or self._approach_start is not None:
            self.reject("outside training prefix")
        self.enter_stage(name.lower())
        self._prefix_started = True
        if name == "APPROACH":
            self._approach_start = self._counts["physics"]

    def feedback(self, step, distance):
        self.before_command()
        expected = self._approach_start if self._last_feedback is None else self._last_feedback + 8
        if step != expected or step != self._counts["physics"] or not math.isfinite(distance) or distance < 0:
            self.reject("invalid training feedback clock or distance")
        self._last_feedback = step
        if self._window_end is None and distance <= .015:
            self.enter_stage("window")
            self._window_end = step + 8


def metered(kind):
    def decorate(fn):
        @wraps(fn)
        def run(instance, *args, **kwargs):
            meter = getattr(instance, "_training_slot_meter", None)
            if meter is None:
                return fn(instance, *args, **kwargs)
            attempt = meter.take(kind)
            meter.check_time()  # Includes the synchronous pre-debit.
            try:
                result = fn(instance, *args, **kwargs)
                meter.returned(kind, attempt)
                meter.check_time()
                return result
            except BaseException:
                meter.stop("failed training " + kind)
                raise
        return run
    return decorate
