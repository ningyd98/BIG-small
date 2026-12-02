# B0 当前租约读取的实际成本

GPT-6.2 Astra · 807b2650d6e9053fbddbda0d104957d650a7afe3 · 仅计划

## 证据与可证伪判断

等深等宽的426文件源树，每次 active 读取并散列53项。两进程未包装 active 中位18.944/22.673ms；带包装 inventory 约12.64ms，53次读和散列各约0.87/0.77ms。818次 is_symlink、764次 lstat、926次 stat、54次 resolve 含嵌套，禁止累加。包装令整次 active 约增加3ms。父轮只允许复用纯不可变名称/Path构造，每次仍要检查实际目录与链接。其收益上限只能是未单独测出的纯构造自耗时，明显不能按全 inventory 或重复系统调用数预支；现有数据不能证明可省一个dt。先测真租约。两次 join 的带包装合计约6.72/6.77ms，owned_wait 为四次 join，行转换约0.17ms。这个包络包括不可移除的锁和查询，实际可省部分须独立证实。984568是旧原生边界，不外推新软件毫秒。

## 源审计与停点

read_visual_worker_lease 在跨进程 publication_guard 内先取 observed，再依次取 job、全部 lease、全部 attempt；身份、唯一性、取消、运行状态、起止时间、两项到期时间、摘要及异常顺序均是契约。get_job 与 _fetch_one 均调用 _initialize，两个列表各调用一次；_initialize 含 DDL、executescript 和迁移，_connect 设置 WAL/foreign_keys 并在 finally 关闭。先逐项审查 _job_writer、_writer_binding、活跃事务、heartbeat/release/cancel/expire/finish/reclaim、publication 确认与恢复路径；标清每种写方是否取相同 flock、真实提交点，兼容独立仓储、其他进程和直接 SQL 提交。检查初始化后段迁移/写副作用能否在一次 join 内合并，路径被替换时新连接可见性、同一 writer transaction 内读自己的写和 rollback。任何无法证明的现行语义均停止候选。

## 离线测量与阳阴对照

等深同宽独立导出807b2650，核验426项、模块来源、角色原始53项；待 broad/codec 等独占计时结束。至少两个独立新进程/不同真实临时 SQLite，正常建立 job、lease、attempt 与大 bootstrap。先用未包装 complete active/owned_wait 12次，再用仅计数或分段 trace 分离 flock等待、_initialize DDL/迁移、sqlite connect/PRAGMA/close、三个 SELECT 和行转换；独占与包含分列，验证 trace 无更改 SQL 结果。正控对单一连接设置或初始化注入已知固定延迟，仅用于检验计数和计时归属；阴控等层空包装/透传及同源未改导出 AB/BA，记录CPU/wall/顺序/行数/连接数和噪声。先证明可能省至少4.167ms且成本来自可合并的工作，否则停在诊断。

## 候选与软件 RED/GREEN

只在隔离树设计单次真实 join 内的窄仓储读取接口，共用原 SQL/行转换，至多一次必要初始化、一个读取连接；三个独立完成并释放游标的 SELECT 按原序、原条件和异常短路执行。维持原时钟观察点、concrete class 限定、外部 publication_guard、已有 writer binding、autocommit 可见性和连接 finally；不可设置线程伪写事务、长期只读事务或池、跨 join 复用观察结果。若要将初始化与 SELECT 共用连接，先证明迁移故障/回滚等价，否则采用独立初始化连接。先 RED 指向多余连接/DDL，其他契约项在基线必须通过；两独立仓储/进程可控 barrier 分别在 join 前、查询间、退出后执行正常取消/释放/心跳续期/到期/终态/新 attempt，验证合法 writer 阻塞点、后续 join 的即时否决、未提交不可见与撤销。另用独立 autocommit 连接在语句间提交验证原实际可见边界，模拟数据库替换和缺表/旧 schema、重复租约/attempt、畸形/丢失行、外部锁与异常关闭。相同冻结 now 比较全部返回字段和摘要/异常，包括旧 lease 已过期和新租约换主。运行现有 worker owner、SQLite 仓储、发布/恢复/并发与 pilot 软件回归，保持原53完整读/hash、active 2/WAIT 4 join、硬安全与期限计数。

## 收益门和后续

两进程基线/候选 AB/BA 各12次未包装完整 active 均快≥4.167ms，负对照噪声<0.417ms，owned_wait 倒退≤4.167ms；列绝对耗时、CPU、原始记录和剩余预算。任一回归、异常根因或不明并发语义即停并保存。仅收益及契约全过且独占窗口释放，回到父计划从984569开始严格排重、登记一次独立无云零动作8步，仅验证真实守卫/记录器各分量与33.333ms原预算；保留5/10/120秒和1:1、租约/CAS/角色源、真实新鲜度，不开付费动作或正式分母。保留旧失败、所有负例和独立读回，提交阶段报告。

## 冻结输入 SHA256

- de082342806348fdfc1dc66ec3fbb621b832079b9d93d5b7ef343b308aebff7b  cache/research/proposal-all-tests-sol62-20261130/b0-live-guard-attribution-01/run-a/result.json
- f7bbb21a355f142b4859697f543d0ed0a31950b6efa71aec9f5b48915b6df37e  cache/research/proposal-all-tests-sol62-20261130/b0-live-guard-attribution-01/run-b/result.json
- d018322a01406020a078303b2aac1396f0c2ef271e5ab298246672e99e67bdd0  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-guard-post-projection-20261202/plan.md
- cb0f8577728b8185382df9bd6456f7333dbaf0f7d50b5077527692a82f6b7793  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-guard-post-projection-20261202/attribute_guard.py
- b90ca9b76b2ddcac1384a87fc4edb99314d3bc2eaec2f1ce9f76170fc100c1e8  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-guard-post-projection-20261202/plan.json
- 30386db6e5378cca81311923cf44842947ee17c51664b44307e070fb2ed05b98  cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/native-timing.json
- de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b  src/cloud_edge_robot_arm/vision/worker_owner.py
- 77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80  src/cloud_edge_robot_arm/vision/worker_runtime.py
- 81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2  src/cloud_edge_robot_arm/research/pilot_worker.py
- 6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2  src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
- c2e460cee4c25d672b010348f4c8557d941f70d1770419ab84674728f678cedb  src/cloud_edge_robot_arm/simulation_runtime/repository.py
- 2c3d8a142239ef4799c60696f179201fcc70bbff3c46f3fcd92434e4248b3685  tests/test_visual_worker_owner.py
- db0e075d9d88e7d75acfe0c007fa15cf07a9beb1916d26ffa06077cdcb2f011d  tests/test_rgbd_publication_failure.py
