# G4 只读 FK 观测时刻对齐

GPT-6.2 Astra · 2026-12-02。输入固定在 [plan.json](plan.json)。

## 问题与证据

包装校验已通过；0003 对照在 read_approach.py 第144行配对断言首次失败。原式为位置误差及末端角度两个条件的合取；错误堆栈不能判明是哪一项失败。0005 原失败仍为 APPROACH 超时。

## 源码与竞争假设

按冻结 backend.py 的 guarded stepping、mj_step、_notify_physics_observer、_collect_actuator_snapshot 对应实现及物理快照逐行追踪：pre_joint_positions_rad 取自实际 qpos，物理快照读取 data.site_xpos[tcp] 与关节。核验原动作结果读姿态及位置的确切调用点、渲染/传感或显式 mj_forward 刷新点、积分器、原生3.3.7动态库和实际启动库来源。候选解释包括 site 使用步前派生量而 q 已更新、显式刷新产生边界特例、模型/scene覆盖或site/坐标不一致、角度定义差异。不得先假定统一滞后一行。

## 只读识别

先固定输入散列并在新的派生位置运行只读比较。分别对三组完整 APPROACH 按 episode 和物理步对齐每个实际观察 t。独立列出 FK(q[t])、FK(q[t-1]) 和 FK(pre_joint_positions_rad[actuator.physics_step=t]) 的 x/y/z 与原 tcp 比较，另逐分量验证前条 q 与同一步 pre-q 相等。派发首步也须从完整原始前序记录取真实 q，绝不填补/复制首值。输出逐步残差、各轴峰值、首个/全部不匹配、动作起末与可能刷新边界；单独报告各候选终态姿态误差与记录 orientation_error_deg 的差，检查角度度数、目标旋转、原函数，另保留终点位置判据。静止区多个候选并列不能作为辨识证据。核验模型 SHA、实际 scene 组装对机器人链的影响、joint/site id/父节点/地址、基座与 TCP 位置及四元数，必要时在同一合成场景做无步进 mj_forward 对照。不得引入 mj_step、渲染或任何物理 rollout。

## 最小修复与反例

仅在冻结源调用时序、动态非零步的全窗逐点验证以及独立终态角度共同支持时，修改只读派生器 FK/singular/angle 的对应 epoch，明确保存实际 observation_step、kinematic_q_step 和来源；不重标原始 q、步、TCP。保留既有 <1e-10 米与 <1e-8 度阈值和所有包装、命令、物理及哈希断言。分时刻规则仅在源码给出明确分支且每个对应点匹配时成立，禁止对每行选择最小误差。负对照验证错移一步、错TCP或变异输入确实被拒绝。若不能确定，保留原始数据并将未确定时刻的 FK/角度/Jacobian 派生项标 UNKNOWN，记录残差和范围，禁止基于这些量作根因结论。

## 验收与停止

在原栈和固定输入上两次独立冷读相同派生量并比对，保留最初断言失败。可继续已有只读诊断中不依赖这些量的证据。新源差或新失败另请 Astra。不得修改运行树、预算、门槛、账本或此前原件，不准模拟、云调用或继续0006/0007。本轮仅制定计划。
