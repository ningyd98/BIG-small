# Standard-07 只读映射来源的进程根核验

GPT-6.2 Astra · 仅计划

1. 03已有20轮联合控制最大gap 73.279ms、Git/preflight、真实磁盘正控、48MiB阈值到空16.330ms。业务实际62个完整样本、4.724986s、outer -15，streams_eof=false，留存字节[0,425]。未取得有效wire或两节点JUnit。已知异常是 /proc/2361451/root/usr/lib/x86_64-linux-gnu/libbz2.so.1.0.4 的stat返回ENOENT。无该VMA行、调用时PID角色或root见证；现在宿主同名文件存在不能证明原进程的可见性和来源。保留03全部原件及原始失败，不把本次签成业务结果。

2. 先在新私有诊断观察器逐次记录有界、按角色脱敏的失败上下文：stage、单调时标、errno、TGID/start_tick/pidfd readiness、cgroup身份与冻结成员、进程根O_PATH目录fd的dev/ino/mnt_id、mnt namespace、maps行的范围/dev/ino/权限/private/shared/deleted、可见mount ID/parent/root/target/ro与目标相对路径。独立核进程根和mountinfo采样前后不变，识别host supervisor、namespace launcher、pytest/辅助子进程；同一mnt namespace不保证相同进程根。修正身份缓存键须含明确process-root与namespace生命周期，不能用同namespace先成功的另一进程替代。用锚定进程根解析真实绝对路径，保留正常loader symlink语义并核实际目标；合法symlink不能授权越过该root或错误bind。

3. 先从冻结VMA的真实/proc/<TGID>/map_files/<范围>尝试受限获取O_PATH、fstat及mount来源，记录errno。可在可见时预先固定同一合法只读映射对象，绑定PID/start_tick、根与namespace、实际挂载、VMA dev/ino和固定fd，且保证文件仍链接。后续若路径改变，必须取得同一真实映射引用或可独立证明的既有同对象/同可信只读源、同一VMA与当前实际只读挂载lineage，才可按狭义候选核验；单靠同dev/ino文本、当前宿主同名文件、一次ENOENT、权限后缀或推测chroot均拒。不同root/mount或进程更替不得跨用缓存。无法区分已删除、遮蔽、可写或别名就保持拒绝，不把host既有例外扩大为通用豁免。scratch、可写/删除外部对象、目录FD、retired WAL和mapping-only等既有规则不变。

4. 无业务真实RED/GREEN：在隔离ext4/bwrap进程中先映射只读私有库样本，再通过受控root可见性变更/overmount制造映射存在而路径不可达，独立writer记录初始open fd及maps真值；区分路径本来不存在、同名错inode、同namespace不同root、进程在采样前退出、PID/root/ns替换、private与shared映射、只读/可写挂载、已删除、多重bind和map_files权限不足。正确路径正常成功，真正不可证明都必须拒；只有证据链完备的可复现场景可通过。不以新造情形断言03当时原因。若无法复现合法例外，允许增强诊断但不允许放宽。

5. 联合资格必须达到03实际最大负载：至少4进程、19任务、242 FD、914 VMA，保留相同目录/文件数量、目录fd、线程独立WAL和映射only及实际作用域可比性，避免用大量被筛掉的廉价VMA凑数；核同dev有效VMA、挂载密度及每阶段工作量。至少两次同配方独立20轮，记录所有样本/异常与工作进展，真实freeze→完整thaw与完成gap均≤100ms；原0.75s回收、实际48MiB阈值和64MiB自有上限、32GiB真实生产门、10GiB保底/30GiB累计/256MiB余量照旧。不够则保持暂停，不以小夹具通过替代。

