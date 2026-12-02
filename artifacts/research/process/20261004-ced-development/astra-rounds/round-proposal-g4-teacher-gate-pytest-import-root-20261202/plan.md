# G4 pytest 测试导入路径修正计划

制定模型 gpt-6.2-astra。

错误进程以 exit 2 结束；ImportError 明示主树 BIGsmall/src 下的 protocol_generation.py。根 pyproject.toml 将 src 和 . 注入 pytest，测试位于根项目的 artifacts 内。此前输出不可计为候选 RED。

03 实测中两侧 3301 个物理观察、3300 个执行器行、521 个命令及五个显式帧成对通过。故障至前缀 23.310→4.166 秒，LIFT 15.270→0.412 秒，教师隐式捕获 1453→0。scope 退出负例与六种证据篡改检查通过。候选产品修改尚未实施。

仅修订测试启动命令/临时本地 pytest 配置和诊断来源记录，保持已冻结测试、宿主和导出的产品源以及旧日志不变。复核摘要后在导出 runtime 工作目录以既有解释器启动，使用 -c /dev/null 或独立临时 pytest 配置，显式 --rootdir 与 -o pythonpath=<runtime/src 的绝对路径>；若实际项目测试另需 runtime 根作为脚本导入路径，限定为同一导出绝对路径。

在同一 pytest 进程完成配置、收集测试之前，用本地只读 pytest 插件/pytest.main plugins 的 sessionstart 钩子导入 protocol_generation。比对 resolve(__file__) 与目标 runtime/src 下确切文件、SHA256，写出解释器、配置、rootdir 和 sys.path；路径或摘要不符立即失败。不要从另一进程的 find_spec 推定 来源。RED 必须只出现已知缺失 _offline_teacher_capture_scope 的预期收集错误、限定测试、恰好一条错误/exit 2。修正的命令、环境及 stdout/stderr/exit 写新文件；来源验证先于确认 RED。

正确 RED 后依前轮有条件计划推进独立候选；GREEN 用同一启动和来源核对，锁定修订后源码摘要及预期用例数，并运行原定正常入口和受保护场景回归。此计划不扩展产品修改范围或独立真实运行资格。不同失败保存证据，转新一轮 Astra。

## 输入 SHA256

- `42fdefae6dff25d26e3ded9ab39c7910ee8116f4aed2e9d8f60eee23809e0933` pyproject.toml
- `10883ac533a86b727d6510619877c4b3a9e7ac7c0aa138c8d4eb1c48d4ece068` src/cloud_edge_robot_arm/research/protocol_generation.py
- `29c06a773555e6709c5c77c0f665aa3e618939ffa511413a51756018dd078823` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/runtime/src/cloud_edge_robot_arm/research/protocol_generation.py
- `c2a282937dfeb1f102e44ed019a1a7a2606c72346aa5f07ce678ce2b523f52b8` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/test_capture_cadence_gate.py
- `092e6060c842eb718bbe7164fb4ddffbf599403a3802ae02950c62209aea66de` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/plan.json
- `4c6f4b70b196ca00b462c53f24854676cb7cd963306f081167ef4a4b9a885478` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/gate-red.stdout
- `53c234e5e8472b6ac51c1ae1cab3fe06fad053beb8ebfd8977b010655bfdd3c3` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/gate-red.exit
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/gate-red.stderr
- `c6141b508a1c4189c13621c0d89d166d8417160cf863c27b7134c004a4d93d44` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-03/comparison.json
- `90d7364ebab2be6268e7eeab6fe6e844a358a843f360af44d3693f84db6083f4` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-03/scope-control.json
- `0980914aa29dd3315f5869ba3cd1b8c75c6bd089ca7e228d142fc428e0994d4a` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-03/tamper-controls.json
