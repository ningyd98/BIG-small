# 新代 Standard-08 与两条 UTC 长分片

GPT-6.2 Astra · 仅计划

1. 本轮仅192项。使用新代1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0、产品5b93a70dc615305771e73e5f395c9bd41c74d6f6。08原退出139与截断fatal不足以确定信号来源；旧代恢复190通过及两个UTC旧通过仅作配方证据。其它正在进行的业务自然结束并释放资源后，按08、utc-memory、utc-sqlite顺序独立单进程运行。允许分时段恢复未启动的整片，不自动重试或替换已终态。

2. 三片显式传 BIGSMALL_R158_COMMAND=final_new23、BIGSMALL_R158_T2_RESOURCE_DIR=<stage>/r158-t2、BIGSMALL_R175_RESOURCE_DIR=<stage>/r175，为本片私有普通目录。golden 是冻结 commit tracked blob 020e12e830a7ce4aa680e303a1053907fef2f000，relative path artifacts/research/process/20261004-ced-development/astra-rounds/round373-full-workflow-rerun-20261101/inputs/legacy-goldens.json，当前私有物化文件与原文件SHA均为 10452e376a00b1672d540fc1332c6beeeaa42b6cff44f03f425531e26a5d0c38。测试逐字与当次 canonical(goldens)+换行比对；禁止生成替代件。必须验证孩子实际环境的 GOLDENS 解析：原 harness 用 HERE.parent，搬至 cache/tool-closure 后可能指向不含golden的overlay（当前物理overlay此路径存在=False）。优先将 BIGSMALL_R158_LEGACY_GOLDENS 显式绑定到同一canonical ROOT内已冻结的tracked绝对路径，与原历史argv语义一致；若须保留overlay拼写，仅追加该已验blob的单文件只读映射，验证hash、目标、父目录只读。无需外部黄金数据或历史脏树。

3. 08在独立私有配方按旧 replay.timeout_free_source 对冻结run_suite准确一次替换 faulthandler_timeout=180→0，记录原/派生SHA、核旧admission的worker_source_sha256和真实argv，除此不改pytest行为。真实外层业务7200s，CPU 4,5,6,7,12,13,14,15。UTC用未修改inside、原无faulthandler覆写、5400s；memory为2,3,10,11，sqlite为0,1,8,9，分别绑定独立原单节点。所有原selector只读，pytest-command仅新归档目录映射，不提前基于静默判超时。核每个节点进出、PID/start_tick与实时CPU。

4. 每次开始前核三只读对象库 HEAD/tree/index/完整status，结束后再核。若分时段重新抢占资源，先真实软件EGL preflight，camera自己取得三锁；08外层按原重放获得原锁（冻结 replay.py:151 取 base.LOCKS[:2]，逐把非阻塞 flock 并核 dev/inode），UTC不加外层渲染锁；独立队列互斥防止干扰。1GiB新scratch、64MiB stage、cgroup 4GiB/零swap/512任务、软件EGL、core=0、空vault、禁付费/外网/物理设备。逐片开始和持续记录30GiB累计、10GiB保底及256MiB波动，预留全套证据与暂存峰值。真实父子wait，记录每30s进度/阶段、CPU、tmpfs、cgroup峰值、流EOF。宿主收尾预算须大于业务7200/5400加有界运输时间。

5. 在worker namespace结束前保存真实侧件。R158文件名按原nodeid SHA，08须14、两UTC各1；校验schema、nodeid、command_id、实际资源生命周期/观察器恢复，逐字存证。R175属于观察调用，每件须原生产者的32小写hex UUID命名、内容call_id等于文件stem、唯一、nodeid属于本片且PYTEST_CURRENT_TEST与实际阶段一致，核原schema、计数、success、methods_restored/local_checks及failures；其归属由本次PID/阶段+私有目录+本次command环境证明，不虚构R175里不存在的command_id。冻结旧38条的逐节点分布作为独立覆盖对照（见JSON），不沿用UUID；出现额外/缺失先解释与原生产调用的关系再验收。UTC旧R175均0，目录仍照原配置建立；有未知件不得丢弃。每件只读普通文件、无链接/遍历，限独立集合和总量；新片SHA入原子传输清单，拒错node、重复UUID、错golden、错阶段及缺件。

6. 08旧R158共11,248,892 B/14件，最大3,934,124 B，R175共208,166 B/38件；UTC各1件分别2,120,844和2,121,141 B。先用原件演算和校准每件4MiB、总payload48MiB、wire52MiB及trial-out64MiB；普通阶段资源监控原1MiB条目需按7200s采样间隔与历史实际长度校核（接近上限时按父预算预注册单独有界遥测导出，不吞行）；超限封存原因。历史留存不是新运行峰值。两次独立冷读验当前源代、真实argv/时限/CPU、双层退出、完整JUnit/phase/collected有序唯一、上述raw及运行资源证据。逐片分别签收，两个UTC不能相互代替；仅全部通过才称同代新增192项软件覆盖，正式云/机器人资格另计。

## 输入 SHA256

