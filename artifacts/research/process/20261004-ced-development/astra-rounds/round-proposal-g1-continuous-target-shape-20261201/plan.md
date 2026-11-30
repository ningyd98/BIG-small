# Astra 计划 · 在物理启动前解码并核实零修正目标

## 失败与分母

初次执行两槽历史连续基准通过，fit-a/control 经原前缀到 856，接受同刻历史 HOLD，在 tick0 第一条观测计算 tcp−goal 时遇 float 与 dict 相减 TypeError。日记与堆栈作为原件保留；执行进度按堆栈和固定控制流重建。旧私有目录为空。因此首次尝试 1、历史 HOLD 接受 1、候选新 joint_target 为 0、分支积分 0、完成 0/4。不得把前缀和基准积分计作干预积分。此前承诺的四条首次干预均可执行。

## 根因与原件

冻结 record-complete.json 共五条登记（fit-a zero/update/two，fit-b zero/update），其中两个 zero 供四个开发分支共用；原六个数指先前测试项。zero result.target 是以 x/y/z 为键的 JSON object。np.asarray(mapping) 产生零维 object。物理入口缺少类型和身份校验，直到 HOLD 后才失败。两槽 zero 注册真值和归档实值逐字比对，fit-a/90101 为 [0.447,0.0,0.045000000000000005]，fit-b/90102 为 [0.4435,0.005,0.047]。

## 唯一修改与安全边界

只在新 run_continuous.py 加入纯 CPU 输入解码，新增或补充对应测试。读取原 bytes 后先检验整份登记键及唯一性，再取两个 zero。目标必须为精确 x/y/z 三键的 mapping，每轴是数值且不是 bool 或数值字符串，按固定 x,y,z 顺序构造 float 向量，shape=(3,) 并全部 finite，按槽/seed 与同一锁定 runtime entry_v2.py 的 REGISTRATIONS 和历史 summary.aim_m 逐轴精确一致。静态读取固定注册或其等价已验哈希表示，避免导入会启动物理的模块；禁止使用 dict.values 顺序，禁止填默认值、强制接受畸形输入或重算目标。原命令序列顺序、tick 类型、五步网格、无重复、(7,) 数值有限逐条核验，fit-a 应有410 条 0..2045，fit-b 406 条 0..2025，二者覆盖 0..1915 并以原交接 HOLD 为起点。校验完成后将同一已验证 goal 向量传给 exercise；禁止修复时重新读取另一套目标。对所有两条 zero 完成预检后才可初始化首个新 backend、执行基准/前缀/HOLD 或创建分支记录。保持既有控制、时限、开爪、接触、光学标记、拒绝计数和 24 列门。

## 验证和继续执行

先保存失效源或可逆 diff 并复核 plan.json 输入摘要。新增测试必须直接解码锁定 Git blob 的两个真实 zero 对象、打乱对象字段顺序、对缺轴/多轴/非数值/NaN/Inf/错误坐标或互换槽及坏网格/形状拒绝。用会抛错的 backend 初始化哨兵证明一槽异常在任何物理工作之前拒绝。原六个用例仍全绿、fresh 进程导入真实来源、ruff 导入检查无误。保存每槽目标/seed/发令数量的纯预检回执。原始尝试保持不变，在新私有目录启动受控四分支，各 1 次，用原连续前缀及历史 HOLD 重新建立真实缓存。不计已执行完毕的分支重试，因为原完成数为零。逐原门保存终止条件、首次窗口实测、两种速度判读及计数，冷读同一四分支原始资料。计划外新失败封存再规划；本轮只提出修复且尚无积分。限定路径提交推送并核验三方 SHA。

## 核验入口

新增测试按本轮登记路径保存；实际运行用从未使用的私有目录。

```bash
ROOT="/home/ningyd/文档/ChatGPT/BIGsmall"
S="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-continuous-cpu-branches-20261201"
R="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-continuous-target-shape-20261201"
env -u PYTHONPATH PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" -m pytest -q -p no:cacheprovider "$S/test_continuous.py" "$R/test_target_inputs.py"
"$ROOT/.venv/bin/ruff" check --no-cache --select I "$S/run_continuous.py"
"$ROOT/.venv/bin/python" "$S/run_continuous.py" --candidate "$ROOT/cache/worktrees/harness-candidate-v10-phase2-20261121" --plan "$S/plan.json" --raw-output "$FRESH_PRIVATE_DIR" --output "$R/result.json"
```
