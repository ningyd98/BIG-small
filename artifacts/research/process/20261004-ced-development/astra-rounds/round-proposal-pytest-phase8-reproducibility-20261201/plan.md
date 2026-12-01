# Phase 8 同种子事件轨迹差异诊断

`gpt-6.2-astra`，2026-12-01，HEAD `21febf1b8fd9ed51cb1e340b68e9c2e4230dd85d`。分片 062 和 077 的同种子结果哈希都一致，失败发生在事件轨迹断言。077 的两个 38 项列表只在下标 3、4、33 不同。只读重算已将两侧这六个摘要全部精确绑定到模式切换的 transition_id。062 的 SQLite 呈现相同身份差异；原失败未保存逐项事件，当前仍按待验证的共同原因处理。

1. 复核已闭合的两套 pytest/JUnit/audit、测试配置、事件哈希、过渡记录实现以及现存两组私有 A/B SQLite 文件的 SHA256。原始临时文件易被宿主清理，优先在受限的新本地证据目录按原字节保全其清单和必要原件；只读打开，检查 WAL/SHM 是否存在。数据库和完整运行数据保持私有。核心输入变化时重新评估计划；不修改旧失败。

2. 分别重算原断言。062 的 seed=7、S02_TARGET_MOVED 用例排除 run_started/run_completed 后哈希 (t,event_type,entity_id,payload) 数组；077 的 seed=9、S08_NETWORK_OUTAGE 用例比较全部事件的 payload_hash 列表。两个 result_hash 断言均通过。077 原始两列各 38 个哈希，只有下标 3、4、33 三个不等。用原始 SQLite 两侧 transition_id、真实预备与提交的虚拟时间和原算法，重算 prepared、deferred、committed 这 6 个事件摘要并与原始失败逐字相等。记录路径与摘要，不从二者结果哈希相同推断事件等价。

3. 对 062 只读比对两侧 SQLite 表和 JSON 叶字段。已有两组相同数据库差异形态：mode_transitions 和 auto_mode_audit_events 中 transition_id 变化，event-autonomy 库还存在 created_at/activated_at/updated_at 的差异。表和 JSON 摘要并非原完整事件轨迹。单凭两边原始总 digest 和存储时间不能判定 062 的唯一原因。跟踪由 ModeTransitionService.prepare 生成 uuid4、经 runtime_harness 与 runner._record_event 传入 entity_id 的路径，并检查其他引用。

4. 安排无并发的短 CPU 窗口，避免与正在执行的真实时钟、仿真、图形或 G1 计时竞争。保留续跑02，优先完成上述只读步骤。独立宿主测试进程沿用原解释器、软件环境和默认 runtime 选择，付费与真实运动保持关闭；每个精确节点仅运行一次原 pytest，使用全新 0700 运行目录，保存退出码、pytest、JUnit 和受限的独立观测。可用临时只读式测试观察器在测试调用原 ExperimentRunner.run 返回后采集实际 events 和 result，将采集传回并原样返回对象；不替换时钟、UUID、虚拟调度、产品事件或 pytest 断言。若独立诊断脚本另跑 A/B，则为新尝试编号，保留其来源。隔离输出，勿复用旧 SQLite。

5. 按每场景原断言对齐并逐项比对 A/B 的事件序号、类型、虚拟时间、entity_id 及 payload 叶字段，报告缺失/新增/顺序变化；对每个字段追溯到首次生成、传播和存储引用。独立重算 event digest、每事件 hash、结果 hash 的原契约，绑定各自同次采集；原 062 总 digest 和新采集 digest 因 UUID 而可能不同。仅在派生诊断副本内按已验证的一一映射替换 transition_id 及精确引用，以其他字段完全相同作为反事实检查，禁止给所有 UUID、时间戳、实体字段普遍归一化。若分歧仍在，独立列出字段和来源；一次通过记为本次未复现。必要时一次额外观察应先说明待证假设。

6. 验收区分原始失败、独立精确复验及因果解释。077 三处六个原始哈希与前证完全匹配；062 完整新轨迹亦仅由同一 transition_id 传播解释时，方可标注两个场景共享已证原因，并保留原 062 全轨迹缺失边界。若根因不同，分别立项。生成步骤报告、原始/派生摘要与对应尝试计数。任何产品修复或身份契约更改需下一轮 Astra 计划。Phase12 环境失败、续跑分母和正式研究质量单列。
