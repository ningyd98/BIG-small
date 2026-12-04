# Standard-07 消失 WAL 目录项的身份与保守计费

GPT-6.2 Astra · 仅计划

1. 02控制成功，业务2.131111s被宿主SIGTERM、outer -15、wire空。原失败为获准case目录中的 runtime.db-wal 已枚举而打开时ENOENT。10个先前固定且已计费的退休inode不包括这个未知对象；原异常没有该d_ino、d_type、nlink、大小或块数，不能追溯认定。02与01完整保存，原两节点仍未通过。

2. 仅开发新的私有观察器和只读资格控制。首选仅观察，原规则仍拒绝。需要能从同一次真实目录枚举取得Linux dirent的 DT_REG 和非零d_ino，使用原父目录fd及其dev/inode/mount ID，不把Python is_file(follow_symlinks=False)的可能stat回退当成原始d_type。根、case/run、父FD前后须固定；严格限定本次确证的 conversion case/run/runtime.db-wal，枚举后 O_PATH|O_NOFOLLOW 打开仅ENOENT。记录原字节元数据、时钟、进程/cgroup、遍次、决定；未知类型、不同父或挂载、其他名/errno、真实多链、特殊类型、越界或超限仍立即停止。相邻路径或后续同名不同inode不充当原对象。

3. 候选计费必须明确写 UNKNOWN_UNPINNED。为每次独立消失事件分别永久预留8MiB逻辑量和可证明的物理最坏分配（含块舍入、extent分配、可能超EOF预分配及元数据），直至整个受控进程树退出并完成终检。同一(dev,mount,d_ino)可回收重用，不可据此跨事件扣费；识别不清时双计可接受。已有pin继续独立fstat；unknown与实测两套账都参与48MiB停止、64MiB总预算、512项与原free-floor。初次不完整只能在≤10ms内完整重扫一次，第二次不完整直接停止。即使后续扫描成功也不冲销未知账。

4. 硬前置：RLIMIT_FSIZE=8MiB不能单独证明物理分配、未见nlink或自有挂载。固定父mount不能从已消失dirent证明叶自身mount。必须证明该封闭进程树的所有写者及原生SQLite VFS均受限，不能创建别名/硬链接/子挂载或绕过分配界；原Python审计不自动覆盖C系统调用。对ext4 extent/预分配上限须有可复核强制约束；少量正常样本不能证明上界。如不能维持原拒绝语义或给出数值物理上界，不准使用未知计费作为放行。替代优先在独立无业务条件验证OS强制边界（例如真实项目配额和inode配额且产品实际statvfs依旧≥32GiB；若配额改变可见free则拒绝），或验证内核在删除前可靠取得真实对象身份和fd，沿既有固定inode计费。仅暂停后重查无法恢复已消失叶。

5. 资格先在同ext4、真实SQLite WAL模式、唯一受控writer和独立observer间用barrier完成：在reader枚举真实WAL之后再让writer真实关闭/清理WAL，使open得ENOENT；记录原始d_type/d_ino、父身份、事件计费与重扫。需有可比较的写者/内核侧真实对象/块信息，校验保守账覆盖真实用量。负控含相同名称异父、未知type、同设备次挂载、已见多链、同inode号再用、持打开deleted fd继续增长、重复消失、第二次不完整、计费后触48MiB/超过64MiB及错误PID。控制中模拟的类型/时限负例与真实内核样本分开签。失败留证不跑业务。

6. 额度与复用：先实算计费根、01及02所有控制/业务私有目录、资格新根和原件，按inode去重，不从保留空间假扣。维持30GiB累计、10GiB物理底线、256MiB波动及真实32GiB产品门。旧控只能证明旧observer的集成结果；observer已变且前一租约已结束，不直接继承02对03的整机合格结论。可复用已签原8/48MiB原始字节及不变的阈值/监督代码证据，另用固定输入跨阈值负控和新真实WAL事件的累积保守额度触发48MiB，以原阈值/原等待逻辑实测SIGTERM响应、≤0.75s和最终≤64MiB，无须再实际落盘48MiB。只有新独立验证能证明同等覆盖，且当前dev/mount/cgroup/限额/源码/独占lease及响应上界全满足，才可签该组合；明确区分其与真实48MiB写入试验。如果无法证明等价，需在新预算确实容得下原强控后再做，否则暂停。不能靠改阈值、删旧控或把估算称为实测。

