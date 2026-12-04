# r593 稳定后目标轮廓拒绝取证

原无队列软件 EGL，seed 6242038、320×240、1/240s、一次正常 reset 后120 settle。原脚本在 step120 先取 frame 再做30次同状态计时，tracker 只用首帧；日志保留 ID7 OBSERVED 与目标轮廓拒绝，无实际首帧媒体或面积值。未达 IK/派发，正式槽未消费。step0 的另一次成功只证明登记与 marker。

量测只新增私有诊断与独立读回：固定原配方、姿态 yaw=.11、相机(0.4,.08,1.35)、软件 EGL vendor/版本、seed、同一 renderer 锁、同捕获顺序与 RNG；允许一次同配方无队列复现，在首帧取得后立刻保存无损 RGB、逐像素 float depth、valid、geom IDs、映射表、相机和帧时间、episode/step、三pass状态摘要、编译 XML/源/配置 SHA。逐一证明借用 backend 无额外 reset、无额外积分、0命令。剩余计时帧如保留不能替换首帧。禁网/云/训练/真实机器人，无 claim，无 IK；120s、512MiB，先查资源。若不同结果仍照实封存，不筛帧或继续找触发。

盲读先冻结原 tracker 输入、目标颜色和 RGB-D 判决及摘要。按原编码逐像素重放：色度距离<.14、RGB极差>30、8连通且面积≥8、唯一组件与边界，再以 RETR_EXTERNAL/CHAIN_APPROX_SIMPLE 计算每个轮廓的像素顶点、面积A与凸包面积H，报告实际被选中者、H≤0 或 A/H<.95、到阈值的差、真实bbox和缺口坐标。内孔/无效深度和目的区不能充当前面拒因。相同原件两个独立进程复算，直接调用未修改 tracker 对照。

解盲阶段只在评分器对齐同帧实例。区分红块自身、附着标记各 geom、机械臂/指尖、其他遮挡体与背景；输出凸包缺口内各标签、目标实例但未中颜色的像素、目标实例轮廓自身的A/H、对应深度/有效性及边缘投影。用固定实际模型的可见表面与深度前后关系验证遮挡；背景凸包像素可能仅为旋转边界栅格化，不能自动推断遮挡或可见。像素/几何证据不足则 UNKNOWN。实例或物理真值不可流入 tracker、控制或 admission。

保留真实历史 fixed-042001-edge_occluder（120 遮挡像素）、development-043005-interior_occluder（12 像素，同名轮廓拒绝）的原有判决边界；不同代/不同几何仅作对照。原 test_opencv_target_evidence/test_marker_extent_integration 原阳性与拒绝继续核验，派生遮盖只算离线对照。若确证物理遮挡，应保持拒绝；若确证输入绑定/颜色处理缺陷，另起最小修复计划。若为有限像素分辨率，仅记录现行门对该合法几何的适用限制；任何新估计器须另案先验与独立遮挡反证。本轮不调阈值/形态学、不改资产/相机/姿态、不释放首槽；无结论仍保留原 RED。

## 输入 SHA256

- dd3d03b852fee6b2e98c42c9576cfa91987e7a692dc11637a93832964461db8b  /tmp/bigsmall-r593-move-preflight.KBvU1M/preflight.log
- 34456ecdb711bd9e73c423c026c1c64ccd3459f355076980dee5205e73ede9ab  /tmp/bigsmall-r593-move-preflight.KBvU1M/preflight.py
- 1bc8e1fc46c95098666692441da56b9c70000b1df41fa0dd1ee182edad4b5134  /tmp/bigsmall-abc-stage-isolation-20261203/report.md
- f916f9f8ce7d852658d0e487c01a328016b7a01d64c08c5feedae441d40e0667  /tmp/bigsmall-abc-stage-isolation-20261203/audit-03.json
- 59c91c6e3d7333b38fc41b22c81fb89262b80a58cf9a7f125afb6f2284ea2af5  /tmp/bigsmall-g3-r593-workbench.yn6Rro/cold-a.json
- a3bdc69a7bf3bcb5093a432c9195100a520916fdcd6e6058380b4a0139eebe26  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-first-action-calibration-20261205/plan.json
- 1a34ac6aa012cd58ab9016387310ebea044169b05b59286f4c5a8c540d3c6afc  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/tracking.py
- 7b9317f0f95cf56937f188ea6d1990dcfec669a915ef735e33e1125a3926a887  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/native_collection_grounding.py
- d49f88da1eb444fe3df5a82cac8342829de205908ecb6dfcee738f8171c4446d  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/native_r593_action_collection.py
- b8c489faccbc1de21e33541b886d3b5183f0f4a158a195410dd2a84fe3fbc1c3  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/r593_reset_recipe.py
- bca0eb7c8b565f5c2040451f505c6b6f94879d3ffb5dbfe211f24f4cb169e5d1  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/configs/research/r593_teacher_reset.json
- 7237d05dca61f70a358ae6a95bfd32eab44b49979f4c2c62e3ed2da410ce1aea  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/configs/research/native_r593_move_above_teacher_v1.json
- ed7b051cc7f466f22e31441c4e84ba74ed90c73eb1e745e66d6d7fe227a72de6  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/tests/test_opencv_target_evidence.py
- 7e363f2b9e4d0c0a7faa0aed95cdfad61a6fbd1e2300cb1e4560ff043e637d66  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/tests/test_marker_extent_integration.py
