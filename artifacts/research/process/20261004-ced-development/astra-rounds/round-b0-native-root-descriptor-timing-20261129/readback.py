"""Execute the byte-bound archived entry point with this round configuration."""
from pathlib import Path
import hashlib

archived_entry = Path('artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-source-frame-encoder-20261129/readback.py')
archived_code = archived_entry.read_bytes()
assert hashlib.sha256(archived_code).hexdigest() == 'bd1532cb8014c5c804623739d54ef522b4c003e2403b9b5aeb570114151d24eb'
exec(compile(archived_code, str(archived_entry), "exec"), globals())