6. 失败收尾独立留存主错误和watchdog异常；在安全终止/确认自有scope空与父真实wait之后，以原每流字节上限和有界收尾期限分别排空PIPE至EOF，记录每流累计、截断、errno、EOF和最后单调时间。安全处理优先，不因排管推迟信号或恢复；后代持管造成超时则标记残余流未知。无业务控制覆盖失败时尾部stderr、临界容量、双流EOF和永不关闭写端。03的streams_eof=false不可补造，空wire不能解码或代替通过。若此辅助改动涉及新控制面则单独验证，业务门不降。

7. 仅在可验证根因、完整对照及同负载资格均满足、实际资源/互斥lease就绪时，另启一次新的 standard07-real-disk-retest-development-04 与 disk07-04-before/after；冻结产品/源代、原两节点、原1800s、零云/硬件、严格两节点六reset分支与两次冷读不变。无任何结果前保留03终止及两个原失败；本轮只写计划。

## 输入 SHA256

- 7d688e7d8d0fd05783fa42501bb91090fe1f6dc7f3067f2a001d3b7ed7218fe7  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/outer-wait.json`
- 3e930b94ffff292aa96dea7356ffcbfa39478d6ffd1505c3c1bccf78c59698ce  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/disk-watch.jsonl`
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/wire.bin`
- 883459f0d504d68b1b2dab02eec3b8ff94b62b6f856f1673012ae33f93a48d9f  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/supervisor.stderr`
- ed59d16641c32e917a82c9fea1f6da72851cb69fd483cd12f9d7523c815b2a41  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/real-admission-after-controls.json`
- 769350e5acbaea3216321ab644add9e8b2a4a71a30d3cde627acd3f7f914d65d  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/renderer-locks.json`
- 4f28e9a66d47bff261a571803efa1d0a0a43e182783ca6049aef0c702bc10a22  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/standard-07/scratch-before.json`
- ed85322bb4ca649fa73deac6130745291e39d15d1871dbfff8c649ccbf50e021  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/admission.json`
- 1bc8ed4ef3277309172d9300a447be5c751feaf7668bdbd7e0239aedff8ff203  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/workflow-failure.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/git-before.json`
- ae93bdb5ab13a07e6680c1d9ebae37bff8cf77f81f170728e38a6031193af70a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/git-after.json`
- a302a1f5d981a084387b355aa89f48f850c38640317b657f5e52361a3af31c9a  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/threshold-control/threshold.json`
- 7198668b323ffbd29d23d76321c4271d5da81cda4b663ccb786e58a776ef5355  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/control/verified.json`
- f19856be8f88b982794d52323367f449b30c82b7a61435d9195847e0e9494dac  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-real-disk-retest-development-03/preflight/transport-verified.json`
- cef811f6304dbcdf0cc9abd87360f7cfb1e01902ed8a675f630a74887a20af63  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_scope_references_v4.py`
- d0757add0e3baa8035130ac5d9ae877899a6cbfe0d014fcf183f9e4c8e71333d  `/tmp/bigsmall-standard10-bounded-driver-01/run_standard07_quiescent_scope.py`
- f48c1b35d29fcb3549d05bf7e46c6c4d01b8cdc9f808a6caa63ad90317a2e9a2  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_lifecycle_v3.py`
- a3c5d33873e3419e05ae9fca5091fcd0a106aac0b2a6dbf62b2f39d31e0c8ee4  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_frozen_references.py`
- e94dda76eba0c477e9862f06f6d0269b30076d203d316d92e6609c2478b2ced1  `/tmp/bigsmall-standard10-bounded-driver-01/standard07_quiescent_monitor.py`
- 8f4cae3f0221e66007d4eefd6232e60573c368836c1cacec6df098f7c5dfb44a  `/tmp/bigsmall-standard10-bounded-driver-01/check_standard07_joint_monitor_v3.py`
- b38def78a68ee8cfe2291958e61c4443dff98e85bb0a9424d05ce8b8060d8fcd  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-live-directory-descriptor-20261204/plan.json`
- de9d6c9aaed14fcf6f8644e780a6dd6f2b8f188cd863f76a9b511af9f4693929  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-quiescent-observer-20261204/plan.json`
