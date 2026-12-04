# GPT-6.2 Sol 同代角色复验与拒网 worker B

## 入口与预算

执行者按既有 run_vector_nominal.run→probe_rgbd_roles.run_probe 构造仅本轮使用的 launcher；参照 refresh_nominal_successor.py 的 offline、vault、asset、paid、cold-a、cold-b 六个阶段。锁定 once-claim、串行并发 1、唯一 GPT-6.2 Sol 已注册 endpoint/path、既有窗口、生成参数、30 s 超时与输出上限；付费至多四次真实 POST（1 first + 3 warm），零重试/重定向/旁路。用户已授权该角色复验。任何外发都消耗对应名额，失败保留，停止后不补发。金额按实际账单或 null，令牌仅从真实响应读取。B 的真实供应商请求独立硬限零。

## 冻结与预演

先在隔离开发树整理最终候选，记录实际 Git commit:path/blob/文件 SHA、完整 dirty 状态、脚本及所有实际导入位置；运行时从完全匹配的不可变 Git 导出，拒绝 mixed imports。候选当前 SHA 见清单，最终对象如有功能性变化先重审。留存 Standard-07 相关已完成回归、7 项等待控制、23 项兼容及真实 backend A/B capture=0,120,128,132、错误止于121的私有原件；不将缺失的整套成绩写成通过。双冷计算云/边/端和 worker 完整 source maps（历史计数 15/5/13/53，按当前注册配置复核），旧 device.execution 差异须自然拒。通过正常函数独立派生新 bundle；旧报告的可用性只核历史源，不能复制历史 BUNDLE、设备签名或硬编码“新等于旧”。

## 账号与安全

采用项目配置 data/model_control.db 对应的 SQLiteModelProfileRepository.get_active_profile_id、真实 ModelControlService 和现有 secret store；只验证 active/enabled、secret_present、精确模型/endpoint 哈希、config_version、解析后的 settings，凭据经生产传输使用，仅私有公开不可逆摘要；不输出 token/key、任意替换 profile 或修改账户。vault 与 asset 阶段禁网；原 8 个预算负控分进程验证串行4、模型错误0、重复认领0、并发1、时间窗0、晚边界0、重定向1、旁路0。只对唯一付费子进程开放注册地址。预检剩余空间、渲染锁、独占输出、无实体/动作、可用时间窗与模型版本，失败零外发。

## 真实名义输入与复验

复用 ced_roles.yaml 原 S01_NORMAL_STATIC/seed=0/warm_runs=3；这属于角色校验专用固定场景。实际 MuJoCo 单次 reset，在原零物理步/零控制条件下取四套同步 RGB-D、mask、instance 等原证；模型仅收普通配置允许的双图和消息，instance/几何真值仅用于独立评估。保留 raw 输入/响应、摘要、观测与校准、reported_model、结构/目标与目的地区域命中、预算/时序。禁旧帧、合成响应或人工指定命中。先完成正常 can_accept_role_probe、verify_role_probe_evidence、RoleRuntimeBinding.validate，新 bundle 按真实结果导出。两独立禁网冷读原件、检测错误代/响应缺件/模型及 bundle 错配，任何未通过不启动 B。角色结果限定 NOMINAL_PROBE_ONLY，既非正式 G1 签发也无动作许可。

## B 登记与启动

在新私有根用本轮 launcher 的 preflight 双冷完成来源与资产核对、原角色绑定和正常 worker 编译，输出逐字相同。沿 run_request_loss.py 的真实采样/几何算法扩充完整已用登记、冻结池与参考几何（包含 984572、984576、984580、其余已消费及正式槽），顺序选首个未用 seed/group 且 nearest axis gap 严格超过原 2 mm，预先登记一次，保留排除表与 xml SHA。输出新 job/run/attempt/lease/assignment 的真实主键。独立拒网 net namespace、空外连 strace、全程零付费，生产 NetworkSchedule rtt=0/jitter=0/loss=1、带宽与原槽一致。正常 _RoleBoundPilotExecutor→run_pilot_visual_worker→PilotWorkerAttempt；120 SETTLE、真实首帧与 reserve_plan，原 owner/租约/截止/SAFE_STOP 不变。此独立无动作开发诊断不开放正式池；若普通入口或安全约束不许启动则封存首拒。禁止复用旧 claim、旧时间、旧释放分配或重启 seed。

## 双冷读与判别

封存 worker 退出、wire/cost、raw 帧/完整操作账本、物理样本、SQLite jobs/events（含侧车）、owner、commands/fault-events（缺失则记录）、strace 及所有散列。两个独立进程在只读副本用原 read_request_loss 的同等完整性校验，按新登记与真实终态分支；禁止使用其针对 984580 的硬编码 TIMED_OUT/1416 步当新槽通过条件。对称核实应用本地一次 loss、零远端到达/回应、request-frame 对应、实际归属生命周期、补步与批尾 captures、样本连续性、零技能及保护命令详情，保留真实实际终态。主假设为同代角色准入、产生本地 RGBDModelCallFailed、正常 MODEL_REQUEST_FAILED 安全清退且外层未被归属超时覆盖，原导出存在。没有队列时间戳时不宣称精确 latency；失租、仍超时、没有匹配来源或任何安全拒绝均为实验结果。两独立 seed 不能单独证明普遍因果。

## 交付边界

脱敏发布来源/证据摘要、按阶段真实请求/成本与 worker 首拒、完整支持或反驳项；原账户和完整 wire/数据库留私有。B0 8步整窗原目标33.333ms、历史364.621/347.308ms，真实时钟不放宽。名义四请求和拒网 B 均不发布正式 G1/G3、动作校准目录或可执行成功计划，无实体、正式生产动作和新正式机会。新的意外根因留原件后另开 Astra。

逐件 SHA256 见 plan.json。
