# B0 历史 catalog 只读挂载

第三次预检通过角色和历史模块导入，在 run_vector_wait.catalog 要求 13 条 allocation 时退出。宿主 984583 双预检逐字相同；13 个真实 allocation 键和 SHA 全部吻合，每个 reset trace SHA 同时匹配历史行和原 result。

从 enter_native_03.sh 新建独立 sibling；按下表仅新增四个同绝对路径只读挂载。原 glob 必须看见完整目录，原 g4_reset 对 0001 只打开三个叶。0002 位于 cache/worktrees，0003–0013 位于 cache/research，均已受原只读 cache 挂载覆盖。保持 -I -B、原 YAML、网络隔离、原锁和显式导入路径。

实施前复核输入哈希、路径类型及容器内只读挂载；两独立 preflight-only 进入新输出根，沿原入口验证精确 13 个文件名与 SHA、原 11 项前缀和余两项、每个唯一 step0、冷读配对与 scene/seed/group/geometry、已消费 984583 的排除和完整排重。两次自然退出零、确定性登记输出相符方可签预检。

保全三次失败，记录新双流、退出码及原始登记。多项、缺件、链接、摘要或身份差异立即停止，保留实际路径。不改产品、旧目录、历史读取器或分母。本轮无 worker、claim、云请求或原生槽启动。

## 新增只读挂载

- /home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations
- /home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/execution-plan.json
- /home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/result.json
- /home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/raw-observations.jsonl

## 输入 SHA256

