# B0 离线传输预检的专用进程隔离

GPT-6.2 Astra，2026-12-03。输入 SHA256 和真实付费路径核查见 plan.json。

1. 单次专用进程契约正确。首次 offline 同一解释器运行八模式，serial 通过，mismatched_model 进入 installed 即在原194行拒绝并退出1。serial 四项系内存模拟，真实请求0。保留原目录、stderr/stdout/exit与全部原件；按固定 launcher 当前输出路径逐项检查 paid claim、started、transport 和名义目录均未创建。此为本次检查时点及此 launcher 的证据。

2. 只改私有后继预检编排，使用新的私有 b0-sensor-frame-freeze-native-check-02 并将父流程后续读取改接该目录；启动前必须不存在。原程序和数据、原 guard、真实 paid claim 路径及预算均保持。原候选 cwd，根 .venv/bin/python -I -B 独立 exec 进程各运行单一固定 mode，顺序 serial、mismatched_model、duplicate_claim、concurrency、window、late_lower_boundary、redirect、bypass。父进程保留零网审计；每个子入口在任何可联网导入或操作前自身安装相同零网拒绝审计，不能假设 exec 继承 sys.addaudithook。保留原 checker 自带 no_network。使用固定参数列表/解释器，禁用 shell 拼接、进程复用、fork-only、重置全局/绕过guard。保留原刻意的隔离导入次序，若需解决 I001，仅在对应绑定块加窄范围 Ruff 指示并核验实际来源。

3. 父进程逐项复核候选路径及源、子进程 pid/argv/exit/原报告、真实网络0、8个原有期望和汇总；每模式保留 stdout/stderr。对于显式的网络负控，仅接受已被审计拒绝；不得产生真实 socket 外联。任一失败保留 partial 并停止签发。所有八项及 source_controls 双侧通过后才一次性生成父计划要求的 verification.json，保证真实 transport 指纹及 marker 一致。回查原件 SHA 与真实 nominal.claim 仍不存在；此修复轮无设备、云调用或 native。父计划后续仅在恢复验收后独立进行。
