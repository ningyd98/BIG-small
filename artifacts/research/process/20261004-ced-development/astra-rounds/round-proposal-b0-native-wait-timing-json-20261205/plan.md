# B0 原生等待计时的 JSON 读回

原 driver 在 run_pilot_visual_worker 返回且同一响应夹具恰调用一次、executed_actions==0 的断言通过后，json.dump 序列化 result.outcome 内 datetime 抛 TypeError。控制进程真实 rc=1；worker 结局另由 case/episode.json 与 source、commands、物理原件核实。控制臂仅此次，原字节封存。

控制时间文件长17580字节。只读严格 JSON token 解析，从顶层首个键顺序消费完整值及边界，要求唯一 batches（4批）、events（4项有界浮点单调时标）、lane=control、provider_posts=0 后进入截断的 result。原文件自身须继续不能完整解码；禁止补括号、读部分 result 或推断在其后排序的 scope。保留原 SHA、退出码、各完整值字节范围；scope 仅可另引 driver。两次独立读回须一致。拒绝重复键、前缀缺件、越界截断、错 lane、事件顺序异常；计时可见的 draft_ready_on_provider_thread 区别于 caller 首次发现。

候选在新私有目录使用 driver sibling；仅更换末尾证据序列化。优先写 batches/events/lane/provider_posts/scope 与真实 case/episode.json 的相对引用及文件 SHA，独立 reader 校验身份、lane、原件 SHA、终态、零执行，连接同次 SQLite owner 与物理证据。先在内存正反夹具验证 datetime 与截断拒绝。完整 JSON 预编码成功后独占原子发布；不改任何采样、worker、等待/时钟、源检查或已有控制结果。

仅在原同一 assignment/seed、冻结回复、原120秒 worker 时限、网络命名空间及 socket 禁令、两锁、软件 EGL 与原来源都验证后，允许后续执行一次尚未启动的候选臂。独立比对两臂已记录批和时标；分别列 driver rc 与业务结果。不得由0 provider回放得出真实服务、正式 B0 或1:1达标结论。104项为已有软件基线，扩展测试结果另行验收。本次仅写计划。

## 输入 SHA256

- `9d8071b4335a0b8a7c2cba2e4099d78d40b506c0c1a9e8028df0a64b3e7f5e55`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native_ready_clock.py`
- `ba7d2f4921d0c910403b0b0f54ae9a1b4af24522f24c32cbcc0c5a4ffcf10257`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/first-green.stdout`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/first-green.exit`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/exit`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/stdout`
- `6d5bf19beb2660e3973b4eed82d4f9bd8c3c83e11d311956d82fd64cb1c32f24`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/stderr`
- `c2c7ce1b307a15d7ea56fcfd17dfca512fd9a035038e123265602cd06fa5d4e1`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/timing.json`
- `8aab1d0680d49121e41f3ae3857985a87c8e199454700873292a1adc701c9d8d`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/case/episode.json`
- `0b4a406971175db04e52fb1a7f69378fe5a87b3b9f6a8103f52ca62c32941ee7`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/case/physical-evidence.json`
- `de2788ca08bca9b3e1696475a2576acbd77dfc0aa349cee0201142b2b5396cc3`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/case/physical-outcome.json`
- `92aff176c9e574f8327077b2a7a31ddae5f6f50b7808a9478f0f394ae4f93caa`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/case/commands.json`
- `27ae086b9f97766ea66747f3b59670f9620f1889bc2127779744c0c095b10a9a`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/case/pilot-worker-source.json`
- `123925c2ec739e7c78866761ec293f83c943beb03387bf0b284c472ced880c43`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/case/raw_episode_v3/allocation-ledger.json`
- `4cb78b6104565aac417c9d248a92869f563670dca6ca72a6141a4c3c6d2e071c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-plan-delivery-admission-20261205/plan.json`
