"""Build candidate maps from sealed source observations after the alpha controls."""
import json
import shutil
from pathlib import Path

import numpy as np
from scripts.graduation.g1_complete_cv_calibrate import BAND, axial, checked_background, digest, plane_map, region_writes_depth
from scripts.graduation.g1_complete_cv_geometry import Model
from cloud_edge_robot_arm.simulation.config import DepthSource
from cloud_edge_robot_arm.vision.observations import RGBDObservation

here=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_bytes())
plan=read(here/'plan.json')
out=Path(plan['out'])
cal=Path(plan['calibration'])
manifest=read(cal/'manifest.json')
assert digest(cal/'manifest.json')==plan['inputs'][str(cal/'manifest.json')]
asset=Path(read(Path(plan['case'])/'allocation.json')['geometry']['asset_path'])
assert not region_writes_depth(asset,DepthSource.COLOR_BUFFER)
dest=out/'calibration'
witness=read(out/'witness.json')
for view,record in witness.items():
    path=out/record['file']
    assert digest(path)==record['sha256']
    with np.load(path) as z:
        assert np.array_equal(z['native'],z['hidden']) and np.any(z['native']!=z['opaque'])
        if view!='panel-start':
            assert abs(z['opaque'][72,146]-1.396)<.00002
dest.mkdir()
for row in manifest['frames']:
    path=cal/row['file']
    assert digest(path)==row['sha256']
    shutil.copyfile(path,dest/path.name)
for label in manifest['controls']:
    shutil.copyfile(cal/f'{label}.robot.json',dest/f'{label}.robot.json')
report={}
for view,reg in manifest['maps'].items():
    frames=[RGBDObservation.model_validate_json((dest/r['file']).read_bytes()) for r in manifest['frames'] if r['role']==view]
    assert len(frames)==5
    images=[axial(f) for f in frames]
    expected=plane_map(frames[0],Model(asset),view!='table',include_region=False)
    z,counts=checked_background(images,expected,BAND)
    assert digest(cal/reg['depth_file'])==reg['depth_sha256']
    old=np.load(cal/reg['depth_file'])
    np.save(dest/reg['depth_file'],z.astype('<f4'))
    report[view]=dict(added=int(((old==0)&(z>0)).sum()),removed=int(((old>0)&(z==0)).sum()),
        changed_nonzero=int(((old>0)&(z>0)&(z!=old)).sum()),old_m=float(old[72,146]),new_m=float(z[72,146]))
    reg.update(depth_sha256=digest(dest/reg['depth_file']),counts=counts)
manifest.update(target_region_writes_depth=False,parent_manifest_sha256=digest(cal/'manifest.json'),witness_sha256=digest(out/'witness.json'))
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
(out/'map-changes.json').write_text(json.dumps(report,indent=2)+'\n')
