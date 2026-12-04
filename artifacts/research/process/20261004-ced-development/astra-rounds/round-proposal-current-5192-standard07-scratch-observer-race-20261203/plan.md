# Standard-07 临时目录观测竞争与准入

GPT-6.2 Astra · 仅计划

1. 原01宿主在1.584956s主动SIGTERM，outer -15/scratch_path_violation，wire零字节，无可签收pytest结果。第41行只记通用异常，数值沿用上一有效样本，第42行同PID2320892/start_tick103645602、相隔2.724ms，扫描得到13条目、6文件及233049逻辑字节。原成功预检、8MiB控件、48MiB实际4.71ms停止及三Git保留。通用分支合并路径、类型、nlink、size等条件；后续目录合法不能证明先前事件必为SQLite unlink，也不能否定真实短时违规。

2. 限定新私有观察器/host适配器的扫描、分类与证据字段；产品、pytest、worker写审计、冻结selector、wire与阈值均保留。先用记录模式准确区分 enumerate/lstat/pinned-fstat/parent-restat、errno、相对路径、模式、nlink、size、blocks、dev/inode及mount ID、两次单调时标、PID/tick。标签区分实际测量与沿用上次完整样本，保留原异常与触发值；既有第一次FileNotFoundError重扫不得成为无限全局重试。

3. 以根和父目录固定fd、逐层不跟随链接、按dirfd取样。对目录及普通叶用安全无副作用的元数据fd（例如O_PATH|O_NOFOLLOW），读取mnt_id与fstat；只认准确单一ext4挂载，同dev不同mnt_id也拒。两个已登记pytest current链接按原确切词法规则，仅readlink；不追链接。真实外链/父路径变更、非法角色/路径、特殊文件、nlink>1、超过8MiB、>512项、嵌套mount、权限拒绝、无法核身份或物理余量不足等立即停止，不允许因随后消失或恢复就翻案。

4. 仅允许已在合法case目录枚举的普通叶发生 ENOENT 或曾证明同inode常规单链接后变零链接，且固定root及parent fd身份与mount稳定时作一次限时复核。原子rename导致同名新inode不得当作旧inode；若旧身份/类型从未被证实则留UNKNOWN并按原严格策略停。复核最多一轮、总附加时间≤10ms，同时服从原采样间隔与停止上限；扫描不完整不刷新最后成功时间，不丢峰值。保持已见旧inode块/大小的保守计费；若仍有worker或后代持有已删除文件，应核受控进程fd及inode并继续计算其分配/增长，不能以路径消失当作释放。不能证明已释放或有界计量就拒绝。跨阈值、free-floor、父进程与采样gap优先即时处理。完整重扫以后再签收当次采样，连续波动、超时或任何未解释错误停止。

5. 先用小型无业务夹具比对旧/新。合成固定barrier重放合法单链接→unlink、rename换inode、子进程保持deleted fd继续写及反复抖动；单一瞬间的多链接、FIFO、软链错误目标、目录换位、越界、真同设备二级bind、超8MiB、513项、低free模拟输入、错误PID/tick分别必须拒绝。绝不操作业务或原锁来造竞争。之后在新0700独占真实ext4目录及同挂载规则上，独立软件SQLite进程用DELETE和WAL的正常创建/提交/关闭，另一进程作合法原子rename与observer并发；用有界循环/明确截止、保存两侧时标与相对路径身份。不得把模拟低空间说成真实生产闸门验证。重做原真48MiB触发/≤64MiB最终/≤0.75s释放、8MiB单件拒绝与固定单目录写面控件；正反控均需自然终态和可冷读原件。

6. 决策：只有同ext4能以受控真实VFS事件复现旧generic并由同步记录定位可放行的窄类，且新读者能识别同一对照、全部硬拒绝及磁盘控制均绿，才允许一次新的 standard07-real-disk-retest-development-02 业务。只证明旧generic不充分，或尚未复现相同类型时，可先完成无业务增强记录控制；停止授权任何放宽的复核规则。若需现场取证，只能另行登记使用增强分类但仍遇异常立即停止的严格诊断，不将多次新业务重试当作排查。无法证明瞬时对象受限/accounting正确则保持暂停，已知首试原因仍列未确定。