- `1d3f5fd104ffdcc6667be77868ce1444b272e4a3f01fd1dc18bae8d54c76622f`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker-preflight-a.json`
- `1d3f5fd104ffdcc6667be77868ce1444b272e4a3f01fd1dc18bae8d54c76622f`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker-preflight-b.json`
- `03b2d58ba30c3d50c853627b3515dde6210386dc80e47e163640bbb05af975d6`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0001-attempt-1.json`
- `86cb787c4238b0361bfc4b14d2e8355bb8801f367b8da591d76fe0ebe0f5d4ee`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0002-attempt-1.json`
- `aaa526646b57100478b5f786fb3bc6325f59bfabf7d1c38e48cb791dc6432d5f`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0003-attempt-1.json`
- `13a8b030c4de0b072863e83221503f5fb32fee48e835af3e1164748699fda600`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0004-attempt-1.json`
- `5857674ba869d0e0e247be5c48b7e9dfa20e5ea981c0352fb762486fa9719a3e`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0005-attempt-1.json`
- `2375fbd0c1bc90b71cfbada208ac719cd189afa95b4ffde8f9e35bc7186588fd`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0006-attempt-1.json`
- `f3fc9e934565b4a05bdf36e9d96604f4e172e497ab0795582db2f58e6fc554a7`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0007-attempt-1.json`
- `94eaeb53b66cdf149cff1d66f4be1955f70719345a9c8d8a740154b841274525`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0008-attempt-1.json`
- `74da87c314f3df00f2dfa90558ae276d810e5fc96c6f68dd032c5be65b6d4e24`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0009-attempt-1.json`
- `01df834307928b6ceec1256544f5abf2c2281ce5a7f62b1092b15315776399a9`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0010-attempt-1.json`
- `6dfaebdb8b74e00c678f5df81faa825d9c33ff66d12e898a4f2fd19cddc114c3`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0011-attempt-1.json`
- `d20977eeacd6acb7bacb9eda4d48cfe0dec3bd26d48e4c2c64a3f4c1fb854fcc`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0012-attempt-1.json`
- `eace794ff654113eb17efa7380148946a75f2f6e1c36c42eea189907ead1ccee`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0013-attempt-1.json`
- `15f0aed967f14c46c63dc830c73499b83bdb406d0d603170495e7e442c31fb2f`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/enter_native_03.sh`
- `441d9806dd06ed695d2cf19ca5be48105b63270384a3c8d4487ee2ddcc421ded`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/run_native.py`
- `0bacf0fae9121389ef36ea306c8125a8fb8618d662f500eff9cd0270d25f7f9e`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native/preflight-a.stderr`
- `35c6e51687643b820a87e3b3c81204fe76f1716233b582d0152758cb6eb267f5`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native-02/preflight-a.stderr`
- `53f9f996b9a355452dbcec59246dcf685c39afd20bc33189b8db17dfed3d9620`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/native-03/preflight-a.stderr`
- `926808559ffa970ff4697e9628c96fb5162d8189fa1f0451b0e8414e2cb62edf`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-capture-float-native-20261202/run_float_wait.py`
- `0e756b5ebededf2aa10732744d947b624aef8e9f7984ffde0268156698231796`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-vector-depth-worker-admission-20261202/run_vector_wait.py`
- `b217944c07f11892e23f382c57fe058e9d47c1b82d0e2ea6e057c1f3082e2afe`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-preplan-isolated-history-import-20261205/plan.md`
- `6e3ba5d407740ed2d5254afb9b45dc81d3ecb97bd3caaf84243b3953cf627dfb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-preplan-isolated-history-import-20261205/plan.json`
- `8d771a5522285978164446de44da9c8d96def5df041e774f79e3feac98be3b6f`  `/home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/execution-plan.json`
- `9e0dc35d98acd8ed4bc3e152793fde6eeeccfa8afc79474e19538453b6facc4a`  `/home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/result.json`
- `4aa40b6bfadf6dacc380897aac5ece076197a68f45eaf1e09f97a2a3cdaef62e`  `/home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/raw-observations.jsonl`
- `5e99124272bee3f95f34f9f30a3d0129ec7e4560ef5de14fa14548371ca1e74d`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/worktrees/harness-candidate-v10-phase2-20261121/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/raw/recovery-0002/attempt-1/execution-plan.json`
- `7d8e175cf1691145b1bf88156814c908ba18e68bcee5a7f7866648d8f78612cf`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/worktrees/harness-candidate-v10-phase2-20261121/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/raw/recovery-0002/attempt-1/result.json`
- `1b3331df5c368b380d39698bee9d2b642322095c014d2b66ee2cf90166deb4f7`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/worktrees/harness-candidate-v10-phase2-20261121/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/raw/recovery-0002/attempt-1/raw-observations.jsonl`
- `2d482c84b96f4c6994339eea2fd4d8590217fdb2225d06a46a4d0fa3944d2fc0`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-v5-owner-01/raw-attempt-1/execution-plan.json`
- `6b939d0eeb1edcc6d90aa26b6a4c3ede6aadbbbf9f2665b685311119410991df`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-v5-owner-01/raw-attempt-1/result.json`
- `a7fbd81127372774711ef8b1860c26b714669bc91416a2220c96552ee38f887b`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-v5-owner-01/raw-attempt-1/raw-observations.jsonl`
- `f6941b832402c9e10132ea2ed14041fb7478c5f92e2a4d19a5958ccff3c2bcdc`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-01/recovery-0004/raw/execution-plan.json`
- `33b7366c5be263f6991c44f104be790b85474795bb332be2a36ffe9b1259a6ad`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-01/recovery-0004/raw/result.json`
- `922f549ca40ecae972a8f1b8dd6a0ee368f5593cee294aede62a654fac919ec0`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-01/recovery-0004/raw/raw-observations.jsonl`
- `18da88fc44c180a9dcff5c5b1efc7e044973c0e71b2f03faec077564a73e65ce`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-01/recovery-0005/raw/execution-plan.json`
- `0afd16561eb949c77e281066f54b4df62766f296c10e4792714b381f1d3a98c6`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-01/recovery-0005/raw/result.json`
- `bea664619e87577b24b1c7b550b09ee1a72d65672dbd7c49796c77e8ee7814dc`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-01/recovery-0005/raw/raw-observations.jsonl`
- `de44567d25cdf43705fa2ed3443f1c3fabd207cf8b5a54fd879ca8fd5f6ad4fa`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-resume-01/recovery-0006/raw/execution-plan.json`
- `02b08cdbc215270179bd62e577d95a153ef63eccd6136ed809c1e75e5309049d`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-resume-01/recovery-0006/raw/result.json`
- `bc77d9077f8e36cef5cd00b309c4573e159e658aa3977fec126384530591abb9`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-resume-01/recovery-0006/raw/raw-observations.jsonl`
- `a27a012b94db7e4e417355253bed4b4433e3515238d4a8f69f8b6f65e3326223`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-resume-01/recovery-0007/raw/execution-plan.json`
- `0a170647441733550efca9d67b1d58b2c79392262fe8e50688da35b3acd8daf9`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-resume-01/recovery-0007/raw/result.json`
- `4651760b316a414a78c77cc7e01b8f40d8ec91cfe98693e154164753c113c0a9`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-resume-01/recovery-0007/raw/raw-observations.jsonl`
- `a6df5d007ae0636b453a04a7b5b313a219445f91d848ba5e94e54a4cfeefba18`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-0008-01/recovery-0008/raw/execution-plan.json`
- `99fa026ca524e2139392b553d4eca18d14f8445cb9705bec64067b281436eb68`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-0008-01/recovery-0008/raw/result.json`
- `99230e78c621f72f728c14f5b3ee2135b3197298948f779fd13c90067d759040`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-0008-01/recovery-0008/raw/raw-observations.jsonl`
- `38da881f9faf3cd146ed81a3b7fd40c1017d62f7b8584cee8478fa85f3f9cfaa`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-0008-01/recovery-0009/raw/execution-plan.json`
- `7bca587e3aa474932f0ace4680df7565110add95fb6ea9d711d2c587a65c5bda`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-0008-01/recovery-0009/raw/result.json`
- `a32302dee1881e4a390477871293f91cf921d15f6bd9ceec2afc583682e8766b`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-0008-01/recovery-0009/raw/raw-observations.jsonl`
- `23c137f61f7bcd06eef05440d97aaba374e59e5438e511a6f9cfb713b6ce4ac7`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-0008-01/recovery-0010/raw/execution-plan.json`
- `7a81d5146f56b9454efed91d8e28c508cd4a926aa3604aa4bef221b5790aa03a`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-0008-01/recovery-0010/raw/result.json`
- `fd90014c2a90fb72e2ac20c8a25abfac6148a7113afb651407ac5b60174b1609`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-0008-01/recovery-0010/raw/raw-observations.jsonl`
- `8aeb47ae05bbd54c42fe284d823bdfc80510655ea37dfcc4929005f6413745c5`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-prefix-0011-01/recovery-0011/raw/execution-plan.json`
- `05293956746c63fa986fdbccb96c4e24ac6f46471dcee0d58ada63be31dacb58`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-prefix-0011-01/recovery-0011/raw/result.json`
- `737a9a00b8cb1ff1d02c9fc5871a4031e9453720aab0b7f71807737aa24d9fbb`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-prefix-0011-01/recovery-0011/raw/raw-observations.jsonl`
- `58c755af3e77ec55e325c775c8dc763430676d5b3bb2a33f7e85f6120d4390b5`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-prefix-0012-01/recovery-0012/raw/execution-plan.json`
- `a646034c2e70aaf2c7f5e5f3b3b178f0be960e3f3d15756bf63a2b9fe7da1f02`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-prefix-0012-01/recovery-0012/raw/result.json`
- `9d35f7b89230da1afe50c71dc81ad889827e7e3831f9a80bbb8ec884dea27c2b`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-prefix-0012-01/recovery-0012/raw/raw-observations.jsonl`
- `e4b9a252efe0edf377889528b5301cb108455c90d781f770af6cbf9b73942cf9`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-prefix-0013-01/recovery-0013/raw/execution-plan.json`
- `97168929e967d9205e2fdb546da3d1feb1f626a5faecdc37ef5e7a3cdc467770`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-prefix-0013-01/recovery-0013/raw/result.json`
- `83873e4b8f08b3f50323b02cfd59373ff67969cd856a4c8e1ba35836dc239e75`  `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/g4-canonical-prefix-0013-01/recovery-0013/raw/raw-observations.jsonl`
