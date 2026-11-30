# 两槽训练执行前检查

基线 2a8a12af。两槽分别经过真实资源选择、任务合同编译和启动入口检查，均在创建作业目录或 claim 之前停于原发布门。本轮实际训练次数、RESET、积分、曝光和签发数均为零。

## 冻结输入与首拒

plan.json 及 plan-freeze.sha256 登记输入。frozen-red.json 和 frozen-cold.json 记录原 c44 代的两次独立检查。端翼资源能构造至未初始化状态。外部准备件与旧作业校核在父分配摘要、尝试次数语义和作业身份上不兼容。原 V2 拒绝无归属的原生后端。owner-amendment.json 另登记日志首条错误沿用本代作为父代的问题，record-initial.json 保留初次结果。

## 实现与验证

从外部光学准备记录和原父分配逐项验证固定任务、角色、场景、种子、装配、代、合同和预算。准备件 attempts=0；生成单独请求后，作业绑定请求摘要，测量编译仍绑定原光学合同。新 V2 原生接线要求同次 worker、机器人、活会话、反馈闭包、计数阶段和原执行发布校核。普通使用保留原路径。作业启动和 prepare_once 均在创建 claim 前校核。

|项目|SHA256|
|---|---|
|候选运行代|5aba1c38d07bd7f51e2ce9ce507931c7f0e958820a18606ce3355354b2d13447|
|派生说明|642e0cad4bd75c3ad6e2e72c123c926c87f8c8755c16a2fb8de998badd358e67|
|仅准备光学批次|bde849ef88c6f3d16be5bc6c7454cfefa0218f8d07013b9c0e2bdf2413ae78da|
|两槽执行请求|fc25613e6a51fa4d35684a5e48fb89c9e0cbc815cfb41948a885bf5b21540cc8|

check-1.json 与 check-2.json 是独立进程对同一准备件的结果。变更合同字段、过期作业、无主后端、错摘要均拒绝。原发布读取器直接读取未签发请求报 registered operational calibration protocol required；即使测试替身提供已解析协议，真实启动仍报 issued training build is prepare-only; execution release required。请求摘要比对只确认字节一致，授权仍须来自独立可信来源。

record-final.json 与 record-cold.json 运行真实 V2 代码及临时目录中的真实计数器，使用记录替身的状态和时钟。fit-a 从 856 起，首窗 2552–2560，341 条命令；fit-b 从 864 起，首窗 2536–2544，336 条命令。复用机器人核心的两组软件对照得到相同结果。陈旧反馈在 864/872 停止，均无首窗。日志首条正确保留父代。此验证仅覆盖合成反馈上的控制与停止；同次现场光学资格、物理响应和墙钟时限仍待真实证据。既有回归 80 项通过。

## 额度及执行边界

每槽拟议至多一次、120 秒、RESET 1、分段预留积分 3008、采集尝试 6427、绘制尝试 19281。前缀各段不可互借；MOVE_ABOVE 受 960 步及 8 秒双限，APPROACH 含首窗受 1920 步及 8 秒约束。失败尝试计费，首拒或首窗结束后停止，后继 GRASP 没有额度。两槽请求共两次，当前实际授权为零。原 18°、原光学与同步保护保持。

## 剩余工程依赖

原 read_protocol 与 NativeResources.require_execution_release 尚无可信的开发训练执行发行及消费通路。后续需由受信发行端在显式授权后绑定本批次和两槽请求、指定运行代、合同、同作业身份及硬上限，执行端必须校验来源、作用域和一次性消费。公开 SHA 本身不能证明授权。本轮真实发布原件维持仅准备。现场还需同次 RESET、编码器与曝光绑定、独占设备及逐步保护。现阶段不能安排实跑，也未给出物理晋级结论。

从开发树根目录，用项目解释器执行下述只读预检。构建及私有原始树见 build.json 与 assemble.py；复核时保留相同私有工作路径。

```sh
R=artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-execution-contract-preflight-20261130
O=experiments/results/g1-training-execution-contract-preflight-20261130
python -I -B "$R/check.py" --build "$R/build.json" --batch "$R/preparation-batch.json" --private-root "$O"
python -I -B "$R/record.py"
sha256sum --quiet -c "$R/receipts.sha256"
```
