# Workbench 真实 PLAN 完成拒绝的冷读

## 原始结局与首要假设

同一帧 REQUEST 1.193580 s、RESPONSE 5.744085 s、PLAN_AFTER 5.751042 s；一笔实际 HTTP、MODEL_RETURN parse_error=null，正常 SAFE_STOP，零普通技能，rev3/pending PLAN，无 COMPLETE、adopt 或 BOUND。10 s 的外层传输限被满足。先查 complete_plan 的内存 claim，再 _operational_finish，后 _transition。发布版 _operational_finish 从同一 owner 取 PLAN token、capture window parent；issue 设 5,000,000,000 ns 并继承父 ages、硬期限，owner.check 先逐一检查自身及父 age，再查 hard。故 capture 父窗是较强解释；PLAN_BEFORE 到 PLAN_AFTER 约4.581 s，但这不是 PLAN token 精确跨度。UTC 帧龄不能直接代入单调域，更不能仅据 pending 断言 SQL 曾被调用。

## 冷读时序

完整证据树冻结，账户快照不参与；在两个独立无网进程、独立只读 SQLite 副本及所有侧车中核一致性。用实际 bootstrap_id/job/run/attempt/lease/episode 与原 history 原样解码三项请求和提交时标，验证 rev3/hash、pending claim、操作模式。逐条导出其 operational_windows 的原 clock identity、kind/parent ids、origin lower/upper、expiry_upper_ns、硬期限；检查实际保存的 response/stop 对应单调读数或合法 clock bridge、误差界与时序。分别判定 capture 5s、PLAN effect 5s、任务/verification deadline、租约与 source hashes。若无同域返回/完成采样，将 UTC 与单调证据分栏，只给可能/排除/不能区分。保留 pre-stop/state_before 与 post-stop 区别，不把事后关闭的 lease 或 estop 当作 completion 当时状态。

## 无网重建

使用已保存 frames/001 的 RGB/depth/mask/metadata 和原角色 settings/instruction 重建 InitialPlanningRequest 和 build_visual_messages，核原 packed wire bytes、图像顺序与哈希，再用原响应 JSON、本次 MODEL_RETURN.evidence.valid_decision_latency_ms、image_size/坐标/grasp_profile 调发布 planner._ground_response（不调用 plan/_post）。按原 execution 补入当时的 role_binding/bundle，核 raw_text、parse_error、parsed proposal、observation.evidence 每个键、snapshot/bundle/prompt/hash；现场 OBSERVATION 各 evidence 字段已与 MODEL_RETURN 同值，但还须与 bootstrap.definition 和原帧交叉核验。_proposal_usable=false 本身应提交下一版 planning_source_usable=false，不能单独解释历史停于 rev3。

## 分支与反事实

核 _transition 前的 check_active/_read_lease、严格 type/schema 与 current_lease、record/hash、robot_state、event_key、claim、draft、operational refs，SQLite CAS/幂等/derive 失败返回 None；lease过期/硬停在 _derive 中也可能形成终止新 revision，应与实际未提交区分。先用原历史每条 VisualBootstrapTransitionInput.from_payload 严格读回，不能将历史 RESERVE_PLAN 改称完成命令。只有原值及对应来源齐备才可重建 COMPLETE_PLAN 候选；未保存的 completion-specific lease、机器人状态、plan window/读取时点列缺失，不拼造真实输入。独立纯内存对照可用明示来自最后 pending 记录的 lease/状态作为假设，原 reply 到 SAFE_STOP 的 UTC 端点作参数验证 _proposal_usable 或纯 _derive 的时间敏感性，不向 SQLite 写入、不伪造 operator/operational references、不发真实 lease、clock 或 owner。对照仅报告从该条件能排除的分支；无法实际重建完整发布能力时停于字段及纯函数检验。

## 验收

两次复核原 HTTP 与观察身份、实际动作/发布表空、原物理结果和 UNBOUND；表格逐项区分观察值、源码必经次序、可复现定义拒绝与未经存证的实际首异常。负控单改 frame/snapshot/role/claim 或将返回时刻跨越有据界限，验证原判定变化；不得借替换更早时刻声称历史应准入。归档双读 argv、环境、摘要、精确未知量及 source map。全程零新模型/worker/物理，不延 TTL，不修改原件、产品或数据库，不计新机会。

原件与发布源码 SHA256 见 plan.json。
