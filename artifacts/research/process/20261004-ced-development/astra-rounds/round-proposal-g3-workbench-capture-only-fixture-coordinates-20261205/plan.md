# 真实相机离线 transport 夹具的坐标协议复核

## 实际故障

native-stale-01：真实 llvmpipe 相机一次、单次离线 transport、零外发；两处十秒检查通过，但 planning_source_usable=false，终态 WORKER_CAPTURE_ONLY_PLAN_NOT_ADOPTABLE。原八步回复文本摘要 156ef67b03147d99a59a16c4c2cdf1421790717633297ae869b646089ede6bca。原真实角色/episode 的 transmitted image 为320×240、normalized_1000；原目标 [560,500]、区域 [414,308] 在原320×240观测经生产转换为 [179,120]、[132,73]。失败槽 snapshot 同尺寸但 coordinate_system=pixel；生产 display_to_observation_pixel 会以 selected pixel is outside transmitted image 拒绝，adapter 可形成 sentinel 且 parse_error 仍为空。未生成 original_pixel_target/destination、未采用，不属于采集阶段A动作结果。

## 限定接线

仅变更临时 native_capture.py 的离线 transport fixture 建立逻辑。tests.test_visual_worker_factory.software_factory 内导入 tests.test_ced_runtime_binding.role_binding，随后根据真实 planner settings 重建软件 cloud request_config_hash。可在其调用前仅包装测试构造器的返回/初始化，将新测试 planner 的 image_size、coordinate_system 设置为由原件核得的 [320,240]、normalized_1000，再由 fixture 普通构造派生一致的测试 snapshot/binding；若需要，显式调用正常 binding.validate(planner) 验证。新 bundle 只作软件 fixture，禁止伪称旧付费角色同代认证。不得修改 production/test 文件或事后绕过验证；保留原 bytes、技能与判据，不能将点预转后当新回包，不能根据点值推断坐标系。复核新消息的坐标说明、schema、图像数量/尺寸/显示变换、新实拍观测大小、模型输入与原回包哈希。实际新帧下的几何/身份须如实测量，旧点不能证明新实拍画面等于原云输入。

## 预演与正负对照

先禁网以冻结旧观测及回包重建普通 grounding，核 normalized_1000 的实际像素与完整八步；pixel 负控须复现越界/sentinel，保留 native-stale-01 原件与包、日志，绝不覆盖。两臂各用新的独立 seed、空输出根与 SQLite/claim，并预先列旧 seed 排除；登记同一默认 S01 固定初态重复、同一原文、同配置、同渲染器、同任务，唯有预注册 delay 不同。fresh 目标帧龄≤5s，stale 目标>5s且≤10s（可沿失败槽5.26s传输延时，但按实际同域回执分类）。各臂最多单次 fixture 调用，独立拒网；实测接收及 SQLite 两处、首帧→采用→BOUND、budget/claim、真实 recorder.capture、无普通命令，正常保护留存。若因新场景像素、角色、时钟或 native gate 不符，记录真实首拒，不裁剪、重签或自动替换试验。

## 验收边界

fresh 不得领取陈旧专用票；stale 仅在全部真实 owner/原角色绑定/预算/硬停通过时进入一次性物理采集，记录源模式、实际相机/operation/原帧与新帧、终态/0普通技能。若新 seed 图像不支持同一回复，止于实际 grounding 拒绝，不强制采用。双冷核 SQLite、持久领取与 raw 摘要。仅将结果定为真实相机与执行器、离线历史回复与软件角色夹具的开发验证；不派云、不启实体、不声称新付费或正式 G3。当前轮只写计划、零模拟。

原件与夹具 SHA256 见 plan.json。
