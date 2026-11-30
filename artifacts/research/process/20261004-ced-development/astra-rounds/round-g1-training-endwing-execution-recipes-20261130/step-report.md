# 端翼执行配方交付

fit-a.json 与 fit-b.json 是正常开发训练入口可核对的完整规范 JSON 原文，均未签署。两槽分别绑定种子 90101、90102，各自编译原动作与对侧双板几何。对应配方 SHA256 为 d2288d1c632036945ba4cd3a37c8a7579b4279827c9b443b8b84cb915ded2ed9 和 f14d9f02872715879953b4e071575e32b50c799729753f77ba8894282a5864c1。双进程从准备件重新编译的字节一致。

新运行代 59772a83e91693b82529b3f650a93b039f5b0f86f5616b096e202444e92e3c62，空目录独立重建一致。双槽准备批次 9a0dc56818f9515c2fa67d570239948c5d407f2eb3be6b677f6fc14ccf7255a6。两个配方各含同代 2213 个输入的完整源码及资产清单。source_generation 是原 recorder 与 grounding 对清单计算的摘要；runtime_build_sha256 独立绑定构建锁。

## 原始缺口与修复

原 ba92 代含正确装配 XML，但正常 marker_family、NativeGeometryRegistration 和源检查都拒绝端翼。原双板视觉适配器的七项均未装载。新树在五份完全相同的基线上重用原适配器，另外两份用原始基线和当前代码三方合并。另一处失败仅涉及构建辅助函数的来源承诺。该函数从原 install_build 拆出了离线构建 API，导致原几何内的摘要不再对应。构建端继续使用新原子 API，树内保留原几何绑定的准确历史字节；两槽几何、标记中心、测量和注册标定均未改写。各次原始失败及勘误见 original.txt、geometry-delta.txt、source-identity-red.json 和三份相应计划。

## 字段与实际消费

|配置|来源和消费者|
|---|---|
|模型、marker family、两板几何、相机、分辨率、种子及装配质量|原 optical 分配与 g1_dual_asset 独立注册 must match。select_native_resources 核对端翼源、资产 SHA、实际模型与任务，构造 320×240、1/240 秒的固定配置。fit-a/b 标定目录由分配指定，manifest SHA 为 c0369782b42fc17766082770e1c3231545743f7ddcda551c5638a9414c264ca3|
|grasp_profile、指爪基准、资源保护、120 步 SETTLE、普通曝光年龄与采样描述|从原 V2 明确挑选可沿用字段。worker 按实际模型调用 matches_calibrated_gripper，check_active、_consume_capture、recorder 和 _collection_guard 执行各自限制。普通曝光许可时长和反馈闭包的 100 ms 是独立核查|
|角色、分配、准备批次、代、测量合同、run/scene、阶段顺序、时限|request_for_slot 与原准备合同绑定；正常资源选择重新编译整份配方，任何字段变更均拒绝。MOVE_ABOVE 控制器返回即停，≤960 步；APPROACH ≤1920 步并包含首窗，均受原 8 秒外层保护；全程 120 秒。max_attempts 一次由作业与计数器共同锁定|
|region_policy、release_reference、admission、动作与安全|使用端翼几何和实际完整清单重新计算参考及区域政策；原安全策略和两动作测量入口负责执行。参考是名义控制参数，抓取资格和现场证书仍须原 gate 生成|
|账本、隐式及显式采集、阶段限额、真实发行|capture_attempt_budget 与配方内汇总用于核对；实际计费读取同一原分配的 stage limits 并在同作业持久账本预扣。authorization_in_recipe=false，read_protocol 独立核验已签批准件。settings 中的说明和重复数值均随规范配方整体校验|
|同作业光学 owner、时钟、binding|发行物绑定其源码和注册输入。真正的 lease、RESET/episode、像素/编码器、参考与独立 FEEDBACK、证书、同步保护必须由相同现场 worker/recorder/time span 提供。没有在配方中预填|

field-consumers.json 索引源码中的直接字段读取。其余描述字段经完整配方核验，实际执行从绑定的合同、分配或底层 gate 取值。例如 settings.timeout_expected_ms 仅重复动作合同的期限，settings.dt_rational 与底层固定步长核对。原通用的侧板、1800 秒和八动作默认均未沿用。部分原采集器沿用历史 teacher 字样的归档标签，训练身份以固定角色、作业及执行配方为准；这些标签不能转成正式成绩。

## 实证范围

两个真实准备件分别通过同树静态几何解析、校准/资产验证、参考生成和正常 worker 资源选择。替换标记族、整份源、标定、分配、时限或控制参考以及互换槽位均被拒绝。独立临时作用域重算请求并用测试权威签署测试配方，进入真实 SQLite、活租约、计数器和端翼后端；在第一次 initialize 调用前拦截，未初始化。原生产权威仍为空。

另从封存的 cvfix-t02 历史训练 RGB-D 读取 APPROACH 的 PRE、reference 和 feedback，在新运行树中使用原 bootstrap tracker 和真实 OpenCVServoFeedback；同一历史 856 步得到与原目标逐轴一致的结果，最大差 0。两次冷读一致。两次历史 CLEAR 只属于旧 episode。本轮没有把旧帧贴到新 worker 的 lease，也没有以历史 CLEAR 放行训练。80 项原软件回归通过。

## 可申请的测量范围

拟议两个开发摆放各至多一次。每槽 RESET 1、分段预留积分 3008、采集尝试 6427、绘制尝试 19281、全程至多 120 秒；两槽合计 2、6016、12854、38562，上限不可互借。首近目标反馈加八步或首拒停止，失败计费，后继 GRASP 无配额。18°、原光学与同步保护保持。

下一必要输入为独立操作者对该范围的明确批准及原许可读取器使用的真实验证公钥。当前运行代未注册实际公钥；登记公钥会改变代身份，须重建同一来源、重新派生两槽并复核最终配方摘要后才能实际发行。实际动作之前须独占设备；每槽还必须通过同次初始化、RESET 与现场保护。本轮真实批准、签发、训练、正式或硬件试次均为零。
