# 原步骤序列化与技能前复核

冻结的原计划在两个独立 Python 进程中经相同入口重建，完整规范 JSON 及其 SHA256 均相同。修改调用方取得的单个步骤未影响下次读取。每个版本预热一次、测量 20 次，重建、取摘要及序列化合计耗时中位数由 10.920 ms 降到 8.275 ms。四份相关测试文件共 262 项通过，4 项跳过。生产改动限于原步骤序列化及基础值处理。

一次本地开发会话在第 158 步复采。SQLite 保存了四条路由，依次为 CLOUD_RETURN 请求复采、CLOUD_RETURN 继续、PRECONDITION 继续、NATIVE_PRE_SAFETY 继续。21 条安全盾规则放行，本地 PRE_SKILL 返回 VALID，完成误差界 9.668458 mm。随后的持久 NATIVE_PRE_SKILL 在重算历史路由时抛出 WORKER_RUNTIME_SOURCE_INVALID，底层原因是 history must recompute canonical routing transition。没有第五条持久路由。零动作、零控制命令、零远程调用。

clock.json 的同一 NATIVE_PRE_SKILL 三次持久证据核对依次为真、真、假，末次帧龄 5.009277 秒。开发驱动取实际当前时刻判断绑定，而历史重算传入原登记时刻。现有日志未逐一分解绑定判定，尚不能认定时钟是唯一差异。后续应在封存材料上区分实时受理时刻与历史复核时刻，保持实时五秒门，并拒绝已过期的新提交。

两次独立冷读确认四条 SQLite 路由与运行记录一致，raw 状态 COMPLETE。此次单例使用本地规划响应及限定于登记帧的数值证据，不计正式成功或请求降幅。
