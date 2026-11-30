# 10 秒云回复有效期与 MuJoCo 抓放复验

**GPT‑6.2 Sol 恢复闭环执行成功，方块已放入目标区。** 本次开发演示以停稳帧的原始采集时刻计云回复年龄，上限由 5 秒调至 10 秒。现场 RGB‑D 仍要求 5 秒内采集，原控制器、安全规则和物理评分沿用。通用研究执行器及其冻结上限按照既有配置运行。

- S01_NORMAL_STATIC、seed 31。注入一次缺场景观测，SafetyShield 暂停首次 `MOVE_ABOVE`，原控制器持位并测得连续 0.100 模拟秒停稳。
- 同一 episode 向 GPT‑6.2 Sol 发送一次真实请求，包含停稳后的顶视 RGB 和对齐深度图。返回 `CONTINUE`。本地重新获取 RGB‑D，OpenCV 验出 ID7、红色方块和绿色目标区。首次动作准入时，回复绑定的观测年龄为 5.823578 秒，在 10 秒有效期内。
- `MOVE_ABOVE`、`APPROACH`、`GRASP`、`LIFT`、`MOVE_TO_REGION`、`PLACE`、`RELEASE` 七步完成，每步的 SafetyShield 后置检查均为 `ALLOW`。
- 独立复算同一 episode 的 4,775 个连续物理样本。方块完整处于目标区内，夹爪张开且双指脱离，落稳 2.1625 模拟秒。最终中心为 (0.2052, 0.2556, 0.0350) m，距目标区中心的水平距离约 7.67 mm。当前检查范围记录零物理安全违规。

离线验证复放了上一轮在 5.368453 秒被拒绝的真实回复，并核验 10 秒整可放行、超过 1 微秒即拒绝、身份不符被拒绝及 6 秒旧本地帧被拒绝。四个独立离线分支均无派发和云请求。19 项定向回归通过。

本次仅用软件 EGL，在控制和安全需要的边界保留 18 次显式 RGB‑D 采集。省略 774 次未被技能读取的控制循环相机缓存刷新，实际物理样本连续。完整帧、逐步物理原件、云请求和响应正文留在本机私有缓存。结论限定本次 MuJoCo 开发回合，正式研究 `formal_accepted=false`。

[事件序列](live/events.json) · [运行结果](live/result.json) · [独立复核](independent-verification.json) · [有效期边界](ttl-boundaries.json) · [上一轮拒绝记录](../round-one-live-cloud-recovery-sol62-reply-20261130/step-report.md)
