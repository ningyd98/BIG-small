# 0013 测试固定许可输出目录

GPT-6.2 Astra · 2026-12-02。测试、旧注册表、许可与 Ruff 证据见 [plan.json](plan.json)。

## 原始证据

普通 Ruff 对当前 test_release.py 仅报 F401，已导入 CACHE 未使用，差在新准入测试未显式确认完整私有目标路径。旧 registry 和独立预镜像 SHA 一致。父许可SHA以本轮固定输入为准。

## 限定修复

仅在 test_exact_release_and_previous_digests() 调用 approved() 之后，增加 assert admissible_output(PLAN) == CACHE / "g4-canonical-prefix-0013-01"。保留 approved() 第一个许可校验及其他旧摘要/目录比较；此步不能加登记、改产品、改helper或删除未使用导入来掩盖目的路径检查。保存测试预镜像和真实Ruff输出。

## 顺序与验收

先普通 .venv/bin/ruff check <test_release.py>，真实输出0；随后在原 registry 的固定 SHA 仍一致时，运行 .venv/bin/python -m pytest -q <test_release.py>::test_exact_release_and_previous_digests，使用先前相同的隔离配置，保存RED stdout/stderr/exit。RED须来自 approved() 拒绝未登记许可，而非导入、路径、目标断言或其他异常。再按父计划仅添加登记元组，重跑相同节点及全部定向、精确120、双入口和后续既定门。不得修改计划SHA、新旧原件或覆盖先前回执；本阶段没有原池分配或原生调用。
