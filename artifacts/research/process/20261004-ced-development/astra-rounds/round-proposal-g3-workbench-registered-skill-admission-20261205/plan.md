# Workbench 云端 PLAN 的注册技能准入

## 前置证据

先完成前轮同代双冷，核原始 HTTP、REV4 及完整 TaskContract 首尾 HOME 与第一条不支持技能的冻结编译检查；若还有更早的现场未知拒绝，应分别列出。即使首异常时刻不可恢复，只有原请求与编译能力的确定性不一致被证实时实施本轮；遇其他独立阻塞不扩大范围。一次旧作业已真实完成10秒接收、尚未采用。

## 最小决策

原 red block→green region 指令继续匹配真实图像。仅增补用户文字会与 messages.build_visual_messages 中强制十步的 system 指令冲突，VisualDecision schema 仍会列出 HOME。优先复用现有 decision_schema 和消息构造接口；在已登记、受信角色绑定的 Workbench RGBD/VISION_CLOSED_LOOP 初始 PLAN 请求边界选择一个不可由模型或自由文本提供的固定技能配置。可用类型化可选请求字段或等价调用参数，默认缺省保持历史普通 planner/角色 probe/监督请求序列化、消息、schema 与行为。不得改变全局 SkillIntent/TaskContract、worker 的 _PRE/_POST 和注册条件。

## 发送及返回协议

唯一允许的非空序列是 MOVE_ABOVE、APPROACH、GRASP、LIFT、MOVE_TO_REGION、PLACE、RELEASE、RETREAT。以一个有序定义生成 Workbench system 的精确序列、该模式的 decision schema（skills 仅 [] 或这八步，列表中禁止 HOME/未知项）及返回严格校验。通过测试核集合等于 _PRE.keys()==_POST.keys()，避免将 worker SQLite/执行依赖引入消息模块。维持 compatible HTTP 的既有 response_format、模型参数、超时与双图格式；检查序列化的消息内 schema 和严格 parser 均生效，不假设供应商会替本地强制 schema。空技能只走原始不确定性及 sentinel 分支；不能升格为空成功。对 HOME、重排、重复、缺步或额外技能保留原响应并按原无效提案处理，禁止从回复中裁去 HOME、拼接遗漏步骤或修改任何原始合同。原合规八步按模型原序与原模板、条件、末步任务 completion criteria 构建并在源证据记录版本/hash。

## 验收

定向 RED 先检查实际发送的 system 与 decision schema，复现历史十步可发可收但无法原样编译的冲突；隔离新模式 GREEN 同时比较同帧 RGB/depth/参数哈希与八步序列。八步合法图示例（明确软件控制）通过原 bootstrap_contract/compile_bootstrap_original_plan 完整编译，核全部步骤、conditions/dependencies/原要求；不能只验 parser。负控包含原十步真实回包、缺步/乱序/重复、非法 skill、不确定 sentinel、错 mode/job/来源。对未选择此模式的普通角色 probe/监督保留既有 wire 字节快照及旧合同读取。执行 .venv/bin/python -m pytest -q tests/test_rgbd_closed_loop.py tests/test_visual_bootstrap.py tests/test_visual_worker_factory.py tests/test_visual_raw_recorder_v3.py tests/test_operational_windows.py，并补本模式定向测试、原 single-POST 负控、真 SQLite 拒网 dry。若合规八步仍被其他 source/编译前置拒绝，登记实际首拒，另开计划。

## 独立付费与安全

按最终候选 Git 对象重算实际云/边/端与 worker 源指纹；messages/planner 修改可能使旧角色证据失效，普通 verifier 及真实绑定必须通过。确需时以新独立根按原 1 first+3 warm 名义协议至多四笔真实 GPT-6.2 Sol，不以旧角色重新签名；另独立一个红块开发作业、至多一笔真实 PLAN（单一既有账号 profile/endpoint、排他 claim、零重试，全部预算先拒网预演）。公开区分四笔身份与一笔任务成本。注册固定 S01 新 job/seed/lease/episode，保留原 default 资产真实颜色、捕获与安全配置。查新同域10秒仅 COMPLETE_PLAN，旧5秒 action/grounding/监督与硬限继续通过各自负控。无独立几何/运动校准则真实 gate 继续 fail closed；不能为获得 BOUND 放开普通命令或伪称 HOME 完成。正式 G0/G1/B0/G3 独立，成功仅按实际原件报告到达层级。此设计轮仅写计划。

原始请求、回包、账本及发布源码 SHA256 见 plan.json。
