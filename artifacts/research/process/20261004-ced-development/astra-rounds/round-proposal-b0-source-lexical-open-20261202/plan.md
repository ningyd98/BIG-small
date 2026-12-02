# B0 Linux 源路径读取的换名语义和收益对照

GPT-6.2 Astra · 9447173fe9052e0cbe15bae6d2a61472bae214ad

## 已否证的收益

无包装 active A1/B1 为23.003528/24.075997ms，A2/B2 为23.177461/18.535772ms，配对净节省 −1.072469/+4.641689ms。两对 WAIT 均改善；两树各44项软件测试与各12项对照通过。ancestor_item 从1042降至422，但53读/hash、818 symlink 和2次真实租约不变。双门未过，祖先复用不合入，不作为下一轮基线。

## 本轮决策与能力门

优先做能反证最小 Linux 读取器的离线差分，先不改产品。宿主 x86_64 Linux 7.0.0-43-generic，本机 uapi 给出 open_how 三个 u64、NO_SYMLINKS=0x04，x86_64 原生 ABI 有 __NR_openat2；源码与 pyproject 未发现已有 openat2 实现。头文件和手册只证明接口定义。在未来同一无网络沙箱，使用从当地头文件编译的最小研究辅助件，先用新建普通文件和祖先链接检测实际 syscall、精确 errno、ABI、权限与 fd 关闭。ENOSYS/EPERM/不支持 flags 或编译环境不适用即记录，禁止提升权限或架构硬编码。

## 试验读取策略与风险

保留 mapping 复制、词法 root 检查及 required/name 验证顺序。针对纯规范普通分量的绝对路径按文件重新从 AT_FDCWD 解析，不跨文件持有根 fd。含 ..、. 或其他不能证明 containment 的路径保留完整旧路径。NO_SYMLINKS 本身不证明相对注册根 containment。普通文件类型须实际 fstat、读至 EOF、SHA 对比，finally 关闭；不要对未确认类型的 FIFO/设备直接执行可能阻塞或有副作用的普通 open。可先 O_PATH 定位当前对象和类型；若需另开可读 fd，必须由绝对路径再次无链接打开，fstat 重新确认类型/身份，并说明如何避免检查至打开的设备置换。对 proc/self/fd 重新打开会固定旧对象，不能替代原按路径读取时点。不得缓存 inode、目录状态或字节。未解决特殊文件副作用即停在研究辅助件。

## 先证同一文件的换名边界

原先 is_file/resolve 后的 read_bytes 再按路径打开。构造受控 barrier：打开旧对象后、首次读前，独立进程原子换为不同字节同长同mtime的普通文件或将根换为含已改源的新真实目录。若旧实现在同一窗口按新路径读取并拒绝，而新读取器仍批准旧 fd，立即否证。对后续 SHA 后的重新 stat/open 不假定能抵抗 A→B→A。证明须指明可比的线性化点、实际 path lookup、可见变更和并发边界；若需改变旧异常/安全语义，停止此次候选。另测跨文件根置换、链接/魔术链接、叶/父同时错误、硬链接、普通同字节替换、缺失、非目录、权限、读取中失败、失败后短路以及旧12项。比较返回映射/拒绝类别和错误顺序；以真实文件事件同步，原 Path monkeypatch 仅验证旧包装，不得冒作新 syscall 的故障或成功证据。能力/语义未知一律不晋级。

## 另一可执行的高包络软件取证

若 fd 候选被否证，回到未改 worker 代码测 owned_wait 整个入口。复用 measure_live_guards 的真实 rev3 大行、lease、53项来源和 pending claim；分离同一次 WAIT 的四次角色源校验、四次租约、bootstrap/预算/claim 校验及调用者自耗时，按真实栈只归属叶段；以同进程的 active 为匹配对照。另以同一真实 SQLite/源树分别调用入口与其已经存在的子检查，只作时间归属，绝不删生产检查。两个独立进程各12次无包装/单点透传/定时延迟阳控，记录 CPU/wall、顺序、余量、原始事件、覆盖率和探针膨胀；核对四次来源调用各自的调用者、业务语义、变更可见边界。输出哪一边界足以覆盖一个 dt 及可证伪原因；无法区分时保留未知。此分支不给物理门通行。

