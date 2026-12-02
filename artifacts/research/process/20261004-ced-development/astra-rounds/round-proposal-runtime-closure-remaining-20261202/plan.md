# 剩余四项运行闭包单节点复测计划

gpt-6.2-astra；仅计划。HEAD 43e0323a4f1ec00df2dd95145c22639b74364647。

## 前轮和历史分母

- 原始 5 项均保留 UNKNOWN。closure-03 后续单独复测 JUnit 1 passed、退出 0、外层 140.347 s，无外层超限或遗留进程。它只说明 memory writer 在该配置下可完成。宿主原生栈只与 closure-03 相符。四项 PID、耗时、退出、节点见下表。F20 已自然退出并完成 52/52；开跑前核对退出记录与进程组消失。

## 问题与假设

- 04 SQLite writer、07 memory UTC、10 confirmation timeout 在约 121 秒退出 -11、无 JUnit。三者独立、分开归因；原样保留 profile、时钟/业务超时及断言，只改变 pytest 定时栈转储并使用外部监督。confirm_timeout 是测试参数。

- 08 SQLite UTC 在 120 s 快照时主线程处于 local_temporal._copy、_history、_replay_bootstrap 等解码调用，心跳线程等待、broker 等待队列；900.016 s 后外部 TERM 退出 -15。单帧和超时不能识别锁等待环或证明一直在做复制。独立检验 CPU 密集、持续等待和主机干扰。

## 调度与范围

- 中文审计与前端 E2E 即将启动。先与主调度确认它们已结束或有独占时段；逐项开跑前复核无其他高负载工作。F20、审计、E2E 不受本轮终止或改配。启动后若发生不可控竞争，记录偏差，不自动补跑。每次仅一个独占 pytest 进程组，顺序 04→07→10；08 单独按下节进入。

- 实施只允许在本轮目录增加独立本地监督入口、步骤报告，写入新 cache 输出；保留上轮 observe.py。可复用其 verify_inputs/scoped_environment/run/result_status/cleanup 等经核对的实现，由新入口为固定白名单节点传本轮 plan 加单一 nodeid，创建每节点从未使用过的路径，核对运行目录为根树、全部 SHA、F20 返回 0。每节点排他启动意图一次；异常恢复仅查看既有记录，不重复启动。

- 使用上轮相同 .venv/bin/python -X faulthandler -m pytest -vv -p no:cacheprovider -o faulthandler_timeout=0、单个目标完整 nodeid、独立 basetemp/JUnit/TMP/XDG/T2/R175 sink、final_new23 和同一 legacy golden。CPU 软件、禁网/禁付费、禁真实动作，沿用隔离环境及原模型、fixture 和 profile。禁用的仅是 pytest 定时转储。不得调低断言、变更业务时限或触碰产品和测试。

- 每节点硬限 900 s（原 closure 预算），TERM 后 5 s KILL 并回收所属组；每约 30 s 记录单调时间、CPU、RSS、线程数/状态和 UTC，核对无幸存者。无原始 core、完整进程参数、环境或堆栈注入。若新失败涉及公共监督器/输入/隔离则停止所有依赖项；若仅与某节点相关则封存并暂停该节点，其他独立项可在前提成立时继续。

## 08 单独准入与观测

- 先只读核对冻结日志、attempt 及该节点可用资源记录，核对 07 新结果而不移用其结论。只在能够新增区分等待和计算的观测时允许 08 最多一次。由外层对本轮子进程/线程按约 30 s 定期采样 user/system CPU ticks 和睡眠或运行状态，权限允许时记录 wchan；可读时仅针对本轮库 inode 对照 /proc/locks 的锁类型、PID、阻塞者/被阻塞者，记录是否匹配，及本轮各库 WAL 大小变化。不得获取其他任务的锁明细、复制 DB、占用写锁或装载调试器。启动前在监督器自身检查所需 /proc 字段可读；至少获得线程 CPU 增量与状态的独立时间序列，否则保留历史 UNKNOWN，记录未执行原因。

- 08 仍限 900 s，沿用外层 5 s 清理；多次同一内核等待位置、锁持有者/等待者关系与 CPU 时间分别报告。采样间隔内定位不到锁时标记未见证据，线程 CPU 活跃仅支持有计算活动，不能证明完成进度或排除锁停顿；再次超时后不得延长或循环重跑。

## 核验与汇总

