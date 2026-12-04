# B0 成功回复交付与登记技能准入

## 984587 证据

一笔真实 GPT-6.2 Sol POST，应用传输3.802528s；MODEL_RETURN 51.600945888s，SQLite COMPLETE_PLAN 原帧龄52.153791s；WAIT 10.529模拟秒/52.506墙秒，0普通技能、目标区外，WORKER_RUNTIME_SOURCE_INVALID。原 owner、帧、草案在提交+1µs的只读重放首次遇到 HOME，compile_worker_original_plan 拒 unsupported visual skill has no registered original requirements。重放证明独立不兼容，不能倒推当时首次错误顺序。保留双冷 RECORDED 和全部未采用事实。

## A　回复交付

先联接原 transport checkpoints、应用收发、MODEL_RETURN、SQLite 及 WAIT 操作区间，注明钟域，缺 enqueue/dequeue/单步可见时刻记 UNKNOWN。使用真正 bounded_model_call、ExperimentClock.advance_wait_cooperatively、生产 owned WAIT 回调与临时 SQLite owner；屏障控制完全相同的模拟工作负载在批初/中/末与 result.get 处产生成功或失败，记录 enqueue、首次 inspect_ready、每步 begin/end、批结束、返回、claim、deadline、进度和 provider slot 释放。旧版 RED 预期失败可在步界抛出，成功只保存在 reply，最终 check_wait() 可再执行整批。分别量化额外步数、耗时及未归因残差，禁止把 51.6 与3.8 的差都归此因。

## A　条件修复

只对有真实 owned cooperative PLAN 的成功结果，在安全步界完成现有 WAIT；拆出不推进的 cancellation/deadline/lease/source/role 终检，保留 _advance_wait_steps 结束时的所有权与停止检查。不得用成功异常跨过后置守卫。按原1:1规则交付前必须偿清至可见时刻的必要步量，只记真实已完成物理步，不能用 wall 推算补记；若交付仍超期则真实拒绝。交错快慢步、同时取消、到期等号、迟回、源漂移、租约换代、在途槽与非 cooperative 旧路径；无合法资格者零派发。不足以证明等价则止于诊断。

## B　注册技能

审实际请求的 prompt/schema、parser 和 worker original compiler。execution.plan 按 runtime.accepts_ten_second_plan_replies 选择 _workbench_registered_skills，该属性依赖 operational_owner；planner._decision_schema(True) 只接受空列或完整固定登记序列。先保留原 HOME 拒绝，以相同物理帧和真实临时 owner 对照合法/非法草案及 fresh/stale；缺项、错序、非法目标、HOME、过期、身份失配均拒。若 B0 原任务允许这套请求契约，仅抽取独立并源绑定的技能格式选择与现有编译器，不能启用 Workbench 特有权限、重拍或放宽原 TTL。方法若改变须重新预登记并重验角色，不能为单次失败偷偷过滤或改写响应。动作采用后的 IK、碰撞、保护及 dispatch 原检查全保留。

## 验收

两项分别 RED/GREEN，再交叉 fresh/stale × 已登记/未登记；分别报告观测可见、提交、采用、派发及首拒，原5s本地/10s PLAN既有适用域、1:1 WAIT、120s worker均保留。B0全四周期0.5/1/2/5s、120×4全分配和共享费用账本维持同一方法。旧案不回填。本轮只规划离线软件对照；后续新开发 Sol 仅在来源、角色、吞吐时限、出站及独立新槽通过后另行执行。

## 输入 SHA256

