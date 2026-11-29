"""Query ordinary temporary copies; keep historical main and observed WAL views separate."""
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory


def read_database(path, amendment, digest):
    files={suffix:Path(str(path)+suffix) for suffix in ("","-wal","-shm")}
    def validate():
        for source in files.values():
            pin=amendment["observed_now"][source.name]
            assert source.stat().st_size==pin["size"] and digest(source)==pin["sha256"]
    def snapshot(include_wal):
        validate()
        with TemporaryDirectory() as tmp:
            copy=Path(tmp)/path.name
            for suffix in (("","-wal") if include_wal else ("",)):
                dest=Path(str(copy)+suffix)
                shutil.copyfile(files[suffix],dest)
                assert digest(dest)==digest(files[suffix]) and not dest.samefile(files[suffix])
            validate()
            db=sqlite3.connect(copy.as_uri()+"?mode=ro",uri=True)
            try:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                assert db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
                tables={}
                for name, in db.execute("SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name"):
                    ident='"'+name.replace('"','""')+'"'
                    h=hashlib.sha256()
                    rows=sorted(repr(tuple(row)) for row in db.execute(f"SELECT * FROM {ident}"))
                    for row in rows:
                        raw=row.encode()
                        h.update(len(raw).to_bytes(8,"big")+raw)
                    tables[name]={"rows":len(rows),"row_multiset_sha256":h.hexdigest()}
            finally:
                db.close()
        validate()
        return tables
    historical=snapshot(False)
    observed=snapshot(True)
    return {"historically_pinned_main":historical,"current_main_plus_wal":observed,
            "tables_with_unpinned_wal_differences":sorted(k for k in historical.keys()|observed.keys()
                                                          if historical.get(k)!=observed.get(k))}
