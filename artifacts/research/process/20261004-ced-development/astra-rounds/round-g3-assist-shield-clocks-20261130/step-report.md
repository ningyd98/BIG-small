# 第一次实际首拒后的软件核验

01 真实场次在 GRASP 前因 STEP_START_MISSING 拒绝，冷读 603 状态、区外、零外发。第一场未修改。CPU 同时复现该拒绝和 WATCHDOG_MISSING。修订将作业单调起点、各步骤当次起点和当前单调值传给原 SafetyContext；墙钟、实际帧龄和原后端速度仍独立取值。使用第361步 HOLD 原关节与原 XML 的关节运动学求得 TCP (0.463310, -0.477042, 0.460000) m，在同型 CPU 状态与新鲜时钟、零速度夹具下，默认 21 项规则全部通过。步骤超时、看门狗超时及过期帧各自拒绝。没有改变规则或边界。

经真实 LocalReplanningService 的 CPU 路由、原 apply 与本地审核，观察请求触发一次本地观察；安全停止保持当前关节；畸形回复或错版本被拒。正确版本的单步修复能进入原合并，其后在原传感动作证据门获得拒绝。当前开发环境并无活动工件全时域误差界，只有后续可证明的合法动作才能获得执行资格。原生门及实际 activation 凭据仍有约束。本轮没有构造 VALID 代替物理授权。

新 preflight 在 cache/research/raw/20261130-g3-one-cloud-assist-02/prepare。来源、摘要以及当前实际模型见 preflight.json。开发脚本在 prepare 中只读 profile.secret_present；直接调用旧 store.has_secret 会触发解密，所以实际取密留给主线程授权的 run。该任务只负责修订和 CPU 复核，真实 POST 与终态核验归同一实际作业。
