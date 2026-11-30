"""Detached, operator-installed release configuration; workers have read-only access."""
import json
import pwd
import os
import time
from pathlib import Path

from .native_calibration_collection import TRAINING_MEASUREMENT_SCHEMA, canonical, digest, load_json, regular, save_exclusive

SCHEMA = TRAINING_MEASUREMENT_SCHEMA
# Freeze the operator verification key in the runtime, just as the original
# teacher freezes its release configuration. A decision can then bind a built
# generation without requiring that generation to include its own hash.
_OPERATOR_PUBLIC_KEY = None
_AUTHORITY = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".local/share/BIGsmall/training-release"
_SLOTS = ("fit-a", "fit-b")


def _configuration():
    # The issuer, database, credential and clock cannot be selected in a worker recipe.
    if _OPERATOR_PUBLIC_KEY is None:
        raise ValueError("no registered development training release authority")
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    # Verify and parse the *same* bytes even if the detached file is replaced.
    payload = regular(_AUTHORITY / "approved.json").read_bytes()
    signature = regular(_AUTHORITY / "approved.sig").read_bytes()
    try:
        Ed25519PublicKey.from_public_bytes(_OPERATOR_PUBLIC_KEY).verify(signature, payload)
    except InvalidSignature as exc:
        raise ValueError("untrusted training release decision") from exc
    config = json.loads(payload)
    if canonical(config) != payload:
        raise ValueError("noncanonical training release decision")
    return config


def _slot(recipe):
    cfg = _configuration()
    slot = recipe["settings"]["registered_training_slot"]
    if (cfg.get("domain") != "bigsmall/g1/development-training"
            or set(cfg["slots"]) != set(_SLOTS) or slot not in _SLOTS
            or type(cfg["expires_unix"]) is not int or type(cfg["starts_unix"]) is not int
            or not cfg["starts_unix"] <= time.time() < cfg["expires_unix"]):
        raise ValueError("training release scope or time differs")
    rows = cfg["slots"].values()
    if (len({row["consumption_directory"] for row in rows}) != 1
            or len({row["protocol_directory"] for row in rows}) != 2
            or len({row["request_sha256"] for row in rows}) != 2):
        raise ValueError("training slots require independent requests and one consumption ledger")
    row = cfg["slots"][slot]
    if (recipe["schema_version"] != SCHEMA or recipe["settings"]["released_assignment"] != slot
            or digest(recipe) != row["recipe_sha256"]
            or row["request_sha256"] != recipe["settings"]["registered_training_execution_request"]):
        raise ValueError("approved slot recipe differs")
    return row


def _directory(row):
    directory = Path(row["protocol_directory"])
    if not directory.is_absolute() or directory.resolve() != directory:
        raise ValueError("noncanonical training issuance path")
    return directory


def issue(recipe):
    """Publish an already independently approved recipe, never issue an approval."""
    row = _slot(recipe)
    directory = _directory(row)
    save_exclusive(directory / "protocol.json", recipe)
    return directory


def verify(recipe, directory=None):
    row = _slot(recipe)
    original = _directory(row)
    if directory is not None and Path(directory).absolute() != original:
        raise ValueError("copied training release directory")
    if canonical(load_json(original / "protocol.json")) != canonical(recipe):
        raise ValueError("issued training recipe differs")
    return row


def consume(recipe, output):
    """Charge the slot before application construction, including subsequent failure."""
    row = verify(recipe)
    ledger = Path(row["consumption_directory"])
    if not ledger.is_absolute() or ledger.resolve() != ledger or not ledger.is_dir():
        raise ValueError("missing private training consumption ledger")
    st = ledger.stat()
    if st.st_uid != os.geteuid() or st.st_mode & 0o077:
        raise ValueError("private training consumption ledger ownership required")
    slot = recipe["settings"]["registered_training_slot"]
    # One filename per preregistered slot, independent of recipe revisions and expiry.
    save_exclusive(ledger / (slot + ".claimed"), {"slot":slot,"recipe_sha256":digest(recipe),"output":str(Path(output).absolute())})
    fd = os.open(ledger, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def verify_consumed(recipe, output):
    row = verify(recipe)
    slot = recipe["settings"]["registered_training_slot"]
    expected = {"slot":slot, "recipe_sha256":digest(recipe), "output":str(Path(output).absolute())}
    if load_json(Path(row["consumption_directory"]) / (slot + ".claimed")) != expected:
        raise ValueError("execution release belongs to another worker output")
