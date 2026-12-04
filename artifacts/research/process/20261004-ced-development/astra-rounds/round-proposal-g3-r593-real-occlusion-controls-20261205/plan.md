# r593 同域真实前景对照采集

## 可执行目标

新轮单独授权范围仅为同域配对的无指令 MuJoCo 光学采集。上一轮回放到此结束；正式 MOVE_ABOVE 首槽继续封存。两份盲结果逐字一致，但两个清晰帧均兼容10 mm前景；4倍误差核为空。中心6.474 mm、旋转4.354°、角点1.190 px、深度4.740 mm为同祖先历史经验最大值。

## 配方与分组

固定版本 416286920ece20bc7029e36eee42f25cef345a18、320×240、相机/ID7/原物块 XYZ、yaw=.11、控制器与噪声不动。预先登记3个物理控制布局A/B/C，每组固定三个独立 reset（CLEAR/EDGE/INTERIOR），共9个无动作 episode、每个仅一个 step120 首帧。独立地登记各组不同前景物体尺寸/位置、编译 XML/父祖先、分离与种子；三个条件使用相同组内种子/启动参数及相同采帧次序。CLEAR 取原未修改派生XML；它在三组共享物理基线，统计按相关组报告，不能宣称三组全物理独立，更不能计正式九组。A/B/C以同一相机投影中的目标中心和局部左右/上下轴事前解析放置真实静态前景片，A/B距注册目标顶面10/20mm，C为10mm、同色困难对照；组间采用不同边或内部偏移。以渲染像素足迹预设EDGE约2×6px穿过外边、INTERIOR约3×3px完全在目标投影内；从名义固定顶面经相机射线变换到世界坐标，记录中心/尺寸/厚度/朝向和公称分离。预先封存精确数字、颜色和 XML 哈希，之后不得依据图像重摆。仅增加worldbody固定非接触视觉geom（contype=conaffinity=0，不接触物块或标记），独立名称/材质；无新相机或透明后处理。实例评分核真正可见前景与位置，未命中保留 ineffective，不能重拍挑帧。

## 运行

研究私有 prepare_controls.py 仅接受封闭枚举、登记九行 manifest，校验 XML 差异除一个 geom/材质外不变；采集器只接受该 manifest 与未消耗 case，独占renderer、软件 EGL/禁外网。复用真实 backend.initialize(config,model_xml=case_xml)→正常 reset(recipe.scenario(seed))→120真实被动 settle→借用 MuJoCoCaptureSession.capture_with_instances 一次→shutdown。pose/grasp profile、相机和前后状态一致；禁止故障、IK、控制命令或抓取。每例120s、512MiB上限；逐例串行。读回 RGB PNG、float depth、valid、实例/几何标签、同状态三pass、时间、命令/接触/真实步数并原子落盘。评分器另行获取实例+真几何；盲测目录中连 case 类型/文件名也用随机代号，排除 XML/种子/标签/位置泄漏。

## 光学证伪

预注册正/负/UNKNOWN 三分表：CLEAR 真实实例可见且无遮挡；EDGE/INTERIOR 真实前景覆盖与标记可见性均实测，报告逐像素数量及深度差。固定上一轮 bounds 与1/2/4倍敏感性分别重跑原盲算法，不以最有利尺度署名。逐一记录 clear/occluded 假设、核心与外环、深度冲突、不可辨像素。任一真实遮挡被判完整即否证；无任何清晰样本获得独占支持则无区分力；困难同色同深情况必须 UNKNOWN。双独立冷读后才解盲比较。采集只实证已登记类型，不隐含对所有遮挡的保证。

## 误差与后续

相机逐像素高斯σ=.001m无有限硬界；可事前报给定全批观测数 N 与风险 α 的双侧正态逆分位 σΦ⁻¹(1−α/(2N)) 作为模型条件的族误差统计界，N 冻结全部有效比较的保守上界；角点/刚体/时钟/深度系统偏差须另有可追溯校准，不能被该公式吸收。将后续独立物理序列留作整组保留集；本9例不足以证明低误放率或发布硬资格。

## 高净空路径

