# SQLite 投影夹具导出的 Ruff 修复

gpt-6.2-astra · 仅计划

1. 冻结当前测试及首次 Ruff F811 三项的 stdout/stderr/exit；三个收集失败和前轮计划持续有效。第一版把同名 fixture 当作 import binding，三处同名测试参数被 Ruff 0.14.14 判定重定义；该版尚无 pytest 成绩。

2. 只替换 projection 中的同名 import，按项目 Ruff 顺序导入宿主模块 from tests import test_sqlite_bootstrap_exact_row，在模块顶层赋值 durable_plan_wait = test_sqlite_bootstrap_exact_row.durable_plan_wait。复用同一装饰后的对象。保留所有测试参数、断言、夹具作用域、生产代码及 lint 配置。开发前已对完整内存候选用真实 Ruff --stdin-filename 校验，退出 0；参考候选 SHA 与导入排版如下。

3. 落地后检查仅计划内 diff，真实文件 Ruff 普通调用正常退出。运行项目 Python 明确检查 projection.durable_plan_wait is exact_row.durable_plan_wait；再照前计划分别以两个顺序合并收集执行（每次 12 passed），单独 projection 3 passed，原 74 节点在同一进程 68 passed、6 skipped，逐项对照原六组对应 SQLite PASS；完整收集仍为5191。各次独立日志和退出码，保留旧失败。新增异常停下重新计划。

实际 Ruff 已验证的导入及绑定为

```python
import pytest

from cloud_edge_robot_arm.repositories.event_autonomy import visual_bootstrap
from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository
from tests import test_sqlite_bootstrap_exact_row
from tests.test_visual_bootstrap_repository import request_for

durable_plan_wait = test_sqlite_bootstrap_exact_row.durable_plan_wait
```

输入及内存候选 SHA256 见 [plan.json](plan.json)。
