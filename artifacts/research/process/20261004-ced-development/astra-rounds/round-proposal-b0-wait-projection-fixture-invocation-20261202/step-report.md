# WAIT 回归的夹具收集复验

原命令在同一 pytest 进程显式收集 `test_sqlite_bootstrap_exact_row.py` 和依赖其夹具的 `test_sqlite_bootstrap_projection.py`。完整基线运行得到 185 通过、2 跳过和 3 个 `durable_plan_wait` 未注册的前置错误，退出 1。缩小命令可重复该错误，单独运行投影模块时 3 项均通过。[原完整输出](evidence/original-broad.stdout.gz) · [原缩小输出](evidence/original-combined.stdout.gz)

按 Astra 计划拆成三个独立 pytest 进程。两个导出树各得到 9、3 和 176 项通过，合计各 188 项通过和 2 项跳过。逐项核对两树 JUnit 用例与原命令的 190 项集合。两个跳过项均尝试在内存后端执行 SQLite 写入失败场景，同节点的 SQLite 分支均通过。冻结测试和断言原样执行。[Astra 计划](plan.md)
