# B0 私有库 DDL 与迁移行对照

保留成功AB/BA、两份冷读和已测 drop_table/extra_trigger、ABA等边界。新增风险是假设：schema_identity 只取 PRAGMA schema_version 与 sqlite_schema 的有序对象摘要，生产 _initialize 则写真实 schema_migrations(version,applied_at) 的 version=1。DELETE 行是 DML，可能不改变上述两项；当前尚无误接受的运行结论。

新私有无网络脚手架仅导入冻结 final-tools 的原候选 observe 和生产 legacy，禁止修改任一逻辑。用正常工厂在每个控制的两个新库分别生成真实 live job、lease、attempt、发布代；固定共同 now。两边建立正确基准再扰动，记录各自初始领域行/身份，比较逻辑初态、等价变更、受影响行数与schema摘要；只用 raw SQL 观察，避免额外 repository getter 提前修复。

五种单故障分开：①两边各 DELETE FROM schema_migrations WHERE version=1，证明此前恰1行，提交后0行且 schema_identity 不变。②实际 sqlite_schema 核 idx_sim_jobs_status_backend 是索引再 DROP INDEX，无该名称即记录前置不符，不换无关对象。③用事务把无依赖的原表（优选 simulation_metrics）替换为同名 view 并验证 type。④在专有副本重命名正常 owner读取必需列如 simulation_jobs.worker_id，查 table_info/引用和成功提交，不关闭生产校验。⑤另设逻辑空库：保留锚定同一常规文件，在私有事务清除应用对象；真实核 sqlite_schema 无用户对象。若 SQLite 系统表或约束使定义不能成立，另以全新零字节文件对原入口作 cold-open 对照，单列 inode/keeper 变化，勿解释为同inode纯DDL试验。每例两个单独物理数据库；区分 schema 漂移与身份/副文件先拒。

每边只运行一次相应原入口，捕获实际成功观测或完整异常类型/阶段；读后核同一未修订的 schema、列、索引、迁移1行、重要业务行与写入痕迹。空库即使基线建表也可能因缺 job 拒绝，须单列建表和拒绝的不同阶段。不要求所有负控同拒。若候选对缺迁移行仍返回正常 owner，将该项记录为实验域准入缺陷，保留两边前后原件，暂停候选推广并另立修复计划；原计时结果保持原意，不重跑。

实际开跑前核所有输入SHA与唯一私有路径，禁止触达正式 DB、云、物理、生产代码。每对在独立 worker/发布锁下操作；用两个只读冷进程重算五个成对结果、DDL和迁移行证据以及输入未变。此轮交付是完整控制矩阵或具体无法执行的行，不计正式 B0。

## 输入 SHA256

- 2ed1292284cb071193cfbafe4ce73fbf70ad7cf9e03b68826a5642a0ab2f503b  /tmp/bigsmall-b0-owner-release.uDl8mT/cold-a.json
- 2ed1292284cb071193cfbafe4ce73fbf70ad7cf9e03b68826a5642a0ab2f503b  /tmp/bigsmall-b0-owner-release.uDl8mT/cold-b.json
- d428e8981d9fc84cc1b83dfc6a71ae43c3c1c65ead8c947336c7422a5a338779  /tmp/bigsmall-b0-owner-release.uDl8mT/final/AB/stdout
- a1d9ec86fb9f81c36a5f45d733eae5e9408e09af368fcb482f85dd01543b3dcb  /tmp/bigsmall-b0-owner-release.uDl8mT/final/BA/stdout
- 8ed20190a71ed4bd550de9255a1e60a475854d0fcadb45a080ff55d307f1081a  /tmp/bigsmall-b0-owner-release.uDl8mT/final/AB/host.json
- f273905f421444581dc974149cdd0c86015d01f38a0af8acab5dacff0e41c9bb  /tmp/bigsmall-b0-owner-release.uDl8mT/final/BA/host.json
- a995e44d0a18ca0560caa46b05215ccff68aa76884b1ad015c1a66ed41575cb5  /tmp/bigsmall-b0-owner-release.uDl8mT/final-tools/launch_owner_cases.py
- b32a40f10a54bf045847247702805d4a6d5230352ac080843c12e7ab622099be  /tmp/bigsmall-b0-owner-release.uDl8mT/final-tools/probe_owner.py
- f6da77e7b98847317abde56b5f2c30c2e00382214f9bb86fe01eac7cbb7aee44  /tmp/bigsmall-b0-owner-release.uDl8mT/final-tools/run_owner_cases.py
- e6e27a825893af569e4dccb533c59c334a399731e0abfc84967fc04772bee1b5  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-owner-release-snapshot-20261205/plan.json
- 03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
