# 两个原 UTC 节点的单次完整运行准入

gpt-6.2-astra。固定提交 807b2650d6e9053fbddbda0d104957d650a7afe3。

## 授权边界与预算选择

- AGENTS.md 规定计划、冻结证据及分别验收，未规定单节点宿主 900 s。冻结 resume_02.py:220 对 closure shard 明设 budget=900，随后各轮将它作为特定诊断运行的上限。用户此次明确要求审查并可另定较长、固定且有界的外部窗口。本轮以新目录和独立监督配置承接，不改写旧计划或其超时审计。既有约 5/10/120 秒的业务、监督、时钟、租约窗口及其真实/受控时基由原代码和 fixture 决定；外层 monotonic 截止只管整个 pytest 子进程组。

- 选定每个获准节点一次固定 3600 s（60 分钟）墙钟，TERM 宽限 5 s 后 KILL/reap。SQLite 先行。两个偏移场景各自完整建立 worker 和监督历史，运行路径相似且输入不同；900 s 仅到首段后期已确认第14笔。另有独立 bound 场景、清理和来源核验。以两段各约900 s 的历史观测尺度加剩余阶段/波动余量，3600 s 是资源上限而非预测。现有资料不提供整节点完成上界，更不能将 2.7 s 单次解码乘调用次数推算总时。每节点只一次，无自适应延长；总授权最多7200 s 调度墙钟加两个 5 s 清理，严格串行。

## 已有准入证据

- SQLite 新旧末点由 13 项 RESERVE_PLAN 到 14 项 COMPLETE_PLAN；新的候选 revision4 的 2466751 字节值按提交后相同域入口解码约2.685 s，真实无 scope 的公开 SQLite getter 约2.729 s，均 263 个 envelope、4+4 replay，并有完整来源/双回执/规范结果。该单次调用可在短测中结束，现场在哪一步耗去余下时间仍未知。

- memory 修订3历史 job 载荷的独立纯解码聚合 CPU 比0.855；额外软件 fixture 的真实 InMemory 仓库在同一真实 _lock 下两次读 revision0，scope=None，每次21411次 _copy，退出0且清理成功。联合证据独立覆盖真实 reader 分支与历史载荷，未证明原进程对修订3的实际 getter 次数/耗时。故先用 SQLite 的完整运行直接判别，memory 为按序的独立原节点取证，不把 fixture 认作历史现场。

## 执行前提与监控

- B0、G3 及其他重作业结束或已有独占窗口、磁盘/内存可用后启动。采用本轮固定交付提交 807b2650d6e9053fbddbda0d104957d650a7afe3 的 src/tests/pyproject.toml，核对 Git 树、源码 SHA、依赖和原测试文件；当前根 exact-str codec SHA 与独立 trial 文件相同。旧900 s 若引用不同树，实施时列出可达差异，不把新旧结果作单变量因果实验。项目实际导入应位于该固定树，plot/短测脚本不插入原节点。保持原 nodeid、参数、原 profile/合法 worker 与 fixtures、final_new23、只读 golden、T2/R175 独立 sink、CPU 本地/禁网禁付费无硬件。

- 每项独占启动标记、pytest -vv、faulthandler_timeout=0、独立 basetemp 与真实 JUnit；使用仅改外部 deadline 的轻量监督器。删除/覆盖旧 900 s 断言、给旧输出续写或改业务时钟均不在范围。启动前校验 supervisor 真正使用3600且没有继承900 s外层 runner/CI 自动杀时。每30s外部记录时间/CPU/RSS/有限线程状态与三个真实阶段目录、当前 DB/WAL 大小，仅记录元数据；以首次出现 −1、+1、bound 目录作阶段观测，不需等待每阶段 JUnit。完整节点只有一个正式 testcase，禁止制造阶段 JUnit 或用外围数据拼接通过。禁止 SQL 读活库、SIGUSR 栈转储或高频函数观察器。

- 允许用户主动撤销或因磁盘/RSS等实际资源异常仅停止自有组；立即记录原因、TERM→5s→KILL 并确认无残留，标为中止。不得把缺少目录变化或仍有 CPU 作为提前判定挂死或自动加时的依据。真正业务断言/异常自然结束立即保存结果。

## 顺序与真实终态

- 先运行 tests/test_operational_runtime_closure.py::test_local_new_schema_ignores_utc_jump_but_external_does_not[sqlite]。若自然结束、退出0、JUnit 和 stdout 唯一节点一致且确认三段运行、清理成功，再运行 tests/test_operational_runtime_closure.py::test_local_new_schema_ignores_utc_jump_but_external_does_not[memory]，同一完整3600 s 外层窗口。SQLite 如有局部普通断言 FAIL，保存有效终态，按 AGENTS 对这个新失败先规划；只有经复核对内存无共同影响后才可使用已预留的一次内存预算。SQLite 再次硬超限、共同配置或监督失败时暂停后继，保留其独立预算但不得自动启动；先根据最后阶段证据重新请 Astra 判断。

