import json,sys
from pathlib import Path
r=Path(__file__).resolve().parent
generation=json.loads((r/"build.json").read_bytes())["generation"]
site=Path("experiments/results/g1-training-execution-schema-worker-20261130/builds").resolve()/generation/"runtime-source/training/site"
sys.path.insert(0,str(site))
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.bindings import _rust
k=Ed25519PrivateKey.generate()
k.public_key().verify(k.sign(b"isolated ephemeral fixture"),b"isolated ephemeral fixture")
assert Path(_rust.__file__).is_relative_to(site)
print("Ed25519 cold sign/verify fixture: isolated -I -S; package and binary from build",generation)
