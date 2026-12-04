# r593 已编译模型证据属性

种子 1824623731 已消费。保全首试全目录及数据库、原队列和释放租约。execution.json 记录 FAILED、TypeError、零实例采帧；代码执行顺序定位于 initialize 返回之后、进入 RESET 之前。零 planner。

离线 RED：禁网、无入队、无模型/硬件，在固定软件 EGL 与原渲染锁下直接调用相同 r593 采集函数，以真实 MuJoCo backend 复现 dict 不可调用，封存异常和操作次数。不要用返回 dict 的模拟方法遮蔽生产属性契约。

唯一产品修改为 compiled = simulator.model_parameter_evidence。保持 @property、编译 XML 摘要与夹爪守卫。用同一无队列入口完成真实 reset、step0 姿态与目标区比较、相机内外参、同状态三 pass RGB-D/实例、ID7 检测、证据构建及 shutdown；核预定六条操作边界、零步/指令/故障、媒体可读。运行原20项及新增属性回归。后续条件失败时保存原件并另案，不能直接启动队列。

全部离线条件通过，在原登记锁下对完整已用清单和并发保留核验全新 seed，分配全新私有根、job、attempt、lease；旧 seed/租约永久禁重用。按父轮限额和安全条件仅一次正常 Workbench CAPTURE_ONLY，双进程冷读原件；开发 reset 结果不计正式九组。

## 输入 SHA256

- 16e4b018d1d5280b655fb70bf20863e14f0541542a490e6173700aa7f37c1c3a  /tmp/bigsmall-g3-r593-workbench.wqpbv9/execution.json
- f774780dfebeffdb899931f8adce96ca2fdd0a93a669d1a1ad844613a7b31e67  /tmp/bigsmall-g3-r593-workbench.wqpbv9/queued.json
- 048ae97532dd1008560a18e93af46bb492fd4f719fb64e40775b650ae17e6371  /tmp/bigsmall-g3-r593-workbench.wqpbv9/run_reset.py
- 1a4a257a3849a5ff9460639fb7264ece1a0730a9cbf9cd7560c6d670a0a48069  /tmp/bigsmall-g3-r593-workbench.wqpbv9/launch.log
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /tmp/bigsmall-g3-r593-workbench.wqpbv9/seed-hits.txt
- 2965cc2dd80600ea84d8193ef4c1873b3ae50a46c4d896fbb87ce2af20ebd325  /tmp/bigsmall-g3-r593-workbench.wqpbv9/application/phase11_1/runtime/sim-bd3d2bced6e3/lease_history.jsonl
- 3e1505a7e7089b21bdbebd256212fba5f43a79854630a3f35f7b8297cd67727f  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/capture.py
- 69cbfd55c37c9dfd675bd0ecbaf50d7b178c77f442cd8735ec59c5b1b2ce9c64  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py
- 60f0e84e72dcab453a5ee61275ec696fcc953adb8a40b988d58e5ad95ffb5e48  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/r593_reset_recipe.py
- b38ce385d77887d2474dda4f951c633fb42b23ad2668e7d1ad4ec697331f7188  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/tests/test_r593_teacher_reset_entry.py
- 1d57f66b6746a518b3e7409865cd4428f487c1f722b4ce01843d99003c671729  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-region-default-20261205/plan.json
