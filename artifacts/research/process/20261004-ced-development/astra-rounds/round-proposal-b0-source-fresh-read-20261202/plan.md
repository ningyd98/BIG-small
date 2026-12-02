# B0 无链接定位与按当前路径重新读取的差分计划

GPT-6.2 Astra · 9447173fe9052e0cbe15bae6d2a61472bae214ad

## 现场

真实 NO_SYMLINKS 对 leaf/ancestor link 均 ELOOP，O_PATH+fstat 可识别 FIFO 且 fd 关闭。旧 fd 对同长同mtime文件或其父目录换名会误收旧内容，原 fresh Path.read_bytes 两种均拒绝。双进程 owned_wait 65.655/65.960ms，active约19.3ms，policy约49.7ms，optional约18ms。实际 owned_wait 的3次 check_active 和1次 _check_optional_sources 各自重新检查来源及租约，另有两次真实配置读取。带包装的每次角色/租约约10.3/3.4ms，只作归因。祖先对象候选未过双门，继续使用原始树。

## 隔离候选

先编译现有 source_locator.c 为研究用小库，固定编译器、参数、二进制SHA、errno传递、架构与加载路径，禁从可写搜索路径隐式加载；评估包内可维护的可选适配器与无依赖旧分支。在互相独立等深导出树，仅等价更换 pin_worker_source_inventory 的逐文件预检；保留根和全部映射/required/name检查及先后顺序。仅对绝对规范已核根下的非空普通后代组件启用，须可逐组件证明无 .、..、空、嵌套分隔/绝对重置及词法逃逸。原 root 的 resolve/symlink 检查保持。每文件重新用完整绝对路径 openat2(AT_FDCWD,O_PATH|O_CLOEXEC,RESOLVE_NO_SYMLINKS)，fstat 当前对象，finally 立即关闭；regular 成功才进入原普通绝对 Path.read_bytes 与完整 SHA 比对，不用旧 fd、proc fd 或跨文件 root fd。非 Linux/能力不可用及任何可观察失败、特殊文件、含糊路径均直接走未经简化的完整旧逐文件路径。对 errno/失败后状态已变化的 fallback 特别做反证，不能把首次失败无声转成成功。不能把 locator 的瞬时成功当成将来打开的路径证明。

## 必须先反证的窗口

旧有 symlink 扫描→is_file→resolve/containment→fresh read；候选 locator/fstat→close→fresh read。保留相对检查点，不把新实现减少的检查当作已经证明等价。正常文件预检成功后、原 resolve 之前，把父目录替换为指向注册根外的 symlink，外部文件与原内容相同：基线若在 containment 拒绝而候选 fresh read 接受，则本候选失格。优先预先登记最窄修正分支：保留原 is_file 和 resolve().is_relative_to(root) 于原逻辑位置，仅替代逐组件无链接扫描；如仍存在不等价则停止。另测目标和父目录换成同长同mtime新内容、相同内容普通文件、同树及跨树链接、真实根替换、悬挂链接、文件丢失、非目录、FIFO/权限、..、文件读异常、A→B→A、失败后恢复和跨文件变更。用真实两个独立进程与屏障，在定位前/后、原 containment 前/后及 fresh read 前明确换名成功时间。保存两实现的相对阶段、inode、传递的错误和拒绝顺序；区分两者共同已有的检查后读竞态与新增放行窗口，不能以有限测试宣称抵抗任意竞争。若任一同一条件出现新放行或无法界定等价则停；测试用普通文件和受控短时限，避免阻塞 FIFO。

## 合法绑定与实际性能

核实 root 9447173f 的源码与实际导入。两真实树各自生成完整53项清单、所有助手代码/二进制单独纳入来源证据。若 native helper 位于安全决策链却未被权限来源与包完整性覆盖，只可报告研究测量，不能产品/物理准入。不得构造假 nominal 指纹；原绑定不能覆盖新树时用经正规软件工厂产生的开发绑定，后续真实资格独立。通过基线各44节点及12场景与新增并发反证后，在空闲 CPU 上 A1/B1、B2/A2 四个新进程，每个原入口12次 direct，另行 trace、正负控、空包装。每次 active 53内容实际读取/SHA和2次真实租约，WAIT 212/4、四个来源与两个配置读取全部原位。核对完整状态、资源释放、失败时不发动作。两对未包装 active 均至少省4.167ms、两对 owned_wait 均不退、噪声<0.417ms，记录绝对时延及差。若修正分支被采用，先单独封存原候选否证，使用全新前缀；不可测后选较优方案。

