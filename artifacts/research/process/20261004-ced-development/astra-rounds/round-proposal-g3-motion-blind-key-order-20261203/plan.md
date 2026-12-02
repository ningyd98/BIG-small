# G3 密集盲读评分的帧键规范化

GPT-6.2 Astra · 512f4a69593f579b63d7afd768dec2b6a6c00b79

## 原件和错误定位

24120302 原生 exit 0，terminal NATIVE_COMPLETE：600步、601帧、600个隐式step帧、零云/外部命令；wall 37.545s。两份冷评分独立在 validate_physics 后同一行退出1。原盲回执含0..600恰601个规范十进制字符串键，601 OBSERVED。blind_decode 生成 int 键；sort_keys 的序列化分别按数字与文本排序，例如2/10。44.523mm 为外部已报告的实测位移，须经本轮完整独立评分重算。不能仅凭排序解释先断言所有 payload 相等。

## 唯一修复

在新研究目录的私有 scorer 中复用已冻结 motion_successor.py 产生的上一代实际 scorer，包括已修的 ID7 tuple 检查。按旧源 SHA+单一 AST 位置替换 score 内唯一 canonical(blind)==canonical(read(...)) 检查；先验证 blind keys 类型严格 int（排除bool）且等于已验 frame_records 的连续 step 集合，原 JSON 严格解析拒绝重复键/非有限数，要求顶层键严格等于 {str(i) for i in steps}。只把内存最外层键变为 str(i)，对两侧使用相同原 bridge.canonical、排序策略与完整嵌套值逐字对照；或逐 i 独立 canonical 对比并校验完整键集。不得将任意输入键 int() 后覆盖别名，禁止修改 blind 本体（下游仍以整数索引）、阈值、门、序列或字段，不忽略任何位姿/标识/时间差异。保存补丁、原源码、私有源码及 import origins；不改原 motion_successor.py 或 gate。

## 软件鉴别门

独立构造2和10等多位数排序反例，再用实际完整601帧冷解码，先验证旧断言确为失败、每步新断言/完整键集确为真；如任一 payload 真不同立即报告首个 step、字段和摘要，并封存停止。负控逐一测漏帧/增帧、01/+1/空白/非ASCII数字/重复JSON键/不连续编号、交换两个不同帧、错误 marker ID、改 captured_at/obs checksum/一个角点或 error bound，均须拒绝。保留原逐帧资产/instance SHA、三 pass、状态和标记真值重建。

## 仅从终态回读

冻结旧 cold 两 stderr/stdout/exit、原 blind 与 frames.jsonl 所列全部原帧及实例摘要。用两个新进程新输出路径执行修正后的 score，各从同一已有 session/registration/blind receipt 只读重新走完整解码、物理及安全检查、逐段评分；禁止触发 register、execute、native 初始化、积分、注入或生成新 native session。两次均退出0、归一化科学产物逐字相同，验证600步/600 actuator/601帧各自完整、601份实际状态及共享盲输入，T7b动态位移/误差/离群/盲区按原门报告，保留原 UNKNOWN 与计数，确认输入 SHA 如前。若下游另有差异，保留新失败，停止扩大修复。

## SHA256

- e89b0034e76a929c1ab25c822d5b926966e585bf09d3ea99cb5849656c98fa72  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/score_motion.py
- b51ec991c3f9a0f8c09e3268c187128dda8633e4c313cebe64d8418ee1a13349  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/motion_inputs.py
- 64db80347a2ac7917843fc56169de8b7cd1cce29f53d969182cf405d264237f5  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-target-motion-actuator-receipt-20261203/motion_successor.py
- 01182b57b515d5057b3207cdc3bbeb7762ba0d40786d123ceaaf098e3b27d32a  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-target-motion-actuator-receipt-20261203/plan.json
- 7ae7f49d498c7fd691dd5627db8c88acb43c91142d2e028a6cd7dc42ef6a7a9c  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-recipe-bridge-20261202/recipe_bridge.py
- 9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/native.exit
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/native.stderr
- 2a4f2769c24655bb5d95677ce0e509d94578004e6640282f81c21a3ce2c4d7fb  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/registration.json
- b8e289ab7e8edafe1e3d56deb3a6fc440f52b7f5bf3b57048f814aa9d8364643  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/blind-open-cv.json
- 9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/decode.exit
- 4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/cold-a.exit
- 34fd047c422c7a3914993a63af0748f1644ddfbbf68e54745c2061e0e4580059  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/cold-a.stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/cold-a.stdout
- 4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/cold-b.exit
- 34fd047c422c7a3914993a63af0748f1644ddfbbf68e54745c2061e0e4580059  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/cold-b.stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/cold-b.stdout
- 56b61e394a4ec09675b26ab38011be91951c730ca69d87a5c18ea30808b772e6  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/terminal.json
- f0bea659c08c0b59ff1a6283865e007f849d72ccd14ddf88c24027abd62f02dd  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/started.json
- 804c0edb3e808ee9d5486d18cf37d320419f43a51cf20a36be732b379628aee5  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/marker-reference.json
- c50e68112408620a62ee8a8fdc7c6b5cc73272aecf1f3c7d9bb07ac2ba061c5d  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/physics.jsonl
- 480318f39861a91817a2cba772d5d89e17af6530b556387aa0edb7e92c6bf6e2  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/actuators.jsonl
- 32b9484f6fb6d1a669b85b68e0b2aab807dfc089e7916a43839e07e8f66af6aa  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/frames.jsonl
- 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/commands.json
- 40de3c9ff054dfe29382e3c192143a00c66784f6c35fbc7e3f483e9f5cd31501  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-02/session/fault-events.json
- d2b38193e80e4324814277d17f5ff76bde1b7d435b6b12ae89337b63020ddacc  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-target-motion-01/early-readback-03.json
