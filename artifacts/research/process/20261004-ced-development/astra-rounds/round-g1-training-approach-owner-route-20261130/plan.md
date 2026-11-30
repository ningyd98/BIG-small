# 训练 APPROACH 的同作业路由

现有 worker 经 recorder→SkillExecutor→robot.approach，原光学 Episode.execute 经 PRE、servo session、RecordedExecutor→同一技能方法。但 run_bound_training_approach 没有正常调用者；登记的工厂与V2本身均拒绝原生派发。

在训练专用正常技能入口接合已验证 V2 及同一 worker 的原生 owner/session/meter；非训练和 MOVE_ABOVE 原样。只有已具备同作业原 PRE 与 RecordedExecutor 时钟才能借用现有 session，绝不构造缺失的帧、lease、episode 或跳过签名。

首窗停止与原动作成功/独立验收分别登记；完整九行、同次时钟与原首拒分别保留。第一拒绝立即阻止后续派发、禁止 GRASP；源绑定、过期、错误owner、时限及普通路径用无物理Python入口测试。区分完整现场两入口能否原样汇合或尚有架构首阻。

范围仅工作树正常工厂、训练技能入口、原训练所有者适配器与本轮离线测试，不修改冻结V2和现场发布。如不能贯穿两套 recorder，记录具体缺件，保留可实证的路由及早拒。未获授权时生产拒绝，无动作、B03、签发。

实现前核对 plan.json 原件。
