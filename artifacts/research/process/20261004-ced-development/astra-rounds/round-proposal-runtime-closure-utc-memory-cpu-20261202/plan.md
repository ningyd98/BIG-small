# closure-07 内存 UTC 试次 CPU 耗时诊断计划

gpt-6.2-astra；仅计划。HEAD fad67df2673295a350d978837ec27705e4129f59；节点 `tests/test_operational_runtime_closure.py::test_local_new_schema_ignores_utc_jump_but_external_does_not[memory]`。

## 两次运行与落盘边界

- 原 closure-07（同一完整 nodeid）于 120 s 触发转储，121.306 s 退出 -11，没写 JUnit。原 Python 栈主线程截断，缺乏本 PID 的宿主原生故障栈。新试次保持观察器和业务断言、关闭定时转储：900.015 s 外部 TERM，退出 -15，无 JUnit 和残留，记 UNKNOWN_EXTERNAL_TIMEOUT。这次未观察到 -11，不能据此证明故障消失或推断断言通过。

- 外部末次采样在 870.010 s 时累计 CPU 870.71 s、18 线程、RSS 167800 KiB。记录的是整个进程 CPU，不能据此确定主线程或任何函数。仅存在 memory-1 阶段目录。其不可变只读 runtime.db 为 22323200 字节，任务 RUNNING，事件序号 1–5，13 条本地 publication 为 COMPLETE，最终确认表 0 行，payload_json 长度从最小 108375 到最大 3945548。此为退出后持久状态，不能把行修订排序当成墙钟序列。memory 仅指事件仓库；runtime job 仍用 SQLite，初始化的 events.db 文件不代表本轮实际内存事件状态。

## 时钟作用域

- 同一测试先迭代 days=-1 和 +1，各自以真实 datetime.now(UTC) 取得 basis；在独立 monkeypatch.context 内把 _b_t3_utc 列出的 16 个模块全局 datetime 替换为每次返回固定 at 的类。两次均为固定 UTC，不随真实时间推进。datetime 模块本体、外部监督器 monotonic、其余模块及 D_app/D_lease 受控计数器各有独立作用域。每次 context 退出撤销替换；最后单独 memory-bound 测试显式将 raw.now 推到 hard deadline。三段均保留。memory1 和 memory-bound 未留下入口目录，已有证据将未完成范围缩小到首段 memory-1；没有证据把它精确到某行或证明整个测试冻结了所有时钟。

## 可证伪假设（按当前证据排序）

- H1 首段大历史随发布重复复制、解码、重放，在原有 profile 逐事件回调下导致高 CPU。依据为完整发布数量与多 MB 负载，及同模块 SQLite UTC 独立快照曾在 _copy/_history/_replay_bootstrap（仅作线索）。预期首段在跨越不同业务阶段、发布量逐步变化，重放调用反复出现。若热点线程长时间等待或定位到另一个反复轮询点，则下调该假设。

- H2 固定 UTC 与依赖 UTC 的等待/轮询结合，使首段某一调用无进展。冻结的存在已证实，轮询关系待证。先从实际调用链找比较的时钟、退出/进展条件和写入点，逐一标注模块 datetime、monotonic 或测试计数器。若路径有独立单调截止或有限次数，且观测在该点成功返回，则否定该点的冻结解释。

- H3 持续运算来自辅助线程，主线程等待锁/消息或伴随线程争用。现有每进程统计不能区分。外部逐线程 CPU 和 wait channel 若显示主线程占绝大多数 CPU 并跨阶段，则单纯主线程被动阻塞解释减弱。持续的 futex 等待本身不能判定死锁。

## 最小观察顺序与实施门槛

- 先离线检查，禁止启动任何用例。以现有 DB 只读 immutable 模式获取发布记录 rowid、phase、字节长度和安全的逻辑操作标签，结合历史源码中 _b_t3_ground_and_route、_b_t3_supervision、_VisualEpisode.check_active 与 _b_t2_exercise 的调用顺序建立最后确认阶段。逻辑标签仅在原数据明确支持时标识，不能用 row_revision 或时间戳猜阶段；检查实际可达循环和截止时钟。保留 SQL 与小型汇总，原始 DB/快照不导出。若已定位具体新根因，直接封存并提交新 Astra 修复计划。

