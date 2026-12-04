# r593 连续投影与遮挡可辨识检验

## 已决事项

416286920ece20bc7029e36eee42f25cef345a18。完整可见实例202像素的 A/H=.904145，实测上层色子集=.919786，旧色组件=.917085。本轮直接构造独立的连续投影可辨识检验。旧0.95仍生效，当前样本仅供已解盲工程诊断。

## 可执行的离线入口

在0700临时根实现两支纯本机 Python 程序 fit_support_bounds.py、blind_support_test.py 与独立评分器，三者输入目录分开。命令顺序为 fit_support_bounds.py --manifest CAL --out BOUNDS；blind_support_test.py --bounds BOUNDS --manifest BLIND --out SEALED；score_support.py --sealed SEALED --labels TRUTH --out REPORT。先用合成微型方盒对解析射线相交、投影边界、坐标轴、像素中心与面积覆盖做精确测试，再对已存 RGB/depth.f32/valid、相机和注册几何运行。观察模型无实例、真 pose、场景 seed 或全状态文件访问，禁止加载 MuJoCo backend 求真值。

## 独立误差来源

先验冻结同版本 320×240、光轴/畸变/内参和渲染采样方法、ID7尺寸与刚性变换公差、深度量化/噪声与 RGB-depth 对齐假设。查同族静止21帧与运动601帧的原注册、光照/设备/噪声/相机/marker和原真值，协议不等价即单列域外。只在独立校准程序使用评分真值，分别计算像素角点偏差、边界混色、深度残差与光学位姿误差；按物理祖先和独立运行划分校准/验证/测试及遮挡留出，绝不拆同一轨迹凑独立样本数。按各来源误差做最坏方向传播并记录单位与覆盖域。历史最大残差、拟合标准差和单次图像不构成硬界；统计界如用需事前覆盖率及独立组数，不能代替硬安全界。pose_markers.geometric_error_bound_m=None 时只出开发敏感性报告，资格 UNKNOWN。

## 连续域算法

用盲测同帧四个有序角点、有效深度、独立误差与标记附着几何生成全部相容姿态集合，保留多解。将固定盒体可见面以连续坐标投影并与每个像素的成像锥/面积足迹相交，求保守覆盖比例区间及最前表面深度区间。使用有界区间细分，对未能证明的分支扩大包络，预算用尽返回 UNKNOWN；禁止只采有限中心姿态就排除其他解。输出必需内域、可能边界、外邻环、逐像素残差及未决区域。RGB 边缘混色只按已验证光照/滤波模型解释，不使用深度与 RGB 有相同子像素混合的假定。连续模型输出的凸性/似然只能诊断。

## 遮挡可辨识判据

检验 Hclear 与 Hocc 两个像素可行性命题；Hocc 按预注册遮挡类别、大小、深度分离和边界缺损建立，不从该帧选择最小可见遮挡。内域须非空且有足够两轴覆盖及实测表面支持，边缘所有可能缺口须计入；前景、两种解释均可、噪声/同色同深/亚像素不可辨、坏深度或找不到相容无遮挡解一律 UNKNOWN。Hclear 成立且目标保护要求覆盖的 Hocc 全被排除才给 DEVELOPMENT_SUPPORTED；若威胁模型只排除部分遮挡须明确最坏未检出尺寸和深度，不能升为完整形状。将每个反证位置和不等式固化供独立冷读。

## 验证及停止

固定同相机、姿态、当前盲数据和所有阈值。正控应包含独立同域真实清晰帧，负控包含原 fixed-042001-edge_occluder 与 development-043005-interior_occluder；它们缺同域 ID7 时只能证旧保护仍拒绝。另需匹配光学域的真实边缘/内部遮挡和保留无遮挡轨迹，按冻结规则全部打分，包括 UNKNOWN 和原因；缺现成样本则列具体缺口，未来独立无动作采集需另案。本轮只能重放，不批准新采集或正式槽。合成负控另测单像素边缘、孔、同色遮挡、无效深度、相机/时间错配及阈值越界；同图隐藏评分真值与打乱真值后盲输出须逐字相同。异进程双冷读，任何已知遮挡误获支持、全拒导致无阳性、域错配、无独立界均不能开通。即使离线支持成立，也须另案审查显式版本的受管入口、全部后续 tracker/owner/时间/IK/碰撞保护和正式准入；不得替换旧门或消费首槽。

## 输入 SHA256

- 0bdff0a9f964f2fb21550fbb455e4f96c21d2b49e71c56e38f5fa9407454e396  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/support-counterfactual.json
- 1b701ecc04d6ad029f3e9c55481e3a7c351defd35189293551f84f75ee1fe862  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/projection.json
- 77429be445a7cd3587ea2986d533fc952322728e41917240ccc9358715af5c1c  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/depth.f32
- bfaa048a8a04666d69fde8604f870f4260d7d2d691d25f4d9b79d03bee5470fa  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/depth.png
- ddee50478ff861e5f73224f441f362be6c0a6ee615258180010e49b114bf5e7b  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/instance_geom_ids.i32
- 9c11ded221e57b06ca79904f67db3fd95fb8104ca175bd5b7a49b7f69a6e03e3  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/observation.json
- cf885e88b82ec99bdd3f2653524575d8f53a1843de03985a6f0a140d04ed3702  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/rgb.png
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/valid_mask.u8
- 23d35d95352f7e6aeb1512d99e1ca2da5b11dbd8c1875e8cddb3cb761ed13db6  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-optical-silhouette-evidence-20261205/plan.json
- 1bc8e1fc46c95098666692441da56b9c70000b1df41fa0dd1ee182edad4b5134  /tmp/bigsmall-abc-stage-isolation-20261203/report.md
- 0c500b6c10339e794693bc610447a2bc60d6901b535c3b9c58e7afb28442df38  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-passive-collection-01/cold-a.json
- 6c375bce17cedbbcf6ddcdea5a52ba933a740f94a2f5c6553822c0f365e92902  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/cold-key-a.json
- 2a4f2769c24655bb5d95677ce0e509d94578004e6640282f81c21a3ce2c4d7fb  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/registration.json
- 9a8919c9a0b9bd90396aea3eb2359b3ede0b94193947cf09e7730bcb1c4e87ef  cache/research/proposal-all-tests-sol62-20261130/g3-renderer-realtime-discrimination-01/cold-a.json
- 68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/pose_markers.py
- 1a34ac6aa012cd58ab9016387310ebea044169b05b59286f4c5a8c540d3c6afc  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/tracking.py
- b8c489faccbc1de21e33541b886d3b5183f0f4a158a195410dd2a84fe3fbc1c3  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/r593_reset_recipe.py
- 7b9317f0f95cf56937f188ea6d1990dcfec669a915ef735e33e1125a3926a887  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/native_collection_grounding.py
- bca0eb7c8b565f5c2040451f505c6b6f94879d3ffb5dbfe211f24f4cb169e5d1  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/configs/research/r593_teacher_reset.json
- 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml
