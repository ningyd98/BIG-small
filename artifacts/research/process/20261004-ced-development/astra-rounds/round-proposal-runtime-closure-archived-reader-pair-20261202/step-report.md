# 归档 SQLite 公开读取的重复解码对照

2026-12-02 · 历史试次源码 `d3c4919f5ba178ee6cb70e952d6806fde1a0e4f7`

真实 SQLite 公开入口对同一合法归档工作副本执行两次 bootstrap、两次 supervision 读取。四份局部回执均已写盘，读取前后原 JSON 与规范化输出摘要相同。两次 bootstrap 读取均进入域解码一次、局部 envelope 解码 77 次、bootstrap 回放 9 次，墙钟为 0.312、0.322 秒。两次 supervision 读取均进入域解码一次、envelope 解码 210 次、bootstrap 回放 4 次、supervision 回放 3 次，墙钟为 1.426、1.436 秒。

进程在逐份回执发布后生成导入清单时失败。路径处理将绝对模块路径与相对历史源码根比较，退出 1，原目录没有终态文件。后续只读核对了四份实际回执。原试次完整动态导入清单仍未知，证据只能支持四份局部读回的重复解码结果。两项原 UTC 节点没有重新启动。本轮云请求为 0。[离线回执复核](../round-proposal-runtime-closure-archived-reader-summary-recovery-20261202/step-report.md)