- 退出、信号、完整日志、原始 JUnit、stage目录、resource生命周期、全部可达源码来源及清理证据归档。单一匹配 testcase 的有效失败或通过分别入新记录，超限/无终态为 UNKNOWN。保留过去每项原始 UNKNOWN 和历史分母；两项完整通过才可报告此版本两项均通过，开发软件证据与真实设备/正式研究验收分别记录。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `pyproject.toml` | 2486 | `42fdefae6dff25d26e3ded9ab39c7910ee8116f4aed2e9d8f60eee23809e0933` |
| `.venv/bin/python` | 8020928 | `e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-interrupted-host-20261201/resume_02.py` | 9222 | `5b5ef59e3735b289e2b74ebe13d00188fec90e80c9c12b55a28e22deee3d694c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-native-watchdog-20261202/observe.py` | 8653 | `51c8080904a4d13ab20542cf7d18993671c71d6af217b67dfab5229806fd8d45` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-boundary-next-20261202/plan.json` | 13716 | `70474921963d57b4953b899b82e5acd81f8f85614335f94ac2eeedb577a036bc` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-boundary-next-20261202/probe_utc_boundaries.py` | 10371 | `54211852dcea50f3a70a11e248d01027b6fe91366e8f9e922a27d61da6000fbe` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-exact-string-terminal-20261202/readback.public.json` | 9525 | `526b9c94969fd7fc538bbef2bead05367f94a04b464208ac0c949ec3d22545a3` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/readback.public.json` | 4191 | `963bfb26474331a6ed9eec919324272b3081329717860c9ff83e4d94f7362637` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-exact-string-admission-20261202/committed-values.public.json` | 3568 | `959a97614fe465ce84b97a5947c1670181b1bda30083f135945a8f01d8561746` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-exact-string-output-path-20261202/archived-short-trials.public.json` | 34520 | `072907a41be2ee083c6ed45bb94b7fa7809e183b99807dd79ffa0b9e13ae74bc` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-exact-string-output-path-20261202/run_original_sqlite.py` | 3969 | `b14e5f29ee8008a5b3d61245a05b8fb0b9bee3a17cbd3192d5ec85dc68cfbc73` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round373-full-workflow-rerun-20261101/inputs/legacy-goldens.json` | 121893 | `10452e376a00b1672d540fc1332c6beeeaa42b6cff44f03f425531e26a5d0c38` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/original-sqlite-single/verification.json` | 418 | `fca70421379ce3e4883e120f78e170bf52b42c6aa075ae61acc7a8ab7cd46e50` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01/verification.json` | 582 | `59c2d402a6357f82008d02934cf940e4f0c4f4141ad2f985c9b36e19f0ddb7bc` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial-manifest.json` | 53464 | `2296e6ef9122ddf0fa4db48e44f459b748e0182dcc204c8aebed97bd14b95524` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-boundary-next-01/sqlite/return.json` | 11957 | `aef51c278cd631a9395e6e35685da3bcebe7d057041945d303236b22c2135044` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-boundary-next-01/sqlite/public.json` | 12041 | `06f255ddb9bd16501a834d067c80649de5387902729761dfcdd108e213e07586` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-boundary-next-01/memory/memory.json` | 1202 | `3cf5753a467bf24ef553cf8042824edbf2578f761f68072d38c980a1bbf9bb4d` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-boundary-next-01/return.exit` | 2 | `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-boundary-next-01/public.exit` | 2 | `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-boundary-next-01/memory.exit` | 2 | `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` |
| `tests/test_operational_runtime_closure.py` | 316555 | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `tests/test_visual_worker_factory.py` | 15847 | `5f99a6bf6e9850875423a5a9eca5f47bbe88e4ff12b97048f218de19b76c57f9` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | 121389 | `81a5cb3e581da21d8ed460cdac186e2e4c05da334fba539961d33ce515aca867` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | 155978 | `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80` |
| `src/cloud_edge_robot_arm/vision/operational_windows.py` | 51050 | `1d4a55e578d35f56247439348cef31aca48b2aaf38d04968c1b45766369dda5e` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py` | 28443 | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py` | 90987 | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` | 151831 | `fcb2bb9f69f70b533b0ddf1ab081ee7c41d3c8a9c0c04117ac61c01c53feb978` |
| `src/cloud_edge_robot_arm/simulation_runtime/operational_lease.py` | 43368 | `caece25a750292a58a4bc6ebc585cd294d19bf8138692d0c3c792cfa0df87f54` |
| `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | 138430 | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
