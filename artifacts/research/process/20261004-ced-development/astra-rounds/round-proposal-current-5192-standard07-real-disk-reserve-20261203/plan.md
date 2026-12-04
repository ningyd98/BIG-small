# Standard-07 两节点真实磁盘余量复测

GPT-6.2 Astra · 仅计划

1. 触发条件已变：已封存同机 ext4 /dev/nvme0n1p5、maj:min 259:5/dev66309，repo与/tmp各显示162,210,091,008 B实际自由空间，为同一物理容量。原07完整181中179通过、两个冻结节点失败；后来的同代两节点诊断在生产32GiB前置处再次失败。保留两套原件和nodeid；此次仅原诊断selector中的两项原序单进程复测。不得改测试、配置、disk_usage、硬门、模型或观察器。源代1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0，产品5b93a70dc615305771e73e5f395c9bd41c74d6f6。

2. 旧成功目录的限定实测：conversion 36普通文件/43个后代条目，299,866逻辑B/409,600普通文件分配B；source 187普通文件/225后代条目，2,653,094逻辑B/3,207,168分配B；单件最大307,200 B。容器目录块和峰值另计；历史输出仅用于体积与分支形态。候选独占 scratch 64MiB预算，48MiB停止阈值、8MiB单件文件限制，512总路径（含目录/pytest自身链接，拒意外链接导出），计费外加128MiB有界证据和宿主原子复制余量。用原14模式给测试进程树设置实际RLIMIT_FSIZE，监控≤100ms，阈值事件到退出须≤0.75s且受控写入终态≤64MiB。该监护是有实测响应的止损，不是硬总量quota；另外核有限测试循环与写点、独立预算/增量界，若不能提供同等保底或监控失效即停止准入。保留所有旧原件。

3. 只有现有2883续跑队列（当前含08 #175、后续片与UTC SQLite）释放共同业务租约才启动，先核PID/start_tick及队列终态, 再非阻塞拿同一把lease，保持到最终wait。禁止停现队、并发、抢锁或重复提交。只申请一个新0700普通目录（固定可信/tmp父下，无符号链接），唯一宿主rw bind到/disk-stage，--basetemp 映射 /disk-stage/pytest，basetemp叶由pytest首次创建。source/三Git对象库、其它宿主目录和三把锁仍原只读；preflight由camera自取三锁，07业务原外层两锁，使用既有G1/EGL锁 inode，R07不需宿主写叶。保持只回环、无云/硬件、4GiB/零swap/原CPU/1800s，常规stage、证据及其余/tmp仍为原有界tmpfs。需要授权时仅为精确目录与原封闭命令。

4. 准入时宿主和子进程实读 dev/inode、mountinfo、ext4、statvfs f_bavail*f_frsize；before/after分别记录，启动时自由空间须≥32GiB+256MiB+本次全部待写上界，同时满足全局30GiB累计自有项目配额、10GiB物理保底、内存、inode及当前所有历史根持久化费用。32GiB是可用空间门，不申请预分配32GiB。复测原物理挂载无业务小正控写/关闭/重读、固定单件越界拒绝、48MiB停止负控及同挂载采样，恢复锁与PID身份后记录独立退出；反面低空间用原同代1GiB诊断的真实生产拒绝作实证，绝不填满宿主。预算按新根逐项记账，若资源或任一控制不满足，两个节点仍失败。

5. 独立三个Git scope前后、selector/原pytest flags与当前软件fixture，除basetemp映射及独立归档路径外无业务变更。进入原应用prepare_native_calibration、from_startup、run_from_worker：check_active与check_sources和32GiB检查均通过后必须有progress.preflight_completed、真实构建recorder及reset证据。每个实际run目录分别保留startup/prereg来源与assignment hash、collection-result、collection-body-result、originals/partial-originals、其中原登记且实际存在的frame source与失败链。SQL数据库、权限和旧产品行为不改；capture/reset来自原软件fixture，不宣称机器人运动。子进程外采样不得注入早错。

6. conversion必须实际达到原RGB短一字节的错误，acquisition ABORTED、source observation_payload为空、render=2、仅reset、零physics、owner正常闭合。第二节点按write/observer/audit/camera/clean跑完五次：逐件核原注入及failures/audit_failures/observer_failures、非clean无guard入口；camera render UNKNOWN/lower_bound=0，其他exact=2；clean走到原guard sentinel并留正常reset来源。六份run均有真实partial与零步、COLLECTION_PARTIAL、owner_closure.completed，分支对应worker错误和原JUnit断言同时成立。write允许其真实空frame_sources；不得造帧。对照历史形状，不绑定历史UUID、时间或哈希为新预期。

