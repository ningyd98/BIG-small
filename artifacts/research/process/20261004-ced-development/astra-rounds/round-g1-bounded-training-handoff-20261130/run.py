from pathlib import Path
import sys,runpy
scipy_root=Path('/home/ningyd/文档/ChatGPT/BIGsmall/cache/isaac-sim-6.0/lib/python3.12/site-packages')
sys.path.append(str(scipy_root))
import numpy,scipy,mujoco
assert Path(scipy.__file__).resolve().is_relative_to(scipy_root)
assert not Path(numpy.__file__).resolve().is_relative_to(scipy_root)
assert not Path(mujoco.__file__).resolve().is_relative_to(scipy_root)
print('SciPy',scipy.__version__,scipy.__file__,'NumPy',numpy.__version__,'MuJoCo',mujoco.__version__,file=sys.stderr)
runpy.run_path(str(Path(__file__).with_name('verify.py')),run_name='__main__')
