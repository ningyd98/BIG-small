# 已脱离监督载荷的重复复制性能修复计划

gpt-6.2-astra；仅计划。基线 ed81a77c9f27a6e092d34970b44481967ccbcfc1。

## 问题、既有候选与选择

- S3 为 1977871 字节的规范化完整监督记录。A 原 JSON 解析 7.686 ms，S0 解码约 0.313 s、S3 约 1.565 s，独立 profile 共约 3.254 s。_copy 调用 4678254 total/7596 primitive，自身 2.226 s；_history 的 2.811 s 包含嵌套，不能相加。单字段历史 prestate 摘要篡改已按原逻辑拒绝。该组只测单次公开解码，与真实节点总耗时及 CPU/锁归因分别列账。

- b5ebdec6 建立严格复制语义；git blame 明确 13579b8e 已采用 R365 精确 dict 快路。R365 保留 Mapping 优先于 list、动态 .items() 及异常顺序，已有测试同时覆盖严格标量/整数边界、非有限数、非法/重复 key、注册虚拟 Mapping、子类、序与多层别名。R315 已有上下文私有验证 memo 与对应失败测试。此次不重复 dict 优化、不前移 list、不改变全局 ABC 行为、不增加共享缓存。纯标量分支虽有重复判断，尚无证据量化收益；本轮只选择一个可直接测量的重复容器复制，勿叠加标量候选。

## 限定候选与证明义务

- 唯一允许的产品位置是 LocalEnvelope.from_payload 中 raw=_object(payload, OUTER_FIELDS) 之后、未命中 memo 时 body=_object(raw["payload"], FIELDS[tag]) 的第二次深复制。初次 _object 必须保持，全树各可变分支已逐项重新分配，重复输入别名按出现路径独立复制。实施前逐个审查 body 及其子树的下游读取、写入、回调、存储或返回路径，包括 _semantic/_history、诊断和 _original。只有证明它是该次调用独占、从其验证直到最后使用无共享可观察变异，才可以在这个位置改为复用既有脱离对象并直接验证严格 dict 与 exact field-set。外层 raw 已含严格普通 dict/list，仍需对不成立路径产生与 _object 相同的 ValueError 及文字。不得把可复用检查推广到公共 _object 或其他调用点；若不能证明或需要更多改动就停止此候选。

- 基线使用冻结比较 commit 和同一 Python/依赖。核对 d3c4919f 的 local_temporal.py 与当前基线逐字节相同；其余模块按前轮真实源码归属规定固定。建独立 worktree/只读源导出，候选相对基线只允许该处与一条专用 RED 断言的测试差异。实测 harness 如校验历史 manifest，必须建立独立 candidate manifest（基线逐 blob，唯一批准变更单列）而非篡改历史清单。

## RED 与安全门槛

- 复用 R365 原测试和 R315 等原件。新小测试使用真实完整 S0 或仓库已有可携带小型合法 fixture，针对未缓存的公开 from_payload：以透明的委托探针捕获真实首次 _object 返回 raw 的 payload 身份，再在实际 _copy 入口统计该特定对象被二次复制的次数；要求该次数为零。只存诊断计数/身份，不改变输入、memo、原返回或验证结果，每次恢复探针。基线预期此单一结构断言 RED，先确认至少一条成功的真实解码且该对象确实被捕获。若 seed 不适合提交，结构 RED 保留在本轮外部 harness，用固定私有 S0；不得将 cache 原件或依赖其绝对路径的 pytest 新用例上游化。

- 改变产品前后分别跑现有 copy dispatch、scoped decode memo 和 projection/promotion 原有保护（核对固定 seed 和规定用时，可分开运行）；记录当前基线预期/既有例外。补齐针对本改动的精确负控：externally mutable nested Mapping、distinct aliases、解码后修改原容器、同一 root 后续变化、payload 非对象、缺/多字段，确认与基线相同异常类型和消息、相同归一化输出。前轮未知/非法 lease/source/history 验证必须走真实公共方法；复用原 S3 篡改 prestate 的已证负控，另核对合法 S0/S3 规范输出、原始时间/lease/source/receipts/修订完全一致，不产生新的 live authority。禁止用 _trusted 或绕过校验引入成功。若现有测试另报新失败，保存并重新请 Astra 规划。

## GREEN 性能试验及取舍

- 在语义 GREEN 后，使用同一 CPU 独占时段、解释器、固定 S3、同环境、fresh 子进程与未插桩公开 codec。预登记三个配对：顺序基线/候选、候选/基线、基线/候选，每次只解码一次 S3，计时区不含 import、JSON parse、序列化、哈希与探针。每进程硬限 15s；性能子阶段含 S0 检查、该六次 S3、单次 baseline/candidate cProfile 与清理总限 180s，不超额重试。单独比较 S0 基线/候选各一次。记录每次 CPU 与 wall，分开报告 profile 和未插桩结果。结构通过条件为本目标重复复制归零，且实际 S3 同组 profile 的 _copy 总调用数减少。