## 若文件候选不可行

下一项具体候选为缩小 assert_owned_plan_wait 末段对真实 bootstrap.to_payload()[pending] 的全行反序列化。先通过实际行来源和实现审计确认同一已严格验证的不可变快照有等价只读 pending 投影；对 _check_optional_sources 的 bootstrap.definition.verification_limits 同理单独计数，选可定位的冗余投影作为唯一变量。活跃/终态/旧行/损坏/并发更新/claim更换的真实 SQLite 对照中，仍在原时点重新读 bootstrap、所有 job 配置与来源，保留全部4次 lease/role 和末次 check_active。先比较完整 WAIT 未包装端到端，报告该 WAIT 专用候选对 active 预期无改善，不得据 WAIT 收益宣称已过 active 门或推进原生；若实现已无冗余或其耗时不足则封存。

## 验收范围

本轮只写计划。实施先复核输入、CPU独占、源树差异和原件保留；软件运行无云、无物理、无命令。原5/10/120秒与1:1不动。只有来源权威、软件双门和安全均有证据，才另行登记独立8步物理复核33.333ms预算，禁止跳过原生或代替正式验收。

## 输入 SHA256

- 9888718ef968284fade6dc95d4f6cc4a62b20f1afa77a6eef5c0d33e956cd7bc  cache/research/proposal-all-tests-sol62-20261130/b0-source-lexical-open-01/controls/result.json
- ce8f11272d60ef878b6b608a06415b3d9a729d40c6e3965b3dece52127606d25  cache/research/proposal-all-tests-sol62-20261130/b0-wait-boundaries-01/run-a/result.json
- 377a8521aafc96aa595e015234e3c0fb9ac5688772d8b2ab97f5deed83aebb3e  cache/research/proposal-all-tests-sol62-20261130/b0-wait-boundaries-01/run-b/result.json
- 59b7a3b12a0eff625f5095c3941e5673b97c47eba6a10064fdc8b3ded7cdcf4b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-lexical-open-20261202/check_source_reopen.py
- b990b3661e39f0c138771a9c467e6f6742ab7d8365a11b750f531805642c78ca  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-lexical-open-20261202/measure_wait_boundaries.py
- dcaca47a6198659c86a26cec149b9f298ffb3194a466e28c54ddc2f88a607621  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-lexical-open-20261202/source_locator.c
- 3058768841ecec4626d6755d30fad2d2ff2e1f9ebe34d0381364724cbe0c7a37  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-lexical-open-20261202/plan.json
- de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b  src/cloud_edge_robot_arm/vision/worker_owner.py
- 77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80  src/cloud_edge_robot_arm/vision/worker_runtime.py
- 2c3d8a142239ef4799c60696f179201fcc70bbff3c46f3fcd92434e4248b3685  tests/test_visual_worker_owner.py
- 5bb66b38f49b9cf5a5214315ebb9497341f47f16dfa0efe43007c4598a520fe6  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/run-a1/result.json
- 6ccd135c829c862c38e84718d2816d271f717a75a70f13b1f90907bc77190b7c  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/run-a2/result.json
- 12d334ddaeb3811c6da008ed62077d9db5459d1ffb014d63de5fa312193d0077  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/run-b1/result.json
- 7cda57ffc0cdb6ec07749472a0843a5488caeeac8030a42e41a5734f907644ed  cache/research/proposal-all-tests-sol62-20261130/b0-worker-ancestor-reuse-01/run-b2/result.json
- 0920e0b726774cd78d5e1e67f4c3d9c3f126f9be7ba74fa0a952f3889d9e37ec  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/role-probe-report.json
- d152b660d23065a6fb368a9304700a9aedceb226a7e317b12cef615b5f82b27a  /usr/include/linux/openat2.h
