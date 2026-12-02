# 已完成抓持后的单次 Sol 恢复开发试次

作者 GPT-6.2 Astra。

## 问题与边界

eae75dc72dcf667f8d288d27b15cdcaad9c0d198。上一开发配对各实际调用一次，目标移动在首个动作前，实跑的已完成不可逆前缀长度为零；仅软件负控曾拒绝重派 GRASP。本轮单臂、单个新私有 episode，formal_accepted=false、正式新增 0。只写轮次目录内开发适配器、冷读器、定向测试、报告；只在私有新目录保留原始件。规划阶段零实跑、零云请求。

## 固定入口

复用 run_pair.arm_run 的实际模拟器构造、显式采帧上下文与逐物理步观察器；S01/31、原 Panda outboard v3 XML、640×480 顶视 RGB-D、marker 7/0.045 m、PICK_XY=(0.45,0)、PLACE_XY=(0.20,0.25)。原七步、控制参数、research_safety_shield、SkillRegistry.default、SafetySkillExecutor、原合同 120 s、故障 Rcap 60 s。禁止触碰硬件。预检和实跑各从独立真实复位开始，不从快照直接制造抓持。

## 1. 固定事务边界

初帧调用 pair.locate 完整检查红块、绿色目标区、标记与标定。base.make_contract，执行 move_above → approach → grasp，每次保存调度前后命令索引、原始 ActionResult 和 SafetyShield 判决。仅成功回执生成已提交 ID，记录 task/plan/seq/step/attempt 与 effect:<episode>/grasp 的唯一键；跨版本用 episode+逻辑 step/effect 禁重复。禁止按 plan_version 重置已提交集合。整个 episode 只准一次后端 GRASP，失败的预检/实跑分开计数。

## 2. 抓后实测与注入

准确时点是第 3 项 GRASP 成功、且第 4 项 LIFT 首次派发门前。保持原夹爪闭合、backend.hold_current_joints()，用连续真实状态采样证明至少 0.1 模拟秒所有关节 |v|≤0.02 rad/s、双指接触 object_geom、无急停/碰撞/禁碰、物体仍受夹；同步记录 hold 命令与前后样本。此时物体可以仍受桌面支撑，不能宣称已离桌。重用 SceneAndTelemetry 的一次性场景输入丢失：前三步 drop_first_scene=False；在第 4 项 start_step 后、execute_attempt 前仅一次置 True，记录输入渠道主动丢弃该次新场景（完整 scene snapshot 缺失，包含目标区；不声称像素遮挡或物体移位）。从当前 TCP 重新 base.make_step("LIFT",robot) 并将同一对象绑定合同中的 lift，禁止使用 reset 时的 LIFT 绝对姿态。要求真实 executor 返回 SAFETY_PAUSE_REQUESTED/SCENE_MISSING、action_result=None、后端命令计数无增加；随后实测同标准持稳。任一门不符即停，零请求。记录原始错误，不用自写拒绝取代 shield。

## 3. 抓后视觉和权限

新采请求帧绑定校准、相机、分辨率、episode、采帧时刻、marker 注册；初帧红块与标记已确认。抓后红块可能被手指遮挡。限定本次视觉查询为绿色放置目标；使用 pair.component 的绿色阈值、唯一连通域面积≥1000、质心在内、有效米制深度、世界位置距固定 PLACE_XY≤0.005 m、地面 |z|≤0.008 m。复核帧重复同门。保存抓后实际 marker 状态；绿色定位只依赖有效原相机标定，持物身份独立来自已核验 GRASP、持续双指接触与闭合遥测，禁止用前帧补目标像素。绿色/抓持任一不可核实即停。原研究移动工作区、速度、加速度、碰撞门全程生效；预检对照 base.make_step 的实际 TCP 相对提升 0.10 m 和原锁定目标区 MOVE_TO_REGION/PLACE 姿态，调用同一 executor 完整预演。若缺场景未被明确拒绝、真实安全门拒绝该姿态或参考区不在工作区即停，不移动目标区、不改 bounds。

