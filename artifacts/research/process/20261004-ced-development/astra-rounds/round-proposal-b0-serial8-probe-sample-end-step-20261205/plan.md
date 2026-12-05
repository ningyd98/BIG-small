# serial8 采样出口步骤读回

实际 RED 位于 summarize_profile 第57行。签名探针 begin 固定 self.sample 和起始 perf_counter_ns，finish 以结束计数 self.step 与 inclusive/exclusive 组成三元组。B1 bounded 结束于978；backend_step、wait_advance 的完整样本出口都是 [2,61]，其中 61 不在叶采样格点。native_physics 的前八步是 0..7。serial8 原十一项负控与已完成原生试次留存。

只派生私有离线 reader。先读真实 timing.events.bounded_started/done、各 batch begin/end、first_step/last_step 与原操作账本；校验时间包含、批序单调、实物理步连续、逐步核票、原首8状态和完整总步数。以真实首个 WAIT 物理步作零点，令 eligible(i)=(0<=i<8 或 i>=0 且 i%32==0)。bounded 的唯一入口为0，唯一出口必须等于完成步数；对 backend_step、wait_advance 按其冻结包装关系为每次实际调用映射真实 batch，按入口 eligible 筛选，再按原顺序逐项核出口索引（保留重复数，禁止仅检查集合或范围）。有提前结束或无法唯一映射时保留失败，不以 B1 常数替代其它臂证据。

父记录本身只存耗时和出口步，不能声称恢复独立绝对 BEGIN/END。用已有实记外层时间、真实物理 BEGIN/END 序与包装顺序核对；对同一对应区间作时钟精度与包含校验。其余标签逐行严格套用原格点及实际步范围，native_physics 的索引按序逐一等于0..7与32、64……小于总步数，无缺、无重复。原 exclusive 和 root 恒等、1ms 墙钟误差、bootstrap 及计数/最大值等检查均保留。

在派生内存夹具拒绝叶改为61、native_physics 缺一行或重复、父出口错一步/错批、交换父记录、伪造 inclusive/exclusive 或原始摘要。以同一已完成的原试次作正序和逆序两次独立冷读；从本臂实测批界推导各自期望，输出原 SHA、完整父出口序与叶统计。没有原件的臂保留待验。仅通过数据质量和可归因门后依父计划报告性能；不改探针、签名、产品、原读回或在途试次，不补跑。

## 输入 SHA256

- `ee92338334977f313e581880dabf23b7f344c55f6d882223a157a04e0eecf7fc` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/initial-profile-smoke.stderr
- `ed0e7270125edf539dc7d7fbf5a326b049321f887f5a59e47a1a0098cd03d13c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/read_residual_pair.py
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/initial-profile-smoke.exit
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/initial-profile-smoke.stdout
- `860b01d02015189fe945829ebda4b945e6a237f38d22c297d311608b967a840a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/initial-profile-smoke.py
- `2b2b620525a6f40b04069f07fc1f1d18a4e8b99cab0497a59aff2f11804a4451` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/performance_receipts.py
- `501e8f58a8d870a63a1581f637783b602376518983f1e3766b507f4dee607e45` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/clock-control.json
- `d542705d296906c9c50c430c500c32e1e7756ff0190e3ef35eb3a63665d50387` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/verification-serial8/admission.json
- `87693ba8fc7bde1647cfafc3a16284a20bff4c1bb10ed02e5e105d971a3e7e63` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial8/performance/B1-probed/native/residual-profile.json
- `28c6988afcc67151bad00a3e149aabdbd03acbc3c0d8d698e779ec10da59eb2b` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial8/performance/B1-probed/native/timing.json
- `a0ebd0dfc95df9a43da01de49b7b5c0b79cf355306b5b808137d60b2331af57d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial8/performance/B1-probed/native/fresh-source-checks.json
- `5eba411aed12b35a7c8f57fc5ef61b3ec81360201f9550413573dbc25c69bc2e` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial8/performance/B1-probed/native/case/raw_episode_v3/allocation-ledger.json
- `0188a294ebcf95169991e93407a1acdbe7f5386dd4a1fb7fb6b0ac0edfcdb4b3` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial8/tools/residual_probe.py
- `ba07a0839091d78d0aa7659b77f54c6a8dfab203c375a35203b85116d4aaee93` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial8/public/release.envelope
- `f202b378bbd5de015af1af6f501840ee1be9496444f44b53b08f373666b41aa3` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-serial7-wait-residual-attribution-20261205/plan.json
