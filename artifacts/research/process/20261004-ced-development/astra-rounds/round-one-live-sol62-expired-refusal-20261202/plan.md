# 真实 Sol 过期建议拒绝与停稳终态验证

制定模型 gpt-6.2-astra。本轮仅制定计划。

已有一次真实 Sol 建议于首恢复派发时云帧年龄 6.211 秒并成功执行，真实过期拒绝尚无证据。目标是隔离 MuJoCo 仿真中一次真实云建议在原安全入口被拒，并实测末态。

仅本轮派生 runner 与独立读回，最小复用 run_prefix 既有机械 hold、顶视图、云 provider、活动窗口、VisualRepairIntent、merge→check_age→pair.require_age 及 finally 收尾。不得改旧 runner、合同、时钟、帧时间、10s/5s 限制、原 60s 恢复上限。禁止正式 G4、真机和第二次真实请求。

新私有隔离命名空间；先用原离线 fixture 完成无网络真实墙钟延迟预演、真实机械臂停稳及冷读回，核对零 provider 调用、无 paid.claim。复核全部输入 SHA、实际运行源和独占锁，复用既有 host EGL 设备资格流程，核对真实 renderer、vendor、节点及顶视分辨率，拒绝不符回退。复核实际模型、无 SDK 或传输重试、预算一笔、磁盘和超时。

沿 move_above→approach→grasp 机械停稳，验证闭爪持物和速度阈值，复现原缺失快照导致 SCENE_MISSING 且 lift 无动作，故障后再次验证停稳。真实顶视采集、绑定 episode/command/version/观察哈希和授权后缀；正常真实 GPT-6.2 Sol 双图及 VisualRepairIntent 请求。新 paid.claim 原子 O_EXCL|O_NOFOLLOW 先登记并 fsync 后发送，绝不读取旧 claim 作为新授权。一旦占槽即冻结，超时、进程丢失、解析失败均不补发。记录实际收发 UTC/单调时刻、脱敏 wire、model、request id、tokens、账本；禁止打印凭据。

原 TTL 从请求帧 captured_at 计到原门的真实 UTC，另算 API 往返，单独报告回复是否在 10s 内。返回即存原始回复并验证 schema、绑定和合法授权后缀。若合法答复自然到达时云帧已过 10s，直接送本地审查；仍有效则在恢复派发前保持停稳，用真实单调等待至云帧年龄约 10.5 秒，再立即采集独立新本地帧、验证位置/持握/速度与视觉。记录等待起止和实际仿真物理步，不把暂停算持续执行。旁路记录原 merge 中 check_age 调用的同一真实时间与两个 captured_at，不替换判断。免费验证后付费最多一次。

传输错误/超时、其它先行拒绝、失稳、非法建议或本地帧亦过期如实分类冻结，只记录受控负样本；仅合法云建议、有效新本地帧、原门真实抛出 CLOUD_REPAIR_EXPIRED 才能证明特定阈值。保持原 60s 边界。正常原 runner 若在 merge 前后丢失记录，只允许在派生 runner 加无副作用事件落盘和 finally 快照，拒绝后禁止后缀 dispatch。

记录停稳前后、故障和拒绝的命令标号、执行器/动作回执、shield；分别统计失败的预派发 lift、安全 hold，以及真实恢复后缀，目标为恢复派发零次。原 finally hold 并稳定 1.2s，采集真实终态 RGB-D、关节速度、夹爪接触、逐步物理与最终物块 xyz，按区域几何和实际放置/释放条件判定。若仍闭爪则记录持物；未在目标区或未释放不得算完成。

两个独立冷进程读取冻结 raw，独立核验一笔真实请求、真实模型和图片绑定、动作有序、云帧 >10s、本地帧 0..5s、真实拒绝、零后缀派发及末态位置。派生副本负控覆盖错误年龄、过期本地帧、错误绑定、重复请求、插入恢复命令和伪造放置。保存 stderr、exit、请求次数和失败；报告区分真实网络耗时/受控等待，开发验证/正式验收。仅按交付边界提交派生报告、推送并核对三方 SHA。任何新根因先制定下一轮 Astra 计划。

## 输入 SHA256

- `a7280b3679966956102cb401951289a7599be2fe5a9fdcd503b09f147e0b744b` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/test_prefix_gate.py
- `0b82dce9eeb72dd918fb13bc436a8cda59f09c750cb7464ba8ef551cab041b9d` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/run_prefix.py
- `d9e44c580421979eb000484a7b4618081bac7bbe3ef20f2ae2f4727baea7e581` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/read_prefix.py
- `460b720819a1402048fd0d7cd45bf7cd79210fcd6815cf7a5d80d1530e90a857` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py
- `b7e0a502a17a4318d81f3cdde9d295e8c303c7dba54af4c936903a7c61f17fca` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/independent.public.json
- `15cec686f717a38cd8668724b1a701656c9d770533d274fd6a70e0e06f900885` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/qualification.public.json
- `ca45ecf83da6fa7439f9db85cc0a3175ec94c1f21258c3ae9241754a4349d8bc` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/plan.json
- `242846d32414471a1ac7b40df35a021e9ea85c29d25a04cf47a98f672834885d` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/step-report.md
- `579102d46cefb615ba3f557fb38bbc4f3f892e5f48bb9db48c96b508970358ff` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-paired-development-20261201/run_pair.py
- `e7d2ee3bbdda3021af9d55ab2c04ed11f3f46499b3d5143f01ae3c5876b4a91d` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-prefix-paid-egl-20261202/plan.json
- `732ec8dfb5014ddbedf6b4137f08c59414aa97efc4ca57d68351dfa3c6d7f062` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-grasp-prefix-01/paid.claim
- `b7e0a502a17a4318d81f3cdde9d295e8c303c7dba54af4c936903a7c61f17fca` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-grasp-prefix-01/paid-egl-02-a.json
- `b7e0a502a17a4318d81f3cdde9d295e8c303c7dba54af4c936903a7c61f17fca` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-grasp-prefix-01/paid-egl-02-b.json
- `74ec1cb982bb7ffcc68855abd4036bd8b2b55c84f67fcf522a5d30a8b5462442` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-grasp-prefix-01/paid-egl-02/raw/result.json
- `0b11e0cb8906d3fdb9a11b027449f8b8384762c2a07b667a7c82cda9d9943937` cache/research/proposal-all-tests-sol62-20261130/g4-sol62-grasp-prefix-01/paid-egl-02/raw/commands.json
- `6d51ac23443cc678b713c1959a3d8d51650a5acc8ee09db2892a05034d377e82` src/cloud_edge_robot_arm/cloud/replanning/role_visual_repair.py
- `34a9b52b77343cbe7dc7d9bd667dbe00fb3d03317bf85f5ee274d2af2df1a80c` src/cloud_edge_robot_arm/cloud/replanning/merge.py
