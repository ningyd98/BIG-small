# 原生 WAIT 批次的结果交付与采集核验

## 新问题

第一候选同步旧实现红 5 项/7 项，候选绿 7/7。该套测试没有覆盖原生 batch 尾相机更新。step(1) 循环会增加 sensor frame、原始 CAPTURE 和 WAIT/归属检查调用，改变吞吐、采集及成功输入；第一候选仅作失败设计原件。逐件输入与三文件 diff 和新增测试的独立摘要随 plan.json 固定。

## 限定修改

沿上轮两代基线，独立分支改 request_control、clock、execution 及定向测试。保留原 step(n) 一次调用、WAIT purpose、批前后归属检查、backend 相机及 observer API。通用 bounded_model_call 只在 owned PLAN 下提供可选 cooperative callback；维持普通 on_wait、slot、线程发布与 deadline 的旧契约。clock 取原整批到期数与实际计数差，清除第一候选人为逐步拆 batch 的逻辑，保留同 episode 的部分失败记账。进度未知或不符安全拒绝。

## 同线程接线

run_visual_episode 已用 observe_physics_steps(collect)，每次 mj_step 后先追加样本、调用 monitor_physics_state；其原有 check_active、监督 poll、连续抓持检查优先。只在这个真实 collect 末端调用当前临时 checkpoint。真实 observer 上下文进入后登记可用性，退出无条件清除；_advance_wait_steps 在所属 claim 内仅在原 backend.step(n) 期间安装 checkpoint，finally 撤销，禁止嵌套/跨 episode/跨线程复用。没有该实际每步观察路径时，在开始 owned cooperative 物理等待之前明确拒绝。普通不使用 cooperative 的调用照旧。

## 交付规则

checkpoint 只执行取消、总截止和无阻塞队列检查，不发命令、不查真值、不访问相机、不补物理。已就绪异常在下一可观测检查点原样传播；取消/截止和之前原始安全 monitor 的拒绝按上轮优先。先检查再入 batch；在途 race 最多等到下一次原生 observer，单步阻塞没有绝对墙钟上限。成功只缓存，完整原批继续，同原算法在 caller 完成本批并收取结果后的最终 check 时刻冻结新整批债，完成后再按原租约/新鲜度/硬截止/complete_plan 检查。切勿按早先在途首次看见成功的时间提前截债，或重复执行最终债。无进度、过期、归属冲突必须原地拒绝。

## 失败边界

backend 在回调前已完成 PHYSICS；回调异常会清除 _step_observer 并退出，不执行该步后置 _capture_completed_physics_step，也不执行正常批尾 _update_sensor_frame。按实际 ledger、物理样本和实际计数区分这一步，缺失项记录缺失，不补捕、不伪造相机/目的区间。由 run_visual_episode 的既有异常分类和 SAFE_STOP 在回调退出后清退。检查 observer/context/slot 清理，保护性 hold/estop 独立于技能派发。

## 测试与命令

先保存第一候选 diff 和新增测试。用事件屏障和可控假时钟，让原生 step(n) 观察模型分别在成功、第一步错误、就绪前错误、最后一步错误、取消/截止、失租/监督或抓持拒绝、无 observer、同 episode counter 部分失败时运行。断言成功分支原 step(n) 参数序列、每批尾相机次数及步骤、每步 collect/guard 与固定债一致；失败触发点无后续 PHYSICS，已整合步计入，缺尾帧符合实际。先在旧候选得到 capture/guard RED，再在新候选绿；运行 .venv/bin/python -m pytest -q tests/test_visual_plan_wait_delivery.py tests/test_b0_wait_accounting.py tests/test_visual_worker_supervision_execution.py tests/test_rgbd_runtime_control.py tests/test_rgbd_lease_control.py tests/test_research_supervision.py tests/test_rgbd_closed_loop.py；复核前轮发布和主树两代以及相邻 MuJoCo observer/step-capture 测试。涉及完整 raw 比对时控制观测噪声 RNG、相机配置及不稳定 wall/UUID 字段，逐项列动态字段。

## 实测门

授权域和旧 seed 排除继承上轮。先隔离本地生产 MuJoCo backend 原版/候选用同冻结初态、合法相机、固定 n 和同一正常完整 batch 序列做开发 A/B，比较 PHYSICS/CONTROL 顺序、每步采样、每批 update 及 raw CAPTURE 的数目/顺序/step、原单次批前后 guard/WAIT、初末场景状态与相机像素摘要，保存无技能/保护记录；无该 backend 真实观测器时须标注软件对照。再以真正独立 development worker 槽验证原生丢包/终止，比较同配置的 batch 内采集序列与实测 8 步耗时；对不同 seed 不比较像素相等或预设绝对耗时。B0 固定 8 步整窗及门槛保持，减少捕获或删守卫绝不能换作通过。真 worker B 仍须同代有效角色/来源/工作预算，无同代角色则停在隔离 backend 实测和软件链，后续另行真实角色认证。本轮无云、无正式池、无实体。任何额外后端改动、来源或新失败另开计划。

候选补丁、测试与失败收据 SHA256 见 plan.json。
