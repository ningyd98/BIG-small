# B0 原生 owner 空时间字段读回修订

六项收流控制通过。serial6 重试已记录 native_owner_ready、55 个真实角色来源和两次原检查；签发前 validate_native_owner 第32行拒绝。现场原 SQL 为 RUNNING 且 released_at、ended_at 均为空文本，生产适配器以 _parse_optional_dt 读取这两列。没有签发、撤销或有效安全负控结果。

唯一实现改动在新 sibling 的宿主 validate_native_owner。精确校验 receipt 键、arm、调用数及 relative_jobs_path；同一 mode=ro 新连接显式读事务内验证三表，各表完整查询最多两行并要求恰一行，禁止 fetchone 忽略第二行。仅这两个时间字段接受 SQL NULL 或类型为 str 且严格等于空串。拒绝真实非空时间、空白、零及空 BLOB。其余 job/run/worker/lease/attempt/status/cancel 比较逐值保持。无 UPDATE、无迁移；签发端及 worker 字节和代次保持。

先从退出且无写者的原 SQLite 主库及 WAL/SHM 完整族复制到私有目录，前后核源摘要；所有读取器仅打开副本，保留 WAL 语义。原候选在正例应复现断言；新宿主在空文本正例通过，SQL NULL 表达以独立数据库夹具验证（原列若 NOT NULL，不改原表）。独立派生坏副本，分别置 released_at 和 ended_at 为非空时间，另测身份不符、额外行和无行；读取均须在调用 signer 前拒绝。记录类型、行数、首次拒因、签发调用数和两次独立读回。

以上满足后，使用已签 serial6、umask 077、原 deadline 与双流处理、原租约及锁，在新独占父目录创建同名 revoke-before-a。复核真实绑定、发行及独立 writer 撤销提交、随后首次读确切拒绝、真实安全终态。原失败目录永久留存。此轮不放行正式 A1/B1/B2/A2；新异常另案。

## 输入 SHA256

- `66b0d707b8978ebe2c9467bc7d1febd93384e80ce79b2fc448815658d46d23cf` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/native-negative/revoke-before-a/host-error.txt
- `d2b28335cf6aa8ad7692dda694d032c99bcb2f16301827e26040852c4cf56ed9` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/native-negative/revoke-before-a/host.json
- `651175930e4899dc992f72759d9afb9c4b3ceeceb7b790773ae17eabd10b3e6d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/native-negative/revoke-before-a/stdout.jsonl
- `1611c1b8daf2a48125cc050eadb54802aab1d52530f3c0b79d8b7f32b43d5196` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/tools/arm_launch_protocol.py
- `22303f04acc92ce4bdb27bf29a22b8ca71d8d87b5c6e7f9b480a0f077fd6cf15` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/tools/launch_native_diagnostic.py
- `7d8a1e52a3fd06c471c39df06236eb3783f097834c2684789772569d7a420c2a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/drain-controls/receipt.json
- `03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/source/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
- `c4d40f0d5dc149b0c77cc11666966c074129863f9efcc2d1017cd68497cb2587` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/native-negative/revoke-before-a/native/worker-runtime/pilot-run-9824911a1e0e48809684fec12e652a4f/jobs.sqlite
- `fd4c9fda9cd3f9ae7c962b0ddf37232294d55580e1aa165aa06129b8549389eb` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/native-negative/revoke-before-a/native/worker-runtime/pilot-run-9824911a1e0e48809684fec12e652a4f/jobs.sqlite-shm
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/native-negative/revoke-before-a/native/worker-runtime/pilot-run-9824911a1e0e48809684fec12e652a4f/jobs.sqlite-wal
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-drain-fixed/native-negative/revoke-before-a/native/worker-runtime/pilot-run-9824911a1e0e48809684fec12e652a4f/jobs.sqlite.publication.lock
- `c5bc5182ea574e1efbca63cbe852de229081a47d91ec1e872f86739f67902e22` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-arm-receipt-drain-20261205/plan.json
- `f8ee5f5190f0fc55cd23ccee6303922c1e948c47ea5ad6feaa648332635f3252` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/native-owner-timestamp-source/rows.json
