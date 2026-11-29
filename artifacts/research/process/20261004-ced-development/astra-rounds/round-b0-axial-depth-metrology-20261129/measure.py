"""Measure ten predeclared horizontal gauge levels at the registered camera."""
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np
from OpenGL.GL import GL_RENDERER, glGetString
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera

here = Path(__file__).resolve().parent
plan = json.loads((here / 'plan.json').read_bytes())
for filename, expected in plan['inputs_sha256'].items():
    assert hashlib.sha256(Path(filename).read_bytes()).hexdigest() == expected, filename
xml = next(Path(f) for f in plan['inputs_sha256'] if f.endswith('compiled.xml'))
receipt = json.loads((xml.parent / 'capture/receipt.json').read_bytes())
baseline = mujoco.MjModel.from_xml_path(str(xml))
out = Path('cache/research/raw/20261129-b0-axial-depth-metrology-01')
out.mkdir(exist_ok=False)
results = []
for split in ('fit', 'holdout'):
    for h in plan[f'{split}_heights_m']:
        root = ET.fromstring(xml.read_bytes())
        root.find(".//geom[@name='table']").set('pos', f'0.35 0 {h - .025:.17g}')
        ET.SubElement(root, 'statistic', extent=repr(float(baseline.stat.extent)))
        model = mujoco.MjModel.from_xml_string(ET.tostring(root, encoding='unicode'))
        assert model.stat.extent == baseline.stat.extent
        assert model.vis.map.znear == baseline.vis.map.znear
        assert model.vis.map.zfar == baseline.vis.map.zfar
        assert model.vis.quality.offsamples == baseline.vis.quality.offsamples
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        z = float(data.geom('table').xpos[2] + model.geom('table').size[2])
        assert abs(h-z) < 1e-14
        camera = MuJoCoRGBDCamera(mujoco, model, width=320, height=240)
        try:
            gpu = glGetString(GL_RENDERER).decode()
            assert gpu == receipt['renderer'], gpu
            frame, ids, labels, states = camera.capture_with_instances(
                data, rng=np.random.default_rng(0), noise_std_m=0)
        finally:
            camera.close()
        assert data.time == 0 and len(states) == 3 and len(set(states)) == 1
        assert frame.calibration_version == plan['calibration']
        shape = (240,320)
        ids = np.asarray(ids, dtype='<i4').reshape(shape)
        depth = np.asarray(frame.depth, dtype='<f4').reshape(shape)
        valid = np.frombuffer(frame.valid_mask, dtype='u1').reshape(shape)
        table = model.geom('table').id
        assert labels[table] == 'table'
        mask = np.lib.stride_tricks.sliding_window_view(ids == table,(5,5)).all(axis=(-1,-2))
        errors = np.abs(depth[2:-2,2:-2][mask].astype(float) - (1.4-z))
        raw = out / f'{split}-{h}.npz'
        np.savez_compressed(raw, depth=depth, ids=ids, valid=valid, rgb=np.frombuffer(frame.rgb,dtype='u1').reshape(240,320,3))
        row = dict(split=split, height_m=h, count=int(mask.sum()), invalid=int((valid[2:-2,2:-2][mask]==0).sum()), max_error_m=float(errors.max()), renderer=gpu, raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(), raw=str(raw), physics_state_hash=states[0])
        row['pass'] = row['count'] >= 1000 and row['invalid'] == 0 and row['max_error_m'] <= plan['limit_m']
        results.append(row)
        (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
        print(split,h,row['count'],row['max_error_m'],row['pass'],flush=True)