7. 仅在身份、物理上限、控制和真实总账均达标后准入一次新 standard07-real-disk-retest-development-03，独立目录、新Git见证 disk07-03-before/after，共同租约内核对原三仓、selector、标准CPU/4GiB零swap、真实ext4的唯一空0700 bind。测试原序、两层wait、六分支原件、稳定wire与双冷读按父计划。若任一必要证明不足，记未准入原因，保留两原失败和当前覆盖，无自动重试。

## 输入 SHA256

- 1bc8ed4ef3277309172d9300a447be5c751feaf7668bdbd7e0239aedff8ff203  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/workflow-failure.json`
- 5e6ff75e5f97bc709a63e65f9c74a04788c54ab4b6d3fd513b556cfb34daf671  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/admission.json`
- d7d5b9b0f0cd0e58967a4d632632cd96794fa80f8d17738a80b1ad1c6c4d2fcc  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/observer-qualification.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/git-before.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/git-after.json`
- e16870b0083ba43334df5e0f3a5ea51a01fa62486a5c36dc6789590dfdab4c60  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/control/outer-wait.json`
- 8086aaac627462f396ac8759fda6d10ae9ff1fac084d27aa3adb61ee2928604e  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/threshold-control/outer-wait.json`
- a53608e1638c52dcd93fc1ef2a9da652643ec7e1a6413697feff5c19df176320  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/standard-07/outer-wait.json`
- 4f6b5a18d99a35467af38045bd2d31704221efc97529b656ab6fa214fbdbb76b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/standard-07/disk-watch.jsonl`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/standard-07/wire.bin`
- 44e0b92be30a04d2328eec885f6f62d31b96b8596e2548d0ee5635074b1a653a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/standard-07/scratch-before.json`
- 9ddf55587acf293924a137b72accf2ae8228c87f6ca73f95a8f759b9328ee2f5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-02/standard-07/real-admission-after-controls.json`
- b8f6b9b28fc604d7bebdf3d20b2c55b89ba2422b21a128259707cb22086e928b  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_observer_v2.py`
- d8746bef44cd39c3559b4c1525213ae97b276999927e975b1acbe2b690326e6a  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_scope.py`
- 963f24f57f1746e8da2fc1ff30af813126632d0735bcb6b3a551cfaaa64bd858  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_guard.py`
- a1855689fcc4d8dab88f007d02206ddf926df2e095472ac734e73a7a4aaf8f96  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_owned_watch.py`
- be3e3ebf950b8eb5f03b1a07c0ec5a88c8280b6e44bdd6beee6992ae89272d9d  `/tmp/bigsmall-standard10-bounded-driver-01/start_standard07_disk_retry.py`
- 4f19b5ea7c058f3871f4c0c12cdf7d15d8e590d451e701b448935ed2132a5491  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard07_disk_retry.py`
- 826eac89bcafb7e8be5f1805ba22f7ed4ef0894e0b8ca47574a66d3633d5213f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-scratch-vfs-race-01.json`
- 487f3112357add9cb5fe3f2a691810d76502e3649bd1a0ba1046df964a26a01f  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-accounted-retirements-20261203/plan.json`
- fe0b6c417eefce9fcec46392489369d8e9b07e23a29ae9f905aed1d16549a120  `configs/research/native_operational_calibration.yaml`
- cf1b09070620bcf9d2a15b59269a0bd64ace65e67cbbaa80ba994b9bb8a75923  `tests/test_native_observer_failures.py`
