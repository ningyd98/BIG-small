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

    def append(self, event, **details):
        if self._fd is None or self._pid != os.getpid() or self._thread != get_ident():
            raise RuntimeError("inactive or foreign training journal writer")
        row = {"seq": self._sequence, "event": event, **details}
        data = (json.dumps(row, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n").encode()
        # A partial last line is terminal unknown. Never truncate or retry a reservation.
        if os.write(self._fd, data) != len(data):
            raise OSError("incomplete private training journal write")
        os.fsync(self._fd)
        self._sequence += 1

    def close(self):
        if self._fd is not None:
            fd, self._fd = self._fd, None
            os.close(fd)
