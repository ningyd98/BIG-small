# B0 嵌套操作通知的冷读配对修正

gpt-6.2-astra · 2026-12-02

## 已证失败

HEAD fb35a709b166d15a7a853b5343dee4c2082fd5a1。首轮 b0-wait-components-cold-01 退出1，measure_original_wait.py:76 假设相邻两行构成同一操作。原始头四行顺序为 RESET BEGIN(1)、CAPTURE BEGIN(2)、CAPTURE END(2)、RESET END(1)。错误在 analyze_interval，位于复制和打开原 SQLite 之前；父轮 verify_pins 的文件哈希只读仍已执行。保留首轮目录、stdout、exit、失败脚本哈希，以及已发布的309对读回结果。

## 限定修正

只修改父轮研究脚本 analyze_interval 的配对与断言。按原始列表顺序遍历，用 operation_id 建立状态或按 ID 分组并保留原始行序号。要求每个 ID 恰一个 BEGIN 和随后一个 END，两端 kind 相同、error 均为 null；拒绝重复 BEGIN、孤立 END、缺失 END、倒序、未知 phase 或 kind 漂移。RESET BEGIN 时 episode_id 可空而 END 有真实 episode；不能附加跨 RESET 两端 episode_id 相等的假约束。不能通过排序 phase 或任取两个通知来伪造完整性。核对618通知、309对（RESET 1、CAPTURE 4、CONTROL 152、PHYSICS 152）、原始顺序的 PHYSICS END 连续1..152。保持原32步偏移和、零命令、零故障、父轮耗时及 SQLite 条件。业务代码、旧 ledger 和原验收算法的性能阈值不变。

## 复验

与其他独占 CPU/SQLite 性能任务串行；先以原字节核对本轮和父轮 SHA。在原脚本使用的同一解释器与工作目录启动两个依次执行的独立冷进程，使用此前不存在的 b0-wait-components-nested-read-01、b0-wait-components-nested-read-02 目录（若名字被占用，登记下一对未用编号）；stdout、exit、result.json 各归同名独立前缀。每次验证原库无 WAL/SHM、仅复制并在隔离副本执行原定大行/合法小行测量，复核原库字节不变。只允许原定两次，禁止重采、网络、模型或物理。逐次登记输出 SHA；两次静态区间、通知数、数据库 SHA 应一致。性能样本与合成软件身份按原口径分别保留，动态时长不要求逐字一致。两次均完成才报告父轮冷读完成，计划外失败原样留存并另立轮次。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `fc12e49a60cc6e56bae0dbf90896ef9a0d06c47306b1cf9552bfa79382d86f39`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/plan.json`
- `b436486fe7dab56ff1f53f034206e8296e8e945d8bd30c40daccff7f9546f9fc`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/plan.md`
- `5965f0665a9eb2d2bd1e21a2c7df75e034d8d89c30f8d2eae04780f048a78c97`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/measure_original_wait.py`
- `cdabaffc588083bd6fe83e9746dbcd02166572f71eaa4e96a3c7c921132c6f4b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/native-throughput.public.json`
- `a8517926b1d33e08d7b11f941606c0a6de37c4eaab014a6fd1de279980247bef`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/step-report.md`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-cold-01.exit`
- `ba48b375e98778f5fea9f10376b1f15a11d159c5a11e2b41f05d719eb28c2625`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-cold-01.stdout`
- `654bdf6393afb4dddbd336e8d6e208a7adf7d7ca33ba738cb9051993f54f5011`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/allocation-ledger.json`
- `84a20d18a631720c12993d91623e388fa50e06bdb561e1448438b0e5bf55e2df`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/raw-artifacts.json`
- `78a1b43aa91883472acb80159b6d3df4251d4513d5cbcac2570bbe0a9dce96d9`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/native-timing.json`
- `af48f0b6e10c071380112e61ca4c06b9635e45b4a8dd0b47c884f7f914ef6c58`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/worker-source.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/commands.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/fault-events.json`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
