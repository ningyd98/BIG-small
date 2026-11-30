# 已消费 v3 的后继开发协议登记计划

1. 前置为上一轮改动已封存，复核本计划输入 SHA 与集成提交。父目录为已用 v3，内容摘要 acd437d2a2611a1aea3f79103e9d13b455ad36e3725606972f3ce890a7b4b6b0。真实 v1 ledger 已耗 0001 和 0002；从 v2 再生成同胞会因 0002 属于 v3 而正确拒绝。新注册只允许 fresh 私有目录，不写三代旧目录、不复制或清空 allocation namespace。

2. 在正常 --prepare --successor-of 和默认 preflight 增加一种明确的后继 schema 并限 DEVELOPMENT，仅在直接父为已审 v3 且各级目录和内容摘要正确时允许。逐级按该代冻结的 archive 集合、父档、18份旧证据、六份 payload、origin、场景池与排除、环境、wall_contract 核验；历史源码验归档而非要求等于现行模块。当前新代码重新冻结，列明协议、教师、reader、测试和计时包装及其完整性；新代数据与各祖先分列。

3. 所有代均引用 v1 的原 ledger。按已验证的三代内容摘要集合读取 allocation、终态和未完成记录；必须保留 v1/0001 PROVEN、v3/0002 FAILED 以及完整13项载荷、原 result 和原 allocation，核对实际 payload 全集、原始长度与散列、命名空间、祖先证据子集。借用 sibling digest、未知代、改名复制、少一个失败件或重复输出都必须拒绝。尚无 result 的已消费分配不可复活。读取前后复点账本及原始输入以检测并发变化，发布后再次复核，确保未把不完整快照标为已准入。

4. 允许在临时协议夹具做正负控（CPU)，再以明确审定的新私有绝对目录执行一次正常 prepare，记录 generation 文件与规范摘要，公开 CPU 默认预检可只读查询下一分配，actual_calls 必须为0。确认两次原分配及所有结果字节与开始时一致、0003 分配和输出均不存在。测试正常 CLI --execute-once 即便摘要正确也应在注册/分配前拒绝这个新 schema，本轮不接实际派发。保持原成功/时限/租约/无隐式重试和冻结 v3 的完整读取。

5. 报告按版本列已耗、已证、失败、未分配和源差异。落盘失败保留独占临时目录并拒绝继续消费；禁止覆写未完成注册。新代真实执行、0003、EGL、积分、对外及正式研究预算均为零。

## 输入 SHA256

- `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-recovery-v3-development-0002-20261130/preflight.json`  `1d0941c8575017f31d0cf6d4b2d5b11324b513a7b843c16516cc2030f6d6166c`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-recovery-v3-development-0002-20261130/independent-readback.json`  `a6f550c6d82bcbb3e64b41c2c46f3e150a6551675cd5bdbde119717d6d0fedf1`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-durable-interrupted-dispatch-20261130/regression-amendment.json`  `35cf1295ff6e3f7349147b62bf7edf233c7f2b5d419db2c21dd52bb6d23994cc`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-durable-interrupted-dispatch-20261130/deployed-regression.log`  `3d4aaa35d25e9fba65051901ff8408ed47cb615a7d899271fd3a3348b25a9cb2`
- `/home/ningyd/文档/ChatGPT/BIGsmall/cache/worktrees/harness-candidate-v10-phase2-20261121/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/protocol/generation.json`  `2a5223db82aa9f2afe507d62c54053bfdbe6e21627e91fd4cc195ba066351dbd`
- `/home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/duration-fix/successor/protocol/generation.json`  `9a4f804aef2b9ff77b16dfe1114649ae0d8693aaa848f850680d97e6527e888c`
- `/home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/generation.json`  `ea21219b1cb98b7520526457211d4ff2dbfaf5a9311451897351a56b911276ba`
- `/home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0002-attempt-1.json`  `86cb787c4238b0361bfc4b14d2e8355bb8801f367b8da591d76fe0ebe0f5d4ee`
- `/home/ningyd/文档/ChatGPT/BIGsmall/cache/worktrees/harness-candidate-v10-phase2-20261121/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/raw/recovery-0002/attempt-1/result.json`  `7d8e175cf1691145b1bf88156814c908ba18e68bcee5a7f7866648d8f78612cf`
- `src/cloud_edge_robot_arm/research/protocol_generation.py`  `7c970d528d7ee5213da09470111b186faee113e681796b921d8dbbd73fe9dac6`
- `src/cloud_edge_robot_arm/research/recovery_dispatch_readback.py`  `5911ca0b73d89417bb393e334da1541b889e7566353b679134441f66b5e1415e`
- `tests/test_protocol_generation_sources.py`  `637250ab79a6f83f0e45b76afcebedf414e02e6c4fc6274cd06503267af10b85`
- `scripts/generate_rgbd_protocol_evidence.py`  `5596a380df0f027702815d1541b6dfd5c9a64e419d83573b13c6f86ec72cbd2a`
