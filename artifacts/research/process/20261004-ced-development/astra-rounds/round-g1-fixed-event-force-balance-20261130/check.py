import json
from pathlib import Path
import numpy as np
r=Path(__file__).resolve().parent
j,k=[json.loads((r/name).read_bytes()) for name in ('native.json','dense.json')]
stats={}
for name,rows in j.items():
    other=k[name];assert len(rows)==len(other)
    for a,b in zip(rows,other,strict=True):
        assert a['step']==b['step'] and np.max(np.abs(np.array(a['inverse_mass_per_axis_rad_s2'])-b['inverse_mass_per_axis_rad_s2']))<1e-12
        assert a['mass_equation_max_nm']<1e-12 and a['acceleration_equation_error']<1e-12
        assert a['isolated_body_forces_max']==a['applied_generalized_max']==0
        assert all(tuple(pair)==(0,11) for pair in a['archived_pairs']) and a['archived_pairs']
        assert max(a['archived_finger_force_N'])==0 and a['tau_j2_nm']['constraint']==0
        assert not a['ctrl_saturated'] and a['actual_interval_qacc']<0 and a['own_inverse']<0<a['other_inverse']
    def span(values):return [min(values),max(values)]
    stats[name]={key:span([x[key] for x in rows]) for key in ('static_qacc','actual_interval_qacc','static_minus_interval','own_inverse','other_inverse','other_inertia','ctrl_error_rad','mass_equation_max_nm','archived_contact_normal_sum_N')}
    stats[name].update(j2_gravity_nm=span([x['gravity_nm'][1] for x in rows]),j2_velocity_bias_nm=span([x['velocity_bias_nm'][1] for x in rows]),
                       max_ctrl_wrong_on_updates=max(x['ctrl_wrong_clock_error_rad'] for x in rows if x['cmd_step']==x['step']),
                       max_effective_feedforward_minus_bias_nm=max(abs(x['archived_effective_compensation_nm'][1]-x['bias_nm'][1]) for x in rows),
                       contacts='table/object_geom', endpoint=rows[-1]['step']+1)
print(json.dumps(stats,indent=2))
