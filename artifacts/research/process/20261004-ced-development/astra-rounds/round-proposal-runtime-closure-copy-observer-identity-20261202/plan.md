# 结构成本观察器的双阶段身份修正计划

gpt-6.2-astra；仅计划。HEAD ed81a77c9f27a6e092d34970b44481967ccbcfc1。

## 故障与根因

- 原始 exit 1 发生在 instrument_body 的联合断言 len(detached)==1 and decoded==payload，未抵达外层重复复制断言。联合断言本身没有记录哪个子表达式为假。源码可证 identity 条件漏抓：VisualSupervisionRecord.from_payload 对本地 tag 委托 LocalVisualSupervisionRecord.from_payload；其 LocalDomainEnvelope.from_payload → _from_local_payload 先对原输入执行 _object(payload)（fields=None），生成独立的普通 dict，再传给 decode_local_payload；LocalEnvelope.from_payload 对这个中间 dict 执行 _object(intermediate,OUTER_FIELDS)。因此原观察条件 value is public_input AND fields is OUTER_FIELDS 对目标根不成立。输出等价性仍需独立验证。

## 仅观察器的修正

- 冻结原工具和失败输出。本轮实施仅允许新目录中保存原工具副本/修订版，或按明确差异更新原工具且先保存其哈希一致的独立旧副本；产品、公开 codec、测试与之前计划不变。复用现有 patch 上下文和 original_decode，不额外解码来伪造目标。

- observe_object 透明调用真实 original_object 并原样返回：当 value is public_input 且 fields is None 时，将该次 result 作为强引用 intermediate，验证 result is not public_input。随后仅当 value is intermediate 且 fields is codec.OUTER_FIELDS 时，捕获该次 result["payload"] 的强引用 detached_body。严格验证两个唯一身份回执各一次且按先后发生；其他嵌套 envelope 不匹配。不得用内容相等、首个 OUTER_FIELDS、任意 payload hash 代替 identity。observe_copy 仍仅在 value is detached_body 时计数，并委托原函数，不记入第一次创建 root 或后续内容相等的其他对象。

- 分开报告 pre_detach_matches、strict_root_matches、序列有效、输出内容等价及摘要、repeated_body_copies；明确命名各个失败条件，保留原断言强度。patch 在异常后恢复。结构诊断 JSON 以独占新路径落盘，先独立验证捕获完整且 decoded == public_input、已知 S0 摘要吻合，再仅在最终成本断言处使用稳定标志 EXPECTED_RED_REPEATED_BODY_COPY。

## 预期 RED 验证与止步

- 不使用 candidate；从固定 baseline 目录核对 codec 与原生产源码 SHA 相同、导入路径正确，使用原 S0、同一解释器、禁网，选新输出前缀。仅一次结构模式，外部硬限 15 s，清理 2 s；完整保留退出码、回执、stdout/stderr。确认两步身份分别唯一、回执顺序和输出摘要正确，基线应为 repeated_body_copies==1（若不是则先收证，不放宽），工具 exit=1 且 traceback 最深点唯一为带 EXPECTED_RED_REPEATED_BODY_COPY 的最终结构断言。此情形才批准回归上轮产品计划；本轮无权实施产品候选。

- 若 exit=0、缺 JSON、观察器前置断言失败、出现多次捕获、其他异常或超过时限，停止并保留新材料，不能将其标为预期 RED、不能更改产品消除错误或立即重复。历史 structure.before 文件不覆盖。不得运行重型测试或 900 s 节点，不产生整节点、硬件或研究验收声明。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-copy-performance-20261202/plan.md` | 10190 | `e9a777304b75d518d180c47409a04b134e0c5962994b072344b4b4f1856f3f08` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-copy-performance-20261202/plan.json` | 11717 | `2d9be320bbd2851c1fd7f776732674f185058a5dc1b7a77fd2ead2b43740dce4` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-copy-performance-20261202/verify_detached_payload.py` | 5536 | `b45d2ee9755238eab3fc14d21460caf6177a153e207399e519b1b0d31212f393` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-copy-performance-01/structure.before.txt` | 694 | `37fccd47afa5ccca4cb1d3f4851921c9ef139b2acb1e88976be47ca28a52a8bc` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-copy-performance-01/structure.before.exit` | 2 | `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | 121341 | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | 40378 | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/supervision-0.json` | 512518 | `0ca1f1d77e775fef16dafea7e307c10be190431c69f04f2d12ac0ca921a12631` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/early.result.json` | 11092 | `09c6d1dd7df75cd6f8bd7f437c7c2e8394b074023719234fca82b869e8642733` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-copy-performance-01/baseline/src/cloud_edge_robot_arm/vision/local_temporal.py` | 121341 | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-copy-performance-01/baseline/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | 40378 | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
