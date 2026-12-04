# B0 选择目录的六个只读输入

第四次 preflight 在 compare_static_placements.catalog 的第一个 samples.jsonl 因 ENOENT 退出。对 static-candidate.public.json 的六个键逐项重算宿主 SHA256 完全相符。原选择配置读取三份 samples 和两份 pilot assignments；ced_exclusions.yaml 还引用已列 samples 及单份开发 assignment。保持原 group_geometry、来源组集合及完整哈希字典比较。

新私有 wrapper 仅新增六个 --ro-bind，每个源与目标均为 $project/<登记相对键>。外层 run_native.main 的初始 cwd 仍为 isolated runtime；实际调用链 run_float_wait.catalog 在 with chdir(ROOT) 内调用 parent.candidate_sources，ROOT 是历史脚本向上找到 .git 的项目根，故 ENOENT 时解析相对路径的位置为 $project。保持两层 cwd、runtime 内容与原挂载布局。在同隔离预检确认该 ROOT 和六叶 mountinfo、常规文件类型、实际摘要与只读性。

直接后继 registered_sources 会比对完整 source_catalog_files_sha256，并读原 historical/development 几何、G4 两分支 physics/faults、已消费 984562 原 reset 以及两笔 nominal observation 的 state hash；这些来源位于已挂 astra-rounds/cache。保留该层 4824 个比较及所有后继增补、984583 排除和间距核验；4824 仅是该历史层数量。

实施前检查所有 pins；先在同隔离视图只读确认六路径可达、缺一/错摘要会拒绝。之后在新证据根执行两次原 preflight-only，保留退出码、双流、清单与确定性登记逐字比对。保持 -I -B、断网、角色 YAML、13 allocation 和原锁。新根因单列，原四次失败封存。本轮无 worker、claim 或云请求。

## 输入 SHA256

- `0f2b10522a4400a827b9aded74c6d4b8d39bc5efc7964a052b0944da592ccba4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/static-candidate.public.json`
- `64995a5170cad715a89305b4349e30db2ace3361f725439e82b197f424fb2fdc`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/compare_static_placements.py`
- `d39ff2eeb5ad15612a65fe7225c510c5d5fef556ff01ec5d6e5abafe66c651ff`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/placement-readback.public.json`
- `77b24e5f4cb2c1e12630e65c6f524daa5a60c7aaadc1c70bfbbef41c8bb1e096`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/run_native_throughput.py`
- `33255fac033705d5d3af328a37258c899b9f92508997b73d80b0f0d3f320840f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-preplan-history-catalog-mount-20261205/plan.md`
- `7cbf92acd5aedc71886c6351965c18bb7b4dfe1d4fafb671d48876966452c395`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-preplan-history-catalog-mount-20261205/plan.json`
- `2ad827b4e055c278982b16dbef96ebd4f038b3285e98dd3af02969d07ed04541`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/enter_native_04.sh`
- `441d9806dd06ed695d2cf19ca5be48105b63270384a3c8d4487ee2ddcc421ded`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/run_native.py`
- `f3350dea7e4a28be9ee72b7a226d12f91df4d90ef88a6070f62e0477b304f31a`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/configs/research/ced_selection.yaml`
- `e3eb4c6b6b6c4b98cd168aab38033713aa938f5226e2684ab4ada556542e2287`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/configs/research/ced_exclusions.yaml`
- `0bacf0fae9121389ef36ea306c8125a8fb8618d662f500eff9cd0270d25f7f9e`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native/preflight-a.stderr`
- `35c6e51687643b820a87e3b3c81204fe76f1716233b582d0152758cb6eb267f5`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native-02/preflight-a.stderr`
- `53f9f996b9a355452dbcec59246dcf685c39afd20bc33189b8db17dfed3d9620`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native-03/preflight-a.stderr`
- `beed7f22d896a402de43ee9248fa1e80488c1f10045bf47493bffa5dc079e307`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native-04/preflight-a.stderr`
- `6b3721b5e679444462c74cd629c2a3f5b645d8a74e163001c9fffb94820b0356`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native-04/runtime-manifest.json`
- `005219649a30ba5df0eb5a6b79caee881a91c1b712afd90fdfec55204c5cd9b0`  `artifacts/research/process/20261004-ced-development/t8-real-raw-development/assignment.json`
- `9d526a685f2faec5901e3c5c51d244c4003ccd728c81abe18ea0a5b9df06af14`  `artifacts/research/process/20261004-t8-foundation/pilot-v1/assignments.json`
- `230434f18a7ac079b488e043b797041d71e480a00e314957c876d05a1324e9f2`  `artifacts/research/process/20261004-t8-foundation/pilot-v2/assignments.json`
- `595c3ee953e5169e16739ae0960c1abd821f548577dd15b82d99d83d7c2bf655`  `datasets/rgbd-ced-dev-smoke-20261004/samples.jsonl`
- `23d52b6291c9a1869662fbdf637f1cb44416a2cae54de99edeb24cb26aa5399a`  `datasets/rgbd-smoke-20261003/samples.jsonl`
- `3ec9488351695d4253e59df7a1c9f28cfaf49c50916bfbf85d2b2594043811eb`  `datasets/rgbd-validation-20261003/samples.jsonl`
- `926808559ffa970ff4697e9628c96fb5162d8189fa1f0451b0e8414e2cb62edf`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-capture-float-native-20261202/run_float_wait.py`
