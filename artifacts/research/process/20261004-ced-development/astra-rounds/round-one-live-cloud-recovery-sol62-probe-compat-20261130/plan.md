# 角色探针与冻结证据的 GPT-6.2 Sol 兼容补充计划

gpt-6.2-astra，2026-11-30。基线 `de982ad3d2b11782aac803ecddc33ed776ae6775`。

6.2 当前默认配置、线上请求摘要和冻结证据的离线重编译依赖三个额外兼容判断。

## 原始离线失败

- 对临时复制的现有角色配置仅替换模型为 gpt-6.2-sol，read_role_config 抛 ValueError: cloud requires a supported model family and fixed 320x240 RGB-D。
- 在实际 summarize_role_request 输入 model=gpt-6.2-sol、reasoning_effort=low、max_completion_tokens=4096，输出 generation_parameters={}。
- 在实际 _recorded_chat_fields 传入同一 6.2 响应设置，抛 ValueError: recorded legacy generation requires temperature and num_predict。以上均为本机 .venv 真实离线探针，没有网络或机器人动作。

scripts/probe_rgbd_roles.py 的摘要分支和配置校验只认 6.1。研究 freeze_evidence.py 的 _recorded_chat_fields、_offline_adapter 相关配置解析以及 snapshot.evidence() 等价约束按 settings["model"] == SOL_MODEL 分派。此前主计划中的 6.2 身份传输修改本身无法修正这些外部调用处。

## 范围与前提

- 限定 scripts/probe_rgbd_roles.py、src/cloud_edge_robot_arm/research/freeze_evidence.py 和 tests/test_sol_evidence_reader.py、tests/test_openai_sol_visual_migration.py、tests/test_rgbd_role_models.py 中直接相关断言。复用主轮同一精确 6.1/6.2 模型集合。
- 主轮 owns 当前默认配置、解析器和其传输测试。相交文件由同一实施者/串行合入，避免丢失已在执行的主轮修改。
- 在主轮源修改之前固定本表；若共享输入现在已改变，仅接受经主轮计划确认的同一精确集合/6.2 默认改动，记录新 SHA 和原 SHA。对两文件的修复先复核原始 SHA。
- 仅需项目 .venv 和本地测试依赖。此补充不需要 API 连接、付费、机器人、研究队列或数据库写入。

## 实施

- [ ] 先记录针对现有两个 Sol 精确 ID 的 RED；新增缺失、不完整、错误模型、非官方 endpoint hash、路径不匹配、模型快照摘要不一致的离线反例。6.1 旧证据仍执行原断言；仅默认配置断言指向本轮 6.2。
- [ ] 把 probe 两处改用主轮接受集合；保留既有 Qwen 兼容分支、320×240 和所有其他配置约束。摘要只提取 wire 实际存在字段。
- [ ] 把冻结读取器三处 6.1 特判推广至同一显式集合。维持精确字段集、实际 endpoint_hash 与 chat_path 对、provider 和整份 snapshot 比对，对旧 6.1 和 Qwen 原样读；拒绝不完整或无法证明的 6.2 信息。
- [ ] 运行 .venv/bin/python -m pytest -q tests/test_sol_evidence_reader.py tests/test_openai_sol_visual_migration.py tests/test_rgbd_role_models.py，并重跑三个原始复现。记录前后结果、变更摘要和提交路径。

## 验收

- 两种 Sol 都可正确读取完整真实字段，6.2 摘要准确保留实际 wire 参数；缺字段或官方路由/整份证据不匹配应拒绝。旧 6.1 历史文件无需改写。
- 此补充只作开发验证，主轮通过真实 6.2 回复和连续物理样本另行验收；研究协议及既有试验状态保持原状。计划外失败或范围扩大须先下一轮 Astra，独立工作可以继续。

## 输入 SHA256

| 路径 | SHA256 |
|---|---|
| `AGENTS.md` | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-20261130/plan.json` | `f33d5d2b9ab5005c6f9edfe51bb79c755b7bf5597e96fc3902a0fa649d966f60` |
| `scripts/probe_rgbd_roles.py` | `36343558606df726e44301822b698e6c7213ad6f3bee1bfdba34ba72d29ad64a` |
| `src/cloud_edge_robot_arm/research/freeze_evidence.py` | `f1ca40dc4a7016940ef4547d45269b4650f8a079e339af35fdc97aab1ecd81a4` |
| `tests/test_openai_sol_visual_migration.py` | `d7987b9f463051cb2452028cff3407bdbccc6aeb967efe35f2dc9cef72826a90` |
| `tests/test_sol_evidence_reader.py` | `55b2918622318eac0dfd6282513706fbd15f209a8982e6d4b77ff88ff6863da3` |
| `tests/test_rgbd_role_models.py` | `07a3ca1d8f0d9340cf7828817d474e08e07fd1196ba5cf7a90be91fc83619a9c` |
| `configs/research/ced_roles.yaml` | `a8c21a58b28d7850e5d577027409e4e1db18be659219f33c2ed029fc06479e47` |
| `src/cloud_edge_robot_arm/vision/model_resolver.py` | `4b54bef1d2b81b8c912329c5102b2599ad72f0821dcfc4df8fc78873add842e0` |
