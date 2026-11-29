"""Run the frozen mechanical procedure under the local registered cutoff."""
from pathlib import Path
import hashlib

archive = Path('artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-retained-dwell-reset-phase-20261129/recover.py')
code = archive.read_bytes()
assert hashlib.sha256(code).hexdigest() == '2a79d6a7ca30f9b51a80daf3da9a3621fa61aa5cfc2c21abcabe871c5b99ac20'
exec(compile(code, str(archive), "exec"), globals())
