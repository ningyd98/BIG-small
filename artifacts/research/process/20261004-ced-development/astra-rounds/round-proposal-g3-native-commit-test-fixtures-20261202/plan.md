# G3 提交证据测试夹具修正

GPT-6.2 Astra · 59fbb62bdfd8596ac81bd8190797d940c78de3d8

## 首次失败

first-green-local 为3 failed、2 passed。4.99和5.01两个参数都在主入口末段 asdict(physical) 遇到普通 object；worker 在 native_action_context_hash 的 sha(role_bundle_hash) 对 worker-role 拒绝。先重核原失败 SHA、未提交产品实现和测试源码。

## 测试限定修改

仅改 tests/test_native_commit_evidence.py。用真正的 EpisodeOutcome dataclass 作 evaluate_episode 的测试返回，优先调用软件纯函数 evaluate_evidence([], criteria) 得到无证据 INCOMPLETE（或显式真实 EpisodeOutcome 字段、success=False、evidence_samples=0），不启动 MuJoCo。worker original.role_bundle_hash 使用固定测试标签字节的 hashlib.sha256(...).hexdigest()，不把它当真实角色资格。保留 native_action_context_hash 校验与 asdict。已有非 worker 路径 digest stub 不经过该 sha，暂不扩大修改。

## 静态先核

保留 sample 的原 observation/UTC captured_at、机器人 connected、collision/estop 清除、真实 unknown motion/geometry及普通 TTL=5.0；4.99秒仍 UNKNOWN、5.01秒 INVALID。两例都只读一次 gate UTC、零派发、SAFE_STOP。核实 run_terminal_reason 如有真实 gate 分支差异先保留实际信息；不凭预期修改断言。worker 的 _local_mode、source.job_id/run_id、grounding 与 publication 映射或 checkpoint、original.requirements 始终匹配；该 worker 用例验证传入的真实有效 requirement 1.625s/0.027m，现有 validator spy 的 VALID 是软件路由夹具。检查 actor/合同 current step 存在，schema 为真实字段。

## 验证与停点

新输出前缀先运行 .venv/bin/python -m pytest -q tests/test_native_commit_evidence.py，5项须真正通过，原失败三节点能各自走完目标断言，另两项不回归。再按父计划已允许的精确软件节点回归，比较工作区产品字节与本计划 pins；原 HEAD 两条 E501 以相同行/规则另记，不改 execution.py 排版。保留 stdout/stderr/exit 与计划外失败原件；若出现新根因停并登记。本次只恢复软件 fixture，不证明真实角色、物理或正式机会。

## SHA256

- 4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/g3-native-commit-sink-01/first-green-local.exit
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-native-commit-sink-01/first-green-local.stderr
- d3374475f960ba1c8c766e165d6ae777b7752b8b4f9b6eb403078d073b975d3f  cache/research/proposal-all-tests-sol62-20261130/g3-native-commit-sink-01/first-green-local.stdout
- c3bd6a6b71b777aeb9fb4ef5340068486172dda49e4953c4fbf703d5e1ebe081  tests/test_native_commit_evidence.py
- 7b7bca4ca9afc33ad1984995019d319a4916178d73c7e2504470964b6bf550a7  tests/test_native_action_submit.py
- dad3574557a08a3a45e698c78a25023070d413c444aae10c786efb72a2b4a352  src/cloud_edge_robot_arm/vision/execution.py
- 007e6c12eccc69d86b9e040c0f6c2d90bcbe1307c9f99193164760cf49c1c966  src/cloud_edge_robot_arm/vision/native_commit_evidence.py
- a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50  src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py
- 4b86f3b0f09611eac5514e3cfd55c52f044b202163f7588810a73dd9fcc8b388  src/cloud_edge_robot_arm/repositories/event_autonomy/visual_verification.py
- 620250de82a557604578b9b7e5cdbbbd5911f1a7bee99a0d7aba8affd0b4c4d8  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-commit-sink-20261202/plan.json
