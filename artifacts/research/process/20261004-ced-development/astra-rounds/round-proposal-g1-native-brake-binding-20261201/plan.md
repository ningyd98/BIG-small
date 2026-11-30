# Astra 计划 · 将已筛选的离散制动接入开发训练控制器

## 证据和需解决的问题

两份独立离线输出字节相同。冻结的五条历史动力学对照复现，五条重定时对照均未持续减速。离散制动五条均通过模型筛查，零/一次修正的两个跨摆放对也通过。fit-a/b 在相对 1688/1664 步触发，首次近窗起点分别为 1704/1688，九点最小单步速率降幅约 0.14646 mm/s。原生训练入口只返回名义五步节点，尚未绑定入选重定时及制动，真实跟踪、双指和禁碰尚待验证。原 59772a83 训练代 _OPERATOR_PUBLIC_KEY=None，两个配方 authorization_in_recipe=false；_configuration 直接拒绝。当前现场可签发槽数为零。

## 工作目录、保护及交付

历史候选提交及 59772a83 构建均只读。以新私有输出目录做子代组装，在研究主分支本轮目录交付新模块、显式源变更、组装验证、测试、可复跑诊断与精简证据。按原 assemble_build/check_tree、端翼准备批次和 compile_recipe 重新派生两槽全源承诺。禁止复用旧分配摘要声明新代，禁止改 AGENTS、历史失败、签名器、权限、光学及运动阈值。构建可采用未经签发的 prepare-only，实际签发独立核查。两套原始试验输入及来源 SHA 见 plan.json。

## 阶段一 · 真实 worker 入口绑定

从已核对的 59772a83 派生。将算法限定于开发 train APPROACH 的 TrainingReference 和 TrainingController 的既有 hooks；有需要可在本轮保存相对该代的补丁及最小约束重构。正常 worker 走 training_measurement_contract → 原 dispatch/verified_v2_robot 与 run_registered_approach → TrainingController；核验运行加载的实际模块和源码摘要。先执行 reference.py 的原实时重定时（前 40 步原样，已有许可修正当时生效）；原 _update_approach_reference 在采样取得并通过位姿跳变/方向等原检查后运行，同刻早于 joint_target 和 apply_joint_targets。只使用该次反馈返回的目标位置与同一物理步后端测量的 TCP，用世界系欧氏距离 ≤16 mm 在八步反馈网格锁存。不得用物体真值、预测锚点、旧帧或预填 q 代替反馈。附加的延迟/解算/预算/owner 拒绝必须在任何新命令前生效。记录反馈 episode、步、时间、目标、实测 TCP、上一对已接受的当前 episode 五步目标和同刻发令顺序。从原低层 accepted 命令取得两条真实派发值，接续之前的有效 HOLD。调用上轮固定 recurrence、零速保持，仅在五步节点提交候选参考。保留原视觉伺服 clip、速度、加速度、关节裕量、执行审核及已发命令回读。没有足够前序发令时按原注册初始网格处理，运行中缺已发身份、错时钟、丢帧或拒绝立即终止。原有 8 s/1920 外门优先于内部 10 s。

## 阶段一 · 开发验证

先编写针对正常训练入口的前后测试：未绑定/未锁存反例、原五类零/一次/两次修正、5/8 同步、已授权视觉纠正与拒绝、工件真值变更不影响发令、错误 episode、前一 ACCEPT/目标不符、紧停、禁碰、时间/限额、前缀扰动及遥测丢失。用已有记录接口喂给原 visual_servo 及原 apply_joint_targets 观测端，对照重定时发令，构造文档明确标为 fixture 的模型反馈用于精确复算五条上轮加制动投影；严禁把代理双指或模型替代现场。分别对发令前和有限速后真实记录的每个 5 步 applied target 与独立分析端同输入计算逐点比较，误差≤1e-10 rad，触发/首窗步精确；原记录接口的实际首窗单独保留。对两槽重新编译同一新运行代，红测、绿测、双进程摘要、原保护回归、原始拒绝和构建锁全部归档。只主张软件实现进入真实分派路径。

