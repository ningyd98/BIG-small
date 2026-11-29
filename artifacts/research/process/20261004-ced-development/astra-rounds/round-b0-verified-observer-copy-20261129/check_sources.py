"""Exercise the actual SQLite observer getter on an independent copy of sealed bytes."""
import hashlib
import json
import sqlite3
import statistics
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from cloud_edge_robot_arm.repositories.event_autonomy import sqlite as storage

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
pins = plan["evidence_sha256"]
db, = [Path(f) for f in pins if "b0-worker-source-byte-compare-01" in f and f.endswith("events.sqlite")]
assert hashlib.sha256(db.read_bytes()).hexdigest() == pins[str(db)]
class DiagnosticTime(datetime):
    @classmethod
    def now(cls, tz=None):
        assert tz is UTC
        return at

with TemporaryDirectory() as directory:
    tmp = Path(directory)/"events.sqlite"
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as src, sqlite3.connect(tmp) as dst:
        src.backup(dst)
    repo = storage.SQLiteEventAutonomyRepository(tmp)
    with sqlite3.connect(tmp) as writer, patch.object(storage,"datetime",DiagnosticTime):
        task, pub = writer.execute("select task_id,payload_json from visual_owner_publications order by owner_revision desc limit 1").fetchone()
        body = json.loads(pub)
        at = datetime.fromisoformat(body["published_at"])
        read = lambda: repo.get_visual_supervision_source_publication(task)
        record = read()
        expected = record.digest()
        deadline = record.effective_deadline_at
        cold, hot = [], []
        for _ in range(15):
            repo._observer_source = None
            for samples in [cold,hot]:
                start = perf_counter()
                current = read()
                samples.append(1000*(perf_counter()-start))
                assert current.digest() == expected and current is not record
        initial = record.to_payload()
        changed = current.to_payload()
        changed["checkpoint"].clear()
        object.__setattr__(current, "_payload_json", "{}")
        assert read().to_payload() == initial and read().digest() == expected
        mutations = [
            ("visual_owner_publications","publication_hash",0),
            ("visual_owner_publications","publication_hash",1),
            ("visual_original_plans","original_hash",0),
            ("plan_versions","command_seq",0),
            ("task_contract_versions","contract_hash",0),
            ("active_task_contracts","contract_hash",0),
            ("execution_checkpoints","checkpoint_hash",0),
            ("verification_budgets","content_hash",0),
            ("recovery_budgets","remaining_retries",0),
        ]
        for table,col,offset in mutations:
            ident,value = writer.execute(f"select rowid,{col} from {table} where task_id=? order by rowid desc limit 1 offset ?",(task,offset)).fetchone()
            altered = value+1 if type(value) is int else "invalid-external-value"
            with writer:
                writer.execute(f"update {table} set {col}=? where rowid=?",(altered,ident))
            try:
                assert read() is None, table
            except ValueError:
                pass
            with writer:
                writer.execute(f"update {table} set {col}=? where rowid=?",(value,ident))
            assert read().digest() == expected
        with writer:
            writer.execute("insert into event_mode_states(task_id,current_state,reason,event_id,updated_at) values(?,?,?,?,?)",
                           (task,"CANCELLED","control","control",at.isoformat()))
        assert read() is None
        with writer:
            writer.execute("delete from event_mode_states where task_id=?",(task,))
        for micro, accepted in [(-1,True),(0,False),(1,False)]:
            at = deadline+timedelta(microseconds=micro)
            assert (read() is not None) == accepted
    repo.close()
print(json.dumps(dict(publication_sha256=expected,external_mutations=len(mutations),cancel_rejected=True,
                      deadline_offsets_us=[-1,0,1],deadline_accepted=[True,False,False],samples_each=15,
                      cold_median_ms=statistics.median(cold),hot_median_ms=statistics.median(hot)),indent=2))
