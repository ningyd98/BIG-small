"""Separate completed dispatch ownership from unmatched commands after interruption."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / ".git").exists())
plan = json.loads((HERE / "plan.json").read_bytes())
for name, expected in (plan["input_sha256"] | plan["positive_control"]).items():
    with (ROOT / name).open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == expected

def classify(actions, commands):
    counts = {"verified": 0, "unmatched": 0, "overlap": 0}
    incomplete = []
    for sequence, cmd in enumerate(commands, 1):
        assert sequence == cmd["command_seq"]
        matches = [a for a in actions if a["command_seq_start"] <= sequence < a["command_seq_end"]]
        status = "unmatched" if not matches else "overlap" if len(matches) > 1 else "verified"
        if status == "verified":
            a = matches[0]
            assert a["episode_id"] == cmd["episode_id"] and a["start_step"] <= cmd["physics_step"] <= a["end_step"]
        else:
            incomplete.append((sequence,cmd["physics_step"]))
        counts[status] += 1
    return {"counts": counts, "first_unbound": incomplete[:1], "last_unbound": incomplete[-1:]}

cases = {}
for source, name in [(plan["input_sha256"],"0002"), (plan["positive_control"],"0001")]:
    folder = next((ROOT / p).parent for p in source if p.endswith("/backend-commands.json"))
    actions = json.loads((folder / "action-events.json").read_bytes())
    commands = json.loads((folder / "backend-commands.json").read_bytes())
    entry = classify(actions, commands)
    if name == "0001":
        assert entry["counts"]["verified"] == len(commands)
        assert classify(actions + actions[:1], commands)["counts"]["overlap"] > 0
        assert classify(actions[1:], commands)["counts"]["unmatched"] > 0
    else:
        assert entry["counts"]["unmatched"] > 0 and entry["counts"]["overlap"] == 0
        with (folder / "raw-wall-checks.jsonl").open() as f:
            before = after = 0
            for line in f:
                row = json.loads(line)
                def contains(value, target):
                    if isinstance(value, dict):
                        return any(contains(v, target) for v in value.values())
                    if isinstance(value, list):
                        return any(contains(v, target) for v in value)
                    return value == target
                before += contains(row,"BEFORE_ACTION")
                after += contains(row,"AFTER_ACTION")
        entry.update(before_action_records=before, after_action_records=after)
    cases[name] = entry
print(json.dumps(cases, indent=2))
