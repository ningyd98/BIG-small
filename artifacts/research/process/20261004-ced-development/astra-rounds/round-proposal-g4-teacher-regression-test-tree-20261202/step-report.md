# 已冻结的回归测试目录

首次回归暂存把完整测试树多嵌套了一层，pytest 找不到选定文件，实际执行 0 项。使用新目录复位导出，逐件比对 452 个测试与配置路径及 SHA256。沿用原选择器和同进程候选源码核验，95 项回归全部通过。[初始失败](evidence/original-missing-tests.stderr.gz) · [复验](../round-proposal-g4-offline-teacher-capture-cadence-20261202/regression.public.json)
