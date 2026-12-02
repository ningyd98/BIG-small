# G3 目标运动首步执行器与标记身份回执的序列比较

GPT-6.2 Astra · 512f4a69593f579b63d7afd768dec2b6a6c00b79

## 首槽的真实边界

登记24120301，实际 backend.step(1) 已返回且计数为1。collect 第256行在写 actuator 前比较 list 与 prior 内的 tuple；asdict 递归但保留 tuple，JSON行落盘后才转为 array。故同值也必定不等。异常仅证明容器类型足以触发失败，不证明未持久化的 step1 两个向量确实逐值相同。原记录为1真实积分、1个step0物理行、1份step0 RGB-D、0 actuator行、0故障、0指令、0云。冻结终态、空文件、注册、首帧和所有失败证据；旧 scorer 对 partial 要求 steps+1 时不应补行或判旧槽为完整。

## 最小修复和审计

保留原源字节 SHA。在本轮私有研究副本只把 collect 内精确一次 list(control["pre_joint_positions_rad"]) == prior["joint_positions_rad"] 改为 tuple(control["pre_joint_positions_rad"]) == tuple(prior["joint_positions_rad"])，保持 prior is not None、step/样本计数、已知七关节 schema、原值精确逐项比较，不排序/容差/截断。复制或基于确定 SHA 的单点替换，断言唯一匹配，AST 比对 collect 其余节点相同。先列同类比较的左右类型和来源：targets 为 .tolist()；prior_reset 读自 JSON；step0转换左侧为 list；score_motion 两侧来自 JSON 均为 list；pass hash/相机数组、fault 和盲读输出按各自序列化边界逐项审查。对同根因的第二处也作精确单点修复：score_motion.py:91 的 estimate 来自 detect_pose_marker 后的 asdict，observed_marker_ids 仍为 tuple；改为 tuple(estimate["observed_marker_ids"]) == (7,)，保留其余 status、geometric_error_bound_m is None、角点和身份检查。私有 scorer 同样固定原 SHA 与唯一 AST 差异。若发现不同根因，暂停相关变更并登记，不广泛 normalize。

## 软件 RED/GREEN

独立无物理测试采用真实 dataclass/asdict 的 predecessor 和 actuator 形状，用固定7个已知值重现旧比较 False；新比较在 tuple/list 方向均通过，改变任一关节、少一项/多一项、错顺序都必须拒绝。用有序透明软件 backend 快照驱动真实 collect 的首两步比较/写入位置，断言捕获调换相邻步仍失败，不伪装 native。复核新 private source import、diff、编译、原存储预算/正负控、原 scorer 对完整流仍严格。历史 raw 不动，公布新源及正式运行前回执。 以原step0帧做独立只读单帧反证，核验 state hash/帧绑定/rigid_reference 后，由实际 OpenCV 和 asdict 复现旧 list 比较失败，修后仅准确一个ID7通过；空ID、错误ID、重复ID和非空误差界必须拒绝。两次新进程封存输入、stderr/stdout/exit 和输出摘要，原空诊断文件按空文件单列，不解释为成功。该单帧证据不能证明step1。

## 独立新登记与实跑

在全新前缀 g3-marked-family-target-motion-02 创建唯一 claim，独立开发 seed 24120302、唯一 assignment/group，注明与旧槽相同几何祖先，绝不作为独立正式分组。明确同步更新登记、SimulatorConfig、reset 场景种子及来源 verifier，而不修改历史登记、原脚本或结果。将私有 loader 和参数变化登记完整 SHA，冻结实际 import。沿已执行 registration 的600步/601密帧、1/240s、step60首发、+Y 0.03m/s持续1.5s、原安全走廊/施力上限/指尖停、120s外层和113s内层、512MiB和独占EGL；这轮修诊断，不引入720步的新工况。借用原 backend 正常共享 RNG，不修改内部读取。只有软件门通过才执行一次真实原生 collect；注册前保存源、原始预算与 run argv，用新 seed 不重复旧时钟/seed/slot，不得自行补发故障或再分配第三槽。

