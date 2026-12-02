# SQLite 投影测试的本地夹具可见性

gpt-6.2-astra · 仅计划

1. 基线 commit 0af6b095b191102cd7ad2e4c937585c5d7ada1c0，项目 .venv Python 3.12.3、pytest 8.4.2。保留原 delta 全套及 5191 项收集记录。74 项得 65 passed、6 skipped、3 setup errors；projection 三个测试体均未进入。前轮已证明 projection 单模块 3 通过，但合并时失败，拆命令无法覆盖正常合集。

2. 只改 tests/test_sqlite_bootstrap_projection.py，将模块级 pytest_plugins 声明替为显式同名重导出 from tests.test_sqlite_bootstrap_exact_row import durable_plan_wait as durable_plan_wait，保持原 @pytest.fixture 的 scope/函数对象、tmp_path 生命周期和三个消费者签名。保留 import pytest 供 raises 使用。测试模块成为自身 fixture 可见性来源，无需修改 conftest、插件、工厂、生产代码、断言或测试参数。

3. 在仓库根沿原 .venv、原插件/配置和非优化解释器运行，使用全新私有目录及独立 --basetemp 和 --junitxml。每条命令用新进程并保存命令、stdout/stderr、exit 和 XML。先运行 .venv/bin/ruff check tests/test_sqlite_bootstrap_projection.py；再运行 .venv/bin/python -m pytest -q tests/test_sqlite_bootstrap_exact_row.py tests/test_sqlite_bootstrap_projection.py，另一次把两个模块参数对调。两次均须 12 passed、0 error/skip，两模块节点集合完全一致；projection 单独再次应 3 passed。保留初次可复现 RED 作为反证对照。

4. 同一进程一次执行 .venv/bin/python -m pytest -q @cache/research/proposal-all-tests-sol62-20261130/current-regression-after-g3-sink-01/delta-selectors.txt；预期 68 passed、6 skipped、0 errors/failures，逐节点检查原 65 通过仍通过、新通过恰为三项目标。逐行比对 plan.json 中六项 memory skip 的原因、每个对应 sqlite 节点 PASS 与原 XML；不能把跳过计作通过。最后 .venv/bin/python -m pytest --collect-only -q 核原 5191 节点及无丢失/重复。全量收集与全量执行分别报告，后者没有本轮实测即不声明。新失败留存并重新规划。

输入 SHA256 和六组逐节点证据见 [plan.json](plan.json)。
