# SQLite 测试夹具导出方式复验

首次显式同名导入在原 Ruff F811 规则下报三处测试参数重名，保留原 stderr 和退出码。现通过定义模块获取同一个已经注册的 pytest 夹具对象后在投影测试模块赋值，Ruff 退出 0。正反序 12 项各通过，74 项一起运行得到 68 通过和 6 个已逐项核验的后端跳过。[起因与范围](plan.md) · [当前增量回执](../round-proposal-b0-projection-fixture-root-fix-20261202/current-regression.public.json)
