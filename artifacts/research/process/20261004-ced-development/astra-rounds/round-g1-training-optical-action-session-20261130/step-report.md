# 同一执行 span 的原视觉会话与动作时钟

基线 4586e5eebfe96168da3a16e6f4f5516b8a24ff04。先登记 plan.md 与 plan.json，输入摘要及原失败见 plan.json。旧原路径将 PRE、参考曝光、OpenCV 反馈闭包、发令和视觉清理放在 Episode.execute 内；collection recorder 也会调用一次 SkillExecutor。直接嵌套这两条路径会发生二次派发。

从 Episode.execute 抽出的 optical_action_session 接受现有 grounded contract、step、binding、PRE 像素和开始时钟。它调用原 admission、reference、OpenCV provider、逐次 FEEDBACK Shield 和原视觉作用域，退出时保留控制/视觉日志；这个会话自身不发令。原八技能入口继续在其内部调用一次原 executor，原 POST、LIFT/RELEASE 驻留和失败规则沿用。RecordedExecutor.execute_attempt 与训练接线共用 record_attempt，核对原 ActionClock.dispatch/returned_at、命令顺序和间隔，并在抛异常时保留命令记录。

训练分支在 VisualRawRecorderV3 已打开 action span 并消费 registered PRE 令牌后，经 NativeFullHorizonRecorder._invoke_executor → invoke_optical_measurement 进入同一个会话。保留的原 PRE 只在当前 execution、同一绝对步与 recorder span 中可读。reference 单独在该步经 recorder 采一次，FEEDBACK 仍在原采样点取一次。PRE 成功后在同一个原时钟内调用唯一底层 executor；PRE 拒绝时零派发，执行异常收尾后清除暂存 PRE 与视觉会话，meter 记录首拒。正常入口只接受 attach_optical_episode 核过的原类型、作业、租约、同一原计划、worker 和 executor，普通作业按原接口调用。

## 训练原档的 APPROACH 实证

train-full-04/cvfix-t02 的原生 APPROACH 在第 856 步的 PRE、独立 servo_reference、第一次 feedback 具有三个不同的帧 ID。PRE 是前一动作留下的实拍帧，后两次均是同物理步的新曝光。两个冷进程核对父分配、索引、文件、原运行代及视觉源码 SHA，从注册 handoff 建原 tracker，再按原角色与历史时钟使用端翼发布代原 OpenCVServoFeedback。得到的目标为 (0.44420174726610384, 0.0104991256783286, 0.04617279819708261) m，与同次 FEEDBACK 原记录逐轴完全一致。原 PRE 与 FEEDBACK 均记 CLEAR。此处重算了视觉目标，CLEAR 为原档读回。未用其他动作帧替代 APPROACH 角色，handoff 仅供其原 tracker 初始化。原始输入定位与 SHA 见 plan.json、cold-1.json，第二进程输出逐字节一致。

从工作树直接尝试旧几何、缺原场景 context、漏 tracker 历史时钟及采用默认侧标记族都产生了真实拒绝，保留错误与勘误。归档验证严格进入原发布代，匹配原场景、原阶段时间与原装配登记的 marker family；不改图像与原门。这项历史回放未签发本次作业许可。

## 软件检查与现场边界

72 项通过，其中本轮 7 项和此前 65 项。原 Episode.execute 的记录测试核对 PRE→reference→一次 dispatch→POST、PRE 首拒；训练 recorder 的替身测试核对真实共享会话与 ActionClock、0 或 1 次下层调用、原控制器返回与抛错的命令记录、视觉清理、首拒停止和普通路径。夹具替代当前所有者、原光学 admission 和 provider；现场光学行为另由前述原档读回验证。两次夹具字段遗漏的原始回执已保留。

**生产入口的下一处首拒是 original optical owner not attached。** 原 ClearanceEpisode.__init__ 仍构造自己的 backend/robot/RecordedExecutor。borrow_registered_owner 能提供真实 worker/lease 引用，但当前工厂尚未将同次 RESET、scene 绑定、校准、证书、前一 MOVE_ABOVE 的实际末帧与原 report/action 状态构成一个借用的 ClearanceEpisode 并交给 attach_optical_episode。新的共享会话与时钟已具备，不需再嵌套 Episode.execute；发布端翼代还须保留 g1_mount_runtime_build 对 marker_family_id 的正式装配替换。现有发布始终 prepare-only。本轮真实训练、原生初始化、RESET、积分、曝光、签发、B03 和正式验收皆为零。
