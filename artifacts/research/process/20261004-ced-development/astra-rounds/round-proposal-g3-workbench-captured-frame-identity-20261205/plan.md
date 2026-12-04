# 阶段 B：真实 SOURCE 帧的独立视觉身份核验

## 已读实证

最终 native-fresh-03 / native-stale-03 从公共 Workbench service 实际入队，SQLite 与 MuJoCo 真实执行，运输仅重放历史 Sol 文本。fresh seed 2026120510 已采用且无采集票；stale seed 2026120511 已采用，第二次真实相机调用前由独立 SQLite 连接实证 TAKEN，随后为 CAPTURED。双冷收据字节相同。原 ONLINE acquisition-3 与新 SOURCE acquisition-4 为同物理状态的独立采集。两臂均零普通技能、放置未验证；terminal_snapshot_mismatch 仍独立。早期 -02 资料只保留为对照。

## 新帧盲读

本轮以最终 stale-03 acquisition-4 为主证，只用新帧 rgb.png/depth.f32/mask.u8 做颜色扫描，未读原点、模型输出、instances 或物理真值作识别。将 RGB 解为[0,1]，复用 online_intent._matches 的红绿 HSV 区间（边界内缩2°、S>=.25、V>=.1），整幅 320×240 图用 OpenCV 八连通，沿用 tracker 的最小面积8。红色唯一组件左上(172,113)、14×14、195像素，绿色唯一组件左上(118,59)、29×30、870像素；各自全部 mask 有效、有限正深度，中位深度1.330214620m/1.395990729m，无额外小色块。此为真实本图独立可复验的可见颜色和距离，尚不足以证明唯一物体身份、支撑平面、误差界、姿态、稳定或可抓取。不可将这些测后像素、阈值调整或 bbox 固化为下一帧选择规则。

## B1 票据与盲输入边界

先写独立只读诊断 CLI：父进程在静止副本核 events.visual_initial_frame_captures、同一 job/run/attempt/lease 与 CAPTURED、origin.original_acquisition_id/acquisition-3、captured.acquisition_id/acquisition-4、capture_window_id/lower/upper、摄像源/采集摘要、media_sha256、observation_sha256、raw_acquisition_sha256、原始 owner/checkpoint/预算关系。提取只含登记任务、允许的 RGB-D/mask、相机内外参/校准版本、身份和新帧散列的独立 seal；子进程只读该包，禁止原 prompted points、云回复、instances、truth、scene geometry、上次 tracker、color/深度 oracle 或原始含标签的 source-frame 整文件。两冷独立对照输出组件、深度统计与确定性摘要，不把离线时间倒填为在线 freshness。fresh 没票必须在进入识别前拒绝。

## B2 新几何与身份的实施门

独立新帧 RGB-D 扫描产生像素建议；现有 validate_grounded_colors 只验给定颜色，OpenCVTargetTracker(observation,grounding) 要求原像素、support高度，均不能独自发现新目标。先复用任务语义/颜色验证与唯一连通性、完整边缘/绿色区域拓扑、目标周围真实支撑深度再估计、相机投影，按现行 _target_relief_above_local_support、resolve_top_grasp 拒绝无有效支撑/边缘/遮挡。永不使用旧像素或旧 support_z。分开记录当前观测对象候选、区域、姿态和任一不可用量，不能将深度中位数当误差证书。设持出帧和独立真负控：同色第二块、遮挡/红色干扰物占旧坐标、缺深度/掩膜、校准/相机不符、区域非矩形、错票/错媒体和超过5秒。可信前置未过只留识别诊断。

## 标记与动作检查

默认 scene.xml 缺已登记姿态标记，不能移用另一装配注册。正式有标记路径须按原 load_marker_registration 的 asset/role/camera/context 固定，detect_pose_marker 及 associate_marker_target 检唯一可见标记、同新帧和原生时钟；replay_marker_target_development 只可做离线诊断。若任务要求标记，本未标记帧报告 UNKNOWN。几何/未来运动两项独立校准 absent 时，native_action_contract→validate_evidence 仍须拒绝；top_grasp 的姿态估计和角色/资产匹配本身不构成完整动作校准。CAPTURE_ONLY_V1 在记录 receipt 后直接 WORKER_CAPTURE_ONLY_COMPLETED，execute 与 worker_dispatch_guard 亦有禁止普通技能的硬门。保持原票单用途，禁止在本轮把 SOURCE 改称 ONLINE、把票视作命令凭据或让 tracker 推进执行。

## 近期可执行边界

最短增量为新 SOURCE 票据盲读与识别专项、无网持出负控及双冷；支持后可单独增加只产出视觉诊断的非动作 hook，在 CAPTURED 与正常安全停止之间验证新帧当前5秒域，原流程和监督/预算/动作权限不变。若需实际新 Sol 仅验证归档/识别数据运输，可在冻结实现、同代真实角色复核、单个预注册固定S01种子/新 job、单POST限制与零动作护栏、拒网预演及相机票双冷就绪后另行登记；可得到合法早停或新 SOURCE 明确失败。当前候选不能进入有普通发令权限的真实付费槽，动作需要独立正规 fresh observation/身份/grounding/计算新动作误差与未来运动证书、真实 shield/owner/监督检查及单独审批；不得重放或转让 capture-only 票。原始 source graph 与正式研究分列。本轮仅写计划，未外呼或启动模拟。

## 两代比较

早期 -02 的红/绿中位深度为 1.3301/1.3960 m；最终 -03 的两组位置、面积和有效像素计数与其相同，深度数值有小幅差异。两次均支持固定场景内的可见颜色观察。此计划只作识别设计，不得自动发令。

候选工作区文件及真实原件 SHA256 见 plan.json。
