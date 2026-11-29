"""Measure frozen three-table reads using independent transactions on a disposable copy."""
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import sys
import shutil
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import SQLiteSimulationJobRepository

plan = json.loads(Path(__file__).with_name("plan.json").read_text())
inputs = dict(plan["inputs"])
if sys.argv[1:] == ["candidate"]:
    candidate = json.loads(Path(__file__).with_name("candidate.json").read_bytes())
    assert sha256(Path(__file__).with_name("plan.json").read_bytes()).hexdigest() == candidate["plan_sha256"]
    inputs.update(candidate["modified"])
else:
    assert not sys.argv[1:]
for source, expected in inputs.items():
    assert sha256(Path(source).read_bytes()).hexdigest() == expected
raw = next(Path(name) for name in plan["inputs"] if name.endswith("/jobs.sqlite"))
assert Path(str(raw) + "-wal").stat().st_size == 0
with TemporaryDirectory(dir=raw.parents[3]) as temporary:
    db = Path(temporary) / "worker-runtime" / raw.parent.name / raw.name
    db.parent.mkdir(parents=True)
    shutil.copyfile(raw, db)
    repo = SQLiteSimulationJobRepository(db)
    identity = repo._teacher_checkpoint_database()
    with sqlite3.connect(db) as writer:
        [(job, run)] = writer.execute("SELECT job_id,run_id FROM simulation_jobs")

        def observe():
            with repo._visual_worker_lease_read():
                return repo.get_job(job), repo.list_leases(run), repo.list_attempts(run)

        expected = observe()
        groups = []
        for persistent in (False, True, True, False):
            timings = []
            with repo._teacher_checkpoint_lifecycle(identity) if persistent else nullcontext():
                for _ in range(200):
                    start = perf_counter_ns()
                    observed = observe()
                    timings.append(perf_counter_ns() - start)
                    assert observed == expected
            groups.append(dict(persistent=persistent, ns=timings))
        with repo._teacher_checkpoint_lifecycle(identity):
            before = observe()[0].cancel_requested
            writer.execute("UPDATE simulation_jobs SET cancel_requested=? WHERE job_id=?", (int(not before), job))
            writer.commit()
            assert observe()[0].cancel_requested != before
            db.rename(db.with_suffix(".original"))
            shutil.copyfile(raw, db)
            try:
                observe()
            except RuntimeError as error:
                assert "database changed" in str(error)
            else:
                raise AssertionError("database substitution accepted")
print(json.dumps(dict(groups=groups, median_us={str(mode):median([ns for group in groups
    if group["persistent"] == mode for ns in group["ns"]])/1000 for mode in (False,True)},
    equal_rows=800, new_commit_observed=True, inode_substitution_rejected=True), indent=2))
