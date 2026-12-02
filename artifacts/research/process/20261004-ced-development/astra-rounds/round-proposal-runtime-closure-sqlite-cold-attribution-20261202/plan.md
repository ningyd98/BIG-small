# SQLite UTC 闭包终止后只读归因计划

gpt-6.2-astra，仅计划。HEAD f92bcaf89ee0b0ebe9045345afaa33a7b2ec9ce2。

## 两次终态及待判定问题

- 原 closure-08 900.016 秒外部 TERM。复测 900.023 秒、退出 -15、无 JUnit、无遗留进程，为 UNKNOWN_EXTERNAL_TIMEOUT。错误路径上的 wal_bytes/locks 仅代表原监视范围。旁路从 449.600586 秒起核对了实际 case inode、宿主 PID/namespace，并见到持有读写锁、文件增长；取样时未见排队。正常持锁与增长不能证明提交的语义阶段，采样窗口不能排除短时阻塞。

- 只留下 sqlite-1。首段最后持久转换待 SQLite 冷读单独验证。memory-1 中已证实的 RESERVE_PLAN 仅为对照，禁止预设此处相同。内存节点当前独立低频观测无须干预。

## 冷拷贝和一致性门槛

- 仅在两个库所属原测试及其进程组已清退、确认不再有写入后，低优先级串行处理，若影响当前内存观测则推迟。源库禁止 SQL 打开、修改、checkpoint 或恢复。记录此时 case 下所有 DB/WAL/SHM/rollback journal 的存在性与 metadata，复核下表哈希；events.db 留有 WAL 与 SHM，runtime.db 此快照无两个 sidecar。若有未计入新文件、哈希变化或源文件集合不稳定，停止并立项。

- 按同一 basename/目录结构一次复制完整冷文件集合至全新的私有目录，核对每个副本及复制前后源哈希。留一份未打开的证据副本；如需要工作副本，从证据副本再复制全部。只能在临时副本以 SQLite URI mode=ro、PRAGMA query_only=ON 读取，保留 WAL/SHM 文件，允许 SQLite 在隔离 scratch 处理内部共享内存。避免使用 immutable=1 绕开 WAL 识别。无需手工逐帧拼接、不强制 checkpoint 或改 journal_mode。

- 记录 SQLite 版本、只读打开、WAL 文件是否完整复制及各库 quick_check 结果，文件摘要只计算一次或串行；遇到缺失、不一致、损坏、锁定或事务边界不可证明时，保留已知已提交行和不确定部分。不得忽略 WAL 读取孤立主文件后声称得到最终状态。源库 A 和 B 的提交时序分别验证；两库没有联合事务的保证。

## 语义核对及反证

- 先检查 sqlite_master、table_info，按原实现选取最小必要列。在 runtime.db 查 job 状态、事件 sequence、确认数量及 simulation_local_publications_v1 的 rowid、phase、row_revision、payload 长度。依 memory 冷读函数已有字段解析规则提取安全的逻辑标签、监督修订、最后 transition，保留 COMPLETE 和待完成阶段的区别；不以文件大小、修订号或物理 rowid 单独推断总序。

- 在 events.db 的已提交视图核对相应 visual_local_publications_v1 及视觉监督记录的可用 schema，用共同的 operation_id、持久 receipt/hash 或匹配的实际语义修订联系两端；先核对具体字段与源码。只取最后几项及必要对照，无需加载整库或导出原始大 payload。列明各端最后可证操作、是否一致、最后 COMPLETE 状态、是否有更新的 pending、终态确认与测试 job 的关系；若两端不同或不能证明相互对应，分别报告并保留边界。

- 将最后可证转换映射到 _b_t3_supervision 或其他实际调用链，明确“发布已提交”“方法正常返回”“后续方法进入”三种证据要求。没有终态佐证时维持 UNKNOWN；某语义转换缺行不能证明函数尚未进入。核对原 UTC 的两个作用域及独立 bound 阶段，只在目录/记录有正证时声称到达。

## 交付和止步

