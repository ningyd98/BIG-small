"""Execute from the isolated historical source root, with its src on sys.path."""
from readonly import install
install()
import hashlib
import json
import sys
from pathlib import Path
from scripts.graduation import g1_dual_asset as rig

root=Path.cwd().resolve()
assert Path(rig.__file__).resolve().is_relative_to(root)
rig.validate_asset(root)
geometry=rig.geometry_descriptor()
rig.validate_geometry(geometry)
files={}
for module in list(sys.modules.values()):
    name=getattr(module,'__file__',None)
    if not name:
        continue
    p=Path(name).resolve()
    if p.is_relative_to(root) and p.is_file():
        files[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps(dict(geometry=geometry,imports=files,family=rig.FAMILY,asset=rig.ASSET_PATH,
                      mass=rig.BODY_MASS_KG,sha=rig.ASSET_SHA)))
