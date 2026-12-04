# 固定 S01 的目标颜色与真实响应拒绝

## 现场与拒绝

工具 98f490 的 reader 对 parsed_json 强取 steps 触发 KeyError。queued draft/launcher 要求 blue block→green region。HTTP JSON 原文的 target_pixel=null、destination_pixel=null、confidence=0、skills=[]，模型解释仅见红块；_ground_response 根据实际冻结 profile、有效 JSON 和空目标返回 _more_observation。parse_error=null 仅代表输入可解析。保留旧 reader 和失败日志；不重发同一帧。

## 独立颜色核验

默认发布 XML 为 object_geom rgba=(0.9,0.2,0.15,1)，target_region_geom=(0.1,0.6,0.2,0.4)。用已封存 request 的模型图像变换与本帧重建比对；frames/001 与 acquisition-3 原 RGB PNG SHA 均为 20c49e8096679fef8bb8683a3274adfdfc52303851423bb3e52b9d8561ac0cb7，A3 的 observation_id、checksum、episode、sim_time、内外参均匹配；captured_at 的 Z 与 +00:00 是同一 UTC 时刻。A1/A2 的空 instances 不作为真值。在 A3 的 320×240 RGB 对应 signed little-endian int32 标签，11=object_geom 的196个像素全部 R>G 且 R>B，中位数(255,158,143)；12=target_region_geom 的870个像素全部 G>R 且 G>B，中位数(101,198,121)。使用实例仅作事后核验，不能向模型传标签、改原指令或将同代 nominal 的另一场景视作本物块。

## 最窄 reader 修正与验收

在彼此隔离的两份只读冷副本重建真实 frame/request/reply 的 PlannerDraft；区分 parse_error、合法完整合同以及 REQUEST_MORE_OBSERVATION sentinel。只有完整合同读 steps；sentinel 核 _reason、无 grounded_target/destination、无 steps、实际模型原文和 observation/role/snapshot 一致。未知类型拒绝，缺 steps 不默认成成功空合同。用错 role、错 RGB、错实例尺寸或空 skills 被强称正合同负控。按原 _proposal_usable 对此 sentinel 应 false；若 COMPLETE_PLAN 真通过其它 guard，_derive 会以 planning_source_usable=false 提交并递增 revision。因此 sentinel 可以解释不可采用，不能单独解释原 rev3 pending。按前轮分别核原生 5s capture parent、PLAN effect 和租约，保留无法重建的下限/上限与可能分支。真实结局零普通动作、UNBOUND，无新机会。

## 下一轮条件

固定目标应依据用户意图与预登记 S01 实际装配；若允许红块任务，事先冻结明确的 red block→green region 并以原相机/资产验证。若任务必须蓝块，须另有真实获准蓝块资产和同代来源，不能重标此物块。另行预登记新开发 job/seed/episode 和预算，当前原件和旧事务不重用。时钟改动须独立设计并先验证：如果同域证据定位 PLAN 回包独立窗口耗尽，研究拆分云端 PLAN 结果接收的原始10s上限和后续行动证据严格5s；请求识别、拒绝 sentinel 也走正常数据库判定，但绝不把已过期捕获延长成可调度行动依据。区分 PLAN 自身与继承父窗；只在证据、授权、完整安全测试，包括过期不能 adopt/dispatch、重新真实观测和完整重编译、租约期限、核不回填时钟或凭据均通过后，再登记一次独立测试。本轮仅读与计划，无付费/仿真/产品变更。

原件及 Git 对象 SHA256 见 plan.json。
