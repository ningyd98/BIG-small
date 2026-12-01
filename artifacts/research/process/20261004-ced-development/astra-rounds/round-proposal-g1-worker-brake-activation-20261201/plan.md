# Astra 计划 · 在训练 worker 发令路径绑定离散制动

## 问题与证据

四条 CPU 实验和独立读回已冻结，两槽制动均通过、禁碰为零。该实验使用归档条件目标、连续历史前缀和真实 MuJoCo，没有调用已签现场训练 worker。现阶段可交付的新增能力是同一制动在实际 worker 软件路径的可构建、可回读绑定。

## 固定目标与入口

从本机只读 59772a83e91693b82529b3f650a93b039f5b0f86f5616b096e202444e92e3c62 派生。真实 worker 调用链为 training_measurement_contract→g1_training_live_session.dispatch_worker_approach→run_registered_approach→verified_v2_robot/_move→TrainingController。核验训练 allocation 的 runtime_source_roles.training_entry、sources_sha256、训练 case/seed/episode、当前 PRE/FEEDBACK、同步 owner/原时限和正式 release 核验均在原路径。只修改受控子代里的 entry_v2.py 与 visual_servo.py、加入锁定 brake.py/重定时所需函数；必要的构建/测试/精简证据写新轮。原 runtime、候选 worktree、通用 backend、其他 references 及 release reader 保留原字节。默认视觉伺服不承担训练对象状态。

## 原 HOLD 与实际发令

entry_v2._registered 当前 already 校验相同 episode/tick/time 已接受且等于 q0 的 HOLD。在该点验证当前序号及有限七轴目标，用实际 HOLD 初始化 AcceptedCommands 并将相对 tick0 标为已接受（可调用 history.accept(0,hold) 纯内存）。不额外调用 hold 或 apply。visual_servo.py:190–204 在同刻 retained HOLD 的 next_control 是 5，原 worker 第一次真实 apply 在 tick5。离线记录替身若 tick0 处有显式 joint_target，只能作为数值投影的等效重复；分开报告真实派发计数及 fixture 的额外 tick0，禁止人为补发。动作从 zero,update,two 已登记曲线生成；在正常 TrainingReference.joint_target 原 grid/lease/episode/deadline 检查之后执行冻结 reference.py 时标（含前40步、原节点变化重建），再用 FeedbackBrake.target 和真实接受历史取得所求目标。不得绕过通用 clip/速度、加速度、关节限位及保留原 settle/hold 逻辑。

## 收到反馈与锁存次序

训练版 _update_approach_reference（父视觉循环约 248–265 行）对每个当前反馈先执行原有 verified_sample、端点跳变/包络/姿态检查和既有 correct_suffix。即使已锁存，目标变更仍须正常校正；correct_suffix 中当前命令和 incoming velocity 对不上原节点时立即用原错误拒绝。禁止伪造锚点、略过校正或把拒绝改成成功。仅将同一步真实反馈位置、同 episode/sim time/步的 trace 当前已采样 tcp_position_m、距离及依据暂存；若同刻 trace 或身份缺失拒绝，禁止用物体真值或命令 FK 替补。原 sample latency、解算、session.records 条数和外 guard 还会在 :269–300 检查。可在紧邻下一次真正 joint_target 时核对最近 session.records 的 feedback 步、目标与预算确已通过，按原反馈 elapsed 提交 FeedbackBrake.observe 而不是按后来发令步算距离；不需要添加通用反馈 hook。同刻先反馈后发令，若任何随后门拒绝，不推进已接受命令或跨次保留锁存。8 步反馈比5步发令慢，检查不存在复用/遗漏；锁存后新纠正合格时先更新源曲线，仍执行已登记的刹停，拒绝时不发下一条。原 15 mm 停窗由独立原 meter 执行，禁止用 16 mm 取代。

## 训练专用发令回读

