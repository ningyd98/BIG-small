"""Owner-thread, single-use development resource accounting. Confers no release."""
from functools import wraps
import math
import os
from threading import get_ident


class TrainingSlotMeter:
    def __init__(self, slot, limits, check_owner):
        if slot not in ("fit-a", "fit-b") or set(limits) != {"reset", "physics", "capture", "render"}:
            raise ValueError("invalid training slot or limits")
        if limits["reset"] != 1 or any(type(v) is not int or v < 0 for v in limits.values()):
            raise ValueError("invalid training resource limits")
        self.slot = slot
        self._limits = dict(limits)
        self._counts = dict.fromkeys(limits, 0)
        self._owner = check_owner
        self._thread = get_ident()
        self._pid = os.getpid()
        self._journal = None
        self._journal_error = None
        self.stop_reason = None
        self._window_end = None
        self._prefix_started = False
        self._approach_start = None
        self._last_feedback = None

    @classmethod
    def for_job(cls, protocol, commitments, settings, job, worker, fencing, model_path, check_owner):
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
                        parent_generation=protocol["runtime_build_sha256"],
                        derivation=settings.get("registered_training_derivation"),
                        job=job.job_id, run=job.run_id, worker=worker.worker_id,
                        lease=job.lease_id, attempt=1, acquired_at=str(fencing[5]))
        meter = cls(slot, protocol["training_resource_limits"], check_owner)
        meter._journal = TrainingSlotJournal.begin(protocol["training_resource_ledger_directory"],
                                                   identity, meter._limits)
        return meter

    def receipt(self):
        return dict(slot=self.slot, limits=self._limits.copy(), used=self._counts.copy(),
                    stop=self.stop_reason, window_end=self._window_end, journal_error=self._journal_error)

    def stop(self, reason):
        if self.stop_reason is None:
            self.stop_reason = reason
        if self._journal is None or self._pid != os.getpid() or self._thread != get_ident():
            return
        journal, self._journal = self._journal, None
        try:
            if self._journal_error is None:
                journal.append("stop", reason=self.stop_reason, used=self._counts.copy())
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

    def check(self):
        if self.stop_reason is not None:
            raise RuntimeError(self.stop_reason)
        if self._pid != os.getpid():
            raise RuntimeError("training owner process changed")
        if self._thread != get_ident():
            self.reject("training owner thread changed")
        try:
            self._owner()
        except BaseException:
            self.stop("training ownership lost")
            raise

    def take(self, kind):
        self.check()
        if kind == "physics":
            self.check_motion()
        if self._counts[kind] >= self._limits[kind]:
            self.reject("training resource exhausted: " + kind)
        if self._journal is not None:
            try:
                self._journal.append("debit", kind=kind, used=self._counts[kind] + 1,
                                     phase="prefix" if self._approach_start is None else "approach")
            except BaseException as exc:
                self._journal_error = str(exc)
                self.stop("training debit not confirmed")
                raise
        self._counts[kind] += 1

    def before_command(self):
        self.check()
        if self._counts["physics"] >= self._limits["physics"]:
            self.reject("training resource exhausted: physics")
        if self._window_end is not None and self._counts["physics"] >= self._window_end:
            self.reject("first training window complete")

    def check_motion(self):
        self.before_command()
        if self._approach_start is not None and (
            self._last_feedback is None or self._counts["physics"] >= self._last_feedback + 8
        ):
            self.reject("missing current accepted training feedback")

    def enter_skill(self, name):
        self.before_command()
        expected = "APPROACH" if self._prefix_started else "MOVE_ABOVE"
        if name != expected or self._approach_start is not None:
            self.reject("outside training prefix")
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
            self._window_end = step + 8


def metered(kind):
    def decorate(fn):
        @wraps(fn)
        def run(instance, *args, **kwargs):
            meter = getattr(instance, "_training_slot_meter", None)
            if meter is None:
                return fn(instance, *args, **kwargs)
            meter.take(kind)
            try:
                return fn(instance, *args, **kwargs)
            except BaseException:
                meter.stop("failed training " + kind)
                raise
        return run
    return decorate
