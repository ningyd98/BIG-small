# B0 新连接所有权与可撤销发布快照

## 差异与目标

证据 b25cf38a5bcb00a058020d8ccda1265aaea0cc63，产品416286920ece20bc7029e36eee42f25cef345a18。真实674件私有装配隔绝外部writer，但54×18实际145–147ms；八步预算33.333ms。旧可见性实验已反证一个连接横跨三个读取仍能观察中途路径替换的假设；历史DDL对照也证明初始化是有效行为。此轮首次联合测试新鲜单事务、受锁写者、已初始化限定域、前后身份与可撤销发布；不重复证明封印导入。

## 材料与权限

用两个各自0700新根、私有SQLite和原软件夹具。由真实 SQLiteSimulationJobRepository.create_job、正常领取/进入RUNNING、start_attempt 创建同一 job/run/lease/worker 当前记录；不得写生产库。以既有674装配和54项清单做独立原 pin/同代角色 verify_role_probe_evidence 冷读，一次性安装结果、实际root/mount、role bundle和source digest进入夹具注册。若使用原存量仅冷读收据须标清，本轮实际测试须建立并核对当前release实例。角色报告不是独立签名。专用发布代与撤销行由测试夹具创建，清楚标注非生产授权。无网络/模型/EGL/物理/正式样本。

## 候选读边界

专用私有 probe_owner.py。在当前 publication_guard 内固定根、db、lock、已存在 WAL/SHM 与发布树的规范路径、file type、dev/ino/mount；数据库使用受控目录和协作写者，预先建立稳定WAL族（真实保持打开的夹具连接只用于保持sidecar，不用于读观察）。对每次 observation 新开 SQLite mode=ro、不用 immutable，query_only、显式BEGIN，首SELECT取得同库快照；读取受管schema实际对象/迁移版本、job、所有本job候选lease及attempt、当前发布代与撤销，拒绝重复、缺失、错归属。结束前后比对 pinned fd 与路径、guard文件、可信根、sidecars与代；核同一个UTC now，观察以快照建立为线性化点，并独立检查返回时仍未超期限。commit/close 后再退出guard；跨请求绝不缓存连接。所有计时包含实际验证开销。

## 原判断复用

原 read_visual_worker_lease 硬约束 concrete repository，直接调用 class getters；_connect 采用 _writer_binding 的活动事务属于写能力。禁止伪造 repository subclass 或私设线程事务。优先复用只读的既有行解码/时间/摘要助手；若无独立纯owner join函数，私有候选据冻结原逻辑计算，并以生产调用作为独立 oracle。稳定窗内双方传相同 now，逐字段比对完整 WorkerLeaseObservation 包括三行摘要、实际时钟、有效期最小值，并核拒因/形态。候选额外的撤销或文件身份拒绝应标注为附加条件，不能声称生产本来拒绝。

## 并发及失效边界

独立进程和实际屏障记录读点及 writer commit。合法 writer 经同一真实 publication_guard 发起取消、释放、结束attempt和发布撤销/代际切换：证明锁内实际等待、读者退出后提交、下一次读即拒。覆盖等于到期/前后1µs、错误 owner、缺/多活记录、错代。另在隔离副本仅为否证测试未协调 sqlite 提交与 db/父目录/锁或sidecar 替换，特别是首次 SELECT 后换入真实已释放副本、返还前换回的ABA。可见身份变化必须拒绝；同inode内容改写、短暂 ABA 或快照后未协调提交可能逃过前后核对，记明实际差异，不能把端点相等当全过程无漂移。若无法通过权限/闭包排除未协调写者，则此结果只成立于协作夹具。调查生产所有写入口和旁路，未证的路径单列。

## DDL与负控

_initialize 可执行 CREATE/迁移，原 _connect 会设 WAL，read-only 候选仅在已有生产初始化且规范schema完全相同的夹具计时。空库、删表/索引、错列、同名视图/触发器、未迁移、锁争用、额外DDL与路径替换：基线与候选在等价独立副本运行，记录真实返回/拒绝及前后 sqlite_schema 和文件变化，基线修复过的副本不能回用。候选拒而基线修复属于域外反证；候选不可静默接纳异常。夹具撤销表是显式唯一增量，不能作为发布者身份的外部信任根。

