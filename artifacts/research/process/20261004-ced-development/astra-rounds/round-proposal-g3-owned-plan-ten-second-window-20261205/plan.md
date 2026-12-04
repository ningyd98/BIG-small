# 原始采集时钟约束下的十秒云端建议接收

## 问题与基线

原真实回复帧龄5.744085s，蓝块指令对红块图像正确产生 sentinel；双冷证实原 capture 的 CLOCK_BOOTTIME 五秒期限，但实际首拒 check 的同域样本未持久化。_operational_finish 给 plan 本身及继承 capture 各5s；_transition 的 bootstrap observation ref 又继承 capture，在 SQLite derive_bootstrap 的单次 _consume_transition 重新核全部义务，任何一处遗留即可拒绝。拟改政策的动机是明确的10秒云建议接收要求，不能逆推出历史事务已成功或漏记。

## 范围与版本选择

选择原 Workbench Job 的受限显式枚举策略（例如 parameter_overrides 内唯一受验证版本名，无浮点秒数和任意 TTL）；注册入口和真实启动各严格核类型、值、S01/MuJoCo/RGBD/VISION_CLOSED_LOOP、真 role 与责任时钟 UTC_LEGACY_VETO，拒绝在不支持的 LOCAL/其他业务模式请求新版。缺键严格保留旧路径、字节与哈希。优先在已有 overrides 中规范化以免给旧 ExperimentDraft 全局添默认字段改变 normalized_config/hash。启动时由正常 job/manifest 和启动 owner 冻结原策略、job/run/attempt/lease、角色及源码摘要；schema 必须可落盘、严格 roundtrip 和区分历史。禁止从 planner、模型输出、环境变量或可修改的运行时参数选策略。若须扩展 typed definition，以可选显式版本、新 schema 分支表示，旧版缺字段不重新序列化成 null。

## 同源签发与生命周期

在实际首次/重新拍摄的既有生产 owner 登记 original acquisition bracket 时，为 opt-in 路径登记独立只读建议来源，和既有 capture 5s 共享原 bracket、原帧身份、原 SHA、CLOCK_BOOTTIME 域/boot/进程/namespace/owner thread。禁止在回包、缓存命中、重读或 adoption 时以新 now 启动10s。RESERVE_PLAN 将单一 claim 与上述来源、上下文、snapshot/bundle 和正常 task/verification/lease 等硬界绑定。COMPLETE_PLAN 在 original PLAN effect 与 original frame 的 deadline 中取交集，上限各10s，两次实际 owner 检查及 SQLite commit 检查都须有效。保留现有任务 bootstrap 硬窗；用明确的新 scope 引用替代此 COMPLETE 原来意外携带的5s普通 capture-derived bootstrap 年龄，绝不简单删父或重写原 capture。收据记受信采集 lineage 与新建议父 ref、唯一 claim、原防重放和 hard dependencies；记录实际检查、age upper/lower、拒绝域与原因，可仅保留脱敏范围。刷新或降级的父、跨 owner 或缺少声明必须拒。

## 用途隔离与派生原件

_validate_references 既在顶层 budget 又在各个 age 项限制5s；新增独立的版本化 PLAN 完成证据解析与明确使用点，仅 COMPLETE_PLAN 可接受这类10s义务。不能将 _FIVE_NS 全局改大，不能将新描述符以任意 kind 放入 _check_observation、grounding、condition、supervision、原 owner publication 或动作 guard。核原 reserve 与 capture 环节仍为旧边界。可用 draft 经真实 complete_plan、既有 adopt/owner publication 和 recorder.bind_worker_source，其发布守卫保持原语义；若其中独立的正常短时门自然拒绝，保留首拒，不用 PLAN 例外扩大出版/执行。sentinel 仅能记为不可采用（planning_source_usable=false），不能 adopt；随后的新图须新 claim。行动仍须原有效5s图/深度、身份、独立校准界、租约、硬限、当前上下文/原地重新编译，旧图即使建议可入账也不能授予技能。

## RED/GREEN 与边界

在 4.999/5.000/5.001/9.999/10.000/10.001s 用同 CLOCK_BOOTTIME 原 bracket 的保守 age_bounds.upper_ns 比较，within_age 的等号通过，硬 deadline 保留各自 exclusive 规则。旧版5s后拒；新版可接收到10s整、10.001拒；在原帧4.9s才发起的迟请求，以采集上限先到为准。测试重现 finish 可过但 SQLite 父龄残留仍拒，必须双点同时为绿；重复 claim/CAS、序列化 cap 类型、错 scope/parent/frame/role/boot/thread/lease/context、窗口到期于 transaction 前、撤销与故障、伪造 refs、负时间和过期图再导出全部拒绝。测试5–10s合法 sentinel 仅 commit unusable；有效 draft 证明是否可记录 adopt/BOUND、任何10s描述用于动作一律拒。无校准、硬停止、5s监督/条件和发布守卫保持既有测试。检查渲染帧/guard 数量、无普通命令、模拟实际完整 batch 相机不变。不能用假 owner 或成功单元测试代替 worker。

## 实施与核验命令

隔离发布树，先用新增 targeted tests 在旧版保留 RED，再运行 .venv/bin/python -m pytest -q tests/test_operational_time_v1.py tests/test_operational_windows.py tests/test_visual_bootstrap.py tests/test_visual_bootstrap_repository.py tests/test_sqlite_bootstrap_exact_row.py tests/test_visual_worker_factory.py tests/test_visual_raw_recorder_v3.py tests/test_operational_runtime_closure.py；分段安排 Standard-07、EGL、真实无网 SQLite startup→单次原角色 worker 诊断与独立冷读。未经实际取得的临界或绑定结果标未验证。

## 真实后置门

先计算并验证新提交的 role/worker/application 完整源与旧4次名义 probe；只有严格来源及普通 verifier/binding 完全匹配才复用，否则另行同代真实名义复验，按原4请求协议独立预算/记录；无匹配来源不启 worker。冻结原版默认红块到绿区的正确用户指令，真实 XML/像素/资产，原 Standard-07 与 1次 transport 的强制出口，最大1次新真实 GPT-6.2 Sol POST；实际预检双冷、独立未消费工作身份、空私库、无实体，default S01 同初态重复。明确区分4次身份复验与1次已注册正向；若账户预算仅1且必须重验，停止在预检。保留首拒或真实 BOUND 两冷原件，原技能控制/正式 G1/G3/B0 门不动。若须扩大其它发布或行动权限、新 TTL 域或 schema 与现有消费者不兼容，停在原因并另开 Astra。此轮仅计划。

原件及发布源码 SHA256 见 plan.json。
