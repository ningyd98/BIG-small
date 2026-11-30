# 同一 recorder 的训练光学借用

原失败：collection PRE 在 recorder，ClearanceEpisode.execute 会重复 capture PRE、建立独立 executor；当前 captured_feedback 只有高层 RobotState，无原始七轴、两指、相机编码器。

在当前 native recorder 的两动作训练条件下扩展同次曝光编码器登记；在正常 APPROACH 派发和已有光学反馈通过后，对照同一曝光的闭包/lease/binding/原事件。缺少原光学正控仍原门拒绝，不能把 RGBD 读通当成准入。

仅选 dense-fit-01/02 索引首个 APPROACH PRE 和紧接首个 FEEDBACK；若无则报告，以首个有归档的同阶段光学帧验证字段边界。用原生模型与封存 marker 光学读回。固定错像素/时钟/重放/过期/跨作业/首拒对照。

不发行或运行实际训练；零采集/物理/签发，不读 B03。保留旧代与 prepare-only。

输入与 SHA256 见 plan.json。
