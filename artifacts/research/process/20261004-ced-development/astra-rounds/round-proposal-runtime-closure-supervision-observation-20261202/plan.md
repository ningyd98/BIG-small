# 内存 UTC 首段监督规划观测计划

gpt-6.2-astra；仅计划。HEAD f92bcaf89ee0b0ebe9045345afaa33a7b2ec9ce2。节点 `tests/test_operational_runtime_closure.py::test_local_new_schema_ignores_utc_jump_but_external_does_not[memory]`。

## 新证据与裁定

- 两次冷读校验原 94 输入；memory-1 runtime.db 为 RUNNING，13 条已完成发布，零终态确认。rowid 13、业务修订 52、监督修订 3，记录 RESERVE_PLAN，3945548 字节。前两条监督转换为 RESERVE_CAPTURE 与 COMPLETE_CAPTURE。原测试在 reserve_supervision_plan 返回后构造 SupervisionDecision，再调用 complete_supervision_plan。落盘不能证明 reserve 调用已返回或 complete 已经进入。

- 在原四个粗阶段外增加 VisualWorkerRuntime.complete_supervision_plan 的实际 code object。该方法获取 self._lock，检查 pending、处理运行中 claim 并执行 COMPLETE_PLAN 转换；只观察其进入/正常返回即可区分最后持久边界前后的多个可能位置。没有证据将超时归于该函数、锁、profile 或 UTC。

## 实现选择

- 只采用 CPython 3.12 sys.monitoring 的局部 PY_START | PY_RETURN，分两次安装。唯一 nodeid 收集完成后，仅从 item.module 读取四个已收集测试辅助函数，核对其 code 身份、路径、限定名及固定源码 SHA，并安装四个局部掩码；记录四点安装回执。收集阶段不导入 worker_runtime 或测试模块，不安装第五点。原测试先执行 _b_t3_api()，随后首次调用 _b_t2_exercise。

- 在首次 _b_t2_exercise 的局部 PY_START 回调内，于该函数体和 software_factory 设置开始前，从 sys.modules.get("cloud_edge_robot_arm.vision.worker_runtime") 取得原测试已加载模块；从模块字典读取真实 VisualWorkerRuntime，再从 vars(VisualWorkerRuntime) 取 complete_supervision_plan 的原始函数，核对 __code__、co_qualname、co_filename、模块路径及预校验源码 SHA。为同一 tool 槽和该真实 code 单独 set_local_events(PY_START | PY_RETURN)，回读局部掩码，落盘第五点安装回执与事件序号，并设置一次性安装标记，后续 exercise 不重复安装。方法不得在回执前进入此测试路径。保持原测试的懒导入和现有 profile，全程不包装或替换业务对象。若模块缺失、身份/路径/掩码不符、设置或回执写入失败，以诊断基础设施错误停止此次诊断；不得预导入、补跑或解释缺失事件为测试行为。退出核验两份安装回执；任一缺失即不能对第五点作否定推断。

- 选择 get_tool(slot) 为 None 的通用槽位 3 或 4，再调用 use_tool_id 原子申领；均占用或申领失败则停止。保留 legacy profile/debugger/coverage 槽。为本 tool 调用 register_callback(PY_START, start(code,offset)) 和 register_callback(PY_RETURN, returned(code,offset,value))，忽略 value，不读取局部变量。全局事件掩码保持 0；仅在上述两阶段分别对四个和一个对象 set_local_events。回调按 code→逻辑标签映射，记录相对 monotonic_ns、native TID、事件、标签和小序号；预开独占 FD，逐条短写，保证被外部终止后仍能读取已写阶段。避免使用 logging、JSON 对业务值序列化、高频递归函数和线程栈。

- 插件正常退出时逐对象清空本槽局部掩码，注销本槽回调后 free_tool_id，关闭 FD。若外部终止，从外层清理进程组。PY_RETURN 只表示正常返回；缺少记录可能源于异常传播、进程终止或观察失败，不能解释为锁死。先独立使用无业务依赖的本地小函数，验证原 setprofile 与 threading.setprofile 安装后两套均能收取事件、函数身份与钩子保存/恢复不变、同一线程事件有序、其他 code 未产生日志。兼容性预检不消耗节点预算；失败则不进入业务试次。

## 准入、预算和交付

- closure-10 独立复测 PASS，241.471 秒、退出 0。closure-08 已按独立计划占用时段。实际启动必须等 08 完成并核对其终态记录、外层回收及无遗留进程，B0 和其他重任务也需错峰。禁止为了本计划中断 08。输入变动先复核。本轮继承原 memory 诊断至多一次启动的预算；两计划合计一次。

- 沿用原根树、同一 interpreter/golden/fixture、原有 UTC/profile/业务断言，CPU、禁网、禁付费和无真实动作。唯一完整 memory UTC 节点、新隔离目录和启动标记、faulthandler_timeout=0、外部 900 s、TERM 宽限 5 s 后 KILL。每 30 s 外部观察目标线程 CPU/状态与允许的文件大小，不主动转储线程。此轮只允许隔离诊断插件、监督入口及输出，修改产品和测试须另立计划。

- 分别判读监督粗阶段、complete 进入/返回、后续段和外层终态：若 complete 已进入且未见返回，定位为最后观测边界；若它返回后仍累积 CPU，后续调用仍需定位；未见进入则重点审查 reserve 返回至 decision 构造及点位安装证明。先同冷读边界和外部线程 CPU 时序交叉核验。新增普通断言、不同原生故障或观测不兼容时封存证据并由 Astra 重新规划。

- 交付一份单节点诊断步骤报告，保留两次历史 UNKNOWN、原分母、源证据及本次独立结果。若未满足门槛，记录未启动。诊断扰动单列，软件观测不作设备或正式研究验收。

## 局部观测对象

- `_b_t2_exercise`
- `_b_t3_ground_and_route`
- `_b_t3_supervision`
- `_b_t3_external_utc`
- `VisualWorkerRuntime.complete_supervision_plan`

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
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/plan.json` | 31772 | `0c162c1606c342efbe2c6b281574bb6d05fdedc05cffcb3b6fcdc3f4bcc19259` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/plan.md` | 26603 | `0e3d62566e21fca7849e6695823f2b0a4295efad3576b492ad0fb9217c70da4c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/read_publications.py` | 2978 | `442d14ae6b67b6ab2713244c94963559da400cdd89265fea6eb7352fc9747c8f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/closed-db.public.json` | 2862 | `c155f189f37b092b8c7e5496f7fb98277e82523e9432b2beb18741df15daa345` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/step-report.md` | 1072 | `60733b187385f9e66f20dea3af27a7e1ce7af1217f4a4121df300e6b531ffbc9` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-10/verification.json` | 455 | `deeb065474753129d3284516013718bbb86430d0d34088a315a4a2230f193b36` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-10/pytest.txt` | 1256 | `5412d0268ef5303655464ec858ba160476e5ebd9aaba0f1fea2cb8718c6f76bd` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-10/junit.xml` | 413 | `f1dd12aeb804f20bafa9615919ab3b8ede0cc0cf5acaeead154d398bc6e3dc30` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | 155168 | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` |
