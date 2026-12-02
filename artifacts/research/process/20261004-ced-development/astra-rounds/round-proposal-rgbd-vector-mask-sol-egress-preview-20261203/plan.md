# Sol 名义请求的零网络预览与外发范围核验

GPT-6.2 Astra · 2012d36bde0a9ee7d77a6a6c1e5895a916912920

## 拒绝及实际外发内容

合并的宿主预检+付费命令被自动审批拒绝，未执行。原9项预算检查及15/5/13源检查不能回答实际发送的内容。当前 wire 并非单张 RGB：每个请求来自同一 MuJoCo reset episode 中一次新采样，发送两张对齐的320×240 PNG，分别为合成彩色 RGB 和按本帧深度范围编码的可视化灰度深度，不发送原 float32 深度。四次各含两张共八个图像部分。实际历史 request.raw 与代码吻合：顶层精确 model=gpt-6.2-sol、messages、reasoning_effort=low、max_completion_tokens=4096、response_format={"type":"json_object"}；system 为固定指令及 VisualDecision.model_json_schema() 文本，user content 顺序为 text、image_url、image_url。normalized_1000 路径 user text 为配置中的 pick the red cube and place it in the green target region，无 pixel 模式附加的范围文本。image_url 仅 data:image/png;base64,… 内联无远程URL。生产请求方法 HTTPS POST api.openai.com:443/v1/chat/completions。仅固定 provider 接受 Authorization Bearer；本轮不读取、生成或输出真实认证值。角色配置、源码/摘要、实例图、相机矩阵、精确 metric depth、原始校准/场景状态、帧/episode ID、路径、环境、日志/成本账本皆留本地；模型名与两个生成参数确属外发字段。

## 独立无密钥零网络预览

写新专用 preview 子命令，不调用 production_profile、vault/service、get_active_profile、from_env 或付费 launcher。以2012d36b已固定 NEXT export、原场景 XML、S01_NORMAL_STATIC seed0、原软件EGL 与锁运行；启动前剔除凭证环境，不读取用户文件/配置，socket/DNS 与网络 opener 强制拒绝，禁止动作/积分，绝不把渲染权限与发送权限合并。按原 run_probe 相同 reset 和4个连续真实 capture_with_instances 生成四份；验证 state hash/三pass、零命令、0步骤，保留原深度噪声/RNG和obs尺寸。用不持密钥的本地 snapshot、同一实际 InitialPlanningRequest、build_visual_messages、compatible_messages、compatible_chat_generation、planner 正常 JSON 序列化，现场捕获真正 urllib Request.data 于无发送界面；用封闭 fake transport 或 pre-send observer 抛 sentinel 后即退出，不允许走真实 opener，避免从历史报告复制 payload 假充预览。逐份保存最终原 bytes SHA/长度及两个解码PNG SHA、RGB mode和灰度编码实际 mode/尺寸/像素、固定文本摘要/完整文字、嵌套 schema 和 allowlist；读者可检查八张合成图与场景清单。来源仅本地注册相机，双方PNG与该帧按原转换独立重算逐字相符。原代码/manifest只在本地核真，无真实 profile/凭证进入该阶段。

## 严格发送边界的离线证明

复用现有 fixed opener、nominal guard、预算和 no-redirect/no-proxy；在最后已序列化 request.data 处，按 index 校验该次完整 body 字节的已审核 SHA 与长度；要求请求内含准确五个键、角色与顺序、预先冻结全文/schema，严格解析 JSON 拒重复键，验证仅两个正确 PNG data URI、像素内容和来源 SHA。每次检查必须发生在第一次可发网络的调用之前；不得由只有 after-send 回执或独立重建的另一份 body 代替。最终 HTTP headers 严格限制标准 Content-Type/Content-Length、固定 Host、由标准库产生且审核的固定 nonsecret headers 和唯一 provider Authorization；不记录 token，不向其他 endpoint/redirect 发任何验证信息。以 dummy token 和本地禁网 opener 测 wrong host/path/port/method/proxy/redirect、额外头/键/文本、源码或日志插入、第三张图/远程URI/图换序/真实照片/PNG附加元数据/额外字节、budget超额重试等，均须在发送前拒绝。至少两次无网络冷预览分别复现四个 index 的最终 SHA；若归档不可重现不得切换更宽的批准规则或传未知图，先停止。

