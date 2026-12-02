# closure-08 真实 SQLite 文件元数据补采计划

gpt-6.2-astra，仅计划。HEAD f92bcaf89ee0b0ebe9045345afaa33a7b2ec9ce2。

## 问题与原始证据

- run_next.extended_monitor 第 110 行调用 local_database_locks(output / "runtime")，实际 sqlite-1 位于 output/basetemp/test_local_new_schema_ignores_0 下。冻结完整 JSONL 行前缀用于复核已有观测；空 wal_bytes/locks 只描述原扫描路径，不能证明实际 DB 没有 WAL 或锁。计划生成时仅 lstat 真实数据文件，示例元数据见下。

## 补采界限

- 只允许在原 08 正在运行且未达到其原有 900 s 限额时，由独立低开销外部进程分次取样。确认启动记录、独占 case 输出目录和原试次身份；使用新的旁路证据路径和独占创建，不改动既有 runner、pytest、产品、测试、归档或任何数据库，不重启、不延长、不发信号、不抢 B0 CPU。若开始前已终止，记录错过实时窗口，只报告事后文件元数据。

## 执行方法

- 使用单独工具进程，启动立即取一次，随后约 30 s 一次。每次按真实 case 下 sqlite-1、随后如已实际创建 sqlite1、sqlite-bound 三个明确目录枚举精确 basename runtime.db、events.db 及各自 -wal 和 -shm；只 lstat 普通文件，拒绝符号链接和路径逸出。逐项记录 UTC/单调时刻、相对路径、major/minor、inode、字节数和缺失/替换状态。禁止打开或哈希活 DB、WAL、SHM，禁止读取 SQL 内容。

- 每次重新解析当下 inode 集，仅在可见且许可时流式读 /proc/locks，按十六进制 major:minor 与十进制 inode 精确匹配，保留匹配行的锁类型、读写、范围、是否等待、可见 PID。行中的 -> 标记等待，持有者和等待者的联系须从实际匹配记录验证；不保存原始 /proc/locks、其他任务记录、命令行或环境。文件消失或 inode 更换时标记取样竞态，可用第二次 lstat 确认。

- process.json 的 PID 属于原 namespace；独立工具进程不得把同号 PID 直接认作 pytest。只有以命名空间 inode/NSpid、原启动身份和所属组等独立证据验证后才归属 PID。若不可映射/权限受限，仅输出文件元数据和实际 /proc/locks 可见性，区分不可读、命名空间受限、无匹配及匹配但所有者不明。零匹配或大小稳定不能证明没有锁、无进展或死锁。

## 停止与验收

- 外层核对原进程终止/原验证回执或 900 s 原时限，任一到达立即结束补采，无额外追踪。记录第一条和最后一条有效样本、错过区间、目标文件集合及 namespace 可见性，关联已有线程 CPU 时间序列并区分两套数据。保存新小型取样文件及哈希；测试真值仅取原监督器和 JUnit，历史分母保持不变。数据库元数据侧录不能修改或推断功能/正式研究验收。新根因须另行 Astra 立项。

## 只读路径与快照

`cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1`，值为 major、minor、inode、字节数，null 表示该时刻未见。

```json
{
  "runtime.db": [
    259,
    5,
    55881524,
    12242944
  ],
  "runtime.db-wal": [
    259,
    5,
    55881528,
    0
  ],
  "runtime.db-shm": [
    259,
    5,
    55881529,
    32768
  ],
  "events.db": [
    259,
    5,
    55881525,
    15392768
  ],
  "events.db-wal": [
    259,
    5,
    55881526,
    9562552
  ],
  "events.db-shm": [
    259,
    5,
    55881527,
    32768
  ]
}
```

## 冻结 JSONL 前缀

```json
{
  "path": "cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/thread-samples.jsonl",
  "bytes": 22135,
  "sha256": "66140930732b9fea6a8b49ebafca5a28d789931c62c675addb15bbec95806c76",
  "rows": 13
}
```

## 输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/plan.md` | 13900 | `3c7cabdc53820aba1c2ba521434fa448691566086cea24f5ef4f50bebfb54e8c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/plan.json` | 17691 | `1fe35453e55d0db36ca76b5afe5e50f230e035ed7a6e0255330397fc9543276c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/run_next.py` | 4844 | `bf231a202c76e75929bac413d4dc482b0eb6e94ba2f7dc4a64282929aad642d9` |
| `tests/test_operational_runtime_closure.py` | 316555 | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `tests/test_visual_worker_factory.py` | 15847 | `5f99a6bf6e9850875423a5a9eca5f47bbe88e4ff12b97048f218de19b76c57f9` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/launch-intent.json` | 2741 | `a7be817ffceea9bbb237e3ef880efbdf4ab9929612189e40501f33f9d3e665b9` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/process.json` | 28 | `22fce75cba7a19ca35d7d72be39823499ddfbce3fb10e9c20fe3244201415532` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/thread-sampling-preflight.json` | 112 | `da1e09c1ab2c40e0c6efcebd0ee34666224fec3890a1a115a73b0ec658718fe7` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-08/audit.json` | 581 | `7645eb2c7580adc9d44333213892940e8b22851dec73493e2d30ef6cf39d7b41` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/closure-08/pytest.txt` | 10499 | `cc06a81cf0e13f3fb3210a18b873b8ff8bfc6f4651bf7bdae0dbcc1802d7841c` |
