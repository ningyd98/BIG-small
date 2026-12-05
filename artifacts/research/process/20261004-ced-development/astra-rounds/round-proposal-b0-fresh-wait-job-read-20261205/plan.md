# B0 作业库逐次新读的窄修复

基线 `35f5ecad7bdb369b4a39c4db9522e6adee00e024`。

## 现场与选择

A1/B1/B2/A2 的前8积分原生状态与操作序一致，整体20.34–21.43s、WAIT速率0.192–0.2013。B1/B2 source 7.195/7.155s，job/lease SQL 7.020/6.974s；两者每步差约0.18ms，小于探针扰动0.85–0.87ms与未分类3.14–3.16ms，不能排列首因。10181次正向 bootstrap 行读取均为精确缓存命中，完整 strict replay 为零。作业库 connect 21229/21250次。即使这两桶总量全消除仍需7.309/7.246ms每步，超过4.167ms。只选一个可单独检验的重复开库点。

## 最小切面

read_visual_worker_lease 在 publication_guard 内先取 observed UTC，再顺序取 get_job、list_leases、list_attempts。get_job 自行 _initialize 后 _fetch_one 再 _initialize，最后另开连接 SELECT；后两读各自初始化并新开 SELECT。首选仅在 SQLite 的此 owner 读路径试去掉第一次重复初始化，调用现有 _fetch_one 及同一 _job_from_row、KeyError 语义；可提取私有 job-by-id 读取并保持公开 get_job、其它调用、InMemory 和事务中分支原样。保留最靠近 SELECT 的完整生产初始化（DDL 与 INSERT OR IGNORE 迁移行全部执行）、独立新连接、新 SELECT、原后续两个 getter/时点/锁和严格 owner 比较。无需增加一次跨表事务或未证明的发布 generation；不复用连接、行或 observed 时间跨调用。先量该单点实际省一次初始化/每 join，别按所有连接计收益。

## 等价与真实 RED

两份独立的正常生产工厂 SQLite 创建 job/run/lease/active attempt，用同一显式 now，对照原读与候选，逐字段/摘要/异常/DB副作用。独立连接在 job SELECT 后原地提交撤租约、结束 attempt 或换文件，后两次新读仍须看见并拒绝；受 publication_guard 协调的 writer 等锁，释放后首次读须拒绝。取消/角色核验前后撤销、任务/租约到期等号、错 worker/claim、重复活 lease/open attempt、坏列/视图、突发锁错误与事务回滚逐例核验；不能将一次原 join 不会重读的 job-only 变化虚报成同次可见。对未协调更改记录每个原 SELECT 的可见边界。覆盖已持 transaction、并发 writer、两仓库实例与原类型限制。

## 迁移与替换硬界

前轮私有 release 策略只在同库事务验证原生产初始化的全排序 (version,applied_at) 及 SCHEMA_VERSION，并已证明删除版本行而 DDL 不变、未协调提交与ABA是不同边界。当前候选继续原生产自动初始化语义，绝不拿只读拒绝冒充原自动补行。对健康/删行/额外版本/同版本改 UTC/缺索引/错列/同名 view/空库分别保存独立前后 schema、完整迁移行、所有实际查询值与异常，同原路径严格对比。专门用屏障在删去的第一次初始化及第二初始化边界替换 DB、锁叶、父路径或 raw DDL，检查原路径可能先失败或产生修复副作用。若原拒绝被绕开、替换文件被不同修复、未协调 ABA 无法限定、锁/提交语义不同或需要新增信任条件，禁止推广；不以同 inode 或终点哈希充当证明。

## 收益与后继

软件先 RED 固定实际调用次数，GREEN 要求每次普通 SQLite owner join 恰少一个重复初始化，job/lease/attempt 三个 SELECT 仍各自打开且顺序不变，所有旧 worker/发布/迁移测试正常。两独立进程无探针AB/BA，记录每步/每join时间、connect/SQL次数的单独观测、尾时延、所有控制结果，两次只读冷核及篡改拒绝。此前私有19ms结果不充当产品收益。只有语义合格且两对改善均超各自计时扰动时，另执行已登记同配方、同冻结回复、断网软件 EGL 的有限原生对照：同源硬守卫、120s、完整物理计数、首8步、全部 WAIT、源前后校验、静止安全终态。无票/无权限/无改善均保留证据。仍须另过真实1:1及5s/10s门，零正式/云/硬件。

## 替代诊断

若上述切面因历史替换、迁移或冷热差异不能安全隔离，停止生产候选。仅将相同档案的 source 验证成本分解成不相加的路径/祖先与 symlink 检查、resolve/stat、fresh open/read/hash、角色组合/重复调用；对全部现行成员逐次真实核验、错同长内容与父目录置换拒绝进行低扰动对照。不切换到旧memfd或跳检。新根因另立轮。

