# G4 独立读回辅助模块路径计划

制定模型 gpt-6.2-astra。

分配前读回导入在 read_candidate.py 第9行因 ModuleNotFoundError: No module named read_trial 退出，实际候选尚未分配。候选已通过 18 个窄测试、95 个回归，v1/v2/v3 已准备。

历史辅助目录目前由 run_candidate 的模块级操作加入搜索路径，但 read_candidate 在导入 run_candidate 之前先导入 read_trial。

只修改本轮 read_candidate.py 的辅助模块搜索路径初始化。在两条本地导入之前，以本文件 __file__ 的绝对解析路径找到同级已归档 round-proposal-g4-independent-native-wall-trial-20261202 并显式加入 sys.path。保留两个辅助模块及导入顺序，不依赖调用者 cwd 或 PYTHONPATH。禁止修改候选源码、run_candidate、原始历史、预算或执行入口。

复核清单，在与实际读回一致的 -I 解释器进程中导入并核实 read_candidate、run_candidate、read_trial 及其实际导入的历史 run_trial 的 resolve(__file__) 和 SHA；分别匹配本轮及归档的确切文件，修改后的 read_candidate 显式记录差异及新 SHA。写新 stdout/stderr/exit，保留原错误。使用既有 canonical-protocol-before.json 与真实 canonical 状态比对，复验既有独立 26 个原始文件、其单一 allocation、canonical ledger 与 0003 prepare-only，检查本次候选 ledger 仍零分配。原始失败和两个既有 ledger 逐字节保持一致。

前置独立读回全部通过、既有相关回归及原轮准入均满足后，只按原计划允许的一次真实候选尝试运行，原时限/证据/来源约束继续适用。本轮不改变正式验收状态。若出现新意外错误先保存证据交新一轮 Astra。

## 输入 SHA256

- `b0074bb1ad9ba23993ae63cfad9985293233b121bf37268dfc1983885fe52352` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/read_candidate.py
- `5e4ceea880b89a8ceaebbba03f4572488c29cba6972d1e521281bc341bd902a8` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/run_candidate.py
- `092e6060c842eb718bbe7164fb4ddffbf599403a3802ae02950c62209aea66de` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/plan.json
- `08667be3b8c1076e9d5fd35f899f2d8de1f9eb04546a0870c192aff43106e0a0` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-independent-native-wall-trial-20261202/read_trial.py
- `f7afca1a9acc5ff6a5b6014e714f2ea6cf87848af33347aaf613f2bb9037cecc` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-independent-native-wall-trial-20261202/run_trial.py
- `ca0cfb4bc9df72b0d7ea1103daad5091284abc2e5d66b1300f2f01fa3444f09f` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/prior-readback-import-red.stderr
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/prior-readback-import-red.stdout
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/prior-readback-import-red.exit
- `5c6f93b2e21b2b8a773ee6d99eaca5d66704a80eeecab3789b2592368ade96d6` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/canonical-protocol-before.json
- `cda6f003336e43c0c23ca943fecbdeea8aaea8262497db23a9e738624a365c43` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/runtime.sha256.json
- `54173dfad61d7abcc4ed9f9e70b74d47eac21cfc889f70858a3d40169773e37e` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/protocol-digests.txt
- `2f0f46e8298c95362bba63d678e90e8bc4771318948d884c224b9918a8084c7d` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/gate-green.xml
- `bd48b09782eab4e2e2e8c9acef9a362bcff58af908f9fad2ceefa958bf8fc04e` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/regression-flat.xml
- `3883e6702362d99f20fb9ba033adf888c346b1f08abc5a8a0e11e515f5e6754c` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/v1/generation.json
- `fbf1776429bb5a529636eb96f38e1a44aa4ac656aa79e107e3c93a91c103096e` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/v2/generation.json
- `9dbef9ee1879925c510303d7b6e1dc35799d81d819107284121fb9f48146f748` cache/research/proposal-all-tests-sol62-20261130/g4-native-cadence-candidate-20261202-01/v3/generation.json
- `de034d2c67bcc98b5bba4947f89ab97fd3268c047c606725161f31e6c7a3961c` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/independent-readback.json
- `c98473d7ad6522bbc561b7a63ef9e186ddf69564acfcd0e5bb38f82d96c881e5` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-02-begin.json
- `6263c86ef9857a80c06b79d2a507d703c51009419c7ad0823ed2a153b37c4f15` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-03-begin.json
- `4c9b78273ea4d9b48cb38eddb83f1b21608d6d99cf63fb4dbc2a13a3e6659eb6` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-06-begin.json
- `43a4fae5718bcb639e642de6f12f7aa1766d6f66311a7c855f25b86ae21525b5` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-step-journal.jsonl
- `b7b0ade93985971e948125705020a3d3b287e8d8088c9e3fa7fc2d7741640a55` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-actuators.jsonl
- `8043edc5ce35e258a659fd528f114ff7f55d323976dfff7131d3288e1eb5fe9a` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/execution-plan.json
- `713bfe712f1fd4ee716d731f8bcd8a7ca5ddfd2c933083dac80964041658d651` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/wall-terminal.json
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-unframed-actions.json
- `9b8084ce68ae2b6126b0a6a93375d583d516a690235ed0ed784e98a2c3d7c5dc` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-fault-events.json
- `d8af6304c260a5054838fa0b9643fe08e07f08358bc0d71130c723175b29a6d1` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/physical-terminal.json
- `468f365b44feb506f7f17388eb162ab5413c038e01b94fa421bb3ed03e4c40ce` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/wall-start.json
- `676714b559fb4b02d86705f7c6d8e58f8f70d1fd454af35c0c7cf1bf111a241d` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-frames.json
- `f13c9b834889baa0911af6fb3fe14f52f50475ca081a7f9d32818bc8d469719e` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/action-events.json
- `33eb47244f2636eed91dc6a94e0159cc43dcbb9e0d88f26a9924961557b2c6be` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/backend-commands.json
- `8aadb4d68a170bb32f1268fe357ce4b2a3ca1d4d6c017cb808f607df9bdabc18` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-02-end.json
- `a5bf18d648d56c52084148fb675e130e16a61bad65d600cbeb1330454b4445c3` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-06-end.json
- `c2e6cd1cd61f3d9d4e4293d044b652851969397320928c3406351669e55920df` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-01-begin.json
- `643a047cea738a50c579c869d6598d3bcd17b246ec3d2d188293b1979918c755` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-03-end.json
- `1e3cd9b46252986462f75edbc01e164a72be09af3f7f77675bd72b2c3cbb90c8` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/result.json
- `f7a63782044aa8867a244559685e09ea8d225d534bb6786d48a699986be05383` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-04-end.json
- `d2c963af91337d9b87a52cb90964baca9c4dd470c9438a95fd5677cdb457b3cd` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-wall-checks.jsonl
- `095ff212913f4c21be47285523cdf2b9282928f1ed18c22d27446af72ac19a4b` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-05-end.json
- `c4063398cea595bd4a37fb83e8188a3f454f4f8d27ef9bb5869dd8a078639372` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-04-begin.json
- `7379c3c3962da09901183f9641d256a090d2343e00b5f5a012fd63d7372c1333` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-05-begin.json
- `99cabd07d7322180cf385a208aa0f7e1b8bdfcdec6f79c28daa4c8d5b2d7710d` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-observations.jsonl
- `e21cf4e45b4958562a1e28e2162df628d58ef18bffa1dc2273d32abe6d96236d` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-01-end.json
- `8be1639f99724104bcceeba8f08586b11c83102eafc939477c3b450e979bd294` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/allocations/recovery-0001-attempt-1.json
