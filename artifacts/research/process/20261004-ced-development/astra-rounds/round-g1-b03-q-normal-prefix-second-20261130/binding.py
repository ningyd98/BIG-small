"""Bind only the new training allocation locations of the untouched frozen owner."""
import hashlib
import json
from pathlib import Path
from scripts.graduation import b03_q_prefix as entry

def main(mode):
    tree=Path(entry.__file__).resolve().parents[2]
    repo=tree.parents[5]
    release='g1-b03-q-normal-prefix-second-20261130'
    public=repo/'artifacts/research/process/20261004-ced-development/astra-rounds'/('round-'+release)
    raw=repo/'experiments/results'/release
    reg=json.loads((public/'registration.public.json').read_bytes())
    digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest(public/'binding.py')==reg['binding_adapter_sha256']
    assert tree.parent.name==reg['runtime_build_sha256']==digest(tree/'runtime-build.json')
    assert digest(Path(entry.__file__))==reg['source_entry_sha256']
    first=tree.parents[2]
    assert digest(first/'batch/b03-q/attempt.json')==reg['first_claim_sha256']
    assert (first/'batch/b03-q/instance/receipt.json').is_file()
    assert reg['cumulative_slot']==2 and not (raw/'batch/b03-q/attempt.json').exists()
    entry.REPO,entry.RAW,entry.DIR,entry.PUBLIC,entry.RELEASE=repo,raw,raw/'batch',public,release
    return entry.main(mode)
