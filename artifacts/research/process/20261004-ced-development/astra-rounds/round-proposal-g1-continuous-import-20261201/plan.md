# Astra 计划 · 显式绑定连续复算程序的导入路径

## 失败与根因

pytest 收集 test_continuous.py 时，从 run_continuous.py 第 18 行导入 brake 失败，exit 为收集错误；物理积分和四个分支均为零。新入口只显式加入 DIAG_DIR。原依赖 diagnose 导入副作用才会加入冻结的 CPU 目录，导入排序后 brake 先解析，因而不可见。原始 trace 和失败源 SHA256 已固定。

## 唯一修复

仅修改既有新入口 run_continuous.py 的本地依赖解析。用 Path(__file__).resolve().parent 的同级登记路径构造原 CPU 与诊断目录，在任何本地 import 之前显式置于 sys.path 前部。保留排序后的导入和原语义；禁止搬运模块、修改旧 brake/diagnose/cpu_checkpoint、用 pytest 环境变量临时补路径。保留修复前原始代码字节（在本轮另存源码或可逆 diff，登记摘要），不要修改旧计划及未通过日志。所有运动、数据字段、判断顺序、签发和四分支数沿用冻结计划。

## 验证

先独立复核输入哈希。修复后在无 PYTHONPATH 的 fresh 解释器中仅加载 run_continuous，通过 sys.modules 的 __file__ 真实路径和 hash 逐个对齐原 brake、diagnose、cpu_checkpoint。限制导入只暴露本轮入口本身，不能预置上游目录。额外用空临时工作目录、独立 Python 运行相同检查。原有 pytest 六个参数展开项全部通过，ruff check --select I 无需 --fix，CLI --help 单独返回零。保留 stdout/stderr/退出码、前后 SHA、步骤报告和清单。后继真正的四条 CPU 支路按上一轮 plan.json 的独立前缀门和验收执行；本轮验证中使用的物理分支为零。任何后继新根因封存再由 Astra 规划，提交仅按明确路径并三方核 SHA。

## 验证命令

导入检查在两个新进程分别执行，第二次从新建空临时目录启动。

```bash
ROOT="/home/ningyd/文档/ChatGPT/BIGsmall"
S="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-continuous-cpu-branches-20261201"
R="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-continuous-import-20261201"
env -u PYTHONPATH PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" -I -B -c 'import hashlib, importlib, json, pathlib, sys; s=pathlib.Path(sys.argv[1]).resolve(); plan=json.loads(pathlib.Path(sys.argv[2]).read_bytes()); root=next(p for p in s.parents if (p/".git").exists()); sys.path.insert(0,str(s)); importlib.import_module("run_continuous"); expected={n:next(root/p for p in plan["input_sha256"] if p.endswith("/"+n+".py")) for n in ("brake","diagnose","cpu_checkpoint")}; assert all(pathlib.Path(sys.modules[n].__file__).resolve()==p and hashlib.sha256(p.read_bytes()).hexdigest()==plan["input_sha256"][str(p.relative_to(root))] for n,p in expected.items()); print({n:str(p) for n,p in expected.items()})' "$S" "$R/plan.json"
env -u PYTHONPATH PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" -m pytest -q -p no:cacheprovider "$S/test_continuous.py"
"$ROOT/.venv/bin/ruff" check --no-cache --select I "$S/run_continuous.py"
env -u PYTHONPATH PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$S/run_continuous.py" --help
```
