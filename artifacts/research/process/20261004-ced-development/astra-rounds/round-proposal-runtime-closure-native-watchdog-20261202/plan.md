# closure-03 原生转储路径单次观测计划

gpt-6.2-astra；仅计划。HEAD 70658805b233d079b14c3e3201651e4a01e32d10。节点 `tests/test_operational_runtime_closure.py::test_b_local_writer_requires_private_scope[memory]`。

## 原始证据与界限

- 只使用脱敏元数据。唯一 PID 匹配的 closure-03 为 1513422，父进程 1461079，信号 11，124.010 s、外层 watchdog 未触发、无 JUnit。宿主回溯 #0 未知、#1 _Py_DumpTracebackThreads、#4 start_thread、#5 clone3，确认崩溃线程当时处于原生转储路径。该信息不能确定触发原因、待测断言结果、锁死或其他节点的原生故障位置。原始 closure-03/04/07/08/10 继续记 UNKNOWN，尤其 08 属于 900 s 外部超限。保留原始退出、JUnit 缺失及日志字节。

## 目的与改动范围

- 同一 memory writer 单节点，原模型/fixture、固定 golden、CPU、本地测试、同一版本与 profile 不动，只取消 pytest 定时的全线程转储，改由外部计时取证。因果解释受宿主时序等混杂因素约束。无产品、测试、断言、阈值、归档或全局宿主配置修改。此轮取代旧计划 120 s 定时转储和 180 s 诊断窗口；禁止二者都执行。

## 运行前提

- 等 F20 的 Linux PID 1533824 及其已识别子进程/进程组正常退出，核对 F20 完成记录和进程身份，避免 PID 重用。确认无竞争测试或研究作业、可用内存和磁盘；不停止 F20。冻结输入不匹配则先解释并复核，若根因或范围变化须另立计划。

- 由外部控制器以排他方式创建从未存在的本地输出目录（建议 cache/research/proposal-all-tests-sol62-20261130/closure-native-watchdog-01），建独立 basetemp、TMP/XDG、T2 和 R175 sink，不跟随符号链接。保留 final_new23、已固定 legacy-goldens、BIGSMALL_R158_T2_RESOURCE_DIR 与 BIGSMALL_R175_RESOURCE_DIR；沿用原始本地禁网、禁付费和无设备条件。仅运行一个进程组，不启动其他后端/节点。

## 一次启动与外部监督

- 本地解释器 .venv/bin/python -X faulthandler -m pytest -vv -p no:cacheprovider -o faulthandler_timeout=0 --basetemp=<独占路径> --junitxml=<新路径>/junit.xml，最后以一个 argv 元素传入固定 nodeid。保持异常信号处理器原选项；0 仅关闭 pytest 周期性超时转储。每轮最多一次启动，启动前排他写入启动标记，已存在即核对，不自动重试。

- 外层用单调时钟自进程启动起硬限 900 s：对齐原 closure runner 的同模块上限；原 120 s 处仅触发诊断，原节点 124.01 s 崩溃，观察器设置 sys/threading profile，并进行重复快照，尚无该节点完成时长的证据。900 s 是预算而非性能指标。不得因耗时或持续 CPU 活动而延长。到期仅对本轮已核验的子进程组发 TERM，5 s 后如仍存在发 KILL，wait/reap 并记录退出和额外清理耗时。

- 独立监督器约每 30 s 记录单调耗时、PID/PPID/PGID、CPU 时间、RSS、线程数与状态，记录 UTC 开始/终止及自然退出、信号或外部超限；只读允许字段，保持 stdout/stderr、可用 JUnit 和资源报告在新目录。无栈转储请求、无调试注入、无进程环境或完整命令行采集；避免原始 core、崩溃报告原文、凭据和命令参数的采集/归档/上传。

## 判读与停止

- 确认仅收集目标一项。完整匹配节点终态、JUnit 和退出码一致才给本次 PASS 或普通断言 FAIL。单次通过支持本条件能完成，不能证明定时转储是唯一根因。若再现 -11 或其它异常，记录新 PID/信号/耗时/允许的脱敏信息；超限或缺少有效终态记 UNKNOWN 并保留原退出。独立标记配置/收集错误、普通断言失败与外部超限，不把 CPU 活动等价为进度。

- 每种结果均结束本轮。任何产品修复、profile 修改、再次启动、扩大节点或新的原生根因均须新 Astra 计划。给出独立步骤报告与阶段总结，保留五个原 UNKNOWN 与本次结果的区别。验收为完成前提核对和最多一次有界软件观测的证据记录；真实运行及正式研究验收均未由此证明。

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