## 审批与实发条件

先独立提交可读的离线预览摘要：准确HTTPS目的、允许的五个顶层字段、两种匿名合成图/可查看副本、四份 body hashes/长度、系统全文与schema、逐条生成预算、没有外发的本地字段、负控和源码 SHA；明确之前拒绝的原因与此次证明。不得用其他工具/域名/切片、拆分付费额度或间接命令绕开原拒绝。只有独立审查这些确证后，才发起新的狭义权限申请，仅允许固定版本专用发射器、受审4个请求和固定 API，不包含任意 shell/预检/其他网络动作。用户已有一般费用授权不等于自动审查批准；新申请拒绝、状态未知或无权限即停。实际必须经正常角色 probe 从真实当前 reset 重新生成并逐次在真实最终 HTTP 边界与已审 SHA逐字匹配，不直接重发私存 payload；若不一致，在联网前停止，不能刷新 allowlist 后继续。模式严格1 cold+3 warm、最多4、单在途、零重试、30s/次、总120s、原10s有效期，只有获批后方可由既有加密 profile 装配 provider 凭证。一次性 claim 与发送前持久 reservation、失败/未知是否已送达均消费额度，终态保存 raw与账本且不得重复；若已存在同轮 paid claim 或任何不可核实已发项先停止。GPU 本地采集可独立按其原权限推进，本轮计划不触发任何请求。

## 输入 SHA256

- f387bd96ab5b283894bd49d7b128ceb35b44fbc0be3f992588dedcc47e230bbf  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/paid-auto-review-rejection.txt
- 7eaefcad72b8d1d323270bd70a8ae9e88866e63aab53e78f67402d9c7caedf58  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/candidate-envelope.json
- 9836f752398a0cd6526cb3da58cf38d1d86abd966fa8648410e4ce61fd131b16  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/next-manifest.json
- be62a3467b6f8cee57350520830e24a53dce7256c1b8f33a01d7906d545152ec  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-rgbd-vector-mask-production-20261203/production_nominal.py
- e4ca7851de700b7335bca006729ef3f471947e4e52909cf72092fe7fdc230d83  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-rgbd-vector-mask-production-20261203/plan.json
- c80a2f9fe4f7c5b67740bdbe898b5ebc2dc4535260cfab0372924a4a9fdb62ff  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-commit-live-role-20261202/run_g3_nominal.py
- d4e87cc42f74c5f8456632e086045935ffd498fb148d6ceec4a4b8a934d719b7  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/run_nominal_role.py
- 986761774ef931b39ed59baf03b314102836d2b2bc276a9bc1ade538db45745b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/sol-request-budget-candidate.py
- 2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463  scripts/probe_rgbd_roles.py
- 9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8  configs/research/ced_roles.yaml
- 5053232556f66f4e9f0eb85aa8c26ddfc8638a4cf05b2f104ee568ac55448977  src/cloud_edge_robot_arm/vision/planner.py
- f60868e4db77ac103d94d2b18b769612ae19b54bed60f79fbfe5a2846c5e30a3  src/cloud_edge_robot_arm/vision/messages.py
- 4b54bef1d2b81b8c912329c5102b2599ad72f0821dcfc4df8fc78873add842e0  src/cloud_edge_robot_arm/vision/model_resolver.py
- 9e4eb325df202fc08b583eef4a90beba3ce6969f04850fb10d76510341b0509c  src/cloud_edge_robot_arm/vision/observations.py
- f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b  src/cloud_edge_robot_arm/vision/capture.py
- 599221eb2289325445b74fbd30d38d2d8b898a2a711853b1d3e875b66cd005d8  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-01/probe/role-probe-report.json
- ea32894030b104d09baad450428382604083e0f099eb662a7fbdd6a473688471  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-01/probe/attempt-00/request.raw
- 6ae4bb309f5d5dee8e097591ba01dee7754a00f713719b8ac4d0d8ddab018f1c  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-01/probe/attempt-01/request.raw
- 93b74a7231e6452bd32266911eb6ce156dda6093e849a08e34d024101db1edde  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-01/probe/attempt-02/request.raw
- 8ce7347f08e64c054763a27013dddb3c0413c7c47332d8280013afb9856393b5  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-01/probe/attempt-03/request.raw