## 输入 SHA256

- `9f4ea58e1541c2a810e2b035e4cf16095a9f73eec1ff35c4b7b804e86a45c3b7`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/preflight.json`
- `47b5fe6708c1c87070391c870c7f3dd8a0dc9bc7bc03278fafa51f7b1229277f`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/cold-forward.json`
- `47b5fe6708c1c87070391c870c7f3dd8a0dc9bc7bc03278fafa51f7b1229277f`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/cold-reverse.json`
- `3efdae1d9e9b46efb57529cea2bbc384bbe89c61be87dab773b325c8d4d8c9cd`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/native_with_probe.py`
- `f96fd104582538eee55cca9c5b382f596f35ca1679c5e10f98c20a132b1c89d6`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/wait_probe.py`
- `b2e69197f0e37ef46104993763bc94ad2cbdcb02076c7d2fc9ea85847b2fc466`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/read_attribution.py`
- `6782506166c7582ed7bec6bf388c78c21100ef6a91951cac68d85f004a3497f0`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/run-lane.sh`
- `129d3ddff3a4d35d1f089e128baf83af8e8754aaec7ea597aa1444eaeac97c76`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/A1/timing.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/A1/exit`
- `0ee6ff6078d39aff972c9f118bdec9ac620a282be04068bce04439a2158d82dd`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/B1/timing.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/B1/exit`
- `6524a92986e3cd9b1863fe2d5eac40a3741267cc0b3ce24012e0d92354b45a78`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/B1/wait-observation.json`
- `0871d69a9d686c82202041e8f0f7d2864d72d7a09083c330106f23b8ee69ee7b`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/B2/timing.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/B2/exit`
- `51b44bcc6fc010f16fa79a840209f10b3190a5a78c22bf45824759ad5e06b7df`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/B2/wait-observation.json`
- `e7b108864f3045e2bc05572458a1841035483b979c2065764acd37cf6d639cb0`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/A2/timing.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/A2/exit`
- `03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py`
- `c2e460cee4c25d672b010348f4c8557d941f70d1770419ab84674728f678cedb`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/simulation_runtime/repository.py`
- `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/worker_owner.py`
- `f0157cd2b17835726677a5b4209a941267cc5748357bfdb7d6ee0b6f05590029`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `e766114f4242528575f83c4c23effeb377b3869ca258cd6b18cf7b613de77320`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/pilot_worker.py`
- `a311743beb405c8bf3ff406e48084ebc1754b388c6c7639ff00517753d36116b`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/execution.py`
- `3204ba036610ed3831a4b56493f6a4566346a7b9342cc366d38f24753f225526`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `e6e27a825893af569e4dccb533c59c334a399731e0abfc84967fc04772bee1b5`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-owner-release-snapshot-20261205/plan.json`
- `9dae12f99735860cee4cfb358760ceaa571553ac3d6727af520099c408a7c2b3`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-owner-release-snapshot-20261205/verification.public.json`
- `6328951971ff93b3e35c2af5b8963a1407a01420a1872484874130e7fce0fa66`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-owner-release-snapshot-20261205/step-report.md`
- `6b6ca1dffe169c6e7120b9cae2ceaacbca5a5b94fbf5496f970aec440867e9cd`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-release-migration-binding-20261205/plan.json`
- `c5a661c8424d5180a3d18cca0e316888590b5702bb67a4105075ffb295fc3dcd`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-release-migration-binding-20261205/verification.public.json`
- `5299165dff53084615d6b9ef6f299f3ccf9b5999ca68ec0ffbf593cf8385a0d1`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-release-migration-binding-20261205/step-report.md`
- `f6d0ff954ae2f69c3e6a8772541ca335b50e6d5382daeaca78f22be2f0478a96`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-lease-read-cost-20261202/visibility.public.json`
- `0feb48a1da7328a2d2b801682b5b75a0b695cb7536d2440a727d11b0914cfc35`  `/tmp/bigsmall-b0-owner-release.uDl8mT/migration-final/program.json`
- `c4b0904445d8b069039edd659d1ddeb79726ecdd22a343b186123ce7de319ad1`  `/tmp/bigsmall-b0-owner-release.uDl8mT/migration-final/AB/stdout`
- `c4cd4efa91d393e273e87ce5693adf9f71354b62b5d3aa2f7d34016626bef75b`  `/tmp/bigsmall-b0-owner-release.uDl8mT/migration-final/BA/stdout`
- `2ed1292284cb071193cfbafe4ce73fbf70ad7cf9e03b68826a5642a0ab2f503b`  `/tmp/bigsmall-b0-owner-release.uDl8mT/cold-a.json`
