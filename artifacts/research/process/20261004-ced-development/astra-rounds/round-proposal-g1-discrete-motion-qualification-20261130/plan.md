# Astra 计划 · 双摆放离散制动命令资格

模型为 gpt-6.2-astra。方案和原始输入冻结在同目录 plan.json。

## 问题与原始证据

9e81ab75 的两处摆放和五条修正记录中，连续曲线减速，但实际派发每五步更新。记录替身的首窗均未通过速带和逐点减速，代理指位仅 31、34 mm。原模板 7b3493a0 的动力学预测在五步交界出现约 0.21 mm/s 的上跳。490418d1 的唯一历史实测低速方向窗从 4.692 加速至 17.808 mm/s；36 个归档摆放中没有完整合格的减速窗。新假设为临近门限时锁存并平滑停止发令，既有驱动器的机械滞后可让实物继续进入首窗并减速。这是待测假设。

## 输入与范围

计划 JSON 记录直接 Git blob 的提交、对象及原始字节 SHA256，另记录本机原始训练档的 SHA256。父计划内递归引用的原件同样须在读取时核对。候选树只读；用空白临时工作目录或稀疏导出的固定提交运行，原始资产可以只读引用；一切派生输出写新路径。主分支只提交本轮计划、分析代码和受控派生证据。禁止合并候选分支。允许在本轮目录新建 analyze.py、test_discrete.py、原始输出、冷复验、报告以及另存清单。本轮模型调用预算无需动用，已获准 GPT-6.2 Sol 的四角色结果只支持服务可达性。

## 步骤一 · 离散命令筛查

先冻结分析程序和测试，再看候选结果。按 fit-a/fit-b 及登记 zero、update，另列 fit-a/two，保留历史交接真实 q/dq、最后 accepted hold、当时可见目标；沿用原命令更新、8/40 步既有修正注册。执行同一冻结执行器模型、惯量/偏置更新及 k 发令到 k+1 响应，在每个 240 Hz 步输出状态；5 步发令且保持，8 步才能评估反馈。先还原 7b3493a0 五条原输入及首窗、数值速度（绝对误差不高于 1e-8 mm/s），再分别以 9e81ab75 record-complete.json 各自的实际发令作为无新制动对照和制动输入。首个返回的有效 8 步反馈中 TCP 到该时目标 ≤16.0 mm 时不可逆锁存；5/8 同刻按先反馈后发令。自首次可发节点起，h=5/240 秒，v=(q_prev−q_prevprev)/h，m=max(abs(v))，m=0 时保持，否则 v_next=v*max(0,1−(0.5/0.3)*h/m)，q_next=q_prev+h*v_next；持续到原停门。锁存后保留原视觉/安全拒绝，不能覆盖目标或改启停次序；若真实调度顺序冲突，以证据记录并重新规划。全程测试单调减小的发令速度范数、关节 0.001 rad 裕量、0.5 rad/s 和 0.5/0.3 rad/s² 上界，浮点比较记录原值。不可重选阈值、时刻、参数和旁窗。

## 筛查验收

逐槽在首个反馈距离 ≤15 mm 的自身时钟取九个连续物理端点，最晚 1920 步内收齐；首拒、超时、无窗及缺失均保留。用冻结的世界系 TCP 速度定义、2.5 < v ≤20 mm/s、vz<0、相对首方向 ≤18°、八个差分严格为负；列出最坏差分、两摆放配对每步方向 ≤18° 及原 24 分量容差 [0.10×7,0.10×7,0.003×2,0.030×2,0.025×3,0.035×3] 原单位，零/一次修正两对都通过才可建议验证。代理指位、工件或接触逐项标为未知；不得据此签发训练。两次独立运行逐字节一致；测试含 5/8 同刻、恰 16 mm、零速度、未来命令扰动不变、从未入窗、跨越 1920 上限和增长一处即失败。报告通过和失败的全部条件以及对照。若原输入校验或基线复现失败，封存失败，先发起新 Astra 计划。

## 步骤二 · 原生门和实际验证

仅当以上筛查通过，才进入发行准备。我方预先发现 59772a83 配方 authorization_in_recipe=false，生产 _OPERATOR_PUBLIC_KEY=None，原配方没有这条新指令。须将完全相同的离散发令包装接入正常训练入口，保持底层伺服参数不变；绑定调用顺序、当前返回光学反馈、真实 TCP 读数、命令及第一窗口原始证据。对两槽重建同源代/批次/配方并比对软件输出，再由原发布流程核对独立真实决定、可信公钥、已签有效期与可用槽、设备独占和账本。无法提供时记录最早未满足的现实输入。不得生成自签替身或写既有发行树。单槽一次，120 s 总限，SETTLE=120、MOVE_ABOVE≤960、APPROACH 含窗口 ≤1920 物理步且仍受原 8 s 外门；各槽 RESET≤1、总预留 3008 物理、6427 captures、19281 renders，首拒或首窗+8 即停，失败也计费。捕获原生同 episode 光学与独立反馈、编码器 q/dq/TCP 跟踪、每步两指各 ≥35 mm、原开爪/禁碰/方向/24 量门和完整时钟，两个不同摆放各自通过后才记录开发资格。报告真实跟踪误差及原门定义，禁止从代理外推。该采集合同仅含两个动作；完整抓取/搬运/释放必须依原完整任务协议另行准入，保存同 episode 末态与物体验证。B0/正式验收仍按原预登记分母及门逐项统计。

## 交付与异常

新目录保存计划摘要、验证命令、全部五条候选与对照原值、原始失败、独立冷复验、实际运行前置结论、步骤报告与阶段总结。工作树和冻结原件只读。预设研究阴性结果直接报告；计划外失败/新根因先由 Astra 规划。研发分支仅按明确路径提交推送，核对 local/upstream/remote SHA。原始运行数据库、完整大批原始数据及 SDK 按现有交付边界保管。

## 实施后核验命令

以下调用本轮新增分析入口；分析端按 plan.json 从固定提交读源码，原始数据只读。

```bash
ROOT=$(git rev-parse --show-toplevel)
R="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-discrete-motion-qualification-20261130"
CAND="$ROOT/cache/worktrees/harness-candidate-v10-phase2-20261121"
PY="$ROOT/.venv/bin/python"
PYTHONDONTWRITEBYTECODE=1 "$PY" -m pytest -q -p no:cacheprovider "$R/test_discrete.py"
PYTHONDONTWRITEBYTECODE=1 "$PY" "$R/analyze.py" --git-root "$ROOT" --candidate-inputs "$CAND" --plan "$R/plan.json" --output "$R/primary.json"
PYTHONDONTWRITEBYTECODE=1 "$PY" "$R/analyze.py" --git-root "$ROOT" --candidate-inputs "$CAND" --plan "$R/plan.json" --output "$R/cold.json"
cmp "$R/primary.json" "$R/cold.json"
```

实际采集仅在原发行流程完成且签发路径、对应槽、运行解释器及新输出目录已经核实后，按槽使用注册入口。

```bash
PYTHONPATH="$SIGNED_TREE/src:$SIGNED_TREE" "$RUNTIME_PY" "$SIGNED_TREE/scripts/collect_native_calibration.py" --collect-once --protocol "$ISSUED_SLOT_DIRECTORY" --assignment-id "$SLOT" --output "$FRESH_SLOT_OUTPUT"
```
