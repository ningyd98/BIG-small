# v4 帧时序与旧图报告一致性

## 可复现分歧

普通同一步 post-latch frame 的真实观测 hash 等于已锁存状态。旧 v3 按同一步最后积分判定，除 terminal_snapshot_mismatch 外还会报 frame_render_pass_state_join_mismatch。当前 writer 第1356行和 reader 第488行均要求唯一固定理由，阻断已由共享核心支持的 after 和 overlap_post。既有参数化测试只覆盖共享核心。0524 尚未开始。

## 最小修订

仅改 v4 发布与冷读的版本一致性门。writer 将当场 validate_raw_episode_v3 的 view 及原 source inventory/observer 实际结果交给签封判断，缺 view、任何独立的来源失败、sticky mutation、observer 错误或采写失败一律不封。读取者从冻结 envelope/records 重算完整 v3 view，要求 raw-consistency 整份精确相等（包括全部计数、digest、scope）；raw-artifacts 严格核实际 schema 的 scope、status、完整有序 reasons 和两个 allocation 计数，并核媒体和完整清单。raw-artifacts 没有的字段不得合成。两层都单独核 ledger.observer_failures 为空及未发生写时漂移，即便 v3 本身已 INVALID 也要核。若 unchanged，额外要求旧 v3 COMPLETE 且 reasons 为空。若 latch，取消固定理由模式；以真正的两端状态、命令、顺序、来源、各帧和完整 v4 共享核心独立得出结果，不删减、放行白名单或比对差集来代替验证。封存成功表示可审计数据已保存，v4 COMPLETE 只由验真产生。

## 验收不变量

仅允许原计划三类共享分派决定版本差异：积分末态/实测终态关系，采帧所处状态，TERMINAL join 的状态与时间。其余完整来源、shader/pass 状态、相机全状态和媒体、动作、单步、因果与分配校验全部运行。跨界帧无法定位侧时给 INCOMPLETE；任一与两侧无关的真实损坏仍 INVALID。保持默认 v3 字节/返回结构、重复 flush 只读及 ONLINE_CED 未准入。

## RED 与 GREEN

在 tests/test_raw_episode_v4.py 新建 test_durable_frame_version_parity，分别构造 before、after、overlap_pre、overlap_post；用同一软件 recorder 正常 publish 到各自新目录并调用公开冷读函数，或若必须分拆，则 writer 用真实构造的两个报告、reader 用封存全图、共享核心测实际边沿，至少一份完整 after 经两端。先保存固定理由门 RED；GREEN 断言 after 的 v3 有两个真实理由、v4 COMPLETE，重叠两种载荷均 INCOMPLETE，且完整旧报告可重算。附加变更顺序/多删一个理由/改 allocation、漂移恢复、observer 错误、坏 pass hash、错误媒体/动作 join、假 terminal 时标，均精确拒绝。运行 .venv/bin/python -m pytest -q tests/test_raw_episode_v4.py -k "durable_frame_version_parity or joins_same_step_frame" 后复跑既有 v3/v4 和封存/变更全回归，保留退出与 JUnit。

## 原生边界

仅上述软件门与父轮全部条件满足后，允许已登记 0524 的一次固定无网限额运行。其预期采集只含停机前帧；即使双冷读 COMPLETE，停机后与重叠帧的覆盖仍只来自软件测试。本计划未运行试验，旧 0522/0523 不追认、不改消费者或正式 G3 分母。

## 输入 SHA256

- `d3541606bc6c45e91b32e1f4be34f1e5836c67ffb70ffb826636b2a1dc041e9a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-versioned-original-graph-20261205/plan.json`
- `d0706f1324f272c1a3d9fccb5e9ddacee002c7748cd979a31a9a7d3989529950`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-mutation-and-seal-20261205/plan.json`
- `79033bad4ee0170282b8ad37afcf5631c3a1c73a0750c9411dd5b1da2bda07b7`  `/tmp/bigsmall-g3-original-graph.7LKRIA/original-v3-baseline.json`
- `fe3f8ec5ccb981fec352e05108b21870b6af2928aa5de47ae4f9a092e794bb98`  `/tmp/bigsmall-g3-original-graph.7LKRIA/native_v4.py`
- `cb34401ce0602713d3bd4a1272b22df794455a1daba067d1155ba027f6e663e6`  `/tmp/bigsmall-g3-original-graph.7LKRIA/graph-peer-green.xml`
- `94f8649b3fab7730f1f587756f23fc713682d3113a77761624baf804bc83759b`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `474edd2f17ab644565710beaadfd9e4fd6cfa519f7ce4762637fbbc42e496332`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `9bc7c7d7dec74daaba6502d4e0e56aac3b8cacf64227b788c2d3140241b165bc`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/research/raw_episode_v4.py`
- `23883793846c938c5048c4e51f5f109ac9a6dbbb5a99a959d714de78d424afc2`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/tests/test_raw_episode_v4.py`
- `17294df36246e63e0dd46e4c95f9fad29785fa888e8c5a5711a1cff7a5771c2f`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
