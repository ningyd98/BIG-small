# Astra 计划 · 连续交接后的四条 MuJoCo 开发分支

## 依据与原始失败

上一轮两份结果 SHA256 均为 2afd3cbd48162683e1a599aa932a38b9988d851c005005bc5b93b0ed9dfb663e。9ed09852 与 59772a83 各自从原初始状态连续执行，两个摆放直至交接+8 步均通过。直接在交接恢复时两代都出现相同首步误差。fit-a/b 的恢复与连续组交接前 q、dq、target、gain、前馈前控制、warmstart 逐轴差为零，首步七轴实写控制差与 bias/gain 差仅余 3.33e−17 / 9.02e−17 rad，含裁剪完整公式残差逐轴为零。结论限定为该首个控制差，之后的各步仍需正常物理积分。

## 范围与输入

仅在本轮新目录实施继任 CPU 驱动、测试和精简报告；pin 并只读复用 diagnose.py 的真实新鲜场景及原命令前缀、brake.py 和原判读。保留旧脚本、旧计划、原归档及首失败。锁定 MuJoCo 3.3.7 引擎二进制、59772a83 后端、两槽相同端翼 XML/SI 参数和零修正条件，100% 原保护。历史 9ed 用于前置对照。测试权威、训练签发/正式现场与硬件均不在本轮。申请四个 CPU 开发分支，主实验各做一次。允许对同一原始结果两个独立进程冷读，不再跑四个物理分支。

## 先过双槽原轨迹门

读取两个独立诊断原件并核验同 SHA，确认两代两槽的 0..交接+8 连续无 first_divergence，q/dq/ctrl/target/time/TCP/物体位置与姿态按原 <=1e−9 SI，接触身份、开爪与步号精确。进入新驱动后可单独做原命令基准（单独计数，与干预分支分开）；两槽前八步对照必须先通过方可执行四个分支。分支各自重新创建 59772a83 场景，按原注册 seed、pose、参数、live observer 时序真实走 [0,S) 历史命令并观察 0..S 每一步，通过完全相同的原门。S 为 fit-a/90101 的 856 或 fit-b/90102 的 864。保留该进程、该 backend 和同一 MjData，禁止 restore、拷贝派生缓存、把历史 ctrl/未来 q 补入活状态或在 live 上额外 forward。读取后续历史真值只用来验证独立对照，分支驱动器只接收前缀命令和当下五步名义目标。

## 交接的确切命令

原同刻 ORDER 为 fit-a HOLD#149 后 joint_target#150，fit-b HOLD#150 后 joint_target#151。归档 HOLD 会把上一有效目标改为当时实测 q，最大变化 0.02159712510752062 / 0.03350299367201094 rad；随后旧 joint_target 每槽均与 HOLD 相差 0.0007233796296296502 rad。分支在 S 步仅执行已归属前动作的同刻 HOLD 一次，核验其 accepted、步/时间、实测 q、命令目标及顺序，且不积分。此时不得再执行旧轨迹的同刻 joint_target。新命令流 tick0 与刚接受的 HOLD 完全相同，由原 backend 实际发出并回读一次；这条零增量 joint_target 保留为 tick0 的接受记录，绝不额外再 HOLD。下一条真实物理步从 S 到 S+1，以此时真实缓存、当前命令和原后端计算控制。记录同刻和首步完整 q/dq/ctrl/目标，原历史对照与新分支从此允许不同。首拒若早于发令则按实际次数记录。

## 四条分支与物理门

固定命名 fit-a/zero/control、fit-a/zero/brake、fit-b/zero/control、fit-b/zero/brake。对照与制动共用同一重定时 zero 名义发令，区别仅为固定的 16 mm 离散刹车。两槽登记目标分别 (0.447,0,0.045000000000000005) m 和 (0.4435,0.005,0.047) m，核对原记录。每步用独立 scratch 得到实际积分态的 TCP 到该槽当时登记目标的世界系距离；当前反馈仅是条件目标，这轮未采集实时视觉。每八步查首次 ≤16 mm 触发（对照也报告经过时刻、制动标记 false），获得首个 ≤15 mm 的反馈起点 S+r 后收齐九个逐物理步端点 r..r+8。逐项存实际距离、前一反馈距离、全程最小距离、绝对/相对步，关节/夹爪量和速度、原始接触对、世界系 TCP/物体、跟踪误差及命令。运动范围、开爪、两指各≥35mm、禁碰、原 clip/速度 0.5 rad/s、加速度 0.5/0.3 rad/s²、关节 0.001 rad 裕量、真实请求接受一致、1920 步/8s 物理时限，均沿用上轮定义；注明 CPU 墙钟与物理时长。每步先判拒绝，发生首拒即停，最迟首窗+8 或时限，绝不另找邻窗。拒绝是预期科研结果，只终止对应分支；前缀或数值实现新故障须保全并按流程重新规划。

## 24 量与资格

固定列序为 7 个臂 q、7 个臂 dq、2 指 q、2 指 dq、世界 TCP−当步物体几何中心 3、世界 TCP 线速度 3，共24。旧 cpu_checkpoint.branch 把两指位置夹在臂 q 与 dq 之间，旧支路只作实现参考。用 scratch 中当步 MjData 读真实 MuJoCo 世界系 site 线速度；另从同一实际 q/dq 采用原模板的 FK(q+dq/240)−FK(q) 乘 240 导出兼容速度，记录两者差值及同一门的两套判定，禁止混作同源速度或挑较好结果。按 9 步真实速度 2.5<v≤20 mm/s、vz<0、对首向≤18°、八个差分严格降低；每对同条件跨放置独立验同一时序 24 分量原容差及每点≤18°，每个门分项报告。对未收齐窗口报告拒绝步和实际分母，禁止把拒绝前观测补成成功窗。只报告 CPU 开发反事实和未知光学/签发，不更新正式指标。

## 验证和交付

测试须覆盖前缀排除 S 时刻新动作、HOLD exactly once、零增量仍经真实发令、旧 joint_target 排除、首步物理时钟、24 单位/列顺序、对照/制动配对命名、在首次物理/命令拒绝停止、末窗/1920 步边界。主实验前冻结新程序和测试摘要。每槽每分支记录 prefix 步、交接命令、申请/开始/完整窗/合格/按原因拒绝/中断数量；区分基准复算、四分支实际积分、正式/硬件/付费 0。完整逐步原始数据留新私有目录，本轮放清单摘要、逐点首窗和首次拒绝、冷读/校验、步骤报告和阶段总结。核对父输入传递 SHA、按明确路径提交推送，验证本地、上游与远端 SHA。

## 新实施入口

指定未使用的私有输出目录后依次执行。

```bash
ROOT="/home/ningyd/文档/ChatGPT/BIGsmall"
R="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-continuous-cpu-branches-20261201"
CAND="$ROOT/cache/worktrees/harness-candidate-v10-phase2-20261121"
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" -m pytest -q -p no:cacheprovider "$R/test_continuous.py"
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$R/run_continuous.py" --candidate "$CAND" --plan "$R/plan.json" --raw-output "$FRESH_PRIVATE_DIR" --output "$R/result.json"
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$R/readback.py" --raw "$FRESH_PRIVATE_DIR" --result "$R/result.json" --output "$R/independent.json"
```
