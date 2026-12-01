"""Keep the acquisition and readback file boundary independent of the runtime."""

import hashlib
import json


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def write(path, value):
    with path.open("xb") as stream:
        stream.write(encode(value) + b"\n")


def pinned(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"pinned bytes changed: {path.name}")
    return json.loads(raw)