7. 传输新版本：固定显式tuple编号或显式名长及内容摘要，不从set建立槽序；限定6个分支和逐件逻辑路径/角色，按原索引关联文件、大小及SHA，拒跨目录/链接、重复、替代和不受控blob。单件≤4MiB、专用payload≤16MiB、协议原48/52MiB封顶；在多种PYTHONHASHSEED下用旧成功样本无业务往返验证；早失败result、缺partial/分支、错PID/mount、错帧/校验、混入历史源、截断须拒。每次两独立冷读核原wire、JUnit、三阶段、两层退出、容量控制、六分支与同代来源。只在两项真正通过时增列同代179+2=181唯一通过；原181次exit1和诊断失败仍列历史。不得据此更新正式native研究权限。

## 冻结输入 SHA256

- 72418989c7d43a88b2019baf0378e78adb862d9a40e79866c6e98f7d935fd580  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-host-space-observation-02.json`
- 2196e31d71854eebdf42310dc9ef413ef69d1809d79b83f5dcfaa7f4ba5229a0  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-07/start.json`
- a4e97d441667090672fa9400f027cb78344132fb98b8330f335c7aaaa1fe94a9  `cache/research/proposal-all-tests-sol62-20261130/current-5192-full-regression-02/standard-07/selectors.txt`
- 852b34cd4ffe404c5ee8d3c32c7a6aaa7e8a92ea5937a5c2141f6294433deb3b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-partial-originals-diagnostic-01/selectors.txt`
- b3ecb156a79f3a35562afb0475549e74a6506acface07863b585d639189298cc  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-partial-originals-diagnostic-01/diagnostic-cold-a.json`
- b3ecb156a79f3a35562afb0475549e74a6506acface07863b585d639189298cc  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-partial-originals-diagnostic-01/diagnostic-cold-b.json`
- d8216150bab5efd143fd2d282b7ac5980f349d8f26e80990cdb0d304c167a79b  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-partial-originals-diagnostic-01/standard-07/wire.bin`
- c9e756ab4a8e9bdec5b72d186d6877b7a1ef1e811ba848998a238bcd8b9683b1  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-partial-originals-diagnostic-01/standard-07/evidence/diagnostic-index.json`
- 2abb0fd86cd94c5f299b522e8b49368b03dd915cf37464996d82318772469ae5  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/wire.bin`
- 1bffb753de8fdca075718b9512dacd8f82756d0dff672182593ed170d5bc6adb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/verified-cold-a.json`
- 1bffb753de8fdca075718b9512dacd8f82756d0dff672182593ed170d5bc6adb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/verified-cold-b.json`
- e942c4a0e220849bb66d06ba91501509b44f59446708729c7d5ee624ab804074  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/evidence/phases.jsonl`
- 12ff7a5487165bb267db7f3ff2c4b6aa283de8f5635445e5303040385cb2f3ba  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard-batch-development-01/standard-07/evidence/junit.xml`
- d6558a2fb731020d3b244d756c41a8469d4547f15823b5b88b6563fd4682dfcb  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/whole-generation-collection-01/generation-identity.cold-a.json`
- ac360a2bb57ab2c03ba76d558159173451605d7a36497d1348c5b04d2b4e704a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard14-disk-slot-readback-01/cold-a.json`
- cf1b09070620bcf9d2a15b59269a0bd64ace65e67cbbaa80ba994b9bb8a75923  `tests/test_native_observer_failures.py`
- ea1d7f5ba9f317b6ec1e8a7235aa679d5a89d521161dd6c40d68fe8b09e8bff0  `tests/test_native_collection_authority.py`
- b670996d36826e3ad303459dd55b89f67f6c6f52a4b4e67392eacde2ee916d0e  `src/cloud_edge_robot_arm/research/native_collection_application.py`
- 9db611d7685948629e740f165f20347016a92fa9b908f961bb790a7d23387324  `src/cloud_edge_robot_arm/research/native_full_horizon_recorder.py`
- fe0b6c417eefce9fcec46392489369d8e9b07e23a29ae9f905aed1d16549a120  `configs/research/native_operational_calibration.yaml`
- cf52954e7c9a6f16dd93171eefcaf42584c7940711adc4345082750b385102ef  `/tmp/bigsmall-standard10-bounded-driver-01/standard14_disk_watch.py`
- 192ed03f13da333c83d0d8fd70db807d2fcd449940cf6b40153458fa3152ef29  `/tmp/bigsmall-standard10-bounded-driver-01/standard14_retest_guard.py`
- c4adf572f96da65ab4babca41154efe60a82bd6e98a7bd1f9f8e0d9a8ade3435  `/tmp/bigsmall-standard10-bounded-driver-01/continue_after_utc_memory.py`
- 5894ffa2102fc12d15cdce4340a110b1a4dbf76b2755ec8a2115350d4b8b6aad  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-partial-originals-diagnostic-01/standard-07/evidence/diag-01.json`
- 1e752f7c9f07b143195dcaefbd6e94258f89146142a6b60bbd3e5e8e7a15f12f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-partial-originals-diagnostic-01/standard-07/evidence/diag-02.json`
- 6536a68ccb49e1e3f043a980bef63b29e314376fee1a9d0de6916f4bbc387fa3  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-partial-originals-diagnostic-01/standard-07/evidence/diag-03.json`
- 1e752f7c9f07b143195dcaefbd6e94258f89146142a6b60bbd3e5e8e7a15f12f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-partial-originals-diagnostic-01/standard-07/evidence/diag-04.json`
- 69a5cae71cc0b3d7e7cdb0059c228b81ffba51c2184f18493f751349f215bcf0  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_conversion_failure_0/run/collection-body-result.json`
- 37b59776d3f9eaca09a59d1410fdf4da018a576c105b931b6490b8acd48f044f  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_conversion_failure_0/run/collection-result.json`
- 5b4e3c1ec0efbad0939042a5d46c1b4df0530c6c1d0fb9bb6a80c6a528e2849f  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_conversion_failure_0/run/originals/frames/acquisition-1/source-frame.json`
- e5308b211bac9e6596b3b86dcfc945b458a5354948c42de20c0d45adca79ef10  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_conversion_failure_0/run/originals/partial-originals.json`
- 2ffd3d12c51e6de1077c1c4dcbca3245e91533bb3615bb6c4141ea97151e78b8  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_conversion_failure_0/run/startup.json`
- 0187d1bfc836b20de56aa187420645a2f57979c0768dea523154f301e2b80217  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/audit/run/collection-body-result.json`
- 32b5eb7dc904cfd3765f64fcf7ea8a323990c585e9941159c73a68b6cbc2d18f  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/audit/run/collection-result.json`
- eadd1413263ed4017d6a11bf185c1a27bfc8fdc5e2e4dd01058bb475f75882a5  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/audit/run/originals/frames/acquisition-1/source-frame.json`
- 418e150e86b939f1909266d2b4c5d91c078b9057c561f4a6997d467de466710f  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/audit/run/originals/partial-originals.json`
- 8f2d067103105412a6a750223777638062a564224a855301ad77fdbf4952d6ff  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/audit/run/startup.json`
- db9440a8f117682b4b0c10c87cbf8730196f5bac17cfd677285f6b100c2dc45f  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/camera/run/collection-body-result.json`
- 771c7d795632b347a0e3418dc7d2225ab332890573270cbee012408fc746ae19  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/camera/run/collection-result.json`
- 86056d9f4def4d3c2e30a605525f20ce9cf47a538f3e86ba85431ad7252dfc0e  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/camera/run/originals/frames/acquisition-1/source-frame.json`
- d63ab4bfc069e31e73cd810ae51e476cec3c98566f27d92069b5e094b166bb97  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/camera/run/originals/partial-originals.json`
- d2f8ee30295bb36e5102251c9ca25a93c60352bd614b79f30158c38a08f54b3b  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/camera/run/startup.json`
- 1206a6f1cbfdc2905f2f9d74c224e77338e28fdaf12c69066777f81f9a41ca6c  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/clean/run/collection-body-result.json`
- c75883728b9608a15250fff7cc0e3ea892ec4ad177a6e661dff1edeea5d92894  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/clean/run/collection-result.json`
- a429f9f5b238e8c09196926f69ca1581baa20514d71905d41ba270656b9ff761  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/clean/run/originals/frames/acquisition-1/source-frame.json`
- 86b88c33e7c13a0f849d274f2c4cc3d87451a1dfbf673eb0c904f4d8bbc77d21  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/clean/run/originals/partial-originals.json`
- a7aa5859ec28def3673a82ea3f8d5f6d5895c97aa1a0953c9feafc35b206d4b0  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/clean/run/startup.json`
- 5c762c948c9a639aa0d4685d9bc7d3f853a7697f1d68d62c8e538b8f3c5e334f  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/observer/run/collection-body-result.json`
- c9399c4c8bdc3c8afd54ab1bb19f1c3a75f50b12ff4473be8d3620c2862c022b  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/observer/run/collection-result.json`
- d390f00fb0119b595ce70e0dab50a06c7782a3eadb97d918582e3f26319388fe  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/observer/run/originals/frames/acquisition-1/source-frame.json`
- 0b795dbc5b2e4028f0550a0bac35fac22f6087ae6d6e539c613749df883425c2  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/observer/run/originals/partial-originals.json`
- e461bdf2834e5eab3e93487c6f8d1ec258ad26a14ec406acc748a76b75beb101  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/observer/run/startup.json`
- 46e023104341f5880521043e1bd1e92edd19552ca0424a466b36adabc34ed830  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/write/run/collection-body-result.json`
- 56c80932df887de220b35519ae7f353a12838132ff8cef856a25c227a5f46418  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/write/run/collection-result.json`
- 7e40aeb329097b95dca0366c15c71f8a3b1e745dc6f60de4ffc1c58b73417768  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/write/run/originals/partial-originals.json`
- 5943eda5b13f636e1e34bf8226252fdc64794a94447510563d36d3a06c3de40d  `/tmp/bigsmall-5192-standard-07-_crju0ff/pytest/test_reset_source_failure_veto0/write/run/startup.json`