7. 业务使用新独占目录、原业务lease，核无并发，复核同代1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0及三库、真实ext4及32GiB+256MiB+64MiB+128MiB现场余量、30GiB累计与10GiB物理底线。固定两原节点、原1800s/4GiB cgroup/零swap、软件离线。原六个reset路径、进入recorder、partial-originals、两层wait、排序稳定的wire、两次冷读全部按父计划验收。无新终态之前计数保持原状。

## 输入 SHA256

- dbafed9e13656b7929f9fe40e9049c10271b979d2cb60ef126da2feb058362a1  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/admission.json`
- 1bc8ed4ef3277309172d9300a447be5c751feaf7668bdbd7e0239aedff8ff203  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/workflow-failure.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/git-before.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/git-after.json`
- f6fd7bc989a4e4f942ec8b07474dd40a59c70d152f1f8e009c07346688e3f704  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/control/outer-wait.json`
- b75d536733e1aa0469c3f94926caae66f1a81dffaf4398ec169454a992fddaed  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/control/verified.json`
- 087469faf6f4541fcb633038f507659e1036b4d87c7fbbd000af1ed85199b9c7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/threshold-control/outer-wait.json`
- 6b11ecc4d51faab2e5b3193ad8b4fdbe1dc81330ebb1367a0a23062c47e23850  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/threshold-control/verified.json`
- 525a536eb4cc68643dd172fb42f7556f583de9ddb991bd944878ae6e13bde676  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/preflight/transport-verified.json`
- b7683da0d1db372116e6bb8df5cb2a38fcc446f47a0c74a27db578d9572efee8  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/standard-07/outer-wait.json`
- 95cd30530168727b989b38f7be4722d18d8547b632d7762ea3ba23ea800ea048  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/standard-07/disk-watch.jsonl`
- 42dc7c7db2980581fd8d41ae7e063cba4e0f40ace670da1817cb6aebd6dc064b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/standard-07/scratch-before.json`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/standard-07/wire.bin`
- 4ac2f4c212a64f4115d2e3b0cde66f175809986941a473c195a4f1935eb298cf  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-01/standard-07/supervisor.stderr`
- d8746bef44cd39c3559b4c1525213ae97b276999927e975b1acbe2b690326e6a  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_scope.py`
- cf52954e7c9a6f16dd93171eefcaf42584c7940711adc4345082750b385102ef  `/tmp/bigsmall-standard10-bounded-driver-01/standard14_disk_watch.py`
- ff684c140297c3c59bf01763d16c22c5bae0d67696bde7c0e2b27e3941431cd4  `/tmp/bigsmall-standard10-bounded-driver-01/launch_standard07_disk_retest.py`
- 8d26fa9a9ff30c98106028b97e106a7cc9d0c0d2ad3a56a8092136ee21e8a941  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_disk_worker.py`
- 963f24f57f1746e8da2fc1ff30af813126632d0735bcb6b3a551cfaaa64bd858  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_guard.py`
- 127e6de1bd31fba864ea54d7d17c7866e893bf76df87dea643f7360e61173fab  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_artifacts.py`
- 82c488bb994296fbeed3f4a80b8ba9d3255d413bbc5eda84b639af50a37a7853  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_disk_wire.py`
- 72418989c7d43a88b2019baf0378e78adb862d9a40e79866c6e98f7d935fd580  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-host-space-observation-02.json`
- 98902d0818e63a46ca1804b451632d0d1764dd1c2d8918e47cbb05a149c0930c  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-real-disk-reserve-20261203/plan.json`
- cf1b09070620bcf9d2a15b59269a0bd64ace65e67cbbaa80ba994b9bb8a75923  `tests/test_native_observer_failures.py`
- fe0b6c417eefce9fcec46392489369d8e9b07e23a29ae9f905aed1d16549a120  `configs/research/native_operational_calibration.yaml`
