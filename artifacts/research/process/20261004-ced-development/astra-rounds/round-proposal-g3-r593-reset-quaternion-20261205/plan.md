# r593 正常 reset 的物块四元数

## 证据

正常 reset 在 backend.py:880 调用 _set_free_body_pose；1416ff 写 XYZ 后无条件写恒等 wxyz。PhysicalScenarioConfig 仅通过 Pose 传入 XYZ。本轮静态核证，原生 RED 待实施者保存。

## 实施

在 PhysicalScenarioConfig 最后追加内部可选 object_quaternion_wxyz，默认 None。合法配方固定生成 (cos(.055),0,0,sin(.055))。构造时拒绝长度错误、非数、非有限或非单位输入；不得默默归一化。reset 仅在原对象姿态写点使用该值，None 明确使用原恒等；目标区、控制与 reset 次序不动。请求只能选择登记配方，不接受直接或嵌套四元数 override。

## 兼容前置

检查 dataclasses.asdict、场景序列化、原哈希与协议重建消费者；历史默认配置若有冻结 wire/digest 必须保留原字节，None 不能成为新增持久键。记录变更源 SHA，原资格只适用于原来源。

## RED

在隔离原生 MuJoCo 中用父轮固定派生 XML 编译，读取 object_free 的 qpos0 证实 yaw=.11；以正常 reset 的实际关节 wxyz 和 body rotation 对照，旧代码应返回恒等。分别封存编译值、reset 值、RESET 操作账本、episode 与步数；不许在测试或应用补写 qpos。

## GREEN

通过一个正常 reset 同时应用登记 XYZ 与 yaw，读取同一 episode 的真实关节、世界旋转矩阵和 step0 帧；用双精度误差 1e-9 验证物块位置及相对 Rz(.11) 的矩阵元素；四元数允许等价整体反号，拒绝 xyzw 错序和轴向错误。验证旧 None 在非恒等 XML 上仍复位为恒等，原 XYZ 保留。以应用证据独立确认无物理积分、零命令、无二次 reset 或重摆，含正常 reset 内自带采帧；篡改或缺证即拒。

## 执行边界

父轮原版本与资产 SHA 匹配、软件 EGL/锁、禁外网且无真实硬件。软件/原生回归与一次父轮 Workbench 应用准入分别记录，不额外消费应用槽；双进程独立读回。未达即暂停该入口，保留原始失败；不计九组、不授权动作、无云训练。

## 输入 SHA256

- 35099db3aa50672ccc915431632fad464c62f5c64a47f393a02e560e848b26dc  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation/models.py
- e9e58865abddf8fe2795cbbbe5b5e0377f8f3818fe0f39ad8222fefeb1214537  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py
- f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/capture.py
- cea44e5c4d3161b5bcf6c9e82618324f335f22dda644915a52ee6ba5a0579992  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-first-teacher-entry-20261205/plan.json
- 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140  /tmp/bigsmall-g3-source-IDgFt5/assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml
