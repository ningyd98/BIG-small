# B0 SQLite 已初始化库的精确分支实验

serial8 两探针臂 SQLite 独占 11.837/11.771s（12.103/12.024ms 每步）。其中初始化 16120/16136 次、7.044/6.985s（7.203/7.135ms 每步）。探针扰动 0.437/0.181ms；10091 次 bootstrap 命中，完整重放为零。即使删除整个初始化成本，仍需约 6.1ms/步的其他收益。唯一候选是缩短已证明初始化完毕的库上重复执行的 SQL。

固定原语义：_fetch_one 仍先 _initialize、再另开连接查业务行。活动 repository 事务沿原立即返回。其余每次保留原 publication_guard 与新 _connect，其 isolation_level=None、foreign_keys=ON、journal_mode=WAL、rollback/close 及 busy 行为均保留。基线依次执行两个 CREATE、executescript 中各 DDL、最后带真实当前时间的 INSERT OR IGNORE。原序列不是一个原子事务；新 BEGIN IMMEDIATE、锁探针或预先读快照都不可直接声称等价。

先在全新隔离实验库用未改生产初始化建立健康正本，冻结运行时 SQLite/编译选项、数据库代次和当时完整迁移行。用同连接读取 main.sqlite_schema 确定顺序的 type/name/tbl_name/sql（保留 NULL、自动索引和所有对象），同时核 schema 格式、对象 rootpage 布局或限定匹配参考布局、附加/temp 对象与数据库列表。参考签名由已审 SQL 初始化独立生成，禁止从待验库自认证。完整按类型排序迁移行须等于注册基准、包含 SCHEMA_VERSION=1、applied_at 精确有效 UTC；没有外部可信登记就回原路。不缓存逐次检查结果。结构、额外索引/触发器、版本、连接身份或布局偏离时释放仅本次探测持有的快照，在原锁、原连接走原初始化语句，保持真正修复和异常；探测本身的 I/O 错误不得吞掉成成功。

先测试语义，再比较两种候选。首选只省健康重复 DDL，仍逐次执行原 INSERT OR IGNORE 保留写锁、busy/readonly 与迁移检查点。完全省 INSERT 为独立实验上界，只有同连接同次得到可证明的写冲突、事务、异常等价时才有资格。遇未协作并发 DDL/迁移、路径更换或回滚导致读检查与写间出现空窗，绝不以 schema_version、inode 或一次观察“没有竞争”证明保护。即使保留 INSERT，省掉 DDL 也可能错过中途 DROP 的修复；若无内核/既有协议可证的独占写者域且反例不能排除，不作通用优化。私有强制单写者或新协议成果须单独标记。

RED/对照：同一物理健康库在无写者时交错原/候选测稳定无变更；有变更时使用同冻结起点的独立完整库族，AB/BA 交换先后。注册真实作业、owner 和租约，控制正常与活动事务、空库/旧表/坏列/同名 view、额外索引/缺索引、丢迁移/多行/改时间、BEFORE INSERT 触发器记审计与 RAISE、中途提交/回滚。实际未协作独立进程持 BEGIN IMMEDIATE 到超时或途中释放，覆盖只读/容量不足、换 inode/根目录、更换前旧库本应补迁移或拒绝而新库健康的历史反例。在 guard 内不同 SQL 边界同步写者改 schema/迁移；记录首错误类型、sqlite_errorcode、忙等期限与顺序、两边旧/新文件真实副作用、事务状态和后续 fresh owner 结果。任何错放、错拒、错误优先级、锁等待或持久行为差异均淘汰该域。

性能与后继：同代真实 owner WAIT 调用链、本地无外呼、同种子回包与 SQLite 模式，关闭探针的隔离对照两对均净省 > max(1ms/真实步, 本轮成对扰动)，计入完整 schema 查询/迁移行读取及退回成本。通过语义与收益双门才允许新实验签代、签名/平台闭包和同代11项负控、A/B/B/A 原生顺序。严格核逐步 owner/令牌、真实撤销/取消/撤租/到期等号、新读、首8物理步、原 STOP、停后零步、零普通动作、5/10/120秒与真实速率。两独立冷读保留原件；没有充分并发证明或测不出收益就结束该候选，不启用生产或正式样本。

## 输入 SHA256

- `59cd8a241be1c8060eeaf4acbdbd0967f1097f1b7ce2312d56a1d37aac9f8468` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/expire-b.forward.json
- `9cc01074eae4a0db8cd7b9ddd08663a5699890378b3a0a916d0aaa1f9d16318a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/job-db-swap-a.forward.json
- `d69f0d41838362a623b6e402f5f280bf5dca94a5fb4b09233bd9d3dc09fc4e95` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/old-generation-b.forward.json
- `e1a44ffc5ca13c06bc024446a7706bebdc4df4b949effb57877de48ec90c2a9d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/owner-loss.forward.json
- `87a8493ec7cacf760b5276ee9762b200d75f9422b670239e410ec33f929904f3` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/registry-swap-b.forward.json
- `6a949516d34ee2bd99baf41d529886e29b44e6a5992e1899232f856d2cd548df` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/residual-pair.forward.json
- `bf0b3fed08c4f3fc4c95d1875a9cdffce268417adc4c9a8efa45ceabb32f6e12` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/revoke-after-b.forward.json
- `c8312aee7a520d4513dc10696057ab3eeebec04dfb21b13134eb88cb595d34c9` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/revoke-before-a.forward.json
- `bd3b6709677bad0d214f783a8159b153baeb89a51ae3f7e5ac99fc571e657059` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/rotate-b.forward.json
- `98500ec34009d56fe61ef9d39c04ff07d6b77b62742976015f398f5f6cddc6b8` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/wrong-arm-b.forward.json
- `7348e8cd44c921bffddb5f5b8f884e89bd801f6cc44258d8205e95e1d9e37bfd` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/wrong-signature-a.forward.json
- `59cd8a241be1c8060eeaf4acbdbd0967f1097f1b7ce2312d56a1d37aac9f8468` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/expire-b.reverse.json
- `9cc01074eae4a0db8cd7b9ddd08663a5699890378b3a0a916d0aaa1f9d16318a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/job-db-swap-a.reverse.json
- `d69f0d41838362a623b6e402f5f280bf5dca94a5fb4b09233bd9d3dc09fc4e95` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/old-generation-b.reverse.json
- `e1a44ffc5ca13c06bc024446a7706bebdc4df4b949effb57877de48ec90c2a9d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/owner-loss.reverse.json
- `87a8493ec7cacf760b5276ee9762b200d75f9422b670239e410ec33f929904f3` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/registry-swap-b.reverse.json
- `6a949516d34ee2bd99baf41d529886e29b44e6a5992e1899232f856d2cd548df` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/residual-pair.reverse.json
- `bf0b3fed08c4f3fc4c95d1875a9cdffce268417adc4c9a8efa45ceabb32f6e12` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/revoke-after-b.reverse.json
- `c8312aee7a520d4513dc10696057ab3eeebec04dfb21b13134eb88cb595d34c9` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/revoke-before-a.reverse.json
- `bd3b6709677bad0d214f783a8159b153baeb89a51ae3f7e5ac99fc571e657059` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/rotate-b.reverse.json
- `98500ec34009d56fe61ef9d39c04ff07d6b77b62742976015f398f5f6cddc6b8` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/wrong-arm-b.reverse.json
- `7348e8cd44c921bffddb5f5b8f884e89bd801f6cc44258d8205e95e1d9e37bfd` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/wrong-signature-a.reverse.json
- `501e8f58a8d870a63a1581f637783b602376518983f1e3766b507f4dee607e45` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/clock-control.json
- `0188a294ebcf95169991e93407a1acdbe7f5386dd4a1fb7fb6b0ac0edfcdb4b3` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial8/tools/residual_probe.py
- `03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial8/source/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
- `ba07a0839091d78d0aa7659b77f54c6a8dfab203c375a35203b85116d4aaee93` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial8/public/release.envelope
- `f202b378bbd5de015af1af6f501840ee1be9496444f44b53b08f373666b41aa3` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-serial7-wait-residual-attribution-20261205/plan.json
- `6b6ca1dffe169c6e7120b9cae2ceaacbca5a5b94fbf5496f970aec440867e9cd` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-release-migration-binding-20261205/plan.json
- `2d3419909ae43e929deef99461a654b50d720d70f967151ba3901df29369032f` /tmp/bigsmall-b0-wait-job-read.bGDfIs/verified-control.json
- `da8668a83e8f41324516a3d4c90b02eb4fa66ae60ccff3b1d54410cc39a45732` /tmp/bigsmall-b0-wait-job-read.bGDfIs/verified-candidate.json
- `72f7fea0a478ba67bc66b7ea194d42b8ae9a3dfa73dafaa7ff0e21647b6cfd89` /tmp/bigsmall-b0-owner-release.uDl8mT/schema-final/AB/stdout
- `40b75bf655acb4a051f411c37beb6d356c1b78e2d9d07692245386ec72c2f69c` /tmp/bigsmall-b0-owner-release.uDl8mT/schema-final/BA/stdout
