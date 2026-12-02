# G4 0008 批次的隔离入口

2026-12-02

首次启动在加载 `batch_gate` 时退出，未消耗原池试次。两个入口改为显式绑定原批次和当前源码目录。以两个新的 `-I -B` 进程从含同名假模块的目录加载，实际模块来源均符合预期，错许可摘要拒绝。原异常保留，真实批次另用新启动日志。[原始错误](evidence/original-isolated-import.stderr) · [生产入口](run_permitted_batch.json) · [冷读入口](read_permitted_trial.json)
