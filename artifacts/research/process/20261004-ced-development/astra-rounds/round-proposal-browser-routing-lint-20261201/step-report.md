# 浏览器启动脚本静态检查复验

原 ESLint 将脚本中的两处 console 报为未定义。仅新增一行 `node:console` 导入，改后脚本 SHA-256 与 Astra 预期一致。Node 语法、目标脚本 ESLint、全量 ESLint、格式、类型、OpenAPI 导出和构建均通过，Python 入口契约 6 项通过。

新隔离目录实跑完整浏览器组，42 项通过，1 项按原开关跳过。单独开启该项后 MuJoCo E2E‑06 通过。43 个唯一身份与原清单逐项一致，20 项 fixture/backend 字节校验通过。Vitest 首次有一项在原 5 秒阈值超时，保留日志和哈希。待浏览器任务结束后原样复验，15 个文件和 54 项全数通过。

本轮覆盖 Dashboard 软件及接口集成。MuJoCo 光学和动作证据属于该浏览器仿真用例，正式研究与硬件计数均为零。

[原始 ESLint 失败](evidence/lint-red.txt.gz) · [全部门禁和运行回执](verification.public.json) · [Astra 计划](plan.md)
