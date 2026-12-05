# serial7 WAIT 剩余墙钟归因

同代 A1/B1、A2/B2 分别省 6.785/6.879 秒。B 两臂均有 973 个 WAIT 步、4.054s 仿真，耗时 16.567/16.471s，即约 17.03/16.93ms 每步（交付墙钟含非步内开销）。与每步 4.167ms 的目标尚差约 12.86/12.76ms。新鲜核票每次中位 3.37–3.40ms，约千次；中位乘次数仅是量级估计。单独消掉票也不足以实时，现有数据不能排其余桶的主次。独立 A0 为 985 步/19.469s、rate 0.211，缺少配对投票装置，不能把 A−A0 都归给签发或读库。

阶段一仅离线：逐臂从现存 timing/episode/source-check/操作记录还原请求提交、草案首可见、调用者交付、WAIT 各批和 stop/lease 关闭边界；列每批墙钟、模拟步数、调用数、实测总和、最大值，区分批内/批间及并行回包时间。以首 8 步完全相同的物理哈希、步号、操作序和相同检查点作公平比较；其余按共同阶段分层，保留完整实际分母。回算原四臂公开读数；旧 35f5 归因仅用作假设，旧 strict replay 为零要在新代独立核。

阶段二预登记一个仅用于诊断的新私有签代（若新探针进入受签闭包），复验签名、只读平台及原安全门；同一工具、同一个签代和固定 worker、同 984587 冻结草案/种子、120 settle、软件 EGL、原独占锁、干净新 SQLite 和试次，串行 B裸/B探/B探/B裸。两组倒序位置差给出真实探针扰动；A0 与 A 使用上轮同定义交叉校准，若需要确认 A 独有角色成本，在同签代独立追加 A裸/A探 的两次反序对照后才作跨臂归因。探针不改变调用返回、次数、先后、异常或睡眠。保留热路径逐步检查；内存预分配整数计数和 ns 累加、首8步与固定每32步采细分，按臂结束后刷盘；抽样数据标注抽样率，禁止外推为精确总量。

分桶先沿真实调用栈登记同步所有者：FreshArm.check 拆新鲜 registry 验票与 SQLite owner 查询，另外识别外层 check_active 的作业/租约、取消及 claim 读，区分 _initialize/schema、connect、query/fetch、快照/角色的设备源/RoleRuntimeBinding 内外检查、bootstrap 命中与真正解码。独立包围 backend.step 和其内 mj_step/contacts、安全或状态观测、缓存 RGB-D/显式采集、operation observer/raw evidence、归档；区分积分与渲染。按同线程嵌套栈扣除直接子时长；异步返回只在其线程另计，时间并集与真实墙钟核对，无法细分者留 residual。记录每桶次数与 p50/p95/max，分别报告未分类、setup/teardown、批间与停机，不对 SQLite 和调用方重复相加。

预登记选择门：两次配对中候选独占可节省的每步量必须同向，并各超过 max(两对绝对探针扰动、时钟空对照误差、1ms/步)；两桶差小于该噪声就并列。若未分类量大到能改变排序，先针对未分类拆一层。对任何候选先给乐观上界及达到 4.167ms 仍需的其他独立预算。仅允许可逆的私有候选测试；若是纯转换/序列化，要求差分逐字同输出及相同即时检查，若是同步多库检查，先证明同一事务与原观察点、原失败/顺序语义，再考虑版本化只读发布协议。历史真实 SQLite 换库已证少一次 _initialize 会漏修旧库迁移行/索引且错过坏库拒绝，禁止合并新读、持久连接、跨步缓存或延迟观察来宣称等价。

决策与资格：独立按正反序冷读并比对 source graph、owner/token、每步检查与原始积分、真实 writer 撤销/取消/撤租/换库/过期等号、hold→estop、零停后步和零普通命令；复验十一项负控，保持本地5s、Workbench 10s、原120s。扰动改变终止原因或首8步身份则保全失败，只发布诊断；新根因另案。即便微观节省可重复，后继仍须无探针同代 A/B/B/A 两对均达到实际 1:1、8步≤33.333ms 并各过适用 TTL、安全、闭包门，才能提独立正式路径复核。正式另需认可发行/登记、完整 producer/auditor 与真实采用证据，本轮零正式样本、零付费，不把冻结回包或失效停机算任务成功。

