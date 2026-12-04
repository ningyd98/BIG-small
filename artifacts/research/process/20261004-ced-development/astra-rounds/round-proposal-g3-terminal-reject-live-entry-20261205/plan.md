# 正常视觉入口拒绝离线诊断及账本标识唯一性

## 在线入口的静态反例

候选 _VisualEpisode.__init__ 校验同 backend/capture/robot，但没有拒绝已请求离线停机快照的 recorder。外层 run_online 提早失败时会将 policy.raw_recorder 交给 _safe_stop_with_evidence，先前 bind_worker_source 的拒绝只在较晚执行路径有效。预绑定 SOFTWARE_ONLY 的 slot 因此可触发同步 pre 读。此为静态路径，另存首次定向 RED、JUnit 及实际调用计数后实施。

## 入口修复

在具体 VisualRawRecorderV3 暴露只读 terminal_transition_requested，由构造时是否显式请求诊断预算决定，独立于 _identity、_terminal_latch_slot 和分配成败。原普通 _VisualEpisode.__init__ 在任何 worker bootstrap、初始物理读取、渲染、planner 或运行之前拒绝带该请求的真实 recorder，对所有正常 run_visual_episode 路径生效；保留原类型、所有者、默认 v3 与 bind_worker_source 拒绝。不能以 getattr(enabled,False) 或仅以 worker 已否绑定作为判定。此为启动准入拒绝，运行中的合法普通 SAFE_STOP 仍原样生效。

## 正常入口测试

通过原 run_visual_episode（不替换 _VisualEpisode）传同 backend/capture/executor 的实际 recorder，分开构造已合法 SOFTWARE_ONLY 预绑定、已请求未绑定、已请求但无可用槽三种情况。对 closed-loop worker 配方验证明确的启动拒绝，记录首次物理读、渲染、模型、技能、停机和订阅均零；测试不能因其他校验失败误绿。普通 recorder 以及无 recorder 对照沿原错误或成功路径，早期运行故障仍恰一次普通停机。

## 账本 ID 第二项修订

_verify_ledger 当前以 int(removeprefix(...)) 作字典键，operation-02 与 operation-2 可占同一键。先逐一审 typed COMMAND/CONTROL_APPLY/PHYSICS_STEP/ACQUISITION 的原始 ID，严格 ASCII 全串 operation-[1-9][0-9]*，限定在真实分配范围，原始字符串和数值都必须唯一；验证完成后才构造索引，同时核数目、连续 2..cursor、与全部 begin/end/帧一对一及原 RESET 分支。拒绝别名、同串重复、无前缀、空格、符号、Unicode 数字、范围错误和跨 kind 影射。用 0523 独立临时副本或由其解析出的 typed records 做针对性 RED；两种排列次序均拒绝，并区分哈希拒绝和真正的语义拒绝。

## 验收与交付

先核现有输入、保存两项各自 RED，再分别实施和回归，核旧 v3/普通 Workbench 及源域政策均保留。离线 0523 harness 的确替换 _VisualEpisode，已完成两次独立 COMPLETE 只证明软件原生线路；它不能证明普通 worker 的入口拒绝。新 reader 对原 0523 只读双进程复核、新输出目录及其自身摘要，原 source、manifest 和结果不可重封。无需再跑物理或真云；不得计入在线或正式 G3。正在运行的回归等真实终态另报，未预认通过。

## 输入 SHA256

- `061b4ea2efc3b9f64381d68605fb440a0a9e517e403eb5aeca082498552a88e4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-terminal-native-scope-20261205/plan.json`
- `2888409fa945684a76af37cf6cbef4e4884404574dbf3f15f21ae0f574e2c44f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-terminal-native-reset-capture-ledger-20261205/plan.json`
- `cd510d9f9d39f33988ab93ab43e49a59120d1b41ee2a9d862eac15c96a9002de`  `/tmp/bigsmall-g3-stop-transition.Vixthv/native_stop_transition.py`
- `092c1de95e2e555368a3713b7e569b70a6262df0ed6a6fdc83ea1d3031947bb5`  `/tmp/bigsmall-g3-stop-transition.Vixthv/transition-final.stdout`
- `654ee2a1393ccf3a55da0fd51f5e81859cf6d5b98ebc8429998233c77c5ecba3`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/src/cloud_edge_robot_arm/vision/execution.py`
- `f3ac58e99bf4320c424e8ee8c487bcb09baf82e2215cff1cd21d63ea789a1346`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `fab1d59ede11ca7adf096841760cd84e4491ebd966a31c8e5a9d948ce98de38d`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/src/cloud_edge_robot_arm/research/terminal_transition_v1.py`
- `b5005aa85c783b16d0d5b983dda5018f42e1ce2d9c661d7273b3279065168a9f`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/tests/test_terminal_transition_v1.py`
- `a871d6a780411ab80c6d71e1ec0e03563e84e04219f0da8025144238b81c27b5`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/tests/test_visual_raw_recorder_v3.py`
- `dbe2c2da57e22278aedb4a8cb4aedd2850663a0900598e6e2ea86ed2a8cf931f`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/allocation-ledger.json`
- `30fd72df3a84d24f98dcd575973e668ed74bc70949dba627dd3fe6236fe1bc35`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/raw-records.json`
- `176ed439902b6b5884c5878a92ad674ff01f938e190cd1da06178aa7381cc419`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/terminal_transition_v1/manifest.json`
- `2161fa84ecb63e6decd60146e4d4fd95876d0f0d5b50beec0be9959f80c60192`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/readback/verified-a.json`
- `2161fa84ecb63e6decd60146e4d4fd95876d0f0d5b50beec0be9959f80c60192`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/readback/verified-b.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/readback/verified-a.exit`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/readback/verified-b.exit`
- `9dbc356a2001ce193e6a5c7930aadb6dab3f47ff52f4f285998a308e73e82dc4`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/readback/reader.sha256`
