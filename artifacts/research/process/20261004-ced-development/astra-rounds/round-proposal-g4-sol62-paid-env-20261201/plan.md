# G4 成对开发运行的进程级付费开关复验

gpt-6.2-astra，2026-12-01。

首个 live 启动在加载 planner 时退出，尚未进入任一实验臂。

01 日志和退出码 1 显示 run_pair.py:817 -> load_planner:254 SINGLE_CLOUD_REQUEST_NOT_ADMITTED；新建的 01 raw 目录经核为空。源码先 mkdir 再 load_planner，之后才进入 arm_run；本次无后端初始化、仿真动作、网络推理或付费请求。原离线两臂各 661 样本，signed ΔY 均 0.019509519542206057 m；3/7 窗口，成对物理及原始帧比较已通过。

父代理报告首次启动只显式设置 REAL_MOTION_DISPATCH_ENABLED=false，遗漏 BIGSMALL_VLM_ALLOW_PAID_CALL=true。service.visual_planner 按该环境变量决定 allow_paid。同一拒绝还可能源于 generation_parameters 不符，所以必须通过零调用双读验证单一变量因果。

## 范围与步骤

仅对指定宿主命令的该进程设置 BIGSMALL_VLM_ALLOW_PAID_CALL=true。保留上轮实际使用的 cwd、解释器、EGL、HOME/vault、数据库、安全门及 REAL_MOTION_DISPATCH_ENABLED=false，不变更源码、数据库配置、持久 shell/profile 或任何无关环境。01 原件留存。

核对全部输入摘要。只读检查 --plan 与原 run_pair.py SHA 匹配 preflight-01/pair.json；独立 preflight-01-proof.json 另行验证。源代码和前置路径显示无需额外改动其他环境开关；保持原主机权限路径和 MuJoCo-only 范围。

- [ ] 同一主机上下文只读复核原付费标志是否未置 true、服务返回 allow_paid=false；只改这一子进程变量再解析同一 ModelControlService.visual_planner()/load_planner，核对 active profile-4f24f5330ad644ad、gpt-6.2-sol、官方 HTTPS path、enabled、secret_present、同一个 snapshot digest、low/4096、allow_paid=true。只输出白名单字段，不执行 planner.plan/supervise/_post 或 test_profile。若不满足，不启动。
- [ ] 使用同一 G4 主计划、不可变 runner、原预检授权参数（含 plan/runner SHA 的 preflight-01/pair.json）及新 0700 输出根 g4-pair-live-sol62-02，仅一个前台进程和同一 RequestBudget，LOCAL 与 FULL_REMAINING 各至多一次、共至多两次真实请求。不得重用 01 或再次尝试未决的发送。保留原 10 秒云有效期、本地 5 秒及 60 秒墙钟截止。
- [ ] 真实完成或拒绝后，按主轮独立 read_pair.py 读取 02 原件、物理和 wire。保存脱敏门禁元数据、命令/退出码、分臂实际调用总数、结果和阶段摘要；正式 G4 无新增。

01 的原始失败未改。零调用对照证实仅付费开关导致准入差异；02 对的成功、失败、超时或安全拒绝均以独立原件报告。若出现计划外失败，先记录并另订 Astra 计划。

## 原始输入 SHA256

| 路径 | SHA256 |
|---|---|
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-paired-development-20261201/plan.json` | `7067f8a59ccf92bd1cc7ae84fbc8314b01523b6fd06e2d94f4ccc9a0144a84e6` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-paired-development-20261201/run_pair.py` | `579102d46cefb615ba3f557fb38bbc4f3f892e5f48bb9db48c96b508970358ff` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-paired-development-20261201/read_pair.py` | `cc853ec39d219419b60970bbc7b87a1d09269355365ca38633e1712649c697a2` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-physical-readback-shape-20261201/plan.json` | `41feb629b546e035b40e433f06e4a742d2ffad96eb7b6e02f6ab3e93ffab2fa3` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-ttl10-20261130/run_recovery.py` | `2f9244aa5a03e8c0e874d78d85da22d2a62c563696679134861ed68cd5a6ac37` |
| `src/cloud_edge_robot_arm/model_control/service.py` | `f41ac5606e0c363df7c6af8eb556b4e6a4e59143689f01b69b960d9873a871b7` |
| `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-01.txt` | `a56ae3a1f823a44bc16ce81e29161b344ffcc7dd28dae54383ceec4beb3446c3` |
| `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-01.exit` | `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` |
| `cache/research/proposal-all-tests-sol62-20261130/g4-pair-preflight-01/pair.json` | `cca9a21a40172d91a81f6b8ff2b4a8d5cb9ee21501fcbf5512e5cf033a7e41ee` |
| `cache/research/proposal-all-tests-sol62-20261130/g4-pair-preflight-01-proof.json` | `44cbe43376109d4866dd555662359c71c5d5aea912ebae604358eef9427ee165` |
