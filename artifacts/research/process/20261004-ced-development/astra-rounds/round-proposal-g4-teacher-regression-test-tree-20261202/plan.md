# G4 回归测试树暂存修复计划

制定模型 gpt-6.2-astra。

隔离 RED 的模块来源已验证，GREEN 为 18 项通过；广泛回归退出 4，运行 0 项。stderr 指出 tests/test_recovery_wall_teacher_checkpoints.py 不存在；regression-origin.json 显示加载了已修订隔离模块。

目标 tests/ 已有三个归档测试，对已存在目录执行 cp -a test-sources/tests test-runtime/tests 会形成 tests/tests/。所缺测试真实位于下一层且 canonical 来源存在。

仅在新的 test-runtime-flat 暂存；保留既有失败树、全部日志、冻结 inputs 及独立运行准备链。不得修改候选生产源、测试内容、选择器或放宽验收。

核对输入、候选 SHA 及已锁定的广泛回归选择器；新建专用空目录，从 patched runtime 逐字节复制至新目录（勿复制失败的 test-runtime），再将 test-sources/tests/. 的内容复制到其 tests/，将 pinned pyproject.toml 复制到根。归档已有同名项先核对来源；新树必须与 canonical tests/ 的完整常规文件集合按相对路径及 SHA256 完全相同，列出缺失、多余、内容冲突和数量。拒绝不明链接和 tests/tests 意外层级；显式确认原选择器列出的每一文件和代表文件存在。候选模块 SHA 和原归档源码清单保持一致。

在新目录以前轮真实解释器、同一来源核验 pytest 启动器、相同配置意图和原选择器执行；只更新工作目录、来源路径、临时日志目标。pytest 同进程采集前核实真实源路径与 SHA 并输出，写新 argv/stdout/stderr/exit/JUnit。验收需非零选中及实际执行、无 missing-path/collection error、完整结果和全部相关 gate 通过。任何下一项意外失败保留原始失败并先规划。

本轮仅修复测试暂存。已准备的实际 lineage 保持独立，真实 execution 等待相关回归和前轮全部准入条件。

## 输入 SHA256

- `5dff8c986466ba359c58073351d86474b60d1088678ca2fd6ef06d921b0902ec` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/regression.stderr
- `7de1555df0c2700329e815b93b32c571c3ea54dc967b89e81ab73b9972b72d1d` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/regression.exit
- `16d67e46d5520043f3d982c140172c4fb75ae44ccca8af3036f7fcc7a429896b` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/regression.stdout
- `c06cb1d6d70b521ff84ab37e144530bdb8e87cba40caf9b1eb62e4246af8bc49` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/regression.xml
- `9ac8c0e2d472795c9e66c1479933e9ef15ec3b1165441b90e0592d62c7b7d4bf` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/regression-origin.json
- `059772659014efa8db745f83bd29a56c4c884aa86eb187695d0f3426472e1b88` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/regressions-sources.sha256.json
- `cda6f003336e43c0c23ca943fecbdeea8aaea8262497db23a9e738624a365c43` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/runtime.sha256.json
- `39beb7e5ad8cab5fd2387c462d850d6182e3763935625fc957ce2715907a2989` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/runtime/src/cloud_edge_robot_arm/research/protocol_generation.py
- `034a85388f25f1aedfb856f1783e6d3c6a3413f00d4a1825b907fe3749399565` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/test-sources/pyproject.toml
- `1055f159ff0d294251ea8192ec5210c8fbf3cc4ea56e75c1e43df45c99b3e475` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/test-sources/tests/test_recovery_wall_teacher_checkpoints.py
- `1055f159ff0d294251ea8192ec5210c8fbf3cc4ea56e75c1e43df45c99b3e475` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/test-runtime/tests/tests/test_recovery_wall_teacher_checkpoints.py
- `2f0f46e8298c95362bba63d678e90e8bc4771318948d884c224b9918a8084c7d` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/gate-green.xml
- `4a0a9401c21b077663383a06a58fc3e02ebf645eab1b23dd63f0766cbbe62d4e` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/gate-green-origin.json
- `8f6f12bd38a8403a5d3a90aca7e52e260e5a4975dfaac481f8748c29219e34b1` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/gate-red-isolated-origin.json
- `8250d20f42b419af40706490ead78aabab9feba93eab09a3f626e3de5256e1f4` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/cadence-gate.ini
- `5fdb404402475bb88f0b5d1e9ac29ba450f7024b06adddf88c500b1facc2c9a1` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-teacher-gate-pytest-import-root-20261202/plan.json
