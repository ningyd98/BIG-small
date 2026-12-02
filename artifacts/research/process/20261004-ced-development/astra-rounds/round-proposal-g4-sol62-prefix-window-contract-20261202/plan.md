# 抓持后全剩余窗口的完成标志

作者 GPT-6.2 Astra。

1. 真实免费预检记录 move_above 命令区间 0→145、approach 145→256、grasp 256→257；故障前后均有实测保持窗口。首个 lift 收到 SAFETY_PAUSE_REQUESTED / SCENE_MISSING，命令 258→258；新请求帧已留存，未写 binding，零云请求。预检止于 COMMITTED_PREFIX_OR_WINDOW_CHANGED。

2. 已确认实际语义。生产 authorized_window(context,True) 从 dependencies.completed 派生替换和保留的有序 ID。此 full_remaining 模式保留所有已完成项，替换所有未完成项。开发 build_context 对七项强制写 False，未同步已经可信记录的成功前缀。计划期只读对照用原 events 的 FAULT 前成功回执提取三项 ID，以 -I -B 调生产 authorized_window（无模拟器和模型）；原布尔值返回 first=move_above，replace=七项，preserved=空。仅按实际已完成 ID 设置布尔值后返回 first=lift，replace=(lift,move_to_region,place,release)，preserved=(move_above,approach,grasp)，两种版本字段均 1/1。对照属于软件语义验证。

3. 仅修改本次开发 runner、冷读和定向测试。实施前重算所列输入，确认旧 raw 字节。用实际成功的 prefix 回执生成 completed 序列及集合，拒绝同名、错序、缺失、非成功、错效果归属。checkpoint.completed_step_ids 和 request.completed_step_ids 与其一致；checkpoint.pending_step_ids 为原合同中逐项排除已完成，必须精确等于原四项。StepDependency.completed=step.step_id in completed_ids。断言合并前 window.first_affected_step_id、replace、preserved、版本/序号，且两集合不交、并集严格覆盖七项。保留现有通过 merge validator 的约束。比较合并前后三个原始 TaskStep 的确定性 JSON 字节；只按已确认四项顺序派发，后端 GRASP 重复为零。

4. 先用冻结的失败回执跑确定性 RED 与 GREEN，复用生产 authorized_window 和实际开发构图路径，覆盖错误 flag、遗失/重排/伪造 prefix、变更任一已完成步骤、重派 GRASP。按关联测试及前轮回归重跑。保持原 PRIVATE，锁定新的免费输出 PRIVATE/preflight-window-02/raw，两个新证明 PRIVATE/preflight-window-02-a.json 和 PRIVATE/preflight-window-02-b.json；入口和 paid 哈希重算根、路径测试同步绑定上述三处。paid 数据仍只准全新 PRIVATE/paid/raw；保持同一 PRIVATE/paid.claim 全局一次额度，不另分配。旧 preflight/raw 和任何旧证明均不得写入或用作付费准入。新证明沿用逐字节一致、当前 runner/plan 指纹和所有原始件摘要校验，保留无路径别名、两模式隔离等原门。

5. 新的完整零付费实跑由原起点复位，必须通过实际持稳、真实拒绝、窗口、合并、后缀执行、独立终态和两次冷读。冷读对账原始事件 prefix、显式 checkpoint/pending、窗口、合并前后原始 prefix 字节、实际后端命令与独占效果，必要时保存新开发回合的 before/after 合同及窗口原件。只有新预检双回执及原全部门满足，才可按既有授权发最多一次真实请求，TTL 10 秒。其余资格、预算、安全限制沿用原计划。新失败保留原始件并另立 Astra 轮。

输入 SHA256 见同目录 plan.json。
