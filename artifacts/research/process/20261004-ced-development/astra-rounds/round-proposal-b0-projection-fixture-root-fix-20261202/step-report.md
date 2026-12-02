# SQLite 投影夹具与当前 Python 用例增量

对照原 5,119 项冻结收集，当前树收集 5,191 项，其中新增或重新参数化 74 项、旧参数身份移除 2 项。首轮按原始次序在一个进程跑 74 项，得到 65 通过、6 跳过、3 个夹具 setup 错误。原投影测试通过 pytest 插件声明从另一个被同时收集的模块取夹具。改为从定义模块注册同一夹具对象，保留三个测试体、生产实现及原子事务断言。首次同名导入形式触发原 lint 规则，新赋值形式通过。

正序和反序合收分别 **12 通过**，单独收集投影 **3 通过**。74 项完整重跑 **68 通过、6 跳过、0 错误**。三项原 setup 错误进入测试体并通过，原 65 通过保持。六个跳过都是需要独立 SQLite 连接才能成立的内存参数，六组同一 JUnit 的 SQLite 分支均通过。修改前后 5,191 项当前节点集合相同，本次执行范围为上述节点。[本轮增量证明](current-regression.public.json) · [Astra 计划](plan.md) · [lint 补充计划](../round-proposal-b0-projection-fixture-export-lint-20261202/plan.md)

显式指定本机真实数据目录后，RoboMIND 与 GraspClutter6D 两个测试都在完整部署检查停止，未进入实际加载。已装的 GraspClutter6D 精选集的来源标识独立。原官方清单的 RoboMIND 两任务约 671.31 GiB，原授权 10 GiB；GraspClutter6D 完整归档约 195.53 GiB，尚无已核验合规大陆直连完整来源。本轮未下载数据。[RoboMIND 官方发布](https://www.modelscope.cn/datasets/X-Humanoid/RoboMIND) · [GraspClutter6D 官方归档](https://huggingface.co/datasets/GraspClutter6D/GraspClutter6D/tree/main)
