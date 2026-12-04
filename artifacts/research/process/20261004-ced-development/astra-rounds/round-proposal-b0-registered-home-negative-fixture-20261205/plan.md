# B0 登记技能的 HOME 负夹具

原两个预期 RED 和后续104项通过均保留。新 SQLite 双参数节点 True 已通过，False 在 complete_plan 之前首技能断言收到 MOVE_ABOVE。两支原本都给 feed_plan 八项 SKILLS。legacy 解析只为比对 core 临时剥掉输入中显式的首尾 HOME，不会凭 registered=False 生成 HOME。独立读取 984587 的 provider 原响应得到下列十项。

实施前对照输入 SHA。只在 test_registered_pilot_applies_only_the_original_eight_skill_proposal 的 feed_plan 输入处按 registered_reply 分支：True 仍传 SKILLS，False 传 ("HOME", *SKILLS, "HOME")。保留原真实 SQLite reserve/complete/adopt、绑定、错误匹配及状态断言；不改 helper、parser、compiler、运行器或生产技能序列。

新日志根重跑完整双参数节点。True 精确采用八步且 ordinary TTL 均为 5；False 解析得到显式 HOME，必须由 complete_plan 在原 registered skill order 边界拒绝，claim 仍 pending、未采用、零动作。其后复核原104项及相关用例。若进入下一边界后异常不同，保存真实首错，按新根因单列，不改断言凑绿。

用同版 Ruff、同配置与路径重读差分：基线14、此前候选17，逐诊断按规则/文件/代码位置核对，区分旧项及新增项，不能单凭总数推断消除。此轮不扩大修复范围。软件验证不证明 1:1 WAIT、10秒云或5秒本地时限；父计划实际运行前需复核同配置的真实步进/交付时序、角色与新鲜度。本轮无新槽、无外呼。

984587 实际序列为 HOME → MOVE_ABOVE → APPROACH → GRASP → LIFT → MOVE_TO_REGION → PLACE → RELEASE → RETREAT → HOME。

## 输入 SHA256

- `f0cee983b36b1e38bb2915157d4ed837ef388f24dc1680a8be097a2e6396067a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-plan-delivery-admission-20261205/plan.md`
- `4cb78b6104565aac417c9d248a92869f563670dca6ca72a6141a4c3c6d2e071c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-plan-delivery-admission-20261205/plan.json`
- `25ad803f106b351b468b80651991366834eaaba11b463e080c704e839b6ed7d7`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live/worker/cases/dev-b0-case-source-live-984587::B0@5/wire/00000.response.raw`
- `30c6ed9e9c8eb7aab80ff23cf300c9a1c31d8c5439d704abc90f824c95607d85`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/live-adoption-compiler-typed.stdout`
- `ddf761806571e6682335e3645f0d414d1b0edf6c63c62bd67224eea4840fef0d`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/tests/test_pilot_visual_worker.py`
- `58e1821cf576cd1563b780a4d450da1a03b8e192272811c137e1e2ab21daeda6`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/src/cloud_edge_robot_arm/vision/planner.py`
- `96d1848813b2d4eaeb19ff3df2a8f970dbb0481f1b84a44320b7b04b6bdd1ddd`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/red.stdout`
- `9d0004efd3eefc75670b058efb1fe76886eb765856252b3cff121afdc9aa2fe7`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/red.xml`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/red.exit`
- `ba7d2f4921d0c910403b0b0f54ae9a1b4af24522f24c32cbcc0c5a4ffcf10257`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/first-green.stdout`
- `897837e698a25badf9a2a32582198f9ffad19c1475976660e42c0a44f5d56729`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/first-green.xml`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/first-green.exit`
- `c491b619541fa01ebf7e51e7e132c411dbcdbcc56156f4ffbb24c14751ac0a77`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/pilot-plan.stdout`
- `8945552496a0445c0406e20c01b264cfe198bb88dfb141cc1e52cb7f4c0c19d6`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/pilot-plan.xml`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/pilot-plan.exit`
- `1275c7e46a31a478d596a7f4e8a842640ce302d7a106f73af9c67c967b19e10a`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/base-lint.stdout`
- `7905f08bce464978b7fab60453870405af4597c557e9749248a04b74207ebba5`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/first-lint.stdout`
