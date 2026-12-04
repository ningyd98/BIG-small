# 原生 RESET 内初次采帧的账本核验

## 原件与失败

0523 独立无网 SOFTWARE_ONLY 原生槽在 step 120 真实停机，前后 estop false→true，测量 135830/133780 ns。已完成软件回归 85 项。冷读的 backend_reset_ledger 来自 _verify_ledger 对头两个事件是 RESET BEGIN/END 的假定。真实四条为 RESET(1) BEGIN[0c07bf8f9bf94a0eaa8250663372f1fd]、CAPTURE(2) BEGIN/END[76c81f3a9e0647308caa03438a8590a9]、RESET(1) END[同一新 episode]，全在 step 0。typed acquisition-1→operation-2 起序1，SETTLE purpose-1 起序3。旧 reader 拒绝、原登记和所有媒体按原字节保存。

## 最小判定

限定新版离线 reader 的 _verify_ledger。保留无渲染相邻 reset 正常分支。增加一个精确匹配的四事件前缀，核上述 ID/种类/步骤/相位、原实例的旧/新 episode 关系、新 episode 等于 envelope、error 与 error_type 全空。RESET 封套只允许这一次完整采帧。以明确头尾位置剔除恰好两条 RESET 边界，只对剩余事件与 typed interval start/end 全序一一比较；保留 operation-2 两条 CAPTURE 参与常规完整核验。要求唯一 operation-2 ACQUISITION 无 action 或伪造 parent、step0 到0、对应唯一真实 acquisition-1/frame+媒体哈希、在 SETTLE 前闭合；核注册 reset/scene/source、分配连续到 cursor 且唯一、单次 RESET 和原所有终态活性检查。重复/额外嵌套、控制、积分、缺失、错序、错源或第二个 RESET 都拒绝。

## 实施和 RED

在独立输出目录先用当前冻结旧 reader 重放原槽记录精确拒因及退出，保留原回执。仅改变新读者和定向测试；受审阅的新 verifier 代码哈希与生产试次生成时 verifier 的原哈希分别记录，不替换已冻结 source inventory。相邻无渲染仍通过，真实四条用同一 native 复制品通过。负控分别篡改 capture END、步数、episode、父 ID、采帧引用或媒体、插 CONTROL、双嵌套、缺边/交换边、重复 RESET、提前 SETTLE；需命中相应完整性或语义拒绝。需测试深层语义时仅在测试副本一致重封。

## 独立签收

只读挂载 0523，两个新进程各自独立读取同一已终态源及预登记输入，分别存 stdout/stderr、状态、reader SHA、各项重算摘要及输入前后指纹。两读须逐项一致地证明原 reset bridge 和真实零步锁存及原控制链，同时保留原 v3 自身 verdict。无新 MuJoCo、相机或模型请求。任何新拒绝留原输出，另案处理。验收只签此软件模拟转换，不升级训练/正式 G3 或历史试次。

## 输入 SHA256

- `061b4ea2efc3b9f64381d68605fb440a0a9e517e403eb5aeca082498552a88e4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-terminal-native-scope-20261205/plan.json`
- `092c1de95e2e555368a3713b7e569b70a6262df0ed6a6fdc83ea1d3031947bb5`  `/tmp/bigsmall-g3-stop-transition.Vixthv/transition-final.stdout`
- `6ea7430122183cb80693cf1b32eb7286434397830e91afdc48f89f7c5fa205d8`  `/tmp/bigsmall-g3-stop-transition.Vixthv/transition-final.xml`
- `6312dbf09fe5593d5d490e1cc81c9216e322629b4bcb4fc99211a4a46bcf5155`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/src/cloud_edge_robot_arm/research/terminal_transition_v1.py`
- `b5005aa85c783b16d0d5b983dda5018f42e1ce2d9c661d7273b3279065168a9f`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/tests/test_terminal_transition_v1.py`
- `dbe2c2da57e22278aedb4a8cb4aedd2850663a0900598e6e2ea86ed2a8cf931f`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/allocation-ledger.json`
- `ae3b94f0d15b3cff03b32a0ad9be877b10f9214bbefa790591a25051be25d56e`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/raw-artifacts.json`
- `0f40347af44d8a829430f930c6962f025807ec95a99922ced2a89de39dd12357`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/raw-consistency.json`
- `61a2fef8e6c3cb70edf6ee8a6f6e23106ed8bcff503a02fb9769a051b553ec5c`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/raw-envelope.json`
- `30fd72df3a84d24f98dcd575973e668ed74bc70949dba627dd3fe6236fe1bc35`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/raw-records.json`
- `b8f135af346fd438d345153bc462da175bcbe04a1c52f69a83041567545308a9`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/frames/acquisition-1/depth.f32`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/frames/acquisition-1/instances.i32`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/frames/acquisition-1/mask.u8`
- `5f7052a5688ad3964600c5626bf5a1b3ae863ec18e417e38183fa3d7d952619e`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/frames/acquisition-1/rgb.png`
- `98a6d14282963e098177712fc6f84d95c9ffaed09914b20383c8e3b2939de1cb`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/raw/frames/acquisition-1/source-frame.json`
- `176ed439902b6b5884c5878a92ad674ff01f938e190cd1da06178aa7381cc419`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/terminal_transition_v1/manifest.json`
- `87b4d1b6dac0813f890446cf1595d50338d088e7a3f233e5d57a36ffbd076ae8`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/physical-outcome.json`
- `8b7d2602eb520b509dc4efe75e03b1a1137086d3375c50c7c978a52499805fb0`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/reset-registration.json`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native.stdout`
- `d783219635027bd018c09c650f086b621b98eb38da51b2cd5288f3e7089ca728`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native.stderr`
- `75b3eb6d6506aac5c9ac53a0d4d4d720690dcedee9c908cc8574ced60e68c80e`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/intake.sha256`
- `d0ecfd4a5616b5404524554224280376e3f2dc56670417ce05e35c82aa648bc2`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/sources/src/cloud_edge_robot_arm/edge/runtime/skill_executor.py`
- `6aaeb0b482cab54d97468f28be281cb8f13788199d3140d9e0d0ddc0c8802096`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/sources/src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `6312dbf09fe5593d5d490e1cc81c9216e322629b4bcb4fc99211a4a46bcf5155`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/sources/src/cloud_edge_robot_arm/research/terminal_transition_v1.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/sources/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/sources/src/cloud_edge_robot_arm/simulation/mujoco/camera.py`
- `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/sources/src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/sources/src/cloud_edge_robot_arm/vision/capture.py`
- `654ee2a1393ccf3a55da0fd51f5e81859cf6d5b98ebc8429998233c77c5ecba3`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/sources/src/cloud_edge_robot_arm/vision/execution.py`
- `9e4eb325df202fc08b583eef4a90beba3ce6969f04850fb10d76510341b0509c`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/sources/src/cloud_edge_robot_arm/vision/observations.py`
- `f3ac58e99bf4320c424e8ee8c487bcb09baf82e2215cff1cd21d63ea789a1346`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-terminal-latch-2026120523/native/sources/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
