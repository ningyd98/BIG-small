"""Re-run stage B after the wire codec repair using the sealed stage A control."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "round-b0-development-owner-cloud-return-20261126"))
import run_owner as owner

old_output = Path(owner.PLAN["private_output"])
owner.PLAN_PATH = here / "plan.json"
owner.PLAN = json.loads(owner.PLAN_PATH.read_bytes())
owner.check_inputs()
output = Path(owner.PLAN["private_output"])
output.mkdir(exist_ok=False)
for name in ("a-cold-read.json", "a-cold-read-2.json"):
    (output / name).write_bytes((old_output / name).read_bytes())
sys.argv[1:] = ["B"]
owner.main()
