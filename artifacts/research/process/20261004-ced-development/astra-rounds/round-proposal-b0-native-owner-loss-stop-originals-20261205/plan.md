# B0 所有者失效后的原始停机证据

冻结 serial6。cancel-b、release-lease-a 的 writer 已提交，episode 报 SAFE_STOP 成功、estop=true、零普通技能；终态分别 CANCELLED、FAILED，租约闭合，两个外层自然 exit 1。pilot_worker 在 run_visual_episode 返回后先调用 owner.check_active()，随后才有 lease 读回、stage 和 detached commands.json。拒绝后进入 shutdown，缺 commands.json，partial 为 INCOMPLETE。原 ledger 分别有734、810条边界；其 COMMAND END 仅含 operation_id、kind、phase、episode_id、physics_step、error、error_type，没有命令名或 accepted payload。先双冷对逐一同案已认证的其他原件查找原始操作结果；单凭 END 数目、episode 标志与历史九例无法补签。

若无法在同一运行原件内唯一绑定两个命令结果，采用新实验签代和隔离的只读观察 wrapper。优先在原 worker 入口捕获真实 preplan recorder 实例引用，原 observe 方法继续完整运行；仅在原 worker 已退出正常控制/完成 shutdown 后从其有界 rows 导出真实操作及原 payload，复核 observe 阶段传入对象已经脱离可变 backend 状态。无法证明稳定和完整则拒绝。禁止在 hold→estop 路径增加 I/O、状态读取、锁、计算签名或等待；禁止重新发送命令。保留原异常及父 wait、原 stage/live lease 条件。若后置导出故障独立记缺失，不覆盖原异常。独立命名 forensic-owner-loss-stop-v1，专用排他输出，不写回 commands.json、原 partial 或正式 case。

以已签名 manifest/worker、原 lane+nonce、job/run/worker/attempt/lease/episode、writer 签名提交及拒绝时序为连接键；区分 worker episode 与物理 episode，以真实 reset/绑定证明关联。外部在进程退出后对回执和工件作哈希封存。双读对完整有界操作序列和 ledger 逐行核 ID/类型/相位/步号/错误，检查 reset、无溢出或 observer 错误、所有命令不能漏记；恰两条接受的 hold_current_joints→emergency_stop，无普通命令，同物理步、末态 estop 为真、停后零物理积分。核独立真实两数据库闭合/取消或失败、原未采用、exit1 及预期异常链。丢尾、插入普通命令、改 accepted、重排、交叉使用 episode、停后额外一步、伪造终态或退出码都拒绝；只能证明本次开发负控。

新工具改变签名闭包，重签独立实验 serial，重新封存 repo/platform/tools，复核 55 源及签名、官方平台成员字节、实际模块/映射、写入和陌生加载负控，原 A 守卫在无网原配方获得闭包。仅 host 冷读且能从原件取全的分支可保留 serial6 的九例；如用新代运行四臂，须在同一新签代重新做全部十一种原生负控，九例旧双读仅作参照。先验证两种 owner-loss，再完成其余九项；相同工具/观测开销用于 A/B，封闭原重放、原活令牌和双锁、5/10/120 秒及时钟、取消/撤租/停机不变。缺任一项则四臂等待，不能拼代。无云、硬件、正式样本或生产源码改动。

## 输入 SHA256

