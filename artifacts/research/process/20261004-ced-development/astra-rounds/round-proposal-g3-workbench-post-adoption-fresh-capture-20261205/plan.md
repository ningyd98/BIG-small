# 原合同采用后的受管重观测与新帧识别

## 实测与范围

固定红块单次响应5.005086秒，十秒 WORKER_COMPLETE 与 SQLite 验证通过。实际八步合同采用并绑定 recorder，随即 make_target_tracker 使用原帧，OpenCV 抛 capture_time_not_fresh，零普通技能，物块未稳定放入目标区。BOUND 是已观察到的来源身份；raw graph INVALID 单独处理。此轮审查授权链与新帧识别，无付费、无模拟、不直接修改生产。

## 控制流缺口

run_worker_online 的 adopt_plan→bind_worker_source→make_target_tracker 顺序有据。recapture 的 reserve_capture 对已采用计划只消费现有 _ordinary_capture_claim；runtime.route 仅在真正的 SQLite NEW_COMMIT 且 route=REOBSERVE 时设置它。HISTORICAL_DUPLICATE/STOP/CONTINUE、采用或原 raw 身份均不能授予拍摄。原 route 又在构造 SQL 请求前，用原采集 reference 与普通条件的 min(TTL,5s) 核 _operational_freshness，失败抛 original condition acquisition window unavailable，尚未扣减/颁发重观测。故原帧的同域5秒到期时无现成闭环。独立核时钟：tracker UTC _binding_reason 用 age>5；先从存证的同域保守上界与时间区间核原路由门，原调用未发生处不能写成实际返回。

## 仅准入诊断

首先双冷核完整原 DB/侧车副本与时间戳、原 adopted/checkpoint/hash、第一步 identity、实际 budget、正负判定和缺失的 route/capture。用无网隔离受控正例验证已采用且原条件窗仍有效时，普通 worker_route(CLOUD_RETURN) 可用真实当前 publication 和空 tracker facts 得到原事务结果。只有 NEW_COMMIT+REOBSERVE 才允许一次 reserve→recorder.capture→complete_capture；是否需推进按已有正规路径明确登记，零步或一步不得虚改 sim_time。若返回其他决定、无 claim 或已届5秒，记录拒绝、零拍摄；不改真实 case。不得借用 reserve_effect_capture（需真实 completion）、假造事实/claim、手调私有字段或直接 camera.capture。

## 新帧身份与几何

新拍摄须绑定同一当前角色/场景/设备相机、校准、episode、job/attempt/lease、原合同+checkpoint 及来源哈希，唯一 frame/acquisition ID、递增时间，照原规则核 before/after、预算与单次 handle，操作原件从 native recorder 发出。旧模型目标和区域仅作非授权的历史假设；不可将旧 pixel、support_z、深度、TCP/偏移、上轮 tracker mask 或 valid 标签填入新帧。以当前新 RGB-D 独立验证原目标/区域语义与唯一可见支持、校准/内外参/有效深度，重新估计局部地面、物块轮廓/高度/区域几何，并核现行 tracker、intent、top_grasp 及关联门；不能从单纯红色一致推断身份。若现有模块没有可验证的新像素/身份来源，诚实报告第二个独立缺口，单独立项。instances 与原件真值只离线评分。

## 正负对照与边界

独立对照包括合法尚新原帧→真实 REOBSERVE→新同场新帧、陈旧原帧零 claim、预算耗尽、历史重复/并发 claim、失租/换角色/错 checkpoint、错相机或 episode、重复帧、短时移动、同色干扰、红块遮挡、旧坐标被另一物体占据、无深度/无校准，均按原门拒绝。验证消耗次数、原始 raw 摄像/物理时序、无新云请求、无普通动作；新帧 tracker 仍限5秒。分开报告取得新帧、识别与几何、具备动作校准三个结果。

## 后续决策

如果已采用且陈旧原帧无法取得普通 route claim，另开 Astra 审查一个明确限定于首步前的 capture-only 授权：独立持久 owner/事件、消耗既有重观测预算一次、检查角色/租约/硬停止、同 checkpoint、禁止重放，不以过期图授权条件或动作。只有受管合法采集与独立新帧识别两者均已验证，才可另行登记真实隔离验证。继续原五秒动作/监督、10秒只适用于云建议，独立几何/运动校准不得借用；不得重写旧云帧、合同或将本轮结果登记为正式 G3 或放置成功。

原件与冻结源码 SHA256 见 plan.json。
