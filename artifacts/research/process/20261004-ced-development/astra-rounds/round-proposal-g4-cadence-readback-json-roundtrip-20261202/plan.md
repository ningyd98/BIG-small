# G4 冷读回 JSON 往返比较修复计划

制定模型 gpt-6.2-astra。

单次真实 v3 原始执行已 exit 0、PROVEN。独立 read_candidate 首次在 wall == result["wall_readback"] 断言失败。单独诊断还复现 result["proof"] == physical 失败。原始错误须保留。

独立计算的 EpisodeOutcome 中 safety_events 和 self_collision_checked_pairs 为 tuple；JSON 持久化后均为 list。wall 和 physical 分别嵌套同两字段。整个结构的项目 canonical_json 字节分别已完全一致，详见固定的差异文件。

仅在隔离 runtime/src 生效后从 cloud_edge_robot_arm.datasets.rgbd.models 导入已有 canonical_json，将 read_candidate.py 两处 wall/physical 的整结构等式改为两侧 canonical_json 字节等式。保持其余所有读回规则、字段、顺序和完整性校验。禁止改源产物、真实运行、结果及 ledger。

复核所列输入及完整 runtime、payload 摘要，记录本次工具 diff 和新摘要。使用实际值和独立内存副本验证 JSON 往返允许 tuple/list 对应；任意确定性值改变、字段消失或新增、非空数组重排须遭拒，不能排序数组或过滤差异。记录正反对照证据。两个干净 -I 进程从同一份保留原始数据独立调用原两种读回，于此前不存在的两条 receipt 路径写入，分别保留新 stdout/stderr/exit，核对结果、原始摘要及独立 receipt 稳定字段。

两次冷读回通过原始真实 v3 的全部墙钟和物理、分配、完整性与来源检查；唯一成功分配和真实结果及原始载荷逐字节保持，canonical 与上一独立命名空间保持原状。只读回既有案例，不再执行任何实际案例。报告区分此次独立 development PROVEN 与正式研究验收；新的意外失败须先规划。

## 输入 SHA256

- `50326a2e2e971a69db583936fe623b9d89d2d2103ee0188782f4861372a16883` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/read_candidate.py
- `5e4ceea880b89a8ceaebbba03f4572488c29cba6972d1e521281bc341bd902a8` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/run_candidate.py
- `092e6060c842eb718bbe7164fb4ddffbf599403a3802ae02950c62209aea66de` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/plan.json
- `f75334aee3076d33864bc1bf8ccd03049523f9d611418fa078ea726ebeebc26f` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-cadence-readback-import-root-20261202/plan.json
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/independent-readback.stdout
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/independent-readback.exit
- `b47884e31335df59c3ca815d7b91cab93322d5ea122acc2c872dd97fdaa705a3` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/independent-readback.stderr
- `8739a503798983379ad9affa749e14cf24f00f8cb3c27e600e755bc0853d324e` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/readback-roundtrip-diff.json
- `5b1332eae425cf7044d7c0fa35d12b08c2c810fd5e7b247290550af441e36b2b` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/native.stdout
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/native.exit
- `cda6f003336e43c0c23ca943fecbdeea8aaea8262497db23a9e738624a365c43` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/runtime.sha256.json
- `5c6f93b2e21b2b8a773ee6d99eaca5d66704a80eeecab3789b2592368ade96d6` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/canonical-protocol-before.json
- `0ceb9c9c7b153d699d418b0060ac7b8d1d5c761eb19dd8de9837d89846a0d14f` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-07-end.json
- `d96797a2ce30d388ea5d86cf252d0383a26e90d9a61db6eea7fe31130c6abd57` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-02-begin.json
- `a384ac50df4f25b5855982bba5c626e015bf510a856202cc9b017c88bcc05119` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-03-begin.json
- `b0f24b8cff3c20c57b17b8a04ac596560748e2339fd25403d5aa764cf2feaa76` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-06-begin.json
- `482c9f7e5b8c9f944cc01d6e89a82aff18029ae80ebaf721b28854ad0c4d78b8` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-09-begin.json
- `0a8933b06c6a31c45b1ce2115069cca75ca93cd863b94b5f56335d7c9ee454da` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/raw-step-journal.jsonl
- `6d7d9a0e15b275c865167bdbe167fca2ee38cfe5f8dc69eda67fde46971a145f` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/raw-actuators.jsonl
- `75fda869af6e4c7e58850cf8c7e6251ac5e05dd2d62eca5fb948201e0e25f4f6` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-09-end.json
- `a21bcd9bb95e17d029c47a1cad0517d21da0745d31c7c3069cb0448c5d5d137e` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-07-begin.json
- `48c9f3eeffb372b6e2f3f0e59de6c13ce995f23d0c8fe28261fc0d191dca880c` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/execution-plan.json
- `e006f64ae4e0e8d694d95250e4a707aa7ef13adb6dc592d5dde8ecc5a94a9127` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/wall-terminal.json
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-unframed-actions.json
- `9b8084ce68ae2b6126b0a6a93375d583d516a690235ed0ed784e98a2c3d7c5dc` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/raw-fault-events.json
- `1a2e9beac6e522ebe12c02d6884905252076e91bad9b52a5db5e548f687c4482` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/physical-terminal.json
- `e8a6b8f15a0334813d58000a525459dbb588edf7cf17d4490a782ea7f5b8a0eb` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/wall-start.json
- `542765eb8d7b5e0a462e8963a3c9b50b823147a1ee01c4b8bf33a4ec919ef2be` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-frames.json
- `bf83e83d4a1ee92fc1185357da9ebdbbac5c8565a4588e9627cd11762935ecbf` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/action-events.json
- `461a79ad6ae19126eca5e38566b33efc5ab255abb4aee9ee5386187c5b773baf` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-08-end.json
- `149c19250358cd515706e44b2676fa9e32932739e9bad083a02d041ce38509f6` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/backend-commands.json
- `59d224c6f766a600dabd62282342530ef13fd2069e561a7e569b7880da792da3` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-02-end.json
- `a41fddef2f431166ca97d3c63bfa3663d7b91efebe10e6707895f715262dc45c` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-06-end.json
- `a344badaa07b261c4addb0a8e50adf2b9d05d372b405ad832a9f8fc8efd42a8f` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-01-begin.json
- `ea62578fa735c2891b53cff8c53692cc8bf21c8e102bd02aaad518e74f933873` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-03-end.json
- `bbda855585e63ee6d92d9bcd6781dbf82037eee332afa61b43d7dbad6859b531` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-08-begin.json
- `e2dd6f64c097cee47af84d6e85aef0987d7c59c8685a854ff2e415d9c3f5ead8` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/result.json
- `25b14e4e661131b8e07b92dfcab7bd6ce962694a498dfcb1acc9db7f7abda4a4` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-04-end.json
- `15de0a90a0f44a596bfa12706daf9a9412342ad206ae0842f1f74fdc56dd2ab3` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/raw-wall-checks.jsonl
- `5bffc9f1626d48c2392158065e902575007858abe5f4094594c495a05df0221a` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-05-end.json
- `08acf939f2037723bdf4d4f5ed467719c4be3da4c2730518d8ff7c9a676a7f1a` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-04-begin.json
- `53e7455cb524f5e07118a2c6ebdd9fc06068aaced33c03955ca729713974d1ee` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-05-begin.json
- `cb83d9d92d33580d5263e732a54d4a0854c4b9dd3a6114ad9673425027172f18` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/raw-observations.jsonl
- `2a2c4e9f91eb1c50db77f1c82b35370a6e188cba7a516eb46bceec37c609b55e` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/raw-attempt-1/teacher-dispatch-01-end.json
- `c577a92d3d22a25854d416b5ebae9ab3aa464d354ad96b4b0cfd91a46b9ae745` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/v1/allocations/recovery-0001-attempt-1.json
- `dba68e874a0b6b128beed39a8b416449d982a6a13bd16ac8c084486788246738` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/runtime/src/cloud_edge_robot_arm/datasets/rgbd/models.py
- `7c773c25680c0bc47600c51251fda79173ebf729a9f3606661c72f5485890cd2` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/runtime/src/cloud_edge_robot_arm/research/recovery_wall_readback.py
- `aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/runtime/src/cloud_edge_robot_arm/research/protocol_evidence.py
