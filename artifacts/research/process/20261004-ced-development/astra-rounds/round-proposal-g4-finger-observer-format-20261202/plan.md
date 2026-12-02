# 截断前缀冷读器格式与事件名校正

GPT-6.2 Astra · 2026-12-02。原件和脚本 SHA256 见 [plan.json](plan.json)。

## 问题

首轮普通 Ruff exit 1，read_truncated_prefix.py 第107及203行均为101字符。冷读器尚未执行。草案第160行另有可独立查实的枚举笔误：原A-recovered/fault-events.json 先记录 TARGET_MOTION_STARTED 步120，后记录 TARGET_MOTION_FINISHED 步360、原因为scheduled_end。

## 限定改动

只改 read_truncated_prefix.py：将第107行 require 的参数列表换行，将第203行减法表达式在既有括号内换行，保持操作数和运算顺序；将第160行首个字面值改为 TARGET_MOTION_STARTED，维持两项的严格有序列表、次数和步号。保持原件、源散列、账本判定、阈值、负控和运行预算。保留初次Ruff真实文本/退出与本计划输入脚本预镜像，禁止编辑运行树和产品代码。

## 验证与验收

复核当前输入SHA和实际事件顺序，检查diff仅含两处换行和一个枚举字面值。依次执行下列命令。专用派生目录须预先存在（可空目录新建），输出名不得已存在，记录真实stdout/stderr/退出码。Ruff 0、两个新-I -B冷读均0且回执逐字节相同。若冷读首次遇其他异常，保留原错、不宽松跳过，依AGENTS另订计划。杜绝MuJoCo启动/步进/云服务及新增分配，沿用上一轮十二项账本和raw核对。

## 验证命令

`.venv/bin/ruff check artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-finger-observer-bound-20261202/*.py artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-right-finger-mechanism-20261202/run_finger_control.py artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-right-finger-mechanism-20261202/read_finger_history.py artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-right-finger-lazy-renderer-20261202/test_lazy_renderer.py`

`.venv/bin/python -I -B artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-finger-observer-bound-20261202/read_truncated_prefix.py cache/research/proposal-all-tests-sol62-20261130/g4-finger-observer-bound-readonly-01/cold-format-a.json`

`.venv/bin/python -I -B artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-finger-observer-bound-20261202/read_truncated_prefix.py cache/research/proposal-all-tests-sol62-20261130/g4-finger-observer-bound-readonly-01/cold-format-b.json`

`cmp cache/research/proposal-all-tests-sol62-20261130/g4-finger-observer-bound-readonly-01/cold-format-a.json cache/research/proposal-all-tests-sol62-20261130/g4-finger-observer-bound-readonly-01/cold-format-b.json`