- 本轮不启动 pytest、模拟器或诊断重放，无额外 SQLite 试次、无产品或原计划修改。形成小型本地只读结果及步骤报告，包含可复核 SQL/映射、源与副本哈希、WAL 边界、旁路观测窗口及局限；不提交/上传原库、WAL、SHM 或原始载荷。不补写原结果，不变更历史分母，无设备/正式研究验收。本轮止于可证的最后语义边界或无法可靠读取的具体原因。

## 旁路样本

```json
{
  "samples": 16,
  "first_elapsed_s": 449.600586,
  "last_elapsed_s": 899.742642,
  "locks_per_sample": [
    2,
    8
  ],
  "queued_observations": 0,
  "verified_namespace_samples": 16
}
```

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/plan.json` | 17691 | `1fe35453e55d0db36ca76b5afe5e50f230e035ed7a6e0255330397fc9543276c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/run_next.py` | 4844 | `bf231a202c76e75929bac413d4dc482b0eb6e94ba2f7dc4a64282929aad642d9` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-live-metadata-20261202/plan.md` | 5800 | `01055d9d4f16cdd00dda83b3461f71860077b97beb091901aabc28228d8c7805` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-live-metadata-20261202/plan.json` | 6519 | `b11fe0d568f1e4468e7211dc1a89840bfef859fa42614394849f99a21a928d37` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/closed-db.public.json` | 2862 | `c155f189f37b092b8c7e5496f7fb98277e82523e9432b2beb18741df15daa345` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/read_publications.py` | 2978 | `442d14ae6b67b6ab2713244c94963559da400cdd89265fea6eb7352fc9747c8f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/step-report.md` | 1072 | `60733b187385f9e66f20dea3af27a7e1ce7af1217f4a4121df300e6b531ffbc9` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08.sqlite-metadata-supplement-01.jsonl` | 26502 | `8e4c4e115d7d909dac540906ac48eb4fb7356e45d017446f7e838d5cfa5fbe60` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-08/audit.json` | 581 | `7645eb2c7580adc9d44333213892940e8b22851dec73493e2d30ef6cf39d7b41` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-08/pytest.txt` | 10499 | `cc06a81cf0e13f3fb3210a18b873b8ff8bfc6f4651bf7bdae0dbcc1802d7841c` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-07/verification.json` | 417 | `0f9f789506fc850ddb3465e37b5abd3f1a96f6dcb7ced6e74237f9403f0cfbf0` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/launch-intent.json` | 2741 | `a7be817ffceea9bbb237e3ef880efbdf4ab9929612189e40501f33f9d3e665b9` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/process.json` | 28 | `22fce75cba7a19ca35d7d72be39823499ddfbce3fb10e9c20fe3244201415532` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/supervisor-samples.jsonl` | 5108 | `9980b0370462e450cf05c94a69d797ba3ebdd70c6cdca17dde8b956360fd34ac` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/thread-samples.jsonl` | 53284 | `184f4e37e775a9d7530a919c1bba61366d82d75e15802f567ea75c84913b7b6b` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/thread-sampling-preflight.json` | 112 | `da1e09c1ab2c40e0c6efcebd0ee34666224fec3890a1a115a73b0ec658718fe7` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/pytest.txt` | 438 | `480299f9191f3a01d1f47d1001ee428beb0a04562eae73d9c04a0d942dbce885` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/verification.json` | 417 | `ad9173a871f6de83fafd38aaa7715009ceb5a76afe7909ec3589b57a976e1af2` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/runtime.db` | 22392832 | `39a2c744d36ab53ded1b354f7d86aed82c1d4ccb3a0bb6d130d3cdf6ec85157f` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db` | 27529216 | `7c0d7337c7844dea6cd293dca81fcb6789ea439327a6623e90089f005d070492` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-wal` | 9970432 | `59fa4c71780d1473631d8ab1f08bdeb0dfa2924804f6307e5efefb88605fad45` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-shm` | 32768 | `f69dcd7b687e77229b327141a7ddafffa41ea6b2a85c6f313313d616ba836fc2` |
| `tests/test_operational_runtime_closure.py` | 316555 | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `tests/test_visual_worker_factory.py` | 15847 | `5f99a6bf6e9850875423a5a9eca5f47bbe88e4ff12b97048f218de19b76c57f9` |
| `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | 138430 | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` | 150198 | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | 155168 | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | 40378 | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