- 只有离线结论仍不足、可增加独立阶段定位、B0 原生试次及独立 10/08 和其他重任务已结束或已有不重叠时段时，授权一次诊断性运行。按上一轮输入/环境校验、独占新目录和排他启动标记；保留完整 nodeid、禁网/付费/真实动作，绝不扩大并发。只允许本轮诊断监督与被动观测，产品和测试文件保持原样。

- 建议在独立诊断入口使用 Python 3.12 sys.monitoring 的空闲 tool ID，采用只针对少数 code object 的局部 PY_START/PY_RETURN 事件：外层 _b_t2_exercise、_b_t3_ground_and_route、_b_t3_supervision、_b_t3_external_utc。每种记录单调偏移、线程 ID、函数和进/出，不记录参数；不观测高频递归 _copy，不替换 sys.setprofile 或任何方法。先用无关小函数验证可与已有 profile 同时运行且不会修改表观身份/项目导入；不能零替换安装则保留只读结论，停止。额外监测可能改变耗时，单列为诊断。

- 外层每 30 s 仅读目标 PID/TID 的 CPU、状态、可见时 wchan，及三个阶段目录、该次 runtime.db/WAL 的大小；不在运行期间读取 SQLite 内容、不注入转储。记录上一次进入且未返回的粗阶段及每线程 CPU，以分辨三个假设。保持 faulthandler_timeout=0、原 profile、相同 golden/模型/fixture 和单节点一次启动。外部硬限 900 s，TERM 后 5 s KILL 并回收。若已有足够的诊断样本并提前停止，明确记为主动停止/UNKNOWN；不凭诊断性运行认定未改动的功能验收。无自动重跑，不因 CPU 活跃而增加时限。

## 独立范围和验收

- closure-10 按前轮自身预算与停止条件处理。closure-08 沿用它独立的 SQLite UTC 新观测准入和 900 s 单次限额；两者均无本轮额外运行授权，本轮 memory 结果不替代它们。B0 优先，诊断不与其竞争。

- 步骤报告含历史与本次真值、源 SHA、只读物证、时钟作用域、假设对应的支持/反证及尚不可判定项。原五项历史分母、原运行字节不变。新根因或新失败先由 Astra 再规划，无产品修复、设备运行或正式研究验收。

