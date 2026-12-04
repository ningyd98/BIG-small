# r593 标记内域深度与姿态轴向隔离

## 问题与可证伪假设

证据代 41343ea205fb67e078817709d074b5ad3b0c4fb0，运行源 416286920ece20bc7029e36eee42f25cef345a18。完整202像素凸性仅.904，上一版各向同性中心6.474mm、角度4.354°造成清晰帧仍 UNKNOWN。404标记实例像素仅作评分事实。假设仅改善 z/roll/pitch 可使20mm分离前景与清晰顶面在必需内域可辨，而横向轮廓仍可能不确定。固定同一 RGB-D、注册、xy/yaw 包络和既有判据做成对消融。

## 盲侧算法与门

重现生产零纠错 ArUco ID7、四角与中心5个3×3中位深度及其原姿态，记录每个 patch 的范围与轴向残差。原检测若拒即 UNKNOWN。独立支路只以 RGB 检测四边形取像素中心距四边均≥2px的内域，按有效 mask 与有限正 optical_z 取样；固定交错格点分拟合/留验，要求两组各≥16点、图像双轴均有跨度、拟合矩阵满秩，任一条件缺失拒绝。保留所有异常点/缺失率，不靠删除高残差获益。不得以实例掩码作ROI。

## 计算

用归一化光线 x=(u−cx)/fx,y=(v−cy)/fy，拟合 1/z=ax+by+c，以中心光线反解深度；平面法向 ∝(a,b,c)，只取已注册朝向，检查可见域分母为正。结合角点投影的中心、yaw及刚性注册 marker→object→top 变换至表面，非零偏心臂的 roll/pitch/yaw 对高度与横向的交叉影响须显式传播；保留 xy/yaw 原界，不将6.474mm三维半径误用为新的轴向真界。固定三路 baseline、只换中心深度、换深度与法向。另留一套理想轴向真值仅在评分器内计算上限，不能进入盲输出。

## 统计及不确定

相机模拟向 optical_z 加高斯1mm噪声，逆深度异方差；点估计可用预定加权最小二乘，权重按 delta method 与 z^4 成正比。区间另以原 z 空间构造：对全批 N≤9×320×240 深度像素、预定族风险α=.01用双侧高斯 Bonferroni 尾界，端点反演成每个1/z约束，以半空间交包住平面系数并传播到顶面和各射线；含独立验证的深度系统偏差、相机/配准/畸变、刚体及角点区间，不以残差低代替。留验点必须与区间可行。无可溯源系统界、模型不符或区间空/无界，输出条件统计/经验敏感性和 UNKNOWN。历史21+601为同祖先序列，按物理祖先留出，不能按像素/帧当独立组。

## 主检验及失败分支

沿原连续支持同一算法和威胁模型，逐帧报告相同光线下预测顶面 z 区间宽度、实际深度区间、内域大小、边缘未决数、与近10/20mm前景解释是否互斥。解盲后比较 B 清晰/20mm 实际前景、A 浅层边缘与内部、C 同色反例；固定判据为所有原清晰对照不得误报已见前景、任何实际遮挡不得判完整；B 的几何实证前景若落必需内域且被证区分，记录定位和敏感性。必需域外的真实边缘遮挡须保持遮挡解释存在。对于仍兼容前景的清晰帧只报告轴向改进，不计可授权完整。若理想轴向也不能区分，则余下限制来自横向/采样/遮挡不可辨；不得回调侵蚀半径、阈值或更换留出样本。

## 实施顺序

仅在新0700私有目录实现 marker_plane_blind.py 与 score_marker_plane.py，并冻结代码和规则 SHA。用解析合成平面/倾斜/无效深度/退化与错误ID验证符号、刚体和拒绝。沿既有 run_support_strict.sh 的净化方式，盲进程仅挂九个匿名 case 的rgb.png、depth.f32、mask.u8、白名单相机元数据及受管几何常量。两个独立断网进程执行 marker_plane_blind.py --manifest /blind/manifest.json --out /fresh/sealed.json；按字节比对再单独挂原物理数据、实例、组别与验证源做评分，换序/打乱真值不得改变盲结果。保存输入前后 SHA、stdout/stderr/exit、每轴残差与完整九行输出；不得重拍或筛样。全部案例此前已公开评分，属于锁定规则的回顾性检验，不称前瞻性保留验证。

## 结论边界

独立无运动数据无法验证受保护动作的全时窗。只有未来另有经接受的独立全域传感器/几何界、同域真实独立遮挡保留集、完整原 PRE/POST、时效、IK、碰撞与真实 owner 证据时才可另案评估 MOVE_ABOVE。本轮无云、无运动槽、无真实机器人，无生产改动。

## 输入 SHA256

