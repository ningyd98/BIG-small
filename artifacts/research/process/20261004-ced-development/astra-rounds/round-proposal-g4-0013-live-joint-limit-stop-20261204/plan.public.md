# G4 0013 硬限位触发后的实时停止候选

GPT-6.2 Astra · 2026-12-04。原始证据、冻结源码与输入SHA256见 [计划与核验摘要](plan.public.json)。

## 已独立复核的原失败

0013/1全3116个PHYSICS观察按原有七个臂关节和两个指关节范围重新比较。最先触发的是APPROACH中的右指index 8，步1625实测0.040120728473164384m，超过含容差上界0.0401m。journal 3251 PHYSICS(1625) →3252 ACTUATOR_PRE(1626) →3253 PHYSICS(1626)。该点后有1490个成功积分样本，299个被接受的后续命令，首个seq255在步1626，步1625无命令；225个越限样本，全部物理观察estop_engaged=false。既有评分首因仍为APPROACH 1919步超时、actual T5 teacher action dispatch failed，独立教师终态另列HARD_JOINT_LIMIT。这里发现的是采集期间没有在首个越限处止步。事后物理评分有效，接触力/冲量未留存，不据此推断机械原因。

## 根因及有限候选

冻结 protocol_generation._collect_physical中的record先将快照加到raw并spool.append PHYSICS，再调用physics_check；后者仅在wall owner存在时核episode及PHYSICS_POST墙钟。教师on_step虽计算sample_physical_observation并缓存，但未据joint_limit_violation抛停；_recovery/独立评分在回合后工作。backend.step各循环在积分后才通知该物理观察，在下一控制/PRE和积分前存在真实中断点。墙钟_owner._bind_backend只绑定身份，不能假定安装原生execution_guard。开发候选可行，最小范围为仅在隔离R07本地生产者中增加一回合持久的hard-limit停止状态，在record的首个违规采样完成保留后触发typed RuntimeError（不得使用ValueError，skill_robot._move会将其变换为ActionResult）。首选直接检查原episode_evaluator.sample_physical_observation(snapshot,预构建的原CompletionCriteria).joint_limit_violation；若重复构造开销影响墙钟，提出并验证从原函数机械抽出单一纯谓词供原评估器和本地候选共用，exact zip(strict=True)、七rad加两m、界内含等号、1e-4本单位，不能另抄或调阈值。改动只写新私有导出；不要热改H5或引入全局普适的安全声称。

## 锁存与不得有尾部动作

设计首错不可清除或由重复快照注销的episode级latch，首错带episode/step/axis/原值/允许界/原因。违规样本必须是最后一个已积分样本，原raw/PHYSICS保留一次，对重入/重复同一步检查只读且幂等；若spool失败则闩住运动并记录证据不完整。保存当前PHYSICS_POST时间观察，明确磁盘失败与安全违规竞合的因果和第一错误；不得为获得完整元数据多走一步。_notify_physics_observer遇BaseException会清除观察器并重抛，单靠观察器不能保护意外吞错或重入。只读异常沿 teacher.on_step→backend.step→skill→_dispatch_teacher_action验证能透传；后者应封印INTERRUPTED、同一停止步和命令边界，不能伪造RETURNED、teacher帧或完整动作。明确专门检查motion_controller.finally的hold_current_joints、skill_robot的异常转换、guard关闭/stop_after_failure/emergency_stop会记录accepted hold/stop并可能写ctrl、teacher sensor scope退出。严禁在observer内部调用受_require_not_in_observer_callback限制的可变方法。先在私有候选试验最窄路径；若任何清理、重入或已解绑observer的同一backend能继续，只允许增加一个局部会话级fail-closed前置门，在实际command/hold接受或目标/ctrl变更前、step循环_apply_control/actuator PRE前、native mj_step前阻断；普通非候选场景保持原语义。单次检查放在teacher下一动作或只拦record为时已晚。不得为通过测试屏蔽正常硬件刹车或全局改写现有保护；若真实安全清理必须新增accepted命令/控制写，与零尾部目标冲突，先报告并停在失败证据，不改名隐藏命令。开发停止可以仅通过隔离模拟器停止推进体现，不能编造estop=true。

## 落盘和部分证据

冻结_step spool为独立写入机制，append不等同fsync。要求触发样本先记录、完整普通退出后spool.close/flush、独立读取原顺序；在诊断/写盘失败时停止且标INCOMPLETE。验证owner.finish(失败)、original command/fault records、finally写raw-observations、raw-actuators、action-events、commands、fault-events、pending observation/teacher frames、unframed-action和physical-terminal.failure；已经完成的前一个动作保留，正被打断动作仅标真实INTERRUPTED，outcome无返回时保留None。write_recovery_source会尝试序列化部分raw，若因中断动作不完整被拒，应保留首个安全异常与二级错误/已写原件，绝不补造命令归属和帧。没有证据即不可宣称形成完整源包、可训练样本或PROVEN。

## 先RED，后本地真实后端验证

从固定runtime建新独立候选目录 g4-0013-live-joint-limit-stop-dev-01；只复制校验的运行源/依赖、本轮测试及fixture，分别保存原manifest、delta和actual imports。先不模拟，按原0013原始顺序重放纯数据到真实候选记录/停止决策切点，旧冻结行为作证据；期望新逻辑在journal3251停止并保留它，拒绝后续3252及以后，原件一字不改。不许通过截短输入预构造成功。再以真实MuJoCo CPU后端、独立临时episode/非原场景和实际生产者/teacher observer/dispatch/finally入口做定向故障回归：优先在专用低层测试fixture设置可控关节初态与速度（只测试，不属于自然试验），开局合法并在一个小型真实step批次中靠真实mj_step得到首个刚越限的后置快照，不用伪造观察器回调或用真实0013场景重演。若自然阈值无法在受控fixture稳定触发，保留FAIL并明确较弱单测覆盖，不能替代真实集成。记录整数步/共同episode、native mj_step计数、actuator PRE、请求/接受/写ctrl、backend命令、teacher/cleanup、capture/observe时间线。观察后仍尝试同会话step(1)、批量step、joint/gripper、hold及再dispatch，要求全部在入口拒绝或已销毁会话不可执行，无accepted、无状态写、无新actuator、无新mj_step，也不可在重置同一episode后隐式恢复。负对照尝试吞掉自定义异常后继续，确认锁存独立有效。新episode安全对照可走完既有短路径，排除一律抛停；启用/无owner使用范围明确标注。另测低界/高界、臂与左右指、等界/nextafter内外、初始违规、重复快照、磁盘异常及wall同时失败。不把2400步开发力试验或原池再运行当回归。

## 有限运行和验收边界

只准隔离的本地软件/故障回归与原数据冷读。先纯CPU，再单进程串行真实后端小fixture安全/越限各一次；每例最多64物理步/60秒墙钟，最多1GiB开发输出，避开B0及云开发共享全局EGL/renderer锁；如正常教师夹具需超过界限则保留不完备并另审，不扩大运行。使用已资格验证软件EGL和离线环境；不改相机/标记、原H5/协议/记录/判据，不允许新原池分配、任何0013重试、0014/0015、云或真实机器人。双冷过程验证触发样本与时间边界，附安全对照、RED/绿色或阻塞、异常/完整性和峰值资源；原13项账本及所有原件SHA前后不变。只有真实后端、真实teacher栈、零尾部和原件读回均通过才称隔离开发候选验证；仍非正式G4或可上线控制。