## 完整性能与真实准入

仅全部差分等价后允许隔离候选与原始基线在等深等宽新目录 A1/B1、B2/A2 四个新进程作真实 complete active/owned_wait 对照，各12次无探针并另做透传与正控。核对所有源/导入及实际生成的两组53项 worker 清单、nominal 角色的真实派生指纹；若冻结资格不适用，只能用合法软件工厂新建双方开发绑定并标记开发范围，不能伪用旧资格。按文件证明53次真实完整读/hash，租约2/4、来源53/212与调用顺序；新原语用真实系统跟踪验证解析次数和 fd 释放，不要求旧 is_symlink 次数作为新证明。两对无包装 active 各净省≥4.167ms、WAIT两对均不退、空对照噪声<0.417ms、安全/发布/撤销与5/10/120秒实测均保留，才可另登记一次严格排重、无云无动作8步原生核对33.333ms和1:1。软件增益不等于达到绝对物理预算。原生阶段重新验证角色准入；本轮只写计划。

## 输入 SHA256

- 5bb66b38f49b9cf5a5214315ebb9497341f47f16dfa0efe43007c4598a520fe6  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/run-a1/result.json
- 6ccd135c829c862c38e84718d2816d271f717a75a70f13b1f90907bc77190b7c  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/run-a2/result.json
- 12d334ddaeb3811c6da008ed62077d9db5459d1ffb014d63de5fa312193d0077  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/run-b1/result.json
- 7cda57ffc0cdb6ec07749472a0843a5488caeeac8030a42e41a5734f907644ed  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/run-b2/result.json
- fcd8982f37896d42d823eae35166def889ec58378c3b447e28723a791de4a5b6  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/check-base/result.json
- fcd8982f37896d42d823eae35166def889ec58378c3b447e28723a791de4a5b6  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/check-cand/result.json
- 6d089328487117aa52e925d3e6074379d3b252baa05e7a748889728123621808  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/base-tests.xml
- efb4aa2d8282fe97f415c013ea57a766977fe430833be9ced64952fe4c21cede  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/cand-tests.xml
- 22b46e31905a01a058fc2a89101ca594e4561c6507754d13b126e85ea0d7dbb3  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/base-manifest.json
- 2eb8b6e33f7d5c4743b97fa7a1fadc06c97eff56d4d1575a66625e6c79e40b2a  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/cand-manifest.json
- 001898f5ce971ff9dd2164a8271ce8547a7f5b3ec5eb574c063d631aa15ed77b  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/candidate.diff
- f3b20c3f11b140b61641923ffabbc8b5d9b890157f60278d451b0e1f5d8fccb6  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-worker-ancestor-reuse-20261202/plan.json
- ba7e63ef36a510f7e376c0cbadd506505c55615a5c9d87d19c6728754bde905a  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-worker-ancestor-reuse-20261202/check_ancestor_visibility.py
- de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b  src/cloud_edge_robot_arm/vision/worker_owner.py
- 2c3d8a142239ef4799c60696f179201fcc70bbff3c46f3fcd92434e4248b3685  tests/test_visual_worker_owner.py
- 42fdefae6dff25d26e3ded9ab39c7910ee8116f4aed2e9d8f60eee23809e0933  pyproject.toml
- d152b660d23065a6fb368a9304700a9aedceb226a7e317b12cef615b5f82b27a  /usr/include/linux/openat2.h
- e34e39ab6237ba98b63d03e677f80c780c7416b9374b747f46c474d1920809fe  /usr/include/x86_64-linux-gnu/asm/unistd_64.h
- 37309b836068d23c588de699e3150d4081495e0e9d6f2da6a157ce9294246f10  /usr/share/man/man2/openat2.2.gz
- 9fd99cec2d36f1856cc32bdb4af51beb710223478af41b4f072ca995dc9d1b0f  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/measure_live_guards.py
- 0920e0b726774cd78d5e1e67f4c3d9c3f126f9be7ba74fa0a952f3889d9e37ec  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/role-probe-report.json