- affc8a9e499c94bae38d3301c733e8cfb87c8e51fa64ffc6a8188b5f9db6f04e  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-01/depth.f32
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-01/mask.u8
- 8c017f853573852daeb45aaf9635453eb3cfee90f7112d65eb2745778d7aa094  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-01/observation.json
- cf885e88b82ec99bdd3f2653524575d8f53a1843de03985a6f0a140d04ed3702  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-01/rgb.png
- 36dfab5ddf9ca51461ab3f74cde3455084255668da01dc0212b739df06f28762  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-02/depth.f32
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-02/mask.u8
- 1eef88005c71b99073ba1bd1426736db1787a879355cf70c5e0caa23f760ad1b  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-02/observation.json
- 955fcdc589541f89a3b27af7944a9706d4624a90223f4a0d3a5cee3e06ea6dc7  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-02/rgb.png
- 2d8eea4d6cde78fcfbe4752b8b8cff7d3bed41702de8bd826af9381d7d0ccff2  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-03/depth.f32
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-03/mask.u8
- cc2ad3920ee9f27f39e6f1d6b8ef8fc83fcca33c2adebae6c0e70c5570d7fc35  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-03/observation.json
- cf885e88b82ec99bdd3f2653524575d8f53a1843de03985a6f0a140d04ed3702  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-03/rgb.png
- 8e0a8a50774abd4d1d1ed8ba13413895fc888c3db755cb8b40ac085c965e9298  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-04/depth.f32
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-04/mask.u8
- dbc537bd2b9001882876f18a54f0e6819ab1611bf1007f992b7213203019f340  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-04/observation.json
- 9aa87f318fb97b88084dfcd393f70d47f38270d02d0d0dcac72559c8ff8a39f5  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-04/rgb.png
- 9e7b35cb93394c904a95d006aa487f88d7790cbe42d71f5481231937d258d87c  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-05/depth.f32
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-05/mask.u8
- bb4ee87a58a05813fdfadb3def98c36acb8f6c213b2a529555c0fdc35e9b7492  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-05/observation.json
- 134d54e1d2b10c11a07bce12cad4cfbe9e1e75bddd651c429e36bd2ed466ec34  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-05/rgb.png
- d7ebd4ac52b760bbb74017a91b1763a7527770b3687ce7499b5542134b720dc8  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-06/depth.f32
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-06/mask.u8
- 4bfe2e18fc233e09b623f989644207cd8956393317136024c82146e0fc1a299d  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-06/observation.json
- cd102b77b4b06384697ffccb448e64fa1536d9a2c874d90fbc09c42078483be6  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-06/rgb.png
- b842162a6d793b5ad61a0779a9f763b3f3912fe770b8d30bed923eda781a6a0c  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-07/depth.f32
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-07/mask.u8
- 8cda7b5c9a4a0e956639064a5357397f8499140002a48a0faf2aa3f3996ac570  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-07/observation.json
- cf885e88b82ec99bdd3f2653524575d8f53a1843de03985a6f0a140d04ed3702  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-07/rgb.png
- a46bee7c2f0966b7512da77764691cd5b017f7ce927eeb36921c8a28a023df16  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-08/depth.f32
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-08/mask.u8
- da04021b744bd7197c9e3017f304d9c4be4fe4c7ca51855c8be208365c8e1c73  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-08/observation.json
- 40723dea55d7d241239b4518cea85f54476ed7adbab18be1b6fbe87733328415  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-08/rgb.png
- 08520e1c1c0283ef0116325966c41864c778687213cf78be18cc3197557b4f4f  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-09/depth.f32
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-09/mask.u8
- 3b8c3797f789e0896d5fcb0bb2c9b39327463ca3b0e3302bdd7a8972b9c36aa5  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-09/observation.json
- 7bdd1a62fe9e7b5195c6e067a8f5597224e1e73e9b26e84bce7cab6eab6bc841  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/case-09/rgb.png
- fe0d910c6d1be7c757b82e1ed747a80a9244722754f384dac7332566f5ae5ba9  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/blind/manifest.json
- f988f87efc74ecce51ea697c7ef9d3796b260709fe7929470673c7e4f9e47028  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review/originals.sha256
- 0651b028e908320eb1b8c2a4e63cd3ec56512a417306786db6a89bcfd45c82ce  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/originals/terminal.json
- e902435216dfcb2f5391b7ad38cd78d0c486b6ac72664361eefb7d9e4f2071d7  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/registry/manifest.json
- 1e0eeaa220b58e6346b6fee094d50ed71c7c64fe7ebb3e493d2ab0b985581619  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/score-a/scored.json
- 1e0eeaa220b58e6346b6fee094d50ed71c7c64fe7ebb3e493d2ab0b985581619  cache/research/proposal-all-tests-sol62-20261130/g3-r593-paired-controls-20261205/review-resume/score-b/scored.json
- e05d3452694310e1c368a0879e3ff677fecb4bda213243ae6e5d9f55f26a124f  cache/research/proposal-all-tests-sol62-20261130/g3-r593-continuous-support-20261205/strict-out/fit/bounds.json
- 944ac566b16759c6d6cfb4810b4341effb61dd2cf7aa01b2448c854739866e8c  cache/research/proposal-all-tests-sol62-20261130/g3-r593-continuous-support-20261205/strict-out/scoring/report.json
- 7689d48562412747333960957a40d2120e8bebdf67236c731e6ea21af1ce3aa8  cache/research/proposal-all-tests-sol62-20261130/g3-r593-continuous-support-20261205/fit-in/manifest.json
- 6720f50d9df4175109950038ee489866a5f2a539b751160d88b28e256ab2fcc9  cache/research/proposal-all-tests-sol62-20261130/g3-r593-continuous-support-20261205/run_support_strict.sh
- cf48c34f10e679bf2a23d860dc4f4ae8f80b096a532a5149e631bedc9ccf4dfe  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-continuous-support-test-20261205/plan.json
- 3f22adaa0ef7579be22f1efd8c88ad04b7d9b329fddc8a304dca7881347b6da0  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-real-occlusion-controls-20261205/plan.json
- 68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/pose_markers.py
- 1a34ac6aa012cd58ab9016387310ebea044169b05b59286f4c5a8c540d3c6afc  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/tracking.py
- b8c489faccbc1de21e33541b886d3b5183f0f4a158a195410dd2a84fe3fbc1c3  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/r593_reset_recipe.py
- d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation/mujoco/camera.py
- bca0eb7c8b565f5c2040451f505c6b6f94879d3ffb5dbfe211f24f4cb169e5d1  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/configs/research/r593_teacher_reset.json