## 验收与停止

首先实际验证首步 actuator 指标与step0逐值、7维、关联 step/episode 一致，正常落盘。验正全部600个真实 actuator、601份连续物理/同步三pass RGBD、≤0.005模拟秒相邻间隔、完整故障开始结束/实际位移/原安全/命令云均零；不预判扰动或光学得分。封存后独立 OpenCV 盲读及两次物理冷评分，旧槽 INCOMPLETE 单列。任何停止保存真实步数和实际写入各流的条数，绝不补计；新意外需重立计划。

## SHA256

- 4087bce733a545a2b96e15d59af2d4a39770c9702a2f28eb0105cc072193085b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/plan.json
- 16e5943ab5b6b26eac0477bc5693bbde530bcf72ed1f0120dd3b0ed51149f4a6  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/target_motion.py
- b51ec991c3f9a0f8c09e3268c187128dda8633e4c313cebe64d8418ee1a13349  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/motion_inputs.py
- e89b0034e76a929c1ab25c822d5b926966e585bf09d3ea99cb5849656c98fa72  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/score_motion.py
- 9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/controls.exit
- e886e9bd802cae8c56f6937e4119de24a98cc64ef4447f958e8bd08194f693fd  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/controls.json
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/controls.stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/controls.stdout
- babc012dfd844b0bebbabca7e6ab7049269c61575a118e7da44786502f0bd237  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/devices.json
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/devices.stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/early-readback-02.json
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/early-readback.json
- 4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/native.exit
- 2d0d180f1a4de7bfaf0f501051741e3f96488a434ccd9d337f9a7b78624b2db5  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/native.stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/native.stdout
- 9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/register.exit
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/register.stderr
- 6372e5b27cb81ad78a631a44ff4ad24505ec3141d0506022734eb462a3fa7a01  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/register.stdout
- 579677f71f783d0ef0f6ea9d1f625fdcd06ca9731eff5b40c1ff4f389817f00c  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/registration.json
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/actuators.jsonl
- 4f39ca27e38e2c6eb3c199b9ee99e1ba179dd09f14324ba89d091b2a0b2c4119  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/blind/0000/depth.f32
- ead67fb995caf81baf503d0a083a615976f643d560026a9a7706af6926d252cc  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/blind/0000/mask.u8
- 598930cbb39e67221b818295b6fc6dbde45c35d01aecbfc10209cac9af0732bf  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/blind/0000/observation.json
- 3dce9d371f59246ae6d5a9060d51fa294bb603f438809a7b4d9c3277ff9ddf04  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/blind/0000/rgb.png
- 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/commands.json
- 894d5c5e27888b062be36c8f30dcc92a0743f9cafdbb090e97930d3d8ebb6044  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/egl.json
- 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/fault-events.json
- 45a4594375517bb1b0c89fb96ee1fcd5656536eee96c9486d3744164c0637b00  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/frames.jsonl
- d2b76129d5685f04529c299ad67cde836177865e26b1d959f48a4c29c5dde3bc  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/instances/0000.z
- 804c0edb3e808ee9d5486d18cf37d320419f43a51cf20a36be732b379628aee5  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/marker-reference.json
- 1ff7bb0d3687abc82b05db499fbb6c72056486c45cc83adc03229580b8f45713  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/physics.jsonl
- 9b5e329542d810b6dbe2f6d1fe32d1bcea08ecd30e98f6665749f9a86e901335  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/started.json
- 2e85d6daa7334679c1fb070495f30290e1fba17a2528f4fc2ffa95506762bda6  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/session/terminal.json
- 53c234e5e8472b6ac51c1ae1cab3fe06fad053beb8ebfd8977b010655bfdd3c3  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/software-ordinal.txt
- 498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0  src/cloud_edge_robot_arm/simulation/mujoco/backend.py