## 输入 SHA256

- `5008a6726c4b569ee070cecead46185b4bb16cd3c9bf41947b5752d37e7bf5e2` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/expire-b.forward.json
- `5008a6726c4b569ee070cecead46185b4bb16cd3c9bf41947b5752d37e7bf5e2` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/expire-b.reverse.json
- `6b0f9f5a9c64126fae00e227addca1bcebec4176e8acdab7efa232184819f8f1` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/four-arm.forward.json
- `6b0f9f5a9c64126fae00e227addca1bcebec4176e8acdab7efa232184819f8f1` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/four-arm.reverse.json
- `a704f3d74beff88d6222485b8aa5ee86f0444e3d2465d54e639a9e9414dbbc49` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/hook-cost.json
- `6c235b7a26b3d68b26e2b99dc5d8bd9129985e84335d458e6a46b1791484f171` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/job-db-swap-a.forward.json
- `6c235b7a26b3d68b26e2b99dc5d8bd9129985e84335d458e6a46b1791484f171` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/job-db-swap-a.reverse.json
- `94e2b275537d2d15fa7c118e84f1c0b3a5ebf7f73a0560846507840001d326e7` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/old-generation-b.forward.json
- `94e2b275537d2d15fa7c118e84f1c0b3a5ebf7f73a0560846507840001d326e7` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/old-generation-b.reverse.json
- `2002f862d90a3e5ac67e23e66cdc17913aa3ed9c28e7d1fd8445d9202b0e5254` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/owner-loss.forward.json
- `2002f862d90a3e5ac67e23e66cdc17913aa3ed9c28e7d1fd8445d9202b0e5254` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/owner-loss.reverse.json
- `3b4f7e0fb9afb22919c82796c50db7da9c6b135d3488b6b8679fe53e3a0468cc` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/registry-swap-b.forward.json
- `3b4f7e0fb9afb22919c82796c50db7da9c6b135d3488b6b8679fe53e3a0468cc` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/registry-swap-b.reverse.json
- `4177a5a4b44fd95fa3d4531e13328f41ffaea3ffd43b7beb5f4b392ef58f8d6b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/revoke-after-b.forward.json
- `4177a5a4b44fd95fa3d4531e13328f41ffaea3ffd43b7beb5f4b392ef58f8d6b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/revoke-after-b.reverse.json
- `92f7a4c93d19042e4b0823d5e8d0e8cf61aca3ba9c4b0b15c4055baaaf69e2e2` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/revoke-before-a.forward.json
- `92f7a4c93d19042e4b0823d5e8d0e8cf61aca3ba9c4b0b15c4055baaaf69e2e2` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/revoke-before-a.reverse.json
- `77fd0735b49ac5f61b55ba2516bc9928c2e155c627866347f9fe7989653ede9c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/rotate-b.forward.json
- `77fd0735b49ac5f61b55ba2516bc9928c2e155c627866347f9fe7989653ede9c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/rotate-b.reverse.json
- `e4e080712b3b5a8a9b17f3f6c928589844f9f7ed0caf7f48786cfa4e7926fb10` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/wrong-arm-b.forward.json
- `e4e080712b3b5a8a9b17f3f6c928589844f9f7ed0caf7f48786cfa4e7926fb10` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/wrong-arm-b.reverse.json
- `19e7f91f374de68398ca51e2dacb9c00ff62e5723fa31dcff8480b27bedbd873` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/wrong-signature-a.forward.json
- `19e7f91f374de68398ca51e2dacb9c00ff62e5723fa31dcff8480b27bedbd873` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/wrong-signature-a.reverse.json
- `d82a4f31e4e50b570be64c29c1a680c001ed4ca21437de4be299b2b687824aaf` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial7/read_performance.py
- `1b0b617ad0456e0cab2026828022fd7d1d11403895e4296cc4732c82e227d89c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/public/release.envelope
- `fe31bf53e4cf6c500a3f9e5af9cc7db136e05d338fa9bc4ec980a3310cfb703a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/cold-a/manifest.json
- `f24c9c15575c255d32103c7284cf18d14ce3c21dea1353a70114964d911da3c0` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/cold-a/platform.json
- `7d0f52a961c6dcea610eeb4da85a1cc71fce206c545b8bf8e29db98c56328e5d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/serial-order.tsv
- `1b5a5e561979f34320a0c5dfff4a442fa78bc1411f9a74e7924fa5b1a414ac70` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/arm_authority.py
- `a5b11ebb2884e9f7fd42266d224a822aa416560ce93b1019c46fbdadfba6e4c4` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/arm_launch_protocol.py
- `460b720819a1402048fd0d7cd45bf7cd79210fcd6815cf7a5d80d1530e90a857` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/egl_probe.py
- `5bef711910b959765671130d3c7820caaf2b918c1b474dc3a71f2a9046606832` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/fresh_arm.py
- `22303f04acc92ce4bdb27bf29a22b8ca71d8d87b5c6e7f9b480a0f077fd6cf15` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/launch_native_diagnostic.py
- `58b4bbed32a7eb97a4b896de32a2882559aa1b1c3080905680f5a570384789ca` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/launch_release.py
- `e3eb3af633463bff814ee9fe376caf39f62f40b79b6833c6bdc1a7298e4e9d8c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/native_arm.py
- `4c0154195b25afabcef385507d2f83c717f4cbf1a651b093eee18553c2ea738b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/native_arm_publisher.py
- `97019292cafdcafb72357a73eb34a657ebb6df7869400744808f9137ece182a7` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/owner_loss_witness.py
- `dfc9cfd87f3c12fee3acfdfb0f4399c181c536c528f9fbf620d94d947bfb9c45` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/profile_probe.py
- `b3363b00fa7869bf288981a968b84c393db8a59bf638708f020abca37d453a9d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/publisher.py
- `d1044fb56c0f926b8ca71d69cf5befc7c48af2aa1c2c7d4ff23462514fcaf31e` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/read_native_discovery.py
- `e5ab0a8a921e8a3630e8fcf6a6574dc3f1c162cf9ec416efdd2c2cc3af5dd8b7` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/release_contract.py
- `ce1840aec19876eddeb51ca355986894f1f340c823639c5f2d9391354f2e37ba` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/scoped_source.py
- `c404037f49961aa3150cf48b6cdd3630183808ade471a1252336b771bfa92ab9` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/verified_worker.py
- `3af6619c98d3b328d6bb27574734a1865754eb8bd3b0954384ef2cd5bea3f6d8` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/verify_drain.py
- `21c327b5803ba8b10cd74d0b6ce14b0a31da10f2c8cdc47e1731857ccca595dc` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/verify_native_owner_rows.py
- `754c7c5b36b53b5fecea128684a1a64ab9a881a2072d134fcfc4b84792680449` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/A1/host.json
- `99b77389b1b347cbab62f2261495e261c488237b7e011f14841a01191f5e0cb5` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/A1/stdout.jsonl
- `a80087125532165c47a96364a5b76ed6e9f6cdab6d22dc7b6c605777b07d2995` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/A1/native/timing.json
- `e61af81f7a0b72794533d832156fadab35a55d512b44eaec8aa1e5fea922c1bc` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/A1/native/case/episode.json
- `cceecb3d283e83754c4559abbdaa211878f6f5087a69ed45edfde40f9783fafa` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/A1/native/case/commands.json
- `415522deca8af50db7ef2b08a20c12ca2bff1d56107da8ab375a91d6d7bd7f2c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/B1/host.json
- `7569bef9ac3db338820cdd66d562c160d0c90d4d393fd54fb0c20828bd827558` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/B1/stdout.jsonl
- `40fa8227b4e7399b96cb9ce8a7e1ee406a10fa3fcb5418e0356886c502c4a9f4` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/B1/native/timing.json
- `5082abd098cf3ff19d15804171b5d8294a8e0797a212ac229e5ca8acf2699055` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/B1/native/case/episode.json
- `c8e67d7d8b8fb864ae9c712bfc22c7d03fe9550c476c7fef55369c99d41b697c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/B1/native/case/commands.json
- `07c5cdc64db380d9b7da50d7feab3889d2617c9e3e5fb30f81d0e371694aa4cf` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/B2/host.json
- `62d7306b950f2bd896151ed342a35e560df5bffd6f13825235ed2f87258bf65f` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/B2/stdout.jsonl
- `178aee6bb752308d5e5a543874a2f5875fac0f17f144b70cd49a942a7ab40f4c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/B2/native/timing.json
- `fb8580cd2fbae721aa940e93ce4a9da3e91cb439006df7ef784948471ed3c91e` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/B2/native/case/episode.json
- `ddd05a84911cf555903358e491fdd121e2435181bf0a848984ddc40be951f90e` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/B2/native/case/commands.json
- `f94d44234ca85ba3b452bec6899bd018f5948a20096d3c9a45f4b6c674264f58` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/A2/host.json
- `59766f43fe34acd8d27ec125d8a1063b3b23e2c7cb1fcbc10e718231add94844` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/A2/stdout.jsonl
- `0cb8daa7a11376c8a8f9017c9fbbde7c07d1b0d148a2e934fe2e5308735d2c33` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/A2/native/timing.json
- `fa335a9a3aaf90efafddffd319080d2e87a837b78cc1929124227c67c557bd88` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/A2/native/case/episode.json
- `83e5e20f08d2edc062867c99f03c343b16fb5fbf1441d7df71a84dc9fb9ffe5a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/performance/A2/native/case/commands.json
- `f0157cd2b17835726677a5b4209a941267cc5748357bfdb7d6ee0b6f05590029` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/source/src/cloud_edge_robot_arm/vision/worker_runtime.py
- `716c8cdc18e1da9fe456d3d65cce23d374e0f38052b03aa9dc8f0b8324d05bf0` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/source/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py
- `a311743beb405c8bf3ff406e48084ebc1754b388c6c7639ff00517753d36116b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/source/src/cloud_edge_robot_arm/vision/execution.py
- `e766114f4242528575f83c4c23effeb377b3869ca258cd6b18cf7b613de77320` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/source/src/cloud_edge_robot_arm/research/pilot_worker.py
- `03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/source/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
- `c3bb9fd43999574d0bdef56bc27874d980cb09e88aabb8dba529c2a122c73f69` /tmp/bigsmall-b0-native-release.0declK/final-forward.json
- `c3bb9fd43999574d0bdef56bc27874d980cb09e88aabb8dba529c2a122c73f69` /tmp/bigsmall-b0-native-release.0declK/final-reverse.json
- `2d3419909ae43e929deef99461a654b50d720d70f967151ba3901df29369032f` /tmp/bigsmall-b0-wait-job-read.bGDfIs/verified-control.json
- `da8668a83e8f41324516a3d4c90b02eb4fa66ae60ccff3b1d54410cc39a45732` /tmp/bigsmall-b0-wait-job-read.bGDfIs/verified-candidate.json
- `f96fd104582538eee55cca9c5b382f596f35ca1679c5e10f98c20a132b1c89d6` /tmp/bigsmall-b0-wait-attribution.cagVJa/wait_probe.py
- `3efdae1d9e9b46efb57529cea2bbc384bbe89c61be87dab773b325c8d4d8c9cd` /tmp/bigsmall-b0-wait-attribution.cagVJa/native_with_probe.py
- `47b5fe6708c1c87070391c870c7f3dd8a0dc9bc7bc03278fafa51f7b1229277f` /tmp/bigsmall-b0-wait-attribution.cagVJa/cold-forward.json
- `47b5fe6708c1c87070391c870c7f3dd8a0dc9bc7bc03278fafa51f7b1229277f` /tmp/bigsmall-b0-wait-attribution.cagVJa/cold-reverse.json