- 交付候选的预注册收益门槛：三对 S3 的 CPU 耗时中位候选/基线 ≤0.95，至少两对 CPU 降低，wall 中位候选/基线 ≤1.05；单个 S0 样本仅作显著退化筛查，候选 CPU 超基线 15% 则记为未通过/需另证，不能据噪声宣布普遍回归。报告绝对秒数、各对比值与结构计数。预设阈值是工程取舍，非已有保证。任一语义、成本或门槛失败均保留 RED/GREEN/无收益证据，停止候选合入，不改阈值、不链式试第二候选。如重复复制节省有限，后续另计划量化具体上游调用频率或精确标量成本。

## 范围与交付

- B0 与其他重型工作错峰，本地 CPU、禁网、无设备无云调用。原 900 s memory/SQLite 节点启动预算均为零，原业务/时间/lease/控制器政策不变。保留旧记录、输入输出 SHA、基线/候选 diff、各步骤退出与阶段报告。即使性能门槛通过，也只声明此完整记录的公开解码性能及已验证语义；没有整条 UTC 改善或物理成功证据。正式集成前按用户分支验证提交和远端 SHA。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | 121341 | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-codec-cost-20261202/plan.json` | 16191 | `95d0221749867f986af33ce0b211dd14fb266df6acce16a1ef9d8aa51f2dfe12` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-codec-cost-20261202/measure_supervision_codec.py` | 13903 | `fcbf9c51db62bd2e781195572f29d5274ba043a78e119a8e1da50274faaf760e` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/terminal.json` | 2743 | `f8940f822131f01064ea13e4e538c5323ac05052d6039f23e00056ddeda603bc` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/extraction.json` | 722 | `6d8567503cd4012fa19f152cf70498124bc0233e0020127f7be87f85cf4fea32` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/historical-manifest.json` | 53464 | `e59e3ae69efdd831a515170081706ae60c396244db16cbbbf2203ce94abb4696` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/parse.result.json` | 66 | `4aecc2a62bab7fe23b4b2d4e86f8af03cee426203ae9c9d6dec563262f40eddc` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/early.result.json` | 11092 | `09c6d1dd7df75cd6f8bd7f437c7c2e8394b074023719234fca82b869e8642733` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/late.result.json` | 11094 | `6e5cb460f191d0b7bddc15903c8dcaf1ba51e08676aa5eff9417679a5d54bc81` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/profile.result.json` | 12823 | `d2a6bfcae49a7e5ab783e5c1ac741b0cc26ee64aa1b398061cf69283b3b89f13` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/tamper.result.json` | 11144 | `7d9734463c21533c04ac18019bd2215cfbddddddc1f925e7bf975c98995942ac` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/supervision-0.json` | 512518 | `0ca1f1d77e775fef16dafea7e307c10be190431c69f04f2d12ac0ca921a12631` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/supervision-3.json` | 1977871 | `fc139f9a7fe10020c6397177c90513035fee4cc4e2036c2ba49c6a47c41e68e3` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/supervision-3.original.json` | 1978897 | `1ca9347b9a48ce3dc30540685b237cda137a7272d94bfd7d477abaad9886d87f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round365-p6-t3-post-diagnostic-next-action-20261024/plan.md` | 4834 | `df8287d0c1402521a08a1e40921949cecf3ffc30f8d3357ab606035a92e6237f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round365-p6-t3-post-diagnostic-next-action-20261024/root-copy-green-acceptance.json` | 4696 | `132cf2b9f2b92095885a2310221d495562c005604a85d74a623cf21359b496b5` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round365-p6-t3-post-diagnostic-next-action-20261024/r365-closure-20261025.md` | 3561 | `08b8903a3da37d62e10c451b42a97599838210048ca1496cd2cc23583b0fb3da` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round315-p6-local-envelope-scoped-validation-memo-20261023/plan.md` | 4224 | `55feaaa7f95c12c2bd39a3d9e496fa4bc564571bf664e54c5920c024dc87983f` |
| `tests/test_local_temporal_copy_dispatch.py` | 8161 | `51cf42610d1b4c5c6be7594e038e0b54645368763bb38540383a6fb35a8cc437` |
| `tests/test_local_temporal_decode_memo.py` | 17438 | `5f0f7b3d8c406fadef8e4b121e46e7808255ae253a1f5cf5352e7f10f018ea18` |
| `tests/test_local_temporal_promotion_bindings.py` | 16233 | `e25cd09c5011cee71c1298e2def539d9b18c27e16eb1dc7af3c11c88ecb07b17` |
| `tests/test_local_temporal_projection_closure.py` | 12498 | `cdcf814b8072fc11995f4455c78fdc39219090e87813c89594d41f5b9c70f5ae` |
