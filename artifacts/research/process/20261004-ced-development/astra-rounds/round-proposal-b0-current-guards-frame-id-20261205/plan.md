# B0 软件采集帧身份修正

## 首次失败

AB-a 在真实 PilotWorkerAttempt/SQLite 夹具中构造软件帧时退出。measure_current_wait.py:209 的 RGBDObservation.model_validate 收到不同的 -capture 与 -frame 身份，冻结 observations.py:45 明确拒绝。原目录及 stderr/stdout/exit 保留；本次没有 WAIT 回调或原生计时。

## 唯一修订

在私有后继夹具构造这份软件帧时仅生成一次新的非空 frame_id，并将同一字符串显式传给 observation_id 和 frame_id。每个 attempt 仍用自己的软件标识，保留真实归档 RGB/depth 字节、由原模型计算的新证据校验和、新 UTC、当前 episode、合法 job/lease/role/PLAN 链。禁止改模型验证器、复用原场次旧身份/旧时间或 model_construct 绕过校验。复核 diff 仅含此身份修正。

## 验收

新私有输出根，保留旧 AB-a 原件。先用原 model_validate 核对同 ID 成功、两不同非空 ID 仍拒绝、RGB/depth 字节摘要相同且新 UTC/episode 绑定成立。然后仅依父计划执行新的完整 AB/BA 软件测量，独立数据库、正常 reserve_capture/complete_capture/reserve_plan、透明对照与真实守卫原样；任何新的阻断留存另轮，单纯帧通过不计 WAIT 成绩。零云/渲染/动作/原生积分。本轮只写计划。

## 输入 SHA‑256

- `aca6367c397b83b36b7b4d688ac00c7e20c694e35685b84b74cc1900755b7cab`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-guards-accounting-20261205/plan.json`
- `c19a4ffc99731ee952a317cf59e123915e934663faeb5b87cd897a8509d77be6`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-guards-accounting-20261205/measure_current_wait.py`
- `9ea8086b701b4432ed56cdd58ec02c0195cf7896d63b4f417a2f15f3b9bc844f`  `/tmp/bigsmall-b0-current-guards.IUete2/AB-a.stderr`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-current-guards.IUete2/AB-a.stdout`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-current-guards.IUete2/AB-a.exit`
- `77b8bd15aa248cac2f7a627a1637c0cc9f90b13d4501b961f688b9504399e5d6`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/frames/001/observation.json`
- `ca87b4ed63079fb0384f14672ac3fb3cc90a44e1a601811ff4902a5e48a1287b`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/frames/001/rgb.png`
- `a832aa087e17ac65e5d9d23fc1b3c7301b83f4b5bcf5f64abb356f65835f43f8`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/frames/001/depth.f32`
- `9e4eb325df202fc08b583eef4a90beba3ce6969f04850fb10d76510341b0509c`  `git:fe46c8925a94808d13d1fe02d6b3f09fca366053:src/cloud_edge_robot_arm/vision/observations.py`