- 按项保存单节点命令模板、启动标记、stdout/stderr、可用 JUnit、实际退出/信号、超限与剩余进程、采样、哈希及观察边界。仅当精确一个预期节点、JUnit/终态/退出一致才记本轮 PASS 或普通断言 FAIL。信号、外部超限、缺少终态、收集错误分别记录；无有效结果维持 UNKNOWN。报告按历史、独立复测、组合覆盖三层列出，历史分母和失败字节保持不变。

- 每节点至多一次，本轮最多四次（前三次各独立，08 有条件）。新根因、修改产品或再次运行须另立 Astra 计划。开发验证、设备/云实际运行与正式研究验收分开记录。

## 冻结节点记录

|shard|节点|PID|秒|退出|原状态|
|---|---|---:|---:|---:|---|
| closure-04 | `tests/test_operational_runtime_closure.py::test_b_local_writer_requires_private_scope[sqlite]` | 1513611 | 121.357 | -11 | UNKNOWN |
| closure-07 | `tests/test_operational_runtime_closure.py::test_local_new_schema_ignores_utc_jump_but_external_does_not[memory]` | 1518692 | 121.306 | -11 | UNKNOWN |
| closure-10 | `tests/test_operational_runtime_closure.py::test_b_terminal_publication_confirmation_fault[confirm_timeout]` | 1526901 | 121.321 | -11 | UNKNOWN |
| closure-08 | `tests/test_operational_runtime_closure.py::test_local_new_schema_ignores_utc_jump_but_external_does_not[sqlite]` | 1519499 | 900.016 | -15 | UNKNOWN |

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-03/pytest.txt` | 2336 | `f8f29fd859321aed5381234ad47f9f4c1c9c4a33b605f9446c6abe3f3cea708f` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-03/audit.json` | 563 | `8d8167f9222f0e6b8a055df3aa607c2f1db34722c6086aea0a1d321c148dd7b0` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-baseline/pytest.txt` | 170402 | `de4457f34b9e22eb726802216faa525d1d3fafc5d875413b5d74b44754c256fb` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-baseline/exit-code.txt` | 4 | `690e07064753123c967bbac0180f32da6a753a5bd8b79a47644cef58e776d9f0` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-baseline-resume-20261201/plan.md` | 4680 | `a0c2c2c041ee8de5778075b2687a7b043ef6f675a5299cfa2ae80bd6f3829e65` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-baseline-resume-20261201/resume.py` | 8979 | `e27d485b2c2d754e353fbabc7019066a40f5f0bd5a52dbbc3f79fdea42e450fb` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-interrupted-host-20261201/resume_02.py` | 9222 | `5b5ef59e3735b289e2b74ebe13d00188fec90e80c9c12b55a28e22deee3d694c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round373-full-workflow-rerun-20261101/inputs/legacy-goldens.json` | 121893 | `10452e376a00b1672d540fc1332c6beeeaa42b6cff44f03f425531e26a5d0c38` |
| `tests/test_operational_runtime_closure.py` | 316555 | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `src/cloud_edge_robot_arm/simulation_runtime/operational_lease.py` | 43368 | `caece25a750292a58a4bc6ebc585cd294d19bf8138692d0c3c792cfa0df87f54` |
| `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | 138430 | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
| `src/cloud_edge_robot_arm/simulation_runtime/worker.py` | 95985 | `65fc357b187eb621a928c3e610fe57c1bcf4696729cb082e331aad90d5637edd` |
| `/usr/lib/python3.12/copy.py` | 8412 | `cbd25547933176fcf6bb05c2adc9f4796d15ac20b9b82dcf890daea7203daeab` |
| `.venv/bin/python` | 8020928 | `e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-04/pytest.txt` | 2034 | `805a7ccce856516914dd802acde1266daef7df1ec3a5433483e2a7654534f423` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-04/audit.json` | 563 | `e7fcb0dff56e7e56d371d666ff96e74f0f57d572d8b3dcc85415942b5323f928` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | 121341 | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `pyproject.toml` | 2486 | `42fdefae6dff25d26e3ded9ab39c7910ee8116f4aed2e9d8f60eee23809e0933` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-host-crash-readback-01/metadata.json` | 2578 | `1a7d61273de5dbeb4bad59751ab96af03cf8a5728d2bcc18e2ce5b6a5916418c` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/attempts.jsonl` | 1007785 | `f5b39f338c38557d4feb5d7d12d69e77d02a62bb361503e97cbb81064d99f9f2` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/complete-coverage.json` | 1109350 | `8dae1711ebed0cc3bee6bbf673e482abbf272fad9a935d33190dc017077392ca` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-07/pytest.txt` | 1536 | `f0176093e357ef8142caece17c43766c2baf41da70712f924ac76ffa1c8d59a9` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-07/audit.json` | 581 | `58f91fc855b8c644679669d3eeaad6d0f6ee4b37e7a36d6d01859b7c0f2fc611` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-08/pytest.txt` | 10499 | `cc06a81cf0e13f3fb3210a18b873b8ff8bfc6f4651bf7bdae0dbcc1802d7841c` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-08/audit.json` | 581 | `7645eb2c7580adc9d44333213892940e8b22851dec73493e2d30ef6cf39d7b41` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-10/pytest.txt` | 2244 | `8863dfb6cd4d5609244a67db03ba9b07bd1468c8ea6dabbc619515db53dce9f6` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-10/audit.json` | 576 | `56fd4c4417353bfb0e2bf287f892ad5b8afd72fde1338f675974825165d4b30b` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-closure-memory-segv-20261201/plan.json` | 9848 | `d992f631de4387473d0c9644db2820f5163aaa3519de6f7899022322ed1f8fe3` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-closure-memory-segv-20261201/plan.md` | 8010 | `3b027e0e0847ea6e8a0ee964e4de2531009826782e606f8a4e20766945c369b6` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-closure-utc-memory-segv-20261201/plan.json` | 4966 | `3a7923677d1e1ee2868e6bd360ac10bf58a3f133ab068893462dd0e8b0386e84` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-closure-utc-memory-segv-20261201/plan.md` | 4017 | `d54e4e398d38d0f0f6aff337a23817833d0b006dbb0775ee6783ee7a2f7b9ede` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-f20-runtime-mode-20261201/plan.json` | 21480 | `986689a146d396b2fb70d64033d5bc25aa0e743f39137ede77d42e3258df2979` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-f20-runtime-mode-20261201/plan.md` | 4799 | `4a9293ce685d066994be1b3cbb67e3d19d6e1c98f3f87983e335e7d328748e29` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-native-watchdog-20261202/plan.md` | 9980 | `f9525501855aaa2d79b576ccfe78d0bb31b0e883757b3ffc0b09050d1c8c493a` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-native-watchdog-20261202/plan.json` | 12003 | `f162d3c303f1e1f89b32a044c729b3dcaf72789950af139f6346d703855ea834` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-native-watchdog-20261202/observe.py` | 8653 | `51c8080904a4d13ab20542cf7d18993671c71d6af217b67dfab5229806fd8d45` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-native-watchdog-20261202/step-report.md` | 1393 | `804dfa038673b61d3148d976f9edee2e40d484fd06c3107a851dc7603e13d138` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-native-watchdog-01/verification.json` | 455 | `754178f11d3dfa514af3fb080b93b559d7293d6f1b01c7412eb4211a1e9a30d3` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-native-watchdog-01/junit.xml` | 400 | `72d232b0e8a8c105dbf3cb6fa60cbc39b8bee3864501a397f679999f05f7cada` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-native-watchdog-01/pytest.txt` | 1217 | `ffc8d6e4cbafda65b1692386d640382a69624be274c33cb0d08a00ff87ad3afd` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-native-watchdog-01/supervisor-samples.jsonl` | 840 | `ccc81b05cf7ac27213055added843c561213528fbe70cb5e1c843f5a53fa6be6` |
| `cache/research/proposal-all-tests-sol62-20261130/f20-runtime-mode-development-01/green-phase12-full/exit` | 2 | `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` |
| `cache/research/proposal-all-tests-sol62-20261130/f20-runtime-mode-development-01/green-phase12-full/junit.xml` | 8086 | `a7efd4fbfbf5917317487a84226e55fe73afc75990de23f2f82c47766186d2c0` |
| `cache/research/proposal-all-tests-sol62-20261130/f20-runtime-mode-development-01/green-phase12-full/pytest.txt` | 35918 | `a295b8ed46ce5c3f853e3c2c2ba0cdaa94e9af11fc55d74c854fa918d93c7199` |
| `src/cloud_edge_robot_arm/vision/owner_registration.py` | 49121 | `bc3b8eab7d3059a40edc81453b15d37777f4d6c4f12ac59344c316636041ff80` |

## 实施前复核

实施入口预检报告步骤报告输入已变化。对照 43e0323a 中同路径的 858 字节（SHA256 466d7f7760524d277849e7eb7b0e9e51dc7ccbd745e82036081ff2f9bcf05a7e），原件是当前文件的完整字节前缀。追加的 535 字节记录 closure-03 已完成的 1 passed、退出 0、140.347 秒，与原 JUnit 和监督记录一致。此次只更新该输入的长度和哈希；逐项重验全部 46 项，其他输入均匹配。
