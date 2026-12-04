# 已接收计划的原合同采用拒绝读回

## 实测边界

单笔实际红块回复 5.474036s；同域 WORKER_COMPLETE 原帧 age upper 5.644049264s、SQLite 5.982411374s 均 VALID。真实 rev4 COMPLETE_PLAN、planning_source_usable=true、十步。无 adopted original/publication/ack/BOUND，安全停止后没有物理步，零普通动作，目标外且稳定放置0秒。泛化错误不证明5秒动作门触发。

## 首个可证的语义阻断

对静止副本读出的原 rev4，首尾均为 HOME。bootstrap_contract 只绑定预声明身份/别名及时间，不删除 HOME。compile_worker_original_plan 在循环首步先查 _PRE，冻结版本 _PRE/_POST 均无 HOME；因而到达这行必抛 unsupported visual skill has no registered original requirements。条件 robot_at_home 属条件注册表，不能充当 HOME 的完整原始技能语义。确定性不可编译与真实首次异常是两个结论；原 job 的 live check_active、is_adopted、bootstrap 读回及时间/身份前置仍可能更早拒绝。

## 独立双冷

封存所有列入清单原件，仅向新私有目录复制 quiescent jobs/events SQLite、WAL/SHM 等现存侧车和原帧；副本前后核 SHA，连接副本 mode=ro、query_only、integrity_check，禁网、禁止存取 profile、禁止加载 worker/渲染。按 job/run/attempt/lease/episode、角色/资产、源代核单一完整事件，读取 rev4 payload 及其 COMPLETE_PLAN 原操作 window、state、完整十步摘要和 source hashes。两次独立进程核相同结果；对外仅列指纹、时标/步骤类型/聚合指标，不输出原提示、响应、私密 profile 或数据库。

## 复算顺序

按封存版本区分 complete_plan 内事务返回后的 check_active、执行层 check_active/role/WORKER_BOOTSTRAP_PLAN、run_online→run_worker_online 与 adopt_plan 入口。记录最后实际层和事件；若日志只能证明事务 committed，不能假设 adopt_plan 已进入。以 rev4.updated_at 为下界、SAFE_STOP.started_at 为上界，核真实前一 lease observed_at、acquired/expires、任务/verification 截止、同 episode 捕获及校准、编译器源清单。若同域、UTC 或 lease 刷新记录不足，以区间和未观测值报告，绝不回移当前时钟、冒充当时有效租约。用原注册证物中可绑定的真实 plan_id、robot_id 构造严格类型并离线调用 bootstrap_contract、compile_bootstrap_original_plan；同一冻结时刻与区间端点分开记录。plan_id 如未落盘，不得补造真实身份；可先复算与该值无关的前置及 HOME 成员断言，若用独立标明的 counterfactual identity 纯函数控制，只报告对身份无关的阻断，不能当作历史重放。

## 注册/发布边界

逐层列 compile_worker_original_plan→freeze_original_visual_plan（逐项全条件、依赖图、签发时刻）→第二次冻结 camera descriptor→bootstrap_retry_budget→initial checkpoint/hash→VisualBootstrapPromotionInput→SQLite.initialize_visual_owner_if_absent 的 initial_inputs、CAS、_promote 重编译与重算重试预算、atomic publication。上层一旦确定拒绝，下游只读列未达到，不能伪造已注册 original 或调用真实库写路径。若有原正向完整输入才在独立内存核纯 promotion/注册谓词；禁止从事后 STOP 状态推定入场瞬间。对照测试以原步序核首尾 HOME、条件映射与技能映射的区别，变更 role/lease/frame 的负控只能放隔离副本。

## 验收与后续

双冷记录输入/代码 SHA、每层可达性、原错误类别、真实观察时间或缺失、最终 raw UNBOUND 与物理结果；只在原异常直接可证时标为现场首拒。后续若需支持 HOME，另轮先核 planner 合同生成与完整工人支持的匹配，必须能证明 HOME 原始完整前后置、机器姿态测量、权限安全/原5秒 TTL、lease 和硬限、实际无动作时不得声称完成；不裁剪 HOME、补假事实、放宽动作校准或重写已提交计划。本轮无修复、重启、模型请求或正式样本。

原件与实际运行源码 SHA256 见 plan.json。
