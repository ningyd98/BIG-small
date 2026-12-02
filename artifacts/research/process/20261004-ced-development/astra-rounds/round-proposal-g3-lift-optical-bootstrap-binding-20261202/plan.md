# LIFT 光学投影注册参考绑定修复计划

2026-12-02 · gpt-6.2-astra · c20e0bbf

## 故障与纠正

02/prepare.exit=1，stdout 已记录原文件、协议内容和源代三个摘要，stderr 在 prepare 第 143 行。前轮字段预审把 registered-tracker-bootstrap.acquisition 误读为 123。冻结 reader 的 native_full_horizon_originals.py 第 1740、1775–1783 行和 producer native_collection_application.py 第 893、2720–2771 行规定了字段关系。

## 固定绑定

registered-tracker-bootstrap.compiler_reference_acquisition、tracker-clock/bootstrap.acquisition（BOOTSTRAP_B）、timeline.bootstrap.acquisition 都是 123，源操作 364。registered-tracker-bootstrap.acquisition、tracker-clock/dispatch.acquisition（BOOTSTRAP_E）、timeline.dispatch.acquisition、timeline.active_tracker_reference_acquisition_id 都是 124，源操作 365。两次采集、两时钟各自 consumption_before/after、timeline.step_before/after 都是物理步 120，transition 为 BOOTSTRAP_TO_DISPATCH_BEFORE_FIRST_ACTION。两时钟 step_id/index 均为 null；注册 sidecar 无独立 step 字段。两张图的 identity、采集时间和 observation checksum 各自独立；完整值见 plan.json。

## 范围与验证

仅改本轮研究投影 prepare 的 bootstrap 来源断言并做对应纯软件负控。保持前轮 58 pin、456 源、协议 raw/canonical/generation 三重检查和 55,583 项清单约束。逐个校验 sidecar、时钟和被引用 source-frame 的 path/SHA，比较完整引用、实际 observation_id/checksum、原始 clock purpose、120 步与操作 364/365；不得仅把常量 123 改成 124 或用同 RGB 推断同一 observation。反例交换 123/124 关系、引用 SHA、时钟用途或步数各自应拒绝。正常入口使用新私有目录；五张固定分析帧仍为 123/7028/11107/11108/11109，124 独立作为已注册在线参考，不新增样本。继续上轮真实 LIFT POST、传感器 BOOTTIME、相机、字节、分量等原校验。其他新失败封存后另交 Astra。

## 前置和验收

复核本轮输入 SHA、前轮计划和真实原件，先保存原失败/修改前程序。成功收据须显示两个读回事务与同一物理步对应的两个不同采集身份，投影及后续盲/解盲验证仍循原计划。此次修复只涉及离线解析，不授权仿真、派发、新 claim 或正式资格。把统计与步骤结果保留至阶段总结。

完整引用和输入 SHA256 见 [plan.json](plan.json)。
