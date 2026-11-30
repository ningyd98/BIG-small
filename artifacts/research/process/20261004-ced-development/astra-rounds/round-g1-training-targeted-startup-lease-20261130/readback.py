import json,sqlite3,sys
from pathlib import Path
with sqlite3.connect(Path(sys.argv[1]).as_uri()+'?mode=ro',uri=True) as c:
    rows=c.execute('SELECT run_id,status,attempt FROM simulation_jobs ORDER BY run_id').fetchall()
    assert len(rows)==2 and all(r[0].startswith('software-test:') and r[1:]==('INTERRUPTED',0) for r in rows)
    assert c.execute("SELECT COUNT(*),SUM(released_at!='') FROM simulation_job_leases").fetchone()==(4,4)
    assert c.execute('SELECT COUNT(*) FROM simulation_job_attempts').fetchone()==(0,)
    print(json.dumps(dict(jobs=rows,leases=4,released=4,attempts=0)))
