"""Independently verify a closed preplan pilot graph and copied owner databases."""

import argparse
import json
from pathlib import Path

from cloud_edge_robot_arm.research.pilot_preplan_originals import verify_preplan_originals


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--runtime-copy", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--source-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        receipt = verify_preplan_originals(args.case, args.runtime_copy, args.source_root)
        with args.out.open("x") as output:
            json.dump(receipt, output, sort_keys=True, indent=2, allow_nan=False)
            output.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(3, f"Preplan evidence unavailable: {type(error).__name__}: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