- 10452e376a00b1672d540fc1332c6beeeaa42b6cff44f03f425531e26a5d0c38  `artifacts/research/process/20261004-ced-development/astra-rounds/round373-full-workflow-rerun-20261101/inputs/legacy-goldens.json`
- 10452e376a00b1672d540fc1332c6beeeaa42b6cff44f03f425531e26a5d0c38  `/tmp/bigsmall-standard10-clean-5b93-01/source/artifacts/research/process/20261004-ced-development/astra-rounds/round373-full-workflow-rerun-20261101/inputs/legacy-goldens.json`
- d1c52e1279e15e8a4902523d7663eb1846e7862ee0c2ff401763344d2ab322fd  `/tmp/bigsmall-5192-external-tools-qhee69gk/tool-closure/astra-rounds/round-proposal-current-5192-full-regression-20261203/run_suite.py`
- 4d8c9a60619dde6fdc0dafd8f06d27eb140ddd3f1c676a0996acc54515e304f6  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard08-exit139-20261203/plan.json`
- b0d69c9b8c24c822693948a49e2a307ec389e71205ef596fb5bd2600f3bceb1c  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard08-exit139-20261203/plan.md`
- 4f1d2b2fc056b8c5e9e60be71200cd04ab44554669980d0e71819472bff75e4a  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard08-exit139-20261203/replay.py`
- 24112c5551dc0ed26b43390cc9aba8800ad0c06293befe3c66a2f5e265f0d4d2  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard08-exit139-20261203/read_recovery.py`
- a98057362ff3a3d78b6d0f4716a13d6e949ca8c9224d771c1443bc159342968e  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard08-exit139-20261203/step-report.md`
- e6c4c1ac7838d7d48dcc1bd0b44d1433e4ab9311dc7b95268a227a0aa80e47bc  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard08-exit139-02/admission.json`
- 0004ef9c8d51566f12f667f2cfa97095100d70f7fa9c09e3903cb4e5823dfec8  `cache/research/proposal-all-tests-sol62-20261130/current-5192-managed08-followthrough-01/standard08-cold-a.json`
- db0682200859b004127aadd853e1bb0e511da564f9b955c58b4afc795dd53514  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/manifest.json`
- 4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440  `tests/test_operational_runtime_closure.py`
- d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- b5234e81b69d5db19154aa6df79817eec7c957020b3934badcbe240d8ea10545  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard08-exit139-02/standard-08/start.json`
- 7ca417edcf13109fde45af3a463503fdf4adb1b35944b61dc88089b7fdafe2ee  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard08-exit139-02/standard-08/terminal.json`
- 91380d1ac1322fdd4b7f4d26c87283057e8b1b0adb9d5aa05b6df172646980a0  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard08-exit139-02/standard-08/selectors.txt`
- ea879221c03660386ccc20bf08eb5780bae72cd06f7ffc03f51c3c24a596ed04  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard08-exit139-02/standard-08/pytest-command.json`
- b0994408dcaf9079cf0de8a9f57895c990d4e51d29ef3bd10c3ef0e24a4b5e16  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard08-exit139-02/standard-08/phases.jsonl`
- 7bb1576cefa4201044b22a179e5affbdd2dd4f0e1e3a615eadb6d55424a6767b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard08-exit139-02/standard-08/junit.xml`
- 20967a8398d01fd38b9162c555aa8e0461de484084e02298638df23f54d56afc  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-memory/start.json`
- e3069e237278acff9a2c91654b9978764eff41bab24c6ac50b20ca88ad968b73  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-memory/terminal.json`
- 01f613913a96fbb8fdfa266024d0c2316e0c1d2991a91399e882d03a39eac1ad  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-memory/selectors.txt`
- 8e80764f3c8a792c387231b9dd73e3e1d6f20edbe8e185590ef992ebcea7de86  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-memory/pytest-command.json`
- 73830329ec98d2a3e75b9ab8e988bdc8d26b8025b47eaaba15e18571c297835a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-memory/phases.jsonl`
- f4ab0f24748e48ab9a0be27d58da510686a40a63fcdbe20c3cc15e5a129a97e2  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-memory/junit.xml`
- cc77ecb5c89624ac0003f7721aa9d59a346c287ec0884b914a1fdc13db2bb822  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-sqlite/start.json`
- 58d2ac4a44198c7b84bebada82b14f1d657657a6d1204c627f5002fad9f5d80f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-sqlite/terminal.json`
- 711483bd0629de59f43572a1c9914f76eb5af07392cc795d76878c1108998107  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-sqlite/selectors.txt`
- cc1ac6cd2d94c4bccc594de2d41916f09fbba7c4caf76bd89d2c3b0f981b20d6  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-sqlite/pytest-command.json`
- 32f6c1ccc0d4b7e0243c60b2fb730c42f99494590ab2298281038735235998cf  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-sqlite/phases.jsonl`
- e1bdd7f8af55d1ad5d71fd01209b9e91d75dc2a405bbe7eb4024cd5162b749c0  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/utc-sqlite/junit.xml`
