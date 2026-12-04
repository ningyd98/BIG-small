# r593 同帧光学轮廓证据

## 冻结事实

同一 step120 对齐三 pass；离线几何投影与实例均202目标像素，未发现前景遮挡。210个红像素为200个目标及10个桌面，遗漏2个目标，面积182.5/199=0.917085。原拒绝有效。一次解盲样本用于诊断；它不能单独验证安全性，禁止以这12个像素或此帧残差定参数。

## 先分离栅格与色分割

离线独立评分器用原 OpenCV 轮廓算法分别对原颜色 mask、真实实例目标 mask、离线物理投影 mask、仅去错色/仅补缺色的诊断反事实量取 A/H、边界、孔与原外环深度结论。若完美可见目标的栅格本身<0.95，记录现门在此分辨率下不可满足并停止以重分色寻求放行。上述理想掩码只保存在解盲评分器。

## 可证伪在线输入候选

新私有离线 reader 仅挂 RGB PNG、depth.f32、valid、清理后的已验相机内外参/时间与固定 r593 几何。严禁 projection/state/实例/labels/真姿态/固定现场坐标；独立审计打开清单，先封候选结果再解盲。由真实同帧 ID7 四角及深度恢复 marker 姿态，传播像素量化、标记定位、相机及 marker→object 刚体、深度误差的独立来源边界；对所有允许姿态逐射线建立必需内域、可能轮廓、可见面深度区间和外环。证明包含所有允许解，包括姿态歧义；无独立保守界、深度噪声仅标准差、或 single-frame uncalibrated 时仅输出描述性结果和 UNKNOWN。

## 判据

主候选只从原红色连通域剔除有正证据的背景：同帧有效深度区间须与任何可能目标表面都不交，且与已证背景一致；目标/背景不能唯一分离则标 UNKNOWN。重算原0.95、唯一颜色身份、内部孔、边界深度、顶面/侧面与区域下游全套门。另独立记录每个必需像素的实测目标支持、可能边缘像素的歧义及前景冲突；禁止腐蚀掉未证边缘或把投影填充进测量掩码。两处缺色仅可报告深度/外观证据，不能凭深度相近排除同色同深遮挡；若欠独立可区分证据则不授予完整轮廓。输出旧判据与候选逐项理由并列。

## 控制与止步

复核真实历史 fixed-042001-edge_occluder（120遮挡像素）、development-043005-interior_occluder（12像素，曾触发轮廓拒绝）。历史归档缺当前同版 ID7/几何则必须 UNKNOWN，同时保留原 reader 拒因；这种跨版拒绝不算同域辨别能力。对当前冻结帧派生可重复负控：标记遮挡/错ID、移位、边缘或内部近距遮挡、红色相同且深度不可分遮挡、无效深度、断边、裁切、过时或错帧。标注派生性质。要求真实同域独立遮挡及清晰对照可用时另做保留集验证，不能用该已解盲帧替代。纯软件双冷读、同输入摘要与逐像素理由一致；任一误放/不确定、缺证或不能复算则记录 UNKNOWN。该轮仅离线分析，无生产更改、无重拍/新姿态、无云、无正式槽、无动作资格。

## 输入 SHA256

- 1b701ecc04d6ad029f3e9c55481e3a7c351defd35189293551f84f75ee1fe862  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/projection.json
- fedc96bb3d4406aaa74f830186cb2d4c92e72199ac37f324a502790f52d4cb76  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/diagnostic.log
- 3d0b89a8fc24bb6af7b7dc70083da1cd03546bfda3bd88cec5c24febb23417ba  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/diagnostic.py
- 77429be445a7cd3587ea2986d533fc952322728e41917240ccc9358715af5c1c  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/depth.f32
- bfaa048a8a04666d69fde8604f870f4260d7d2d691d25f4d9b79d03bee5470fa  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/depth.png
- ddee50478ff861e5f73224f441f362be6c0a6ee615258180010e49b114bf5e7b  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/instance_geom_ids.i32
- 9c11ded221e57b06ca79904f67db3fd95fb8104ca175bd5b7a49b7f69a6e03e3  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/observation.json
- cf885e88b82ec99bdd3f2653524575d8f53a1843de03985a6f0a140d04ed3702  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/rgb.png
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/frame/valid_mask.u8
- a8d2791a6be7e788968eab8224a33cf9981040e097311832935e0ae7ce0d2211  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-settled-contour-20261205/plan.json
- 1bc8e1fc46c95098666692441da56b9c70000b1df41fa0dd1ee182edad4b5134  /tmp/bigsmall-abc-stage-isolation-20261203/report.md
- f916f9f8ce7d852658d0e487c01a328016b7a01d64c08c5feedae441d40e0667  /tmp/bigsmall-abc-stage-isolation-20261203/audit-03.json
- 68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/pose_markers.py
- 1a34ac6aa012cd58ab9016387310ebea044169b05b59286f4c5a8c540d3c6afc  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/tracking.py
- b8c489faccbc1de21e33541b886d3b5183f0f4a158a195410dd2a84fe3fbc1c3  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/r593_reset_recipe.py
- 7b9317f0f95cf56937f188ea6d1990dcfec669a915ef735e33e1125a3926a887  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/native_collection_grounding.py
- bca0eb7c8b565f5c2040451f505c6b6f94879d3ffb5dbfe211f24f4cb169e5d1  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/configs/research/r593_teacher_reset.json
- ed7b051cc7f466f22e31441c4e84ba74ed90c73eb1e745e66d6d7fe227a72de6  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/tests/test_opencv_target_evidence.py
- 7e363f2b9e4d0c0a7faa0aed95cdfad61a6fbd1e2300cb1e4560ff043e637d66  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/tests/test_marker_extent_integration.py