仅另作离线可达性/安全可辨性报告：从在线同帧可证的目标与障碍物体积包络出发，验证既有 MOVE_ABOVE 的实际接地目标和完整臂/夹爪扫掠体在全路径对所有允许状态的净距下界、IK合法解/关节与速度界、原保护和工作空间；视线外/盲区保持未知。GT只用于事后证伪。在原 dt、5秒 PRE/POST、连续新鲜度、真实 owner 和原动作语义下，若安全高度须改目标或完整轮廓仍是原必需前提，高净空不授权原 MOVE_ABOVE。任何动作版本、全臂碰撞证书、独立保护来源与实动验证须另案；本轮不发令。

## 输入 SHA256

- e05d3452694310e1c368a0879e3ff677fecb4bda213243ae6e5d9f55f26a124f  /tmp/bigsmall-r593-support.0N5Jqw/out/fit/bounds.json
- c66017e22f217f3f35316d289132aaa45cfcc4d25140df2e1d51285303acbf9d  /tmp/bigsmall-r593-support.0N5Jqw/out/blind-a/sealed.json
- c66017e22f217f3f35316d289132aaa45cfcc4d25140df2e1d51285303acbf9d  /tmp/bigsmall-r593-support.0N5Jqw/out/blind-b/sealed.json
- 944ac566b16759c6d6cfb4810b4341effb61dd2cf7aa01b2448c854739866e8c  /tmp/bigsmall-r593-support.0N5Jqw/out/scoring/report.json
- 944ac566b16759c6d6cfb4810b4341effb61dd2cf7aa01b2448c854739866e8c  /tmp/bigsmall-r593-support.0N5Jqw/out/scoring/report-shuffled.json
- 372d6ca985e0087cfac6132c07a005f66e85ac8a13dda8b3906a76488898bc7d  /tmp/bigsmall-r593-support.0N5Jqw/out/synthetic.xml
- fb2c362dc56c525d7320560ee113d6bc0ff6d39aee14717785e9fcb368e78a5c  /tmp/bigsmall-r593-support.0N5Jqw/run_support.sh
- 43284570ff46c0de96711133ecf4b66ee056fff7b1b5220f6c87225ccfaf4499  /tmp/bigsmall-r593-support.0N5Jqw/program/blind_support_test.py
- 7eac8e5729e9e1fdd7f30f40d2a15c400fc778ead50412ceb2fe120d853652c3  /tmp/bigsmall-r593-support.0N5Jqw/program/fit_support_bounds.py
- bd6366489c961f74d5d3579e0c96f29213181a1c0049e1fa3fd455d90b4051b9  /tmp/bigsmall-r593-support.0N5Jqw/program/prepare_support_inputs.py
- 3283e91ddcd0d1eefa0939dba26d8b7f6b4afda3b050d0102b8d1009c30ae012  /tmp/bigsmall-r593-support.0N5Jqw/program/score_support.py
- 8a74a396493e63eee86673fcac714f7b6e993d3db5ff1af9f6514eaca5b4d8e4  /tmp/bigsmall-r593-support.0N5Jqw/program/support_geometry.py
- 5be923d6dfdfbb47798805065a53062dd0252f8d1f0e6f4aa94354e22ad0901c  /tmp/bigsmall-r593-support.0N5Jqw/program/test_support_geometry.py
- cf48c34f10e679bf2a23d860dc4f4ae8f80b096a532a5149e631bedc9ccf4dfe  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-continuous-support-test-20261205/plan.json
- 0bdff0a9f964f2fb21550fbb455e4f96c21d2b49e71c56e38f5fa9407454e396  /tmp/bigsmall-r593-contour-diagnostic.FLWpZL/support-counterfactual.json
- 5ed00556a369f04bb2272e068b9ef7fc305d77b0eb142c62fa7e0b5608bdc2a7  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/capture.py
- b8c489faccbc1de21e33541b886d3b5183f0f4a158a195410dd2a84fe3fbc1c3  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/r593_reset_recipe.py
- d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation/mujoco/camera.py
- 69cbfd55c37c9dfd675bd0ecbaf50d7b178c77f442cd8735ec59c5b1b2ce9c64  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py
- bca0eb7c8b565f5c2040451f505c6b6f94879d3ffb5dbfe211f24f4cb169e5d1  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/configs/research/r593_teacher_reset.json
- 7237d05dca61f70a358ae6a95bfd32eab44b49979f4c2c62e3ed2da410ce1aea  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/configs/research/native_r593_move_above_teacher_v1.json
- 1f8f5422846ba768167d40463e11cb7a556370faa393488669b679209d542925  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation/mujoco/native_horizon.py
