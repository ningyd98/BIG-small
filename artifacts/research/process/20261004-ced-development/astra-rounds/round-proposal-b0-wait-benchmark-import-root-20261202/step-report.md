# WAIT 计时导入根复验

首次计时命令只将导出树的 `src` 加入 `PYTHONPATH`。现有计时依赖在导入测试辅助包时触发 `ModuleNotFoundError`，进程退出 1，计时未开始。[原始失败](evidence/original-a1.stderr.gz)

只在逐树调用中加上对应导出树根，工作目录保留项目根供冻结输入校验。预检核对两树各 153 个已导入产品和测试模块均来自对应导出树，产品字节与 426 项清单相符，测试字节与冻结提交相符。四个直接计时进程及两个独立跟踪进程均退出 0。[Astra 计划](plan.md) · [计时结果](../round-proposal-b0-source-fresh-read-20261202/pending-timing.public.json)
