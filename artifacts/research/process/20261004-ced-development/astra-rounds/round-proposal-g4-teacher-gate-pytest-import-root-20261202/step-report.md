# 准入测试的候选源码核验

首次 RED 从主树导入了同名生产模块，未验证候选。显式指定 pytest 配置和导出根后，在同一 pytest 进程收集前校验实际模块路径和 SHA256，复现候选实现缺失。应用候选变动后，同一入口的 18 个准入与回退测试均通过。[原错误入口](evidence/original-wrong-root.stdout.gz) · [复验](../round-proposal-g4-offline-teacher-capture-cadence-20261202/regression.public.json)
