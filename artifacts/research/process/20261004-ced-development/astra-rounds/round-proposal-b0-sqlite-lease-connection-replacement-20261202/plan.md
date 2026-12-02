# B0 租约换库可见性与初始化成本

GPT-6.2 Astra · 1f30e14ea4f6347fcac56b8e34c10ff02e10b1d9

## 已经证伪的连接复用方案

真实 writer 制备的已撤租数据库在 job SELECT 之后替换原 inode。production 同次核验拒绝 unique live job lease required，三 SELECT 共用一个 autocommit 连接的负对照仍接收原 observation，重新打开才拒绝。原地 autocommit 提交双方当次可见，另一个正式仓储的取消等待 publication_guard 并于下次读拒绝。永久排除此单连接候选，保留所有原 reopen 点、顺序、外层 flock、observed 时间、真正的三表内容读取及所有拒绝。

## 收益证据

前次软件 active 的两次 join 共14次打开关闭、8次初始化和6次 SELECT；104条 CREATE 仅是次数。跟踪的初始化共8.425/8.501ms，扣除每个 join 的首次初始化为6.279/6.325ms，含打开/PRAGMA/DDL/关闭等。无包装整次为34.046/28.718ms。保留每次 reopen 后，能省的纯 DDL 成本尚未分出，不能把整个6ms列作收益。984568旧原生计时仅提供物理端基线。

## 先做可推翻的 schema 快路判断

只允许隔离的软件对照。逐条列出当前 _initialize 的 CREATE/executescript 与 INSERT OR IGNORE、各 autocommit 边界、writer 已绑定事务时提前返回、journal_mode/foreign_keys、publication_guard 和 close。用同一 SQLite 构建和同样的独立打开，分测原 CREATE 群、migration INSERT、打开/PRAGMA/close、完整目录核查成本，空包装/固定延迟和相反顺序各12次。总可能净省低于4.167ms即放弃。若仍有机会，试验性证明限定为完全相同且受保护的当前 schema。每次在本次新打开的真实连接重新核查 main.sqlite_schema 全部对象的 type/name/tbl_name/sql、精确迁移表和版本行、PRAGMA/表与索引约束等，基准由固定代码新建库生成；禁止只看 schema_version/user_version、历史缓存或 inode。任何未知、旧版、新版、同名异型、缺表/索引、触发器、临时命名遮蔽或无法读明的状态须走原始初始化或传播原始失败。保留原 migration INSERT 的触发器、写锁、权限与错误语义，除非逐项证明等价。受控 raw DDL 可以绕过 flock 在目录核验与原本 CREATE 之间 DROP/rename；只先查 schema 或开长事务会改变可见性、阻塞或 SQL 失败。没有证明涵盖这种写方的等价机制即关闭 schema 快路，本轮不授权产品实现或新增强制写锁。

## 真实软件反证及验收

等深两个独立源树和独立真实 SQLite 进程，使用原 check_lease_visibility 及可控 barrier；相同 frozen now 下对比完整 observation/摘要、拒绝类别/次序、数据库前后逻辑内容（含 trigger 副作用）、每个 writer 的阻塞/提交/回滚和后续读。增加同 inode 直接 DDL 在探测前/后与 SELECT 间、旧库与空库/未来库、版本行存在但表体错误、同名视图/索引、BEFORE INSERT trigger 在冲突时触发、缺 migration 行、文件替换为已撤租/缺 schema、raw 写锁争用、真实 writer transaction 内读未提交和回滚。保留基线行为即使是异常。任何不等价立即保留双方原件、停止候选。对有效候选保持53项实际读取和 hash、每 active 两次 join/WAIT四次、到期/取消/换主和 publication 边界全部通过。完整无探针 active AB/BA 两进程都须净省≥4.167ms，底噪<0.417ms，owned_wait 退化≤4.167ms，任何新故障单独立轮。

## 更低风险的下一项归因

若快路无法证明，直接在原 attribute_guard 的相同软件夹具分别测纯 Path 构造、祖先迭代、真实 lstat/stat/read/hash、持有守卫前后与 recorder 调用的独占时间。先取未包装 active/owned_wait 总时，再单项透传、空包装和已知延迟正控，避免嵌套累计。只评估同一调用内不可变字符串拆分或对象构造；仍逐文件检查每级当前链接/目录、从实际路径完整读53项并散列，加入中途替换/同长同mtime内容的反证。若收益不足，报告剩余分量供下一轮选择；无需先实施 schema 优化。

## 实施前置与真实边界

UTC 60分钟节点及冲突任务完全退出后才能计时；先核对 pins、导入源、等深与独占，使用新前缀保留原 stdout/exit/JSON。此轮产物只有计划。只有软件安全与净收益均通过、额外物理问题已明确，才依父计划从984569起重新比对登记唯一物理独立新场景，一批8步无云无动作；原33.333ms批预算、5/10/120秒与1:1、角色源和安全边界照原。记录物理原始账本及独立读回，实际超门停止，无正式B0分母或付费动作准入。

## 输入 SHA256

- 76104909f24c8903830c399390fefcc2f7f1305a11f8c1f1d5444ace4da7268c  cache/research/proposal-all-tests-sol62-20261130/b0-lease-visibility-01/result.json
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/b0-lease-visibility-01.stdout
- 9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-lease-visibility-01.exit
- 029ae1af6dbb900ad94baec96aee01755dcd46158d60fbbd1dfea74986cc3ace  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-lease-read-cost-20261202/check_lease_visibility.py
- d0977bcfb754a34b35f6c6d45cbe788c46add74cb53a46d3b6d210be5d5f676c  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-lease-read-cost-20261202/measure_sqlite_lease.py
- 6771948545a9b53d4e4f440e2d20456890af4d8ea55a8fe8353ee3dcedd60630  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-lease-read-cost-20261202/plan.json
- 69be7b1f0cd660b25291ee85c641c5f6d3761c6c7892e2265eea6269d29d897b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-lease-read-cost-20261202/plan.md
- 836fc0b99bea633998a7b0be5554523a918f302a27e043139058faa8c0d8ba00  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-lease-read-cost-20261202/software-readback.public.json
- f9d30fd0e2bf6271ea87a904abbf5a00d157bcf8b4d1674557f5a32dc8394610  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-lease-read-cost-20261202/step-report.md
- e642940a369b0381f692b1ce034661f0cc2dfdfc4dd3aa32c27fa56d1c534867  cache/research/proposal-all-tests-sol62-20261130/b0-current-lease-cost-01/run-a/result.json
- 76819386b42feb5b83ef3581c720e8c8e9e93cf5b8b5b83af63f151a83aefb4f  cache/research/proposal-all-tests-sol62-20261130/b0-current-lease-cost-01/run-b/result.json
- 6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2  src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
- de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b  src/cloud_edge_robot_arm/vision/worker_owner.py
- 81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2  src/cloud_edge_robot_arm/research/pilot_worker.py
- cb0f8577728b8185382df9bd6456f7333dbaf0f7d50b5077527692a82f6b7793  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-guard-post-projection-20261202/attribute_guard.py
- 30386db6e5378cca81311923cf44842947ee17c51664b44307e070fb2ed05b98  cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/native-timing.json
