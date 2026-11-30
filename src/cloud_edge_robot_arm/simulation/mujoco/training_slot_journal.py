"""Append-only private evidence for a single training allocation. No reopen for dispatch."""
import json
import os
from pathlib import Path
import re
import stat
from threading import get_ident


class TrainingSlotJournal:
    @classmethod
    def begin(cls, directory, identity, limits):
        root = Path(directory)
        if not root.is_absolute() or root != root.resolve(strict=True):
            raise ValueError("canonical existing private ledger directory required")
        key = identity["allocation_sha256"]
        if not isinstance(key, str) or not re.fullmatch("[a-f0-9]{64}", key):
            raise ValueError("invalid allocation digest")
        dfd = os.open(root, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
        try:
            entry = os.fstat(dfd)
            if entry.st_uid != os.getuid() or stat.S_IMODE(entry.st_mode) & 0o077:
                raise ValueError("owner-only private ledger directory required")
            fd = os.open(key + ".jsonl", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_APPEND,
                         0o600, dir_fd=dfd)
            try:
                journal = cls(fd)
                journal.append("start", identity=identity, limits=limits)
                os.fsync(dfd)
            except BaseException:
                os.close(fd)
                raise
            return journal
        finally:
            os.close(dfd)

    def __init__(self, fd):
        self._fd = fd
        self._pid = os.getpid()
        self._thread = get_ident()
        self._sequence = 0

    def append(self, event, *, sync=True, **details):
        if self._fd is None or self._pid != os.getpid() or self._thread != get_ident():
            raise RuntimeError("inactive or foreign training journal writer")
        row = {"seq": self._sequence, "event": event, **details}
        data = (json.dumps(row, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n").encode()
        # A partial last line is terminal unknown. Never truncate or retry a reservation.
        if os.write(self._fd, data) != len(data):
            raise OSError("incomplete private training journal write")
        if sync:
            os.fsync(self._fd)
        self._sequence += 1

    def close(self):
        if self._fd is not None:
            fd, self._fd = self._fd, None
            os.close(fd)


def read_slot_evidence(path):
    """Interpret retained v1/v2 evidence. An unfinished writer never implies returned hardware calls."""
    attempted, returned, reserved = {}, {}, {}
    outstanding = set()
    phase_counts = {}
    stage_limits = {}
    mode = None
    terminal = False
    partial = False
    with Path(path).open("rb") as stream:
        for index, line in enumerate(stream):
            if terminal:
                raise ValueError("post-terminal training evidence")
            if not line.endswith(b"\n"):
                partial = True
                break
            row = json.loads(line)
            event = row["event"]
            if row["seq"] != index or terminal:
                raise ValueError("discontinuous or post-terminal training evidence")
            if index == 0:
                if event != "start":
                    raise ValueError("missing training start")
                mode = row["identity"].get("debit_mode", "per_operation_v1")
                if mode not in ("per_operation_v1", "stage_reserve_v2"):
                    raise ValueError("unknown training evidence format")
                stage_limits = row["identity"].get("stage_limits", {})
                attempted = dict.fromkeys(row["limits"], 0)
                returned = attempted.copy()
            elif event == "reserve" and mode == "stage_reserve_v2":
                if row["phase"] in reserved or row["limits"] != stage_limits.get(row["phase"]):
                    raise ValueError("duplicate or foreign training reservation")
                phase_counts[row["phase"]] = dict.fromkeys(attempted, 0)
                reserved[row["phase"]] = row["limits"]
            elif (event, mode) in (("debit", "per_operation_v1"), ("attempt", "stage_reserve_v2")):
                kind = row["kind"]
                if row["used"] != attempted[kind] + 1 or (event == "attempt" and row["phase"] not in reserved):
                    raise ValueError("unbacked or discontinuous training request")
                attempted[kind] += 1
                if event == "attempt":
                    phase = row["phase"]
                    phase_counts[phase][kind] += 1
                    if phase_counts[phase][kind] > reserved[phase][kind]:
                        raise ValueError("request exceeds reserved training phase")
                    outstanding.add((kind,row["used"]))
            elif event == "return" and mode == "stage_reserve_v2":
                token = (row["kind"],row["attempt"])
                if token not in outstanding:
                    raise ValueError("unmatched training return")
                outstanding.remove(token)
                returned[token[0]] += 1
            elif event == "stop":
                if row["used"] != attempted or (mode == "stage_reserve_v2" and (
                    row["returned"] != returned or row["reserved"] != reserved
                )):
                    raise ValueError("training terminal counters differ")
                terminal = True
            else:
                raise ValueError("unexpected training journal event")
    return dict(mode=mode, retained_requests=attempted, retained_returns=returned if mode=="stage_reserve_v2" else None,
                reserved=reserved, terminal=terminal, partial_tail=partial, restart_allowed=False)
