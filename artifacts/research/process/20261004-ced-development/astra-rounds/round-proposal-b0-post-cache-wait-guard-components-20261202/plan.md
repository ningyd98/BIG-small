# B0 完整行复用后的 WAIT 剩余成本与准入

gpt-6.2-astra · 2026-12-02

## 当前源码与现场

基线提交 c35f61801f6bbed804771da2dd946dfb050b66ea 加已通过验证待提交的 SQLite 完整行候选。采用清单内实际源码字节，后续整合提交时对照这些 SHA。237项通过、8项参数分支跳过，两套冷暖软件比较及独立原生984568已完成。74个真实SQLite bootstrap SELECT路径调用、测量区0次 from_json/from_payload，八步493.703864 ms，仍是33.333333ms预算约14.81倍；无动作/云/故障。两次原生为不同摆放，属于同协议开发复测。现有分组不足以判定单一首要项。

## 先做零新增原生的分解

从native-timing.json按原monotonic线程栈重算18次 _validate_role_sources 的145.250538ms（该标签涵盖整个角色验证函数自身，不能径称全是读取文件）、10次 _VisualEpisode.check_active 的115.462335ms、18次 _read_lease 的60.365566ms、2次 assert_owned_plan_wait 自身53.905559ms、34次 _emit_operation_source 自身87.016ms（可能含内部记录回调）、批尾相机15.195802ms。74次严格 SQL 行读取部分11.560731ms。逐步8/8 other_guard最大，首/尾分别lease/recorder最大。区分函数波及的归属、边界、实际包含以及未计时：工作项分组值不能再与其包含的子项相加。仅去掉全部other_guard，旧测量仍有378.241529ms，不能据局部改良为付费开槽。

## 纯软件定向取证

首选现有984568原始 SQLite 不可变冷副本与新的正常软件 job/lease。前者只读，用已验证的同一行和真实负载测 legacy record.definition、definition.digest、record.revision、terminal_reason、verification_state、pending、对 to_payload/_load 的调用次数；新库走合法引导→采集→reserve_plan并记录负载形状，使用独立请求来源与当前完整源清单，不复活旧租约或更改真实帧日期。为 _VisualEpisode.check_active 的 backend episode比较、runtime.episode_id、policy.cancelled/owner.check_active、robot.get_state、runtime.check_active、runtime.verification_state 和时限检查分别透传计数；为 validates_wait_policy、assert_owned_plan_wait、SQL授权读取、_emit_operation_source 内真实监听回调与预备/回执值构造另计。能清楚归属者才量化；在旧关闭库上不能声称实际live成本。每组原/探针两独立进程交错各12次，记录大小、真实调用次数、嵌套排他时长、CPU/wall/底噪。测量和codec/G3串行，不加 native 重跑。只有两进程方向一致、目标分量差各≥1个dt且空壳底噪≤dt/10才进入对应性能候选。真实源码SHA和数据字节必须独立核对。

## 第一可实施候选：仅复用同一完整验证行的不可变子投影

已验证行命中仍查真实 SQL 并比较全部列及类型。以当次严格重演、索引核验成功的 legacy 行为依据保存少量规范化不可变子字段，如 episode_id、已验证定义摘要/定义素材、terminal_reason、验证预算的规范化小JSON；对外每次生成原语义的 detached 定义/预算，严禁缓存可变对象或租约/时效判断。优先在 exact-row 现有单条生命周期/专属读路径实现，非legacy、miss、重开、换行等走原路径。属性若可供普通 record 使用，保留任意原构造器、已有记录及被篡改返回对象的隔离性；命中不得把可变映射指向仓储缓存。若采用 runtime.episode_id 或复用预算的替代入口，只许每次真实读取仍建立原定义/当前状态证据，不能使用 self._episode_id 常量、上次check结果或移除原后置预算读；若尝试合并两次可并发变化的业务读，需先证明最后可见状态/租约/期限及CAS语义完全等价，未证明先不合并。不要预计算大历史/图像副本；先确认收益大于缓存成本再取最低限度投影。保持 SQLite strict replay、索引拒绝、每次 SQL 和外部API完整。

## 真实角色源、租约及并行边界

另对53份 pin_worker_source_inventory 分离源清单验证、路径/父级 symlink 检查、source bytes 读取/SHA 和 _validate_role_sources 其它工作。当前不允许TTL缓存、mtime/inode替代内容哈希、跳过每次角色或lease读取。只在纯软件候选中研究相同调用内重复只读解析；若考虑并行读取/预哈希，须证明在并发写入、文件替换/链接更换、source变化、lease撤销、预算耗尽、取消与墙钟到期时都不放行，以及返回时与原前后边界等效。后台结果、上一物理步先验、加大dt、缩小步数、删除监督原件、延长业务时限不满足此条件。只读摘要在后台算完也不能代表当前源或新授权；无等价证明则原路径保留。若主要成本确属固定53文件反复读取/每步SQL且本轮合法优化不足以实现预算，应另立有证明义务的来源连续性设计，不通过自动降级/临时豁免推进B0。

## RED/GREEN与推进

