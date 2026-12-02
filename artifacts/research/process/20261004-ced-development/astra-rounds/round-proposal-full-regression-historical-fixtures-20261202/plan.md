# 全量回归中 R399 子进程路径与 R413 诊断目录

gpt-6.2-astra · 仅计划

1. 原离线后继继续运行。02 原187节点中184 passed、3 failed，子进程 stderr 均报找不到 tests。03 原184节点中181 passed、1 failed、2真实外部数据默认 skipped，失败为 R413_STAGE_DIR 缺失。独立保留两个根因、对应原 JUnit 和终态。允许的修改限新开发 launcher 的按片环境，禁止改被测源码、原测试或活动 supervisor。

2. 02/R399 来源：测试 _run_child 使用绝对脚本路径启动 python -B -u tests/test_eteac_retry_lock_regression.py --child…，cwd=ROOT 仍由脚本目录占 sys.path[0]；lines 113/149 导入 tests.test_recovery_lifecycle_module 与 tests.test_phase11_1_simulation_runtime。旧 R399 plan.json 的 PYTHONPATH 明列 repo/src、repo、repo/tests 等，已冻结 lock_contract_green 的两个 recovery 子进程及 native_queue_green 的 MOCK 子进程正常回收与 JUnit；Nov30 baseline 行251–253三项通过。当前 env_for 仅留审计目录。先保留原 RED，对新一组精确节点只将原审计目录后的 PYTHONPATH 追加经解析的项目绝对根，用相同 direct-file 调用和 cwd；不得添加空串、旧历史路径或替代 tests 包。记录 plugin、导入的两个 helper、tests 包的 __file__/SHA 与 child reaped、returncode；原有两个超时预算及 native MOCK、队列、真实 Git provenance 断言原样。

3. 03/R413 来源：test_guarded_execution_v1.py:121 使用必需环境键，结果写 <stage>/actual-diagnostic。历史私有 r413-guarded-replay-01 的 invocation 和 JUnit 验证 1 passed/10.42s，旧 step-report 对照2次 PHYSICS END、0 CAPTURE，三项拒绝、UNKNOWN/UNAVAILABLE，既非实际设备也非正式准入。当前缺键 RED 已保存。用 os.mkdir 独占创建新0700空 stage 后仅给该子进程 R413_STAGE_DIR 的绝对路径；禁止复用历史目录。精确节点再次验证同原物理步/无拍摄、expired_command/expired_step/closed_step、零主次异常，以及退出、JUnit、注册和原始操作文件。

4. 同一有审批的 bwrap --unshare-net 仅 lo、原拒网审计、无密钥、真实设备禁用、原软件 EGL 双锁、私有空 vault、已验证的仓外 TMP 拓扑和原工作根；每个 exact 对照与整片都用不同 tmp/DB/stage。02 与03分别应用自己的变量，其他环境冻结。先三项和一项 exact 通过，再在资源锁空闲后串行重跑完整原 selectors，分别应187 passed，182 passed 加2默认外部数据跳过。证据使用新 sibling current-5191-full-regression-historical-fixtures-01；记录收集/阶段/完整 JUnit/exit、独立匹配原 nodeid、原无关通过和两原 skip 原因保持。原波次不改，若后续分片发现其他缺参独立规划。5191 组合只以完整分片替代映射核算一次，原 RED 与各级对照单列。

输入 SHA256 见 [plan.json](plan.json)。
