# Standard-03 R413 真实容量修订

GPT-6.2 Astra · 仅计划

1. 原03子进程自然1、outer自然0、运输完整，选中184项。原产品先独占创建actual-diagnostic，再检查 shutil.disk_usage(output).free >= 1073741824，随后才构建SimulatorConfig并初始化真实模拟。原R413_STAGE_DIR位于64MiB trial-out，实际触发 diagnostic needs at least 1 GiB free；无11件，reader严格拒绝。此节点尚未推进物理。源/fixture/产品门一律保持。04、25尚未启动。

2. 先以新私有诊断reader在两个独立进程冷读首试冻结wire与原184 selector/JUnit/phase/collected/双wait。逐一核181 pass、2个外部完整RGB-D根缺失的真实skip原因、1个唯一R413 call失败和具体异常、artifact-failure，保留原reader stderr。负控拒把缺件当通过、错误节点/理由、残缺阶段。本读回是已完成节点及失败证据，不授予原03完整资格。

3. 仅03候选将私有 /tmp 容量从1024增加至1152MiB，R413_STAGE_DIR指向新鲜0700 /tmp/r413，不在/trial-out分配原件；64MiB trial-out继续仅存常规证据。保留源根、只读selector、1800s、CPU、两锁、cgroup 4GiB/零swap、通用preflight三锁，原生模拟的步数与边界不变。worker核当次真实mountinfo、statvfs和原变量，同一 /tmp 挂载（不要重复计成独立可用容量）。保留原 /tmp scratch低余量守卫，基线容量核验仅03取1152MiB。新私有导出器从真实/tmp/r413按原11相对文件固定映射回逻辑r413/actual-diagnostic路径。拒绝未知件、链接、跨挂载逃逸及空件；新目录内字节不改、逐件SHA、原wire上限。 03直接用 artifact_records("standard-03", Path("/tmp")) 保持原逻辑名及严格内容校验；04/25继续原路径。worker在业务前后把这两个挂载的真实statvfs写入本次回执，两次独立冷读复核。

4. 原03 resource-progress 只有启动时单样本（free=1073741824），不能证明进入节点前实际scratch峰值。准入时实测新挂载容量，记录前置节点在同一重跑中的 scratch/free 高频有界监视，尤其在目标节点setup/call阶段标记最近采样。不得用0时刻或128MiB估作真实余量；在setup时可由独立只读观察器读statvfs同一/tmp挂载，不阻断或改pytest结果。决定性判定仍是原产品真实disk_usage及其输出。若先行用量吃尽128MiB缓冲，保留实际失败或准入不足；不得伪造空间、动态加盘、删除前项产物或反复试容量。

5. 原准入基线占用30,039,597,056 B、原计费1,346,371,584 B。03额外计费134,217,728 B，新全量1,480,589,312 B。按旧基线+全额+256MiB对30GiB尚余 423632896 B；历史只能示意。本次规划实看物理剩14,189,772,800 B，运行前重新扫描累计计费根（含失败证据与新导出，避免重复/漏算）、两端可用空间/inode、RAM≥6GiB。总额≤30GiB并保持10GiB物理保底+256MiB余量；新cap/峰值应由真实cgroup/mount记录。禁止用未证实“空witness”腾额度、宿主无限写面，或软化资源准入。用独立私有无业务mount对照实测64MiB拒绝、1152MiB有余量，普通文件和剩余块数真读，证明worker导出命名及预算守卫。

6. 另起不可覆盖的新epoch，先独立 preflight、同代三Git检查，再在条件满足时按原序完整重跑03一次，双冷读新184项与全部11件。核两步真实PHYSICS END、零CAPTURE、预期三拒绝、无主次错误、闭合与既有UNKNOWN资格；旧失败并列保留，同代只计184个唯一节点，skip分列。04与25仍用原1GiB /tmp、原/trial-out专用目录、各自预算和原生产证据；若03不具合法容量，按新独立具名epoch在资源释放后顺序运行04/25，绝不复用03的放大预算。其它常规覆盖4282项（4268通过/12跳过/2失败），07的32GiB硬门不受影响。所有运行限离线软件/本地模拟，无外网、真机器人或付费。

## 输入 SHA256

- b6a89016b40f0d291280b14db6870f9054d09cca8dceeeeb210a76826ba32273  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/workflow-failure.json`
- fbd40c75fa4020fca333d1eff4acb824c574f27c58975915660cf96cd7368e32  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/verified-cold-a.stderr`
- 622af8b505ce7660cae2b855e2ee740e8e0c26293794492953974517e407f9ca  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/transport-verified.json`
- 70f47a2f3109c030742d49338f90665765934aa1542f2105fd5c3744de94cbd3  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/outer-wait.json`
- 57c54ad41bdc79f574dac0431ccd195d1c2fad999f1f1f5b6954b10c10f9c015  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/admission.json`
- 864df2d3246c699733ca31de2af0053e474d0b64eeb6e051c6e0d89e2133a704  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/evidence/worker-wait.json`
- e391fa9d4590078f4cedced26fe446868a49e7e5ae73d07a534e28828b026891  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/evidence/junit.xml`
- 82a426c69387241d0aceff87e6cf16a0088714f4afc2eba2ea4649c6f4a0b5f2  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/evidence/phases.jsonl`
- 686526dbc9a52a6d286a1e04ce008091b793ce635a564334dbf922929cda3a13  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/evidence/artifact-failure.json`
- cd07cd63d7c317f347fdf46f3fad39e95ae5aba96782af6555203910b8c80fd0  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/evidence/resource-progress.jsonl`
- af42c939a05637386af0376f136fa7ffff781ddaee1852e09c0a9ca6471205c3  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/evidence/collected.json`
- 3078a49832cc5bd699f40ae92bbd79a07c422df772f43e01439ff78f5f36eff7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/evidence/pytest-command.json`
- 02caaaa88e984f87f250f22f4a25f4b9cf569620f03b22d2fb1edf725bd706bd  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/evidence/stdout`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-special-development-01/standard-03/evidence/stderr`
- 2167850b9f7fd9eb593a445ac930c9c95b230f98a1a49203e1eb8c600c11ba70  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard_special.py`
- 0a2e8f1988afea1a59aafb7e0daf341887e3b024246a4fbe0e5557258cfdd53a  `/tmp/bigsmall-standard10-bounded-driver-01/read_standard_special.py`
- 092f249f2ee333af69a23f30bb26ce06204c37d765295ee7edcc57ca3a402b4f  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard_special_worker.py`
- 5357a01f00bbed2428eb25f509d3df336eabe137e316eda10d6b1f0ef51f944c  `/tmp/bigsmall-standard10-bounded-driver-01/standard_special_config.py`
- 92d28253062dbe69a54b763a2cae4c335778aaa66049436756b92d903d94908e  `tests/test_guarded_execution_v1.py`
- e0d2235471249b7306d2b51535db5f81c32455debcde5bbade01229729ea9ce6  `src/cloud_edge_robot_arm/research/guarded_execution_v1.py`
- 368f5f9412fecac227161d288034366d9536cda373dd1e8fc175b45d102d33dc  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-03/selectors.txt`
- ba60facbaa263d07d16e4b2d3d4b73dc57dd96e73de284046127f78a106cc1be  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-same-generation-standard-special-environment-20261203/plan.json`
- d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- d0c4f7cd4ec8327d26b5a2468439d7a72a9558c5297a35576144a75802b3a697  `/tmp/bigsmall-standard10-bounded-driver-01/standard_special_artifacts.py`