## 输入 SHA256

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
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/plan.md` | 13900 | `3c7cabdc53820aba1c2ba521434fa448691566086cea24f5ef4f50bebfb54e8c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/plan.json` | 17691 | `1fe35453e55d0db36ca76b5afe5e50f230e035ed7a6e0255330397fc9543276c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/run_next.py` | 4844 | `bf231a202c76e75929bac413d4dc482b0eb6e94ba2f7dc4a64282929aad642d9` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/verification.json` | 417 | `0f9f789506fc850ddb3465e37b5abd3f1a96f6dcb7ced6e74237f9403f0cfbf0` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/supervisor-samples.jsonl` | 5111 | `6465bc8b3562b7d25d0b2c9fe6bc802c90e146dc5ec9858e2bb6a21017e13df2` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/pytest.txt` | 438 | `a180bf3654bf33a6a0ee93fa4982f99ba84f555f36b34b0e38367422297f62ff` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/process.json` | 28 | `42fac6f6d3e8b838780ea4114ab1a4d1d8b7898131be8047b91ee4c261f18049` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/launch-intent.json` | 2741 | `8b8e9b6d676a680734d195e6ed49313280e3586d201b754d0f05bae28cac05dc` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/runtime.db` | 22323200 | `1f4bba697d362315f60b3bedd44728ef4b9c38ef3354a64cac05a25f3422f481` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/events.db` | 327680 | `851199f0503d55c003d9fc1b638846e4a9e4b43474aaf4c95fb5bb453af506a8` |
| `tests/test_visual_worker_factory.py` | 15847 | `5f99a6bf6e9850875423a5a9eca5f47bbe88e4ff12b97048f218de19b76c57f9` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/cloud.py` | 24 | `15a151ab3d6c07483240ae5de4b92d25fa9e2ba83c8d4db6d44c3d721cc112c1` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/device.py` | 24 | `15a151ab3d6c07483240ae5de4b92d25fa9e2ba83c8d4db6d44c3d721cc112c1` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/edge.py` | 24 | `15a151ab3d6c07483240ae5de4b92d25fa9e2ba83c8d4db6d44c3d721cc112c1` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/edge/evidence/conditions.py` | 12574 | `cb46973249c6bc122b45c33bdcf5ba92a3caa84682f174d9f3dff84f47dc3f39` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/edge/evidence/models.py` | 3660 | `25553a2957d78fbf78c55cb57b4dd90da5095dbebcc68705e885933317e73e42` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/edge/evidence/validator.py` | 7989 | `cb71ee7c8e05bdb751b34ce6be17c0c7fa29d7cd20fa557b240592d426552674` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/edge/recovery/verification_router.py` | 7430 | `9e38a56ba3c4cfe80b8cb17f9deb39917b342c3b7658ea3c88c2f1c31ce37a12` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/edge/runtime/skill_executor.py` | 5286 | `d0ecfd4a5616b5404524554224280376e3f2dc56670417ce05e35c82aa648bc2` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/edge/runtime/skill_registry.py` | 10036 | `2cd6c6db8170778d19ecf46fc16f827df9f1809b919c1574b570349d3774df92` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py` | 90987 | `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py` | 28443 | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` | 150198 | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py` | 54779 | `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_owner.py` | 32475 | `d42f9ce1bf2e9e57364a7be60665e440078e12a82014ba12b4819bae06a89d0b` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | 40378 | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_verification.py` | 57744 | `4b86f3b0f09611eac5514e3cfd55c52f044b202163f7588810a73dd9fcc8b388` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/research/operational_time_v1.py` | 20734 | `b1fa45a96837072d7bcf8cec57d1a7ae01dceeabec0131503b6aee5ab27dd90b` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/research/raw_episode_v3.py` | 76565 | `6aaeb0b482cab54d97468f28be281cb8f13788199d3140d9e0d0ddc0c8802096` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/simulation/config.py` | 2078 | `ece5dba5a710f63ba46bc99260ae768cec07c2773e7e0687bd2f55a4758f1d7b` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/simulation/mujoco/backend.py` | 62321 | `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/simulation/mujoco/camera.py` | 7566 | `d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py` | 17453 | `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/simulation_runtime/operational_lease.py` | 43368 | `caece25a750292a58a4bc6ebc585cd294d19bf8138692d0c3c792cfa0df87f54` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | 138430 | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/simulation_runtime/worker.py` | 95985 | `65fc357b187eb621a928c3e610fe57c1bcf4696729cb082e331aad90d5637edd` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/action_evidence.py` | 2520 | `a122df9e5e4edba513a96abeed46b3b1d9f3dff13a51df5d56cfd63388591edc` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/capture.py` | 6887 | `f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/evaluation.py` | 13863 | `7f9e255b9d35dbec1226c60ea81f2c0b593225a4930c976bd8f17aa38e9b64f4` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/execution.py` | 104819 | `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/observations.py` | 11603 | `1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/operational_windows.py` | 51050 | `1d4a55e578d35f56247439348cef31aca48b2aaf38d04968c1b45766369dda5e` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/owner_registration.py` | 49121 | `bc3b8eab7d3059a40edc81453b15d37777f4d6c4f12ac59344c316636041ff80` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py` | 44175 | `4eabd3bf9cdf15b3942c4a740781a95c22ea684f410853c853d0336952d7a303` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/role_models.py` | 10271 | `0d134caf57e32953c7f67f55855f6bd5261f8fb59820698c57c82047be448b96` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/runtime_binding.py` | 6092 | `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/worker_owner.py` | 26889 | `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/basetemp/test_local_new_schema_ignores_0/memory-1/source/src/cloud_edge_robot_arm/vision/worker_runtime.py` | 155168 | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` |
