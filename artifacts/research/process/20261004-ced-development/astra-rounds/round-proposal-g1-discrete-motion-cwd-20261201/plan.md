# Astra 计划 · 保留冻结程序的工作目录修复

首次主运行在任何模型求值前退出 1。dynamics.py:14 在进程当前目录读取历史清单的相对路径，主工作树缺少 attribute.py。原冻结的八个软件测试此前通过。

模型的 __file__ 已指向候选源，但历史脚本的 Path(key) 仍按进程 CWD 解析。另一个已静态复核的约束是 read_jobs 用相对清单键与候选根作词法 is_relative_to 检查；传绝对候选路径会导致 20/20 键判假。将 CWD 设到真实、固定候选根且参数写为 .，两者都指向同一输入。已逐份检查四个递归清单的相对键，无 ..，真实路径在候选根内，原始字节 SHA256 均匹配。

只修启动参数和进程工作目录。禁止改动既有分析器、冻结计划、动力学、控制器、门、原始日志或候选工作树。所有输出在新轮目录，禁写字节码。第一次非零、基线异常或输入变化立即封存并按新根因另拟计划。

按先后运行两个独立解释器，上一条失败即停止；执行前核实计划中的全部 raw/SHA、候选提交和输出路径尚未存在。必须复现五条历史原对照及 1e-8 mm/s 界限。完整保存五条登记输入各自的原命令与制动对照、首窗和两对结果；两份规范输出 cmp 一致，阳性或阴性均按原始门报告。上一轮研究边界和真实运行条件继续生效，当前实际调用、原生积分、曝光和正式试次数均为零。按明确路径提交、推送并核对本地、上游、远端提交。

固定输入、对象及 SHA256 见同目录 plan.json。下列命令以候选根为只读工作目录，每次成功后才执行下一条。

```bash
ROOT="/home/ningyd/文档/ChatGPT/BIGsmall"
CAND="$ROOT/cache/worktrees/harness-candidate-v10-phase2-20261121"
OLD="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-discrete-motion-qualification-20261130"
NEW="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-discrete-motion-cwd-20261201"
cd "$CAND" || exit 1
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$OLD/analyze.py" --git-root "$ROOT" --candidate-inputs . --plan "$OLD/plan.json" --output "$NEW/primary.json" >"$NEW/primary.log" 2>&1
PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$OLD/analyze.py" --git-root "$ROOT" --candidate-inputs . --plan "$OLD/plan.json" --output "$NEW/cold.json" >"$NEW/cold.log" 2>&1
cmp "$NEW/primary.json" "$NEW/cold.json"
```