## 4. 单次意图

checkpoint.completed_step_ids=[move_above,approach,grasp]，pending=[lift,move_to_region,place,release]，failed_step_id=lift；同时绑定实际已提交回执、effect、缺失场景事件、当前持物状态、真实请求帧散列及当前版本。用 authorized_window(context,True) 得到原序四项；校验 preserved 三项。只请求这四项，使用 VisualRepairIntent 原 schema、pair.binding_for、严格 parse_intent。提示必须描述缺场景与已抓稳；LIFT 仅允许原位竖直提升的既有技能，target_pixel 和 destination_pixel 均 null，三个放置相关步骤仅允许绿色区域 destination_pixel。既有 request_real 硬编码旧故障提示，复用其传输观察、模型检查、计费与密钥过滤逻辑，在本轮适配器传入新消息。不得使用旧 messages_for 原文或旧 local_merge 的红块 LIFT 像素门。云端不能更改姿态、位移、力、阈值、步骤或目标区域。使用原研究端点/配置的真实 REPLANNER（gpt-6.2-sol），既有付费开关与凭据只检查就绪，禁输出。唯一持久请求槽在传输前独占认领，禁自动重试与进程重启重发，超时/缺响应/响应错误保留占用。

## 5. 零付费预检

先以真实物理/同资产跑完整预演，使用明确标识的本地 schema 对照，禁止网络。要求真实 GRASP 持稳→真实 shield 拦下未下发的 LIFT→新帧绿色与持物可见证据→原四步可通过相同安全门→独立判定放稳。负控独立覆盖伪造/重复已完成 ID、跨版本别名 GRASP、错绑定、错误像素、场景变动/持物丢失、工作区拒绝、TTL 超 10 s，断言零新增后端命令。冷读必须确认。预检失败即输出具体原始 gate、帧、命令和测得值，实际云调用 0；新根因按 AGENTS.md 另起计划。预检通过才启动新的实际 episode，并在请求前重新满足现场门。真实请求挂起时模拟器是否推进由样本/时钟明示，不把暂停的模拟时钟当成墙钟持续稳定证明。

## 6. 本地提交与冷读

收到实答后重新独立拍摄并验证目标区、已抓持、三项完成回执、binding、四项有序 schema、无重复、无额外参数。每个目标像素在原云帧和新帧皆落绿有效域且反投影差≤5 mm；冻结目标工位，以通过复验的区域作为原动作准入条件。读取两帧间所有更新，保证相机内外参一致。检查 0≤云帧墙钟年龄≤10秒、本地帧≤5秒，在本地合并与第一项恢复技能实际提交边界均验；处理时钟倒退、失效、无回执即安全保持、终止。仅此次决定授权固定后缀，后续逐步重验持物、原安全门与合同期限，不以旧云帧发起新决策。利用 ReplanMergeValidator.validate_candidate / merge_steps，完整前缀字符与效应不变；执行器仅遍历未提交后缀，从当前 TCP 生成 LIFT，允许一次真实成功 LIFT 派发，第一个被拒绝的调用仅属准入尝试。RELEASE 前必须在原目标区且安全高度正确。记录全物理序列、控制命令、原始帧、原生故障、模型请求响应、单槽账本和时间界。冷读独立从原始件重算，复用 read_pair.read_sample/first_placed_index 与物理 evaluator，校验步序连续、双指、举升、释放、整块入区稳定、安全违规、故障至首次独立终态墙钟≤60 s；逐步动作和原生后端记录关联，报告 GRASP 总派发=1、抓后重复=0、恢复 LIFT 实际派发数、云次数和 wire bytes。拒绝/超时也保留完整终态并明确失败。两次只读冷读一致。费用仅取提供方确定金额，缺失写未知。正式资格与硬件状态不变。

输入文件及 SHA256 见同目录 plan.json。
