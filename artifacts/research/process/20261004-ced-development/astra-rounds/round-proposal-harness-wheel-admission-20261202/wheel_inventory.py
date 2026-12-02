"""Verify complete wheel files and stage compatible local dependencies for offline installation."""

import base64
import csv
import hashlib
import io
import itertools
import json
import shutil
import sys
import zipfile
from email.parser import BytesParser
from pathlib import Path, PurePosixPath

from packaging.tags import Tag, sys_tags
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version

WANTED = set("""
    setuptools wheel packaging cryptography cffi pycparser
    fastapi starlette anyio sniffio idna exceptiongroup pydantic pydantic-core
    annotated-types typing-extensions typing-inspection annotated-doc pyyaml
    uvicorn click h11 httptools python-dotenv uvloop watchfiles websockets pillow
""".split())


def verify(path, *, wanted=None):
    with zipfile.ZipFile(path) as wheel:
        names = [info.filename for info in wheel.infolist() if not info.is_dir()]
        metadata = [name for name in names if name.count("/") == 1
                    and name.endswith(".dist-info/METADATA")]
        if len(metadata) != 1:
            raise ValueError("one wheel METADATA file is required")
        member = metadata[0]
        headers = BytesParser().parsebytes(wheel.read(member))
        name = canonicalize_name(headers["Name"])
        if wanted is not None and name not in wanted:
            return None
        version = str(Version(headers["Version"]))
        prefix = member.removesuffix("METADATA")
        info = BytesParser().parsebytes(wheel.read(prefix + "WHEEL"))
        tags = {Tag(*tag.split("-")) for tag in info.get_all("Tag", [])}
        fields = (
            sorted({tag.interpreter for tag in tags}),
            sorted({tag.abi for tag in tags}),
            sorted({tag.platform for tag in tags}),
        )
        if not tags or set(Tag(*row) for row in itertools.product(*fields)) != tags:
            raise ValueError(f"cannot identify the exact compatibility tag set for {name}")
        stem = prefix.removesuffix(".dist-info/") + "-"
        build = info.get("Build")
        if build:
            stem += build + "-"
        filename = stem + "-".join(".".join(field) for field in fields) + ".whl"
        parsed_name, parsed_version, _, parsed_tags = parse_wheel_filename(filename)
        if parsed_name != name or str(parsed_version) != version or set(parsed_tags) != tags:
            raise ValueError(f"package metadata and wheel filename differ for {name}")
        if len(set(names)) != len(names) or any(
            not item or PurePosixPath(item).is_absolute() or ".." in item.split("/")
            or "\\" in item
            for item in names
        ):
            raise ValueError("duplicate or invalid member path")
        record = prefix + "RECORD"
        with wheel.open(record) as raw:
            listed = list(csv.reader(io.TextIOWrapper(raw, encoding="utf-8", newline="")))
        if {row[0] for row in listed} != set(names) or len(listed) != len(names):
            raise ValueError("RECORD does not enumerate exactly the archived files")
        for target, digest, size in listed:
            if target == record:
                if digest or size:
                    raise ValueError("RECORD must omit its own checksum and size")
                continue
            algorithm, expected = digest.split("=", 1)
            data = wheel.read(target)
            actual = base64.urlsafe_b64encode(hashlib.new(algorithm, data).digest())
            if actual.decode("ascii").rstrip("=") != expected or len(data) != int(size):
                raise ValueError(f"RECORD mismatch for {target}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        return {
            "filename": filename,
            "name": name,
            "version": version,
            "requires_python": headers.get("Requires-Python"),
            "requires_dist": headers.get_all("Requires-Dist", []),
            "extras": headers.get_all("Provides-Extra", []),
            "sha256": digest,
            "tags": sorted(str(tag) for tag in tags),
            "files": sorted(names) if wanted is None else len(names),
            "entry_points": (
                wheel.read(prefix + "entry_points.txt").decode("utf-8")
                if prefix + "entry_points.txt" in names else ""
            ),
        }


def stage(out, caches):
    compatible = {str(tag) for tag in sys_tags()}
    candidates = {}
    for cache in caches:
        for path in sorted(cache.glob("**/*.body")):
            with path.open("rb") as stream:
                if stream.read(4) != b"PK\x03\x04":
                    continue
            try:
                found = verify(path, wanted=WANTED)
            except (ValueError, KeyError, zipfile.BadZipFile):
                # HTTP cache can contain source and data archives as well as wheels.
                # The offline resolver still fails if a required valid wheel is missing.
                continue
            if found is None or not set(found["tags"]) & compatible:
                continue
            name = found["filename"]
            existing = candidates.get(name)
            if existing is not None:
                if existing["sha256"] != found["sha256"]:
                    raise ValueError(f"conflicting local archives for {name}")
                continue
            shutil.copyfile(path, out / name)
            candidates[name] = found
    return sorted(candidates.values(), key=lambda row: row["filename"])


if __name__ == "__main__":
    if sys.argv[1] == "stage":
        output = stage(Path(sys.argv[2]), [Path(path) for path in sys.argv[3:]])
    else:
        assert sys.argv[1] == "verify"
        output = verify(Path(sys.argv[2]))
    print(json.dumps(output, indent=2, sort_keys=True))