## 运行与判定

两次独立冷启动，各固定同CPU、无竞争；AB与BA反序，3预热后每臂12批×18 observations，真实新连接、真实03类join及每次发布/身份/时限检查。报告冷启动、每调用与每批中位、p95、最大、真实SQL/连接次数、失败及超时；另有非计时插桩验证。分别报原owner路径和带新检查的候选总时长，若需量估撤销开销则另标其边际成本。禁止把发布下界直接从完整WAIT相减：events.sqlite取消、claim/budget、54项原重验及物理成本仍独立存在。若判据不一致、侧文件或权限无法固定，给具体否证；性能无收益也完整报告。每进程≤120s、≤512MiB新临时分配、无外部DB变更；先做历史原件与当前源SHA复核，随后原始结果及双冷读留私有。无正式B0通过或生产替换权限。

## 输入 SHA256

- 3029218a3e2c4d9724937a3d10803b73dde25c6d95f6e3cbb89f96798ba42a6f  cache/research/proposal-all-tests-sol62-20261130/b0-private-release-current-20261205/cold-a.json
- 3029218a3e2c4d9724937a3d10803b73dde25c6d95f6e3cbb89f96798ba42a6f  cache/research/proposal-all-tests-sol62-20261130/b0-private-release-current-20261205/cold-b.json
- 5e426c1d5fefec9e4b04ffc871256a577c1aece6e0405e6fb10f0104b834fe0a  cache/research/proposal-all-tests-sol62-20261130/b0-private-release-current-20261205/current-inventory-difference.json
- 49e2561bbf51b81f565336882b0a4ee184a6c14e74607ee050900e5cbd1b65f9  cache/research/proposal-all-tests-sol62-20261130/b0-private-release-current-20261205/readback54-final/AB/host.json
- a701d9ae57afacb4ac0991b38cbea7b548c1b7f3d61dad16bb3223a2b35dc470  cache/research/proposal-all-tests-sol62-20261130/b0-private-release-current-20261205/readback54-final/BA/host.json
- 3d3acef14cd4516abc6eb011b669c92cb159c4b4e1f1a31cbbcc0ed9f4957705  cache/research/proposal-all-tests-sol62-20261130/b0-current-41628692-sol-role-20261205/role-evidence/cold-a.json
- 3d3acef14cd4516abc6eb011b669c92cb159c4b4e1f1a31cbbcc0ed9f4957705  cache/research/proposal-all-tests-sol62-20261130/b0-current-41628692-sol-role-20261205/role-evidence/cold-b.json
- 0546688b66b3753c37e2cc03b20d96e501a6dce38421ed19a3c496c006e44aa5  cache/research/proposal-all-tests-sol62-20261130/b0-current-41628692-sol-role-20261205/role-evidence/nominal/probe/role-probe-report.json
- 76104909f24c8903830c399390fefcc2f7f1305a11f8c1f1d5444ace4da7268c  cache/research/proposal-all-tests-sol62-20261130/b0-lease-visibility-01/result.json
- 029ae1af6dbb900ad94baec96aee01755dcd46158d60fbbd1dfea74986cc3ace  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-lease-read-cost-20261202/check_lease_visibility.py
- 7a24b4bf6048185464bece31e0ce5cdac4d0094789adb4de3e1e597ba09a5d8b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-lease-connection-replacement-20261202/schema-control.public.json
- 0f91044b48c013b88a395ef793b24a574d15960d419a3192b2d58da8d8e66f26  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-lease-connection-replacement-20261202/check_schema_ddl_visibility.py
- c1b2095e6a34fe264f65bd28bd33a25610e4e67b848fd2a1b1ab61d11814d281  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-guards-accounting-20261205/verification.public.json
- de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/worker_owner.py
- c5a2555670d6ce41348be50f62fcacfaa84ab41c3978236b1548a5d4aa6c5f87  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/worker_runtime.py
- 03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