对已量化的重复大行投影建立精准 RED，要求真实 SELECT 次数与旧版本一致、相同缓存行重复访问不再完整解码大媒体、返回值/错误/digest等价。两连接热读、换行/同revision篡改、删除、rollback、过期/硬安全、发布后变更预算、采纳/local subtype、不同repo/关库重开、公共返回对象篡改后不污染后续对象；真实模拟/网络均关闭。保留每次源及lease核验次数和期限顺序。达成语义后先对全部8步流程预算列出已证下限/剩余，不将投影一项加速解释为整体达标；允许独立顺序开展其它已归因安全子项，新的产品根因另立Astra。若软件证明已消除可量耗时且需要原生确定下一主要层，在最新树、角色与源码复核后另选严格几何排重的新场景，自984569起，加入所有已用真实位置，单次新reset/120步settle/一次受保护8步、原full guards、零动作/HTTP，并发G3/codec窗口释放后运行。通过已有8步/32步正式开发实时准入门和5s本地/10s云回复/120s worker 独立约束后才有新付费B0机会；保留原一比一推进、动作安全和正式480/200/P6D阶段。任何不满足的真实测量原样收档，不能补跑同一场景。

## 交付边界

计划阶段仅写本轮双文件。先保全已验证SQLite候选现场，避免未提交改动丢失；开工前固定最终提交与此轮输入差异。分解、纯软件候选和原生准入分别记录原始证据、人数/步数/次数、失败与未测项，不修改旧 native 原件。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `c49e3e70c1db4388ef12284cdf7485f208f166db358627b37caa7020d1e0c0bb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-bootstrap-exact-row-replay-20261202/plan.json`
- `a9f46d26e93fb3cb708bd9f2373637c3cf819d86f2f7b9a671b63ecca03b4434`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-bootstrap-exact-row-replay-20261202/measure_bootstrap_reads.py`
- `958c11887ef31b0879c772aacbebae1215e9cc94a248c7f4765f1fd4f4b1afbf`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-bootstrap-exact-row-replay-20261202/reprofile_native_wait.py`
- `1c6ef775f9d733fc809489e536d3825cb15a5bdaa1479ad1dc5680e28c3d1ceb`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/registration.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/native.exit`
- `30386db6e5378cca81311923cf44842947ee17c51664b44307e070fb2ed05b98`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/native-timing.json`
- `da9a4644bf868c7fafeb0545bc08901db4b2caa3b6a4f7daa34d4fc87c3fefd3`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/worker-source.json`
- `de5d7e7a367bf420c5f2d74dc29c39b0af2a4715bd391803ba6834e84b8a6e35`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/case/raw_episode_v3/allocation-ledger.json`
- `d76d013ba399cff5e3bfcf0ad42581bfdcf330eff7e52768a90b034e63f01cf3`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/worker-runtime/pilot-run-511f6dc01a4d4e309c6bced1eda6fed7/events.sqlite`
- `da791bd725cfecc23520d80926e03acdc248e9c88ddf279548c7ebee1da2817c`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-native-01/worker-runtime/pilot-run-511f6dc01a4d4e309c6bced1eda6fed7/jobs.sqlite`
- `a4e374408f2a91e1e32a7d8cb64b3a039e5c2486f1c04938a9e4c7d399e99067`  `cache/research/proposal-all-tests-sol62-20261130/b0-native-wait-eight-step-profile-01/native-timing.json`
- `45745442981e88f11ad5a464e07877016dca0669b0a9abd8f706f76a6b7a5ef9`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-software-02/green.xml`
- `e76f43fa035e14f4fc036d468b071b2715eb1e2788161b41b9f0e72c7ddec2aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-software-02/red.xml`
- `13f152693246afd4533b0eceb83d7d3f1070341538a93ee191b66d1eca46e8a2`  `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e`  `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9`  `src/cloud_edge_robot_arm/vision/execution.py`
- `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b`  `src/cloud_edge_robot_arm/vision/worker_owner.py`
- `4eabd3bf9cdf15b3942c4a740781a95c22ea684f410853c853d0336952d7a303`  `src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `abe6f84ff6dcfacc3ae36168db178e5819e7deb76a234b2feba41bef2b455ed4`  `src/cloud_edge_robot_arm/research/clock.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `9433d3e646d6c55b9392f3272fb0075c17b0daae3042590834126959ec37111e`  `tests/test_sqlite_bootstrap_exact_row.py`
- `01099e0a6199fe2dca1fa15a5c0af5f63e1daaee3b9c992314ea80f5a789c428`  `tests/test_b0_active_snapshot.py`
- `e2c0e9db9aec5426997bd2c615f1838c7625452446e8400319cc266269987de7`  `tests/test_visual_worker_runtime.py`
- `39ecd26d0ce4d4c946137c52ad657e4f53bd21c317a89602b77a6b044c20676b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-eight-step-profile-20261202/wait_timing.py`
- `981ab8b555e54bc40f993f7be15f45e92262516ab7428f19672e6ff72dc0137e`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-benchmark-01/candidate-01/result.json`
- `dea1280b82f6c31556b760567776adbcadb521c1f16c52e73a29877b3762907b`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-benchmark-01/baseline-02/result.json`
- `f15327c12b5a54cd5eec61fc0b175aeb527065a52ad97728bfca04790c9f0285`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-benchmark-01/candidate-02/result.json`
- `29459b825866d3589b0d4a68285c17c2233e596f619f8b8f9ecc77271bd23c6e`  `cache/research/proposal-all-tests-sol62-20261130/b0-bootstrap-exact-row-benchmark-01/baseline-01/result.json`
