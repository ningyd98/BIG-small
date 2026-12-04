# B0 只读所有权快照绑定迁移登记原行

已证实：从真实初始化的私有库删除版本1行后，DDL摘要不变。生产读取器补行并返回健康 owner；原候选在仍为零行时返回相同 owner。其余四个 DDL 对照候选均拒。冻结原 AB/BA 和五组回执，本轮只修私有诊断候选。

新 sibling probe_owner.py：由原生产初始化完成且当次身份受控的 fixture 在登记时，使用同一读事务取得原 schema_identity 与 SELECT version,applied_at FROM schema_migrations ORDER BY version,applied_at 全部原行。核 typeof 为 integer/text、版本唯一、当前 db.SCHEMA_VERSION 恰一条、时间文本能解析成有时区且 UTC offset=0 的时间。冻结原始整数与文本值而非仅解析后的时间，不强制不同库具有相同 applied_at，不从已扰动库重新登记。

每次 observe 新开只读连接，在原 BEGIN 的同一连接与快照内，先保留完整 DDL 校验，再按相同方法比较完整有序行，成功后才返回 owner。缺项、多项、重复/错类型、畸形时间、同版本合法时间变更应明确拒绝；严禁修复库、缓存上次读数或另起连接核验迁移行。保留锁、身份复核、期限和撤销的全部条件。

新根沿原 schema_cases 的独立候选/生产 fixture 对照，最小扩充夹具与回执以保存完整行：健康、删除当前版本、追加另一版本及合法UTC时间、仅更新当前版本到另一合法UTC时间。健康应与原 owner 完全一致；后三项候选必须拒且前后原行逐字一致；生产每项也真读一次，分别记录补行或保留附加/改时记录的实际结果与 owner 结果。两个独立冷读重算前后事实与程序散列。夹具/源异常则保留原件并停。

无需重复性能AB/BA；旧约19ms仅属于未新增行查询的候选，新版性能未测。未协调提交、路径ABA限制依旧，迁移行一致性仅约束登记后的快照，不能证明任意更早历史。无业务、无真实生产库更改或正式B0资格。

## 输入 SHA256

- 72f7fea0a478ba67bc66b7ea194d42b8ae9a3dfa73dafaa7ff0e21647b6cfd89  /tmp/bigsmall-b0-owner-release.uDl8mT/schema-final/AB/stdout
- 40b75bf655acb4a051f411c37beb6d356c1b78e2d9d07692245386ec72c2f69c  /tmp/bigsmall-b0-owner-release.uDl8mT/schema-final/BA/stdout
- f8fc687cfb9bdd673003a4c8a35596ff04038e1de30361d9c24f4b39c3a59834  /tmp/bigsmall-b0-owner-release.uDl8mT/schema-final/program.json
- 9fbb8c739761f4d4a251e4bb9d72f5d9fabef736cbf7ace016331bd6ca9c3a65  /tmp/bigsmall-b0-owner-release.uDl8mT/schema-final/release-files.json
- b32a40f10a54bf045847247702805d4a6d5230352ac080843c12e7ab622099be  /tmp/bigsmall-b0-owner-release.uDl8mT/schema-tools/probe_owner.py
- 7fa4f54897098b7557a32f4ddf4ff92d17c4c44042e7b8bd4df15b1163342867  /tmp/bigsmall-b0-owner-release.uDl8mT/schema-tools/schema_cases.py
- 2ed1292284cb071193cfbafe4ce73fbf70ad7cf9e03b68826a5642a0ab2f503b  /tmp/bigsmall-b0-owner-release.uDl8mT/cold-a.json
- 20c6297987095cf67f12b92eef30ad6073f431d9014b125a6aa9247dd125288a  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-release-ddl-migration-controls-20261205/plan.json
- 03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
