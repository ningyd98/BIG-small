# F20 SQLite 运行探针显式输入模式修复计划

`gpt-6.2-astra`，2026-12-01，HEAD `921a64ae6b200becf90eb0798deb14464de324b0`。目标为 F20 验证配置真实证明 SQLite 重跑、租约恢复与工作进程竞争；保留 RGBD 相机阻断和所有研究资格边界。

原生最后一份 receipt 的三个 worker 均以 RGBD + VISUAL_PLANNING 运行 MOCK，返回 RGBD_CAMERA_REQUIRED；原 45 项分片 44 通过、1 失败。默认阻断和显式 legacy 成功已有独立原生测试，需分别保留。

1. 核对固定源文件、45 项分片原始 stdout/JUnit/audit（44 passed、1 failed）、同一 run_id 连跑两次后保留的最后一份 receipt 和私有 SQLite。日志显示首次返回值 runtime_completed=False，最后留存的 receipt 三分支均 RGBD+VISUAL_PLANNING→RGBD_CAMERA_REQUIRED；其 evidence_valid、lease_released 为 true，runtime_invoked/runtime_completed=false。将首次结果与最后回执的归属分别标记。对失败目标在新私有路径跑原测试以确认 RED。

2. 历史输入依据：1327b1f2 的 F20 helper 从创建起只设 backend=MOCK，没有 input_mode；a33b32af 引入 ExperimentDraft.input_mode 时直接以 RGBD 为默认，并无原显式 LEGACY 默认被改写的证据；d2afb0d9 引入 VISUAL_PLANNING 默认。f63e271f 和 R419 专门规定未显式选择 legacy 的 F20/S15/MOCK（含 PCSC）要诚实上报相机阻断，其独立 legacy 正对照只在测试设置输入。F04、F05、F06 也注册同一适配器。仅按 backend/实验号、run_id、AUTO/PCSC 或修改适配器注册实例统一切模式会损坏现存契约。

3. 最小修改限定 Phase12 内部调用上下文、runner 生成该上下文处、adapter._draft 和直接 SQLite 重跑用例的输入。保留 Phase12RunContext 现有参数顺序，末尾添加默认关闭、语义限定为 F20 SQLite recovery probe 的具名选项。仅在受信任的 Phase12 VALIDATION 注册行（F20_STRESS_AND_RECOVERY、PHASE11_SIMULATION_RUNTIME、S15_SQLITE_RESTART_DURING_RUN、MOCK）选择该项；其余实验、默认直调和其他 profile 保留原有行为。适配器只在显式选择且 F20/S15/MOCK 匹配时，向 completed/recovery/duplicate 共用的 _draft 加 input_mode=LEGACY_PIPELINE，执行作用域仍为 VISUAL_PLANNING。对选项与上下文不匹配的请求不得授予 legacy。使用该测试内部选项不影响对外 API、数据库 schema 或历史草稿。

4. 原直接测试只明确指定 MOCK，未指定 legacy。修改该用例的上下文以明确选择本项，仍由同一正常 adapter、真实 SQLite、真实 worker、租约/恢复和竞争机制连续运行两遍同一 run_id，保留原完成断言。既有默认 F20 阻断对照和显式 legacy receipt 对照的全部判断保持原样。在现有测试就近覆盖新增的 opt-in 与缺省/错配负对照，不按调用者的测试名称或 run_id 判断，不通过 monkeypatch 工作进程、伪造色深、删去失败断言或改写权威资格得到成功。

5. 新私有目录中先运行精确失败、默认 RGBD 原生阻断、已有明确 legacy 正对照、错配/非 F20 负对照与 registry 正常入口集成 test_f20_uses_real_phase11_runtime_receipts。对重跑的两次 receipt 在下一次调用前分别留证；核查新鲜 SQLite、来源与内部 SHA、三分支实际状态、lease 到期与释放、重新排队、竞争仅一位获胜、实际调用次数、终端工件一致性和输入模式。两次软件成功仍需 authoritative_for_thesis=false，质量/时延继续按现行未鉴定口径。对照 F04/F05/F06、未 opt-in 的 F20/S15/MOCK 继续受原相机门。保留前后 JUnit、argv、退出码及原始日志。

6. 在实施后的相同代码版本，按 plan.json 冻结清单实际跑完整 52 项 test_phase12_2_runtime_authenticity.py，以及完整 test_phase11_adapter_receipt_truthfulness.py 模块。可分片、复用同源同版本且已闭合的实跑结果；逐 ID 对账、区分快速和耗时条目。对调用完整验证管线的测试设置独立资源目录/足够预算，并与现有 timing/图形负载错峰。沿用私有宿主 .venv、软件 EGL、禁实际运动与付费。保存所有断言失败、超时、跳过和来源；无关失败进入单独 Astra 轮，不借由更改相机门、资格或历史原件解决。

7. 交付时并列报告旧隐式默认的真实阻断、新明确软件探针正对照、默认直调负对照、各模块实际运行与未完成节点、研究资格。只有这些分支和真实 receipt 已完成核验，才可宣称 F20 SQLite 探针恢复。独立 G1、Phase8 与其他 Phase12 的环境或正式资格问题分别记录。

固定源文件、原始回执及两个模块的 94 个精确节点见 plan.json。
