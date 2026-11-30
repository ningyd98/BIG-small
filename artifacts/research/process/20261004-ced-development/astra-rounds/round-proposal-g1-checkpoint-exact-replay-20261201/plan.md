# Astra 计划 · 首步原轨迹复算误差诊断

## 原始失败

fit-a 在原交接 856 的零步状态匹配，随后原命令的第 1 积分步失败。q、qvel、ctrl、TCP 最大绝对差分别为 2.369858254080981e-9、3.3989806655712607e-7、4.1259137056881556e-7、2.0251317289776694e-10，target、time、object 和 rotation 为零。原进程 exit 1，fit-b 尚未进入，反事实分支 0；前轮软件绑定、两槽原生复算尚未验收。

## 待区分解释

两个模型 XML 均需实际逐字节复核，运行时为 MuJoCo 3.3.7。历史 9ed09852 与子代 59772a83 后端摘要不同。静态差异中 _apply_control 和 apply_joint_targets 增加 training meter 检查，_advance_unobserved_physics_step 加入计费装饰，step 还调整 observer 调用。仅比较文件摘要不足以判断动态影响。旧后端按实际 qfrc_bias[:7]/gain 作重力前馈。原采集器几何诊断在独立 scratch 数据上运行；原 INTEGRATION 位组不直接保存 qfrc_bias 等派生缓存。restore 在 live 做 setState → forward → setState。连续步末的值与根据当前 q/dq 重算的值是否不同、是否足以解释全轴 ctrl 残差，均须同进程实证。另核对解算器/积分器、warmstart、场景 reset、同刻命令顺序及 observer 模式。

## 实施范围

原日志、实现、归档、运行树保留原字节。仅在本轮新目录写 read-only 诊断、测试、数值记录和阶段报告；原实现先保持冻结。正式运行和候选制动分支数均为零。允许独立继续不依赖该失败项的 worker 软件绑定。可将原动作的开发 CPU 复算推进至两处交接加 8 步；原 8 s 研究动作上限不变。

## 实验矩阵与观测

分别用两个独立解释器加载两代 backend，确认导入路径、Python 模块摘要、MuJoCo 版本和二进制、模型 XML 及所有包含文件和实际关键参数、重力、timestep、integrator、solver、damping、增益和齿比一致。每代每槽各设一条用原状态 restore 的支路和一条从历史原初始条件不间断运行的前缀。先用历史 handoff-physics-native.setup 及登记 seed/场景，以真实 accepted 命令顺序包括同刻 HOLD 和 observer 语义在同一 MjData 上复算，不把未来记录写入模型；只使用历史本来会收到的指令。按时间从归档起点查首个差异，保留首次初始化/初始状态/第一步/交接/交接后八步。若第0步是初始化后特定快照，按原采集生成途径复核，不盲从通用 init。复制/分支诊断时确保 fresh backend，不能因拷贝产生共享状态。每槽再在同一代创建连续未重置 live 参照与直接恢复实例；对两者分别在原命令前、命令后、原 _apply_control 前/后、真实积分后作只读探针，探针不得在 live 上额外 forward、apply 或 step。在另一个 scratch 里独立计算前馈。保存逐轴 q、dq、当时 ctrl、accepted target、裁剪前后、gain、bias、bias/gain、warmstart/act/history、qacc、time、contact、solver 设置及其差值；核对混合 gripper 分量、重力补偿、控制时序、RK4 内部末段等可选因素。归档 ctrl[k+1] 只在对照端读取。必要时加载同一完整前缀的 MjData 副本作干预测试；只允许操作实验拷贝且单因素，禁止往正式复算回填未来 ctrl、猜测的 bias 或归档下一步 q/dq。

## 判别与验收

在同 XML 相同时，若两代连续前缀都通过而两代直接恢复同样失败，并由前馈、裁剪和剩余项定量解释 ctrl 的带符号逐轴差，才支持派生缓存解释。若同初始化、同模式下两代分开，记录首个不同函数、参数或命令并独立验证。若 warmstart 或其他状态可解释，给出启闭/替换实验及剩余，不能只用相关性归因。计算误差绝对值和带符号原值；原 q/dq、ctrl、目标、时间、位姿≤1e−9 SI 每项，开爪、接触对、步号一律精确，两槽各 0..8 步全测。仅在独立冷读相同，并证明不输入未来的通用恢复/连续前缀途径满足全部门时，形成后续 CPU 分支的实施建议。若连续前缀可精确，允许建议对每个后续分支单独从原命令前缀重建同一完整 live 状态；如果只有 archived ctrl 回放才过，把它记作诊断对照。任一未通过即保留失败、分槽报告，禁止降低容差或雇用代理。新根因/超范围修改另由 Astra 规划。

## 交付

登记两代路径及所有输入摘要、原始首失败、无扰动基准与矩阵、逐轴差、初始状态和读数时间、冷读结果、单步与八步验收界、步骤/阶段总结。大块原始状态维持本机交付边界；明确路径提交推送并对齐本地、上游、远端 commit。

## 诊断入口

实现本轮诊断后依次运行下列命令。

```bash
ROOT="/home/ningyd/文档/ChatGPT/BIGsmall"
CAND="$ROOT/cache/worktrees/harness-candidate-v10-phase2-20261121"
R="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-checkpoint-exact-replay-20261201"
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$R/diagnose.py" --candidate "$CAND" --plan "$R/plan.json" --output "$R/primary.json"
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$R/diagnose.py" --candidate "$CAND" --plan "$R/plan.json" --output "$R/cold.json"
cmp "$R/primary.json" "$R/cold.json"
```