## 阶段二 · 无签发时仍可执行的 CPU 动力学开发实验

独立于注册采集作业，沿用 brake-physics-replay.py 已实际使用的 mjSTATE_INTEGRATION 恢复及 MuJoCo 后端积分方法，在相同端翼 XML、物料、惯量、关节、执行器、夹爪、接触参数和引擎版本下做归档交接点分支。输入为 fit-a/b 90101/90102 的 restart.npz、normal.npz、commands/handoffs/actions/summary；原交接 856/864，packed 为实际归档的 149 维，须用模型查询状态尺寸、队列和时间验证。用原版本正常发令重放交接后至少 8 步，与归档逐步对照 q/dq、双指、TCP、物体、接触集、上一有效目标和时间；数值误差 ≤1e−9（SI），接触身份/开爪/步号精确。失配先记录并找 Astra，禁止手填状态使其达标。通过后，每个训练摆放各只做两次独立 checkpoint 分支（zero 模式，无新制动及有制动），总计四条。复用阶段一完全同一制动类和原后端 actuator/五步持有；以归档授权历史 zero 模式目标作为条件命令输入，实时以本次积分得到的 TCP 和登记目标计算反馈距离；它在该试验中是命令条件，禁止当作当前光学观测。保留原 8 s/1920 步、原运行的合法关节/命令范围、每个积分点双指≥35 mm、开爪、原禁碰和首个 15 mm 窗+8 即停，物理越界或首拒立即停。记录每步 q/dq、指状态、工件、碰撞对、TCP 速度、跟踪误差和每五步请求/实际控制；用上轮独立判读器给出两槽首窗与跨槽 24 量/18°对照。阴性、无窗、早拒和可判端点均为有效研发结果。该独立离线 MuJoCo 重放不创建训练 worker/lease、无签发/重置现场作业、无硬件/新图像；原光学门和当前独立证书在结果中标未测。不得从此支路提供正式证书、后继 GRASP、B0 或真实训练计数。若 worker 组装遇到外部发行权限缺失，此诊断仍可用已测试相同命令模块独立推进。

## 实际注册跑及验收

原生采集仅在实际维护端提供该用途的可信公钥、针对最终源代/两槽新请求的独立有效签名、未消费额度、设备独占后执行。固定生产读取器检查 domain、时窗、两槽、配方、协议目录和持久预扣。既有 None 及 unsigned 原件保留；禁止自签、借用测试公钥或构造假审批。核验后按原 collect_native_calibration.py --collect-once 每槽最多一次并保留全部光学/同步/双指与禁碰门；登记阶段资源、总120秒、MOVE_ABOVE≤960、APPROACH含末窗≤1920、两个动作既有范围原样继承。只有真实双槽有效窗可申报开发训练资格，完整任务另走原协议。输出分别记录软件绑定、CPU反事实与签发状态及其真实分母。每次计划外失败先冻证据，另由 Astra 规划；阴性试验结果直接按计划报告。按显式路径提交/推送并核对三个 Git SHA。

## 实施后运行命令

先创建上述本轮入口。在运行前将 PRIVATE_FRESH_DIR 指定至新建的私有结果位置，保存原采样；仅受控派生报告进入 Git。

```bash
ROOT="/home/ningyd/文档/ChatGPT/BIGsmall"
CAND="$ROOT/cache/worktrees/harness-candidate-v10-phase2-20261121"
R="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-native-brake-binding-20261201"
PY="$ROOT/.venv/bin/python"
PYTHONDONTWRITEBYTECODE=1 "$PY" -m pytest -q -p no:cacheprovider "$R/test_binding.py"
PYTHONDONTWRITEBYTECODE=1 "$PY" "$R/verify_binding.py" --candidate "$CAND" --plan "$R/plan.json" --output "$R/binding.json"
PYTHONDONTWRITEBYTECODE=1 "$PY" "$R/cpu_checkpoint.py" --candidate "$CAND" --plan "$R/plan.json" --raw-output "$PRIVATE_FRESH_DIR" --output "$R/cpu-readback.json"
```
