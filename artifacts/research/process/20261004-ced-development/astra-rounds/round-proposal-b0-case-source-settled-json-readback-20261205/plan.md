# B0 已结算逐案结果的读回

1. 保留初始缺接口 RED 和首次 GREEN 的 74 pass / 2 fail / exit 1。第一项是 test_settled_pilot_case_has_independently_readable_source_coverage：最终文件已写出，publish_case_source 却收到含 tuple 的内存 outcome 行；JSON 读回这些有序字段为 list，_recompute 精确比较拒绝。第二项 dry 测试在隔离 cwd 缺第一份 samples.jsonl；同批独立主目录 dry 已留下480条分配。

2. 仅改候选 scripts/run_rgbd_pilot.py 的 publish_ced_pilot_results 最后一个循环：原 publish_final_costs、逐案 cloud_requests 与 case-result 写入、最终 results.json 写入均完成后，从该原表读取一次 JSON 数组，按原序逐项与逐案原件经原严格 reader 对照再封存。保留独立验证及路径/身份/摘要检查；拒绝截断、缺失、重复/异案或不等的最终行。禁止通过 tuple/list 宽松比较或重新序列化内存 row 代替读原表。原 unsettled 返回值及既有费用含义不变。

3. 测试环境仅将已核 SHA 的六个普通叶按登记相对路径只读映射入私有测试 cwd（或使用有这些原件的项目 cwd，显式绑定候选脚本、src 和测试）。记录实际 sys.executable、脚本与被测模块 __file__、候选摘要和六叶摘要，防止测到主树旧代码。保留既有 E501 纯折行，不作其它生产修订。

4. 在新结果根先运行两个确切失败节点；正例含原 tuple 字段，核实落盘 JSON 表与逐案行相等及独立冷读成功；对保留副本修改一字段或案 ID 应精确拒绝。dry 使用完整120组×四周期，逐案排除及原480分配不变。再运行原76项的同一选择与定向 Ruff，保留 JUnit、双流与退出码。若出现新失败停相应分支。此轮不调用模型或启动新试次；后续单次 Sol 开发预检仍按父计划。

## 输入 SHA256

- `a4a07fc92758545c96f2844d3492a4723363ecf5423ab65ecffbf6183ca5419d`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-case-source-contract-20261205/plan.md`
- `c013238a659950795ae49e61541e4263d15210e3c659917c097ce813640c49f5`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-case-source-contract-20261205/plan.json`
- `0f2b10522a4400a827b9aded74c6d4b8d39bc5efc7964a052b0944da592ccba4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/static-candidate.public.json`
- `919c75bc05a154ef073d10b6f21acafc4186898f68f0b71f89c63f6774cc10e1`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate-base.sha256.json`
- `678b7bdb6e08bc9d681a0bc4f6ad384268f44cce728175386efc6ad6f99ba2f4`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/new-red.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/new-red.stderr`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/new-red.exit`
- `8a80e9da0f9afad1523068816afc5d8d2b4f8e19ce4c99ffe14fd70ebb898827`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/new-green.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/new-green.stderr`
- `7f5533d2b39a113a141f669bf31adf22cad2387e877ed1f92743463bbda34168`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/new-green.xml`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/new-green.exit`
- `fda987f14463264b681aeb4ac8d3fa22f20c4b701b62219b50a22c74272dc00b`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/new-lint.stdout`
- `1121cfccd5913f0a63fec40a6ffd44ea64f9dc135c66634ba001d10bcf4302a2`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/selection-cli-dry.exit`
- `07eb82c9fd18fd03fefcf0d23c2ae3273088324d3f1418c4b5c8c386ff262812`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/selection-cli-dry/summary.json`
- `17908a2e3dbead3c6353434fa0a453f6556f743796584d9b8f240a57db8a103f`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/selection-cli-dry/assignments.json`
- `f584e3375b0648cbb476b955a542091fa88da8992ee71cb01db40aeb6f6f7d92`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/scripts/run_rgbd_pilot.py`
- `b59302bfa4d2fcd54383ed653a638106b733ec4fe02689511f7ac4d13fd9f77e`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/research/pilot.py`
- `e381b93bae3967a219bfe93d7796b05e590db2cea0304e797dd1c4453d0fb536`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/src/cloud_edge_robot_arm/research/pilot_case_source.py`
- `0ae2309d8eb62b98d69343989ed0d1a8f59bd3ceb2f931eacbb3575b9faaf0cc`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/tests/test_pilot_case_source.py`
- `726bd915f9eff65d205c0ccc85870332736b7fa1f812b5c0ecc321bd564f8d6d`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/candidate/tests/test_ced_pilot_stages.py`
- `005219649a30ba5df0eb5a6b79caee881a91c1b712afd90fdfec55204c5cd9b0`  `artifacts/research/process/20261004-ced-development/t8-real-raw-development/assignment.json`
- `9d526a685f2faec5901e3c5c51d244c4003ccd728c81abe18ea0a5b9df06af14`  `artifacts/research/process/20261004-t8-foundation/pilot-v1/assignments.json`
- `230434f18a7ac079b488e043b797041d71e480a00e314957c876d05a1324e9f2`  `artifacts/research/process/20261004-t8-foundation/pilot-v2/assignments.json`
- `595c3ee953e5169e16739ae0960c1abd821f548577dd15b82d99d83d7c2bf655`  `datasets/rgbd-ced-dev-smoke-20261004/samples.jsonl`
- `23d52b6291c9a1869662fbdf637f1cb44416a2cae54de99edeb24cb26aa5399a`  `datasets/rgbd-smoke-20261003/samples.jsonl`
- `3ec9488351695d4253e59df7a1c9f28cfaf49c50916bfbf85d2b2594043811eb`  `datasets/rgbd-validation-20261003/samples.jsonl`