- `af5d42920bd3af3833721c52cbba429c22dc547d8b0189b2d16477aa4654fc9f` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/registry-swap-b.all.reverse.json
- `f1b90000d03fc8feffa7b87bf7f1b0702a7240821e6b7910352955a9938896cc` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/old-generation-b.all.forward.json
- `008b7c96cb1be6b4df4a6decd1e401d7c4477625ae9e4fd4403ce40e96825b8b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/rotate-b.all.reverse.json
- `7c85dd3ea299d5278ab78c651b253395c54419630e54e1148ceda71fd33abc6d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/revoke-before-a.all.forward.json
- `49dcba5c1ce41fc8cd130ebcd115a8dfbe8a2f896bdc180bb542d06dbcad4d31` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/revoke-after-b.all.forward.json
- `abc6cd4031c68060c1d84bc1bc5319c29f407ed570206d91cd77ec2c921b2fd8` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/expire-b.all.reverse.json
- `d8a089b7c8e1e33ff14a9c1143939a2f19d2816f555eae50b5bbb0da66729d88` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/wrong-arm-b.all.forward.json
- `49dcba5c1ce41fc8cd130ebcd115a8dfbe8a2f896bdc180bb542d06dbcad4d31` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/revoke-after-b.all.reverse.json
- `7f46c17cb0ff2eca0429c228caaf1ada42e8931b67c2a143896f1b3cf4480517` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/wrong-signature-a.all.forward.json
- `7f46c17cb0ff2eca0429c228caaf1ada42e8931b67c2a143896f1b3cf4480517` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/wrong-signature-a.all.reverse.json
- `f1b90000d03fc8feffa7b87bf7f1b0702a7240821e6b7910352955a9938896cc` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/old-generation-b.all.reverse.json
- `008b7c96cb1be6b4df4a6decd1e401d7c4477625ae9e4fd4403ce40e96825b8b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/rotate-b.all.forward.json
- `d8a089b7c8e1e33ff14a9c1143939a2f19d2816f555eae50b5bbb0da66729d88` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/wrong-arm-b.all.reverse.json
- `54136426ab7a8f399914bd554c66a75ba5df0d118d0d3b9245cb7ff9940c10d1` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/job-db-swap-a.all.reverse.json
- `54136426ab7a8f399914bd554c66a75ba5df0d118d0d3b9245cb7ff9940c10d1` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/job-db-swap-a.all.forward.json
- `abc6cd4031c68060c1d84bc1bc5319c29f407ed570206d91cd77ec2c921b2fd8` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/expire-b.all.forward.json
- `af5d42920bd3af3833721c52cbba429c22dc547d8b0189b2d16477aa4654fc9f` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/registry-swap-b.all.forward.json
- `7c85dd3ea299d5278ab78c651b253395c54419630e54e1148ceda71fd33abc6d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/revoke-before-a.all.reverse.json
- `a4e938c8c9cf8c0df98ef7b489fb62e9c584d0f8abf646b67edf08e4ffb5e601` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification/read_native_token_control.py
- `7eb9da52f18db90376faf50c634c9d4d7214ba520ef7b4de32423fedffbe7f60` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/public/release.envelope
- `22303f04acc92ce4bdb27bf29a22b8ca71d8d87b5c6e7f9b480a0f077fd6cf15` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/launch_native_diagnostic.py
- `d1044fb56c0f926b8ca71d69cf5befc7c48af2aa1c2c7d4ff23462514fcaf31e` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/read_native_discovery.py
- `e5ab0a8a921e8a3630e8fcf6a6574dc3f1c162cf9ec416efdd2c2cc3af5dd8b7` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/release_contract.py
- `58b4bbed32a7eb97a4b896de32a2882559aa1b1c3080905680f5a570384789ca` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/launch_release.py
- `3af6619c98d3b328d6bb27574734a1865754eb8bd3b0954384ef2cd5bea3f6d8` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/verify_drain.py
- `21c327b5803ba8b10cd74d0b6ce14b0a31da10f2c8cdc47e1731857ccca595dc` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/verify_native_owner_rows.py
- `1b5a5e561979f34320a0c5dfff4a442fa78bc1411f9a74e7924fa5b1a414ac70` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/arm_authority.py
- `dfc9cfd87f3c12fee3acfdfb0f4399c181c536c528f9fbf620d94d947bfb9c45` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/profile_probe.py
- `e3eb3af633463bff814ee9fe376caf39f62f40b79b6833c6bdc1a7298e4e9d8c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/native_arm.py
- `5bef711910b959765671130d3c7820caaf2b918c1b474dc3a71f2a9046606832` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/fresh_arm.py
- `a018a79533ac81be296f60feeb25145d2487f3718bd594a03c6ba74439e1dca8` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/verified_worker.py
- `4c0154195b25afabcef385507d2f83c717f4cbf1a651b093eee18553c2ea738b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/native_arm_publisher.py
- `ce1840aec19876eddeb51ca355986894f1f340c823639c5f2d9391354f2e37ba` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/scoped_source.py
- `a5b11ebb2884e9f7fd42266d224a822aa416560ce93b1019c46fbdadfba6e4c4` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/arm_launch_protocol.py
- `460b720819a1402048fd0d7cd45bf7cd79210fcd6815cf7a5d80d1530e90a857` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/egl_probe.py
- `b3363b00fa7869bf288981a968b84c393db8a59bf638708f020abca37d453a9d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/tools/publisher.py
- `89a27e6806ffadd964b350f721ba9e7732076e3e4de8f2b5769f80422943d9a6` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/issuer.jsonl
- `9dbb13efdbad0cc7eea04dfdc4599dfe95ab9cb93b85163814db79f77774c0fa` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/host.json
- `51f834e9f6f42e66c3477fb441c7cb5a7bd29095c5f5c0d99b6a224dc9b4f48e` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/host-owner.json
- `2b151dcf120519b26c78b96ed0aa064669f34b4e888cdf5be15759483a857fc2` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/stdout.jsonl
- `b468536898543ca3e37736ffc202a8f71add326949a0d919cb63e9c3c5c5a622` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/stderr
- `316bfab2e1dbc2a9bd7165ee12eeb1de43d7f7fd7982c23fdd702a02252d31b0` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/case/episode.json
- `beabfafe0bf12ab82499fe0b1a1d5885bf641a8173b9462d71ea4f213dcf0f62` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/case/physical-outcome.json
- `5f4b341668c840f93f4391a863e5b4159fd009b97543c8163ddff9a0a8f636f6` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/case/physical-evidence.json
- `318f5123a9e716dfa264031c0c2d6e5b6fc3cc911c0adcde955e29a4865005e4` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/case/pilot-worker-source.json
- `3cabba3432f019aa154fdda345f8ece1bd000e0386d8f20d701f360561afd3db` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/case/raw_episode_v3/allocation-ledger.json
- `5f1b190c6b434a4f0c4bd16e9933a8899e2816b08027dacb3223486831a4da45` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/case/raw_episode_v3/raw-artifacts.json
- `d7a4a3902b3ba2294de39db02596b0d2a941123892bbf442bf97599faf3ef86b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/case/preplan-original-physics-v1/partial.json
- `f90b6eaf8d566262397af27ff779134bdbe996f38bcbfe78f8b7cb333d2a5c7c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/case/preplan-original-physics-v1/registration.json
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/worker-runtime/pilot-run-c6ed250bb27c44c6a1edeb95ebf37710/jobs.sqlite.publication.lock
- `743a1105624c7eee2df608c525fd9467c81baac82217a920ae20069b3fa422a2` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/worker-runtime/pilot-run-c6ed250bb27c44c6a1edeb95ebf37710/events.sqlite
- `d60f8a17d66444c44e4fc17252c0902690f4da874e3fd2782f274d144654009b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/native/worker-runtime/pilot-run-c6ed250bb27c44c6a1edeb95ebf37710/jobs.sqlite
- `75684a22308d9e77aa8450cb05461d32a7925f05a0d15d36060eaa282c8a390f` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/cancel-b/registry/live.sqlite
- `5149d9f4a1884867b2fc4404b8b64cc5834ad457656e61f98ab26387f9ba5bcc` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/issuer.jsonl
- `8d2733a82984db6d58de9d27ccff3f25ae8431e222cf3c915f505169ddffaa9a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/host.json
- `947cad15e3c00a46f414d6812feab8d99478cb21292870c15646ac48cbdbfb28` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/host-owner.json
- `466fffc90b8e2890e2a8b579570c16c871743874bd098ac0ff6ab88015bd2553` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/stdout.jsonl
- `079a0b52315b0d450f43790e9a4f0469decaea973e85b6578658dee5f48573fb` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/stderr
- `b919325b9687817ac3415548190c84fa99ad4fb9b1da9e807b6d0006a7abbf47` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/case/episode.json
- `52180eb3a110a1a3e9195aba30247921d137ffcb51eaf1a57ef9ce0ae85ab3d4` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/case/physical-outcome.json
- `962692513b998263aeae7089537f7c98b799bfb43b487417c41143210b8c8158` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/case/physical-evidence.json
- `a65d33ed996aa73973f2c271b2b74f11deccdda555fd7d224fca695955634825` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/case/pilot-worker-source.json
- `8b5999ce3f4818d08497363050e913b9bd11d4186c823dd2055e741761666b39` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/case/raw_episode_v3/allocation-ledger.json
- `8a0fe84404ae2cc4d0f075a717868c36635e21f3d7097e8db679074894ab91fa` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/case/raw_episode_v3/raw-artifacts.json
- `d7a4a3902b3ba2294de39db02596b0d2a941123892bbf442bf97599faf3ef86b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/case/preplan-original-physics-v1/partial.json
- `991212e7743913abd0492e3ac84c45e0dcab49cd95855b1cb0f48e6a94327a1a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/case/preplan-original-physics-v1/registration.json
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/worker-runtime/pilot-run-94afa095e7f64d1d99cc36f5e61c108f/jobs.sqlite.publication.lock
- `1f65c6f17fa0a85e105108107f663f0dbfe3f81f3f9647518002dfc6d13fb077` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/worker-runtime/pilot-run-94afa095e7f64d1d99cc36f5e61c108f/events.sqlite
- `7a92e0abb537784867032c06d606e02834f908d441fec60aab231ec5ecce5f25` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/native/worker-runtime/pilot-run-94afa095e7f64d1d99cc36f5e61c108f/jobs.sqlite
- `b523ad4e4a73f209c311de6275e277112ed949a4b32b19d588846c7d04cc89ac` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/native-negative/release-lease-a/registry/live.sqlite
- `e766114f4242528575f83c4c23effeb377b3869ca258cd6b18cf7b613de77320` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/source/src/cloud_edge_robot_arm/research/pilot_worker.py
- `c1572023c77c0bc7ca5fb6553b2fb8d6084ebe4f879fa29b52be05541f0cc4cf` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/source/src/cloud_edge_robot_arm/research/pilot_preplan_originals.py
- `716c8cdc18e1da9fe456d3d65cce23d374e0f38052b03aa9dc8f0b8324d05bf0` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/source/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py
- `69cbfd55c37c9dfd675bd0ecbaf50d7b178c77f442cd8735ec59c5b1b2ce9c64` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial6-owner-fixed/source/src/cloud_edge_robot_arm/simulation/mujoco/backend.py
