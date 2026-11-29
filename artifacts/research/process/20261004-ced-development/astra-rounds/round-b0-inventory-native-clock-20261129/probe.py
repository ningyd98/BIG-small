"""Execute the byte-bound archived entry point with this round configuration."""
from pathlib import Path
import hashlib

archived_entry = Path('artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-source-frame-encoder-20261129/probe.py')
archived_code = archived_entry.read_bytes()
assert hashlib.sha256(archived_code).hexdigest() == '260e5e182fe2dbf0b42ec004e3b201a10804e951ef1c7920ac0ba5f22e46589e'
exec(compile(archived_code, str(archived_entry), "exec"), globals())