- `30c6ed9e9c8eb7aab80ff23cf300c9a1c31d8c5439d704abc90f824c95607d85`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live-adoption-compiler-typed.stdout`
- `5024da1339af6e7211cb7c518f1534fb03a037a02c1d57f72fb3c1102f29e34c`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/run_live_case.py`
- `0e582ef39fe7dda296ccf4ce7b43e9e737702f0d6b496a3908027ce8fcb9e7c8`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/read_live_case.py`
- `c68c924b977a4d1488758bbc22f12f5e4e04663c2c4d1458b4e14b2000cedced`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live-cold/a.json`
- `c68c924b977a4d1488758bbc22f12f5e4e04663c2c4d1458b4e14b2000cedced`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live-cold/b.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live-cold/a.exit`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live-cold/b.exit`
- `899b4cbb4b7d426c347b6a5df11981d6fe26291ecf695e693e623090fd245fb1`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/transport-summary.json`
- `7f8c09f265655ef19dd11a173f9f8c52f094a0cf58c5e2097d7e142a9522d6ee`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/transport-checkpoints.jsonl`
- `fd455aed999c9c1ab003b007ecdc9104c319a0c0559e4643e33654f4ae0b2c8c`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/runtime-manifest.json`
- `7517cf6fa6ad0a7e62d0fc70a5407b7d495031333863500ab87354070a2b9536`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker.claim.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/run.exit`
- `f7632d45013d29345b4d3d6318bd0255529eaab089afccda34b4c8ef0ab33bf9`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/results.json`
- `77ed23118a142f5138b3296963d0761cf3bb4016754953e27b719b4558bddc90`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/assignment.json`
- `7bbdd45df5b91bc89e9f62f297760b09d6c48d543ad0ffffe4857875617cac2f`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/case-result.json`
- `9c2ed7e7baa3389563f9afb56623207ce349cd5cc3b2dce3223dd0aa3b096765`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/episode.json`
- `9900aa3c2021fcb02beac664087584bd02fabf49d51accd2150a3d9db8c040e9`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/pilot-case-source.json`
- `2706eb1c1789740c941050a5ea145547dc6a108cd3d101f205bda83e525d9c0f`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/commands.json`
- `0b3c78983050a82f4d7cbdd65e7203f7a85a489b5a03840ab75cd4f3cebd79af`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/pilot-worker-source.json`
- `4725007a09c7695e597d823756f2de532642fbf192eed55eeb9874658019b669`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/policy.json`
- `e0fabd2840a9a292d270c1cd7b9d3396adfb1182562163d25fa2d20dfbd19027`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/costs.json`
- `618e7a26e653a1e91043c0748d7f4b5170f65fd7349da1e7a626b64d07680708`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/wire-index.json`
- `8b98d19b26fded07d2e7120e09ceadd9be47dd08d00fece89151f7d1a1d15423`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/raw_episode_v3/allocation-ledger.json`
- `a0e3e9d064e4c328ce5712896bf30afbf2ef7223a41541d00043e53137605a7b`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/worker-runtime/pilot-run-95b706c02ee44c7596dfc6af0b988289/events.sqlite`
- `550cab4bc82072be8617a6e622d1c75ac4f368469b06b9aecc64652bf9760821`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/worker-runtime/pilot-run-95b706c02ee44c7596dfc6af0b988289/jobs.sqlite`
- `25ad803f106b351b468b80651991366834eaaba11b463e080c704e839b6ed7d7`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/wire/00000.response.raw`
- `6365d688574ec67b4bb0f74d7d810c04af51f14c5dd622a73f8cdef68bc18077`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/wire/00000.request.raw`
- `c013238a659950795ae49e61541e4263d15210e3c659917c097ce813640c49f5`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-case-source-contract-20261205/plan.json`
- `08f80709e63600fbea2de6f70fcc7e2acfcb44fc3ba3a21dc6234284f356e4e8`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/vision/request_control.py`
- `7b3a8283a1e0401f93e364bc1e7a713c7f658e61ad2929f96faddb0fa536cd52`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/research/clock.py`
- `eef577b8d707a87113dd7efa909750cb3de17a9e2d2fa84cba73ef12ec707ef5`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/vision/execution.py`
- `58e1821cf576cd1563b780a4d450da1a03b8e192272811c137e1e2ab21daeda6`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/vision/planner.py`
- `1908ec9dfde0c6255d0cb5f07d16cfd889b6f948f1225f1c20762996eaf4e1af`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/vision/messages.py`
- `c5a2555670d6ce41348be50f62fcacfaa84ab41c3978236b1548a5d4aa6c5f87`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/vision/worker_owner.py`
- `8a8ba65680c129eb85675f8839b6b986e43f358378bc7612780e84c22d028115`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/research/pilot_worker.py`
- `2a54ead0d19c66891e87782fb9353454411cb169787dbb5df4c24494ffc014a4`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/research/freeze_evidence.py`
- `b59302bfa4d2fcd54383ed653a638106b733ec4fe02689511f7ac4d13fd9f77e`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/research/pilot.py`
- `97f4f47d96beb1f64f9bb0be0182aa23069ba1ab0fed75f192ed87d6d5a52501`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
