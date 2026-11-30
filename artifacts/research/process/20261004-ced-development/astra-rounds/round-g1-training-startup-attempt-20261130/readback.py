import json,sqlite3,sys
from pathlib import Path
with sqlite3.connect(Path(sys.argv[1]).as_uri()+'?mode=ro',uri=True) as c:
    jobs=c.execute('SELECT run_id,status,attempt FROM simulation_jobs ORDER BY run_id').fetchall()
    assert len(jobs)==2 and all(j[0].startswith('software-test:') and j[1:]==('INTERRUPTED',1) for j in jobs)
    assert c.execute("SELECT COUNT(*),SUM(ended_at!='' AND result='INTERRUPTED') FROM simulation_job_attempts").fetchone()==(2,2)
    assert c.execute("SELECT COUNT(*),SUM(released_at!='') FROM simulation_job_leases").fetchone()==(3,3)
    print(json.dumps(dict(jobs=jobs,closed_test_attempts=2,released_leases=3)))