在父 MuJoCoVisualServoController 提取唯一受保护的薄派发方法，默认按原样将原 JointCommand 逐字交给 backend.apply_joint_targets 一次。正常发送约 :334 及 terminal retain-hold 约 :310 两处调用该方法；不要为所有 reference 增加检测字段、回调、读账或第二次传送。训练子类 override 在 apply 前记原 episode、tick、sim time、next_command_sequence、被限幅后的 command 与本次 reference proposal；调用 super 一次，紧接返回、未 step 时只取本次新增的一行真实端末记录。验证序号精确 +1、type、accepted、无 estop、episode/时钟、expected tick、请求及 applied_target_positions_rad 均有限且与真实 request 和可允许误差匹配。只有真接受之后 history.accept(tick,applied)；异常/记录缺失/拒绝立即中止，保留原始原因和有限证据。不要每 5 步 deepcopy 全部 command_records，不再触发传感器/渲染/采图、写 SQLite 或在 live 上 forward。可在此 train-specific code 读取已有 _command_records[-1] 或现有 O(1) 读取接口，只复制必须标量和七轴，固定序号确保它是此调用记录。区分正常与 terminal 已派发记录，任何 terminal 成功仍不能冒充首窗资格。测试双路径。

## RED/GREEN 与现场边界

先在原实际入口以登记 fixture 验证未激活/发令不符的 RED，另做共享刹停纯数值控制。以真实 TrainingController 父循环、原 session 和记录式 backend 重放五种约束条件及两槽 same-tick retained HOLD，测试 5/8 同刻、late correction 后合格或原样拒绝、超时/丢帧/错误 episode/额外序号/被改 applied/紧停/不可用当前状态、terminal/default 普通 controller 行为。分别比送入参考、通用限幅后 requests 和真实返回 applied；对五条模型反馈 fixture 按相同输入对齐前轮出参，<=1e−10 rad，真 HOLD tick0 与实际第一 apply tick5 单列。用因果独立生成的相同模型反馈条件验证触发、首窗和发令；原记录替身自身首窗/拒绝另列。未经验证的末端拒绝完整保留。软件测试覆盖训练 worker 入口真实源定位/角色及非消费构造；准许原正式入口正确拒绝无授权。fixture/录制器只出现在测试进程。此轮不执行原生训练、重启四条 CPU、硬件或云调用，正式签发公钥仍为空。实际软件资格报告逐项保留结果与限制。

## 可复建的发行准备

实施前验证 parent 的 runtime-build SHA 与全清单，通过 check_tree，确认原端翼资产和所有上述输入；由外部固定候选 helper assemble_build 在新的 private 根拼入最小变动，补全 effective runtime_files_sha256 包括新增模块和每个改动文件，原有效资产/配置维持。若 helper 不支持某种 import 放置，选择合法受控源码路径并将其装入完整清单；切勿用 PYTHONPATH 把 root/候选外源码借进子代。独立进程从新树导入，印真实路径与 SHA；training_entry 绑定由原 external_prepare 用新 inventory 重算。按既有非消费 derivation→双槽 optical batch→compile_recipe 两份未签配方→_check_protocol_sources 和 select_native_resources/原验证。登记原 8 s 外门、单槽资源、现场光学门和 owner 不变，签发 false 且原生产空公钥拒绝；记录两槽新摘要。两次独立新私有构建/重算配方使 generation 与规范字节相同。保留验证脚本、独立摘要、红绿原始记录和 stage report，不将完整 SDK/私有运行数据打包。若出现新根因、源码布局/授权范围需扩张，保留失败先交 Astra；可独立继续不受影响的软件测试。按明确路径 Git 提交、推送、核对本地、上游和远端。

## 新实施入口

验证时为两次构建分别指定独立空目录。

```bash
ROOT="/home/ningyd/文档/ChatGPT/BIGsmall"
R="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-worker-brake-activation-20261201"
CAND="$ROOT/cache/worktrees/harness-candidate-v10-phase2-20261121"
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" -m pytest -q -p no:cacheprovider "$R/test_worker_brake.py"
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$R/build_worker.py" --candidate "$CAND" --plan "$R/plan.json" --private "$NEW_PRIVATE_BUILD" --output "$R/build.json"
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$R/verify_worker.py" --plan "$R/plan.json" --build "$R/build.json" --output "$R/worker.json"
```
