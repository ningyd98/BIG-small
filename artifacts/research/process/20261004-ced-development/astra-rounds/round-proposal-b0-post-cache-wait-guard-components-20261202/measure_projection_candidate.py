"""Repeat the pinned live software check using the isolated B0 implementation."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import measure_live_guards

from cloud_edge_robot_arm.repositories.event_autonomy import sqlite, visual_bootstrap

IMPLEMENTATION = "src/cloud_edge_robot_arm/repositories/event_autonomy/"
ALLOWED_CHANGES = {f"{IMPLEMENTATION}{name}.py" for name in ("sqlite", "visual_bootstrap")}


def main(args):
    root = args.source.resolve()
    manifest = json.loads(args.manifest.read_bytes())
    differences = set()
    for name, item in manifest.items():
        candidate = sha256((root / name).read_bytes()).hexdigest()
        assert candidate == item["candidate"], name
        if candidate != item["baseline"]:
            differences.add(name)
    assert differences == ALLOWED_CHANGES
    for module in (sqlite, visual_bootstrap):
        path = Path(module.__file__).resolve()
        assert path.relative_to(root).as_posix() in differences, path
    measure_live_guards.main(args.output, args.reverse)
    with (args.output / "source-evidence.json").open("x") as stream:
        json.dump(
            {
                "checked_candidate_files": len(manifest),
                "manifest_sha256": sha256(args.manifest.read_bytes()).hexdigest(),
                "verified_product_changes": {name: manifest[name] for name in sorted(differences)},
            },
            stream,
            indent=2,
            sort_keys=True,
        )
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reverse", action="store_true")
    main(parser.parse_args())
