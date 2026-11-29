"""Run the frozen mechanical procedure under the local registered cutoff."""
from pathlib import Path
import hashlib

archive = Path('artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-retained-dwell-reset-phase-20261129/readback.py')
code = archive.read_bytes()
assert hashlib.sha256(code).hexdigest() == '3dee79d32ff358f5f8b788cb689aca92295b78be2220d9707b9d62f700cf647d'
exec(compile(code, str(archive), "exec"), globals())
