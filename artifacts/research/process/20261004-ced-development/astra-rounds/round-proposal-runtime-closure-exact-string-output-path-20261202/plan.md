# 精确字符串归档基准的绝对输出路径复验计划

gpt-6.2-astra。提交 f577745ed035f2282e68e15b83d176c212dfcae8。

## 原始失败

- 原第一个 baseline 子进程复制、核验了归档工作副本。validate_archive 在 sqlite3.connect 调用参数求值时对相对路径 (working / "events.db").as_uri() 抛出 ValueError。后续 pair.measure 未执行。pair-1 仅有 working-copy 中四个文件，无 getter 回执或 terminal.json。pair-1.stdout 为失败原件，目录中未见单独 pair-1.exit，不补造退出记录。此前结构 RED/GREEN 已记录 S3 精确 str 多余 isinstance 从 2853022 次降至 0，两组定向测试各 2 项通过，controls 字节相同；这些既有结果不重做。

## 唯一修正与准入

- 只调整外层命令的第一个位置参数 output：从已验证仓库根计算全新专用父目录绝对路径，为每个子进程传绝对且不存在的 pair-N 输出目录；保持原 cwd、root、manifest、隔离导入路径、解释器和命令其余参数，继续使用原 measure_builtin_strings.py 与 read_archived_pair.py 的同一 SHA。参数名为 output 位置参数。用纯路径操作预检 (absolute_output / "working-copy" / "events.db").as_uri() 可生成 file URI；不打开 DB 或运行 getter。工作目录和原始输出不改名、不复用。

- 先复核输入/候选及两个源 manifest、原测试回执和 controls；确认基线/候选导入完整来自各自根。禁止将其他分支当前产品字节替代固定 base/trial。G3/B0/其他重作业错峰、单核禁网、禁付费/真实动作；原 assert 必须启用。只建新的监督输出根；每个子目录仍由原工具独占创建。

## 六子进程复验

- 按原计划三组 AB/BA/AB：1 baseline、2 candidate、3 candidate、4 baseline、5 baseline、6 candidate，串行运行。每个进程上限45秒，时序部分单调总限240秒；以剩余总时间约束每次启动、清理和回收。每个进程用其全新绝对路径，完整执行 bootstrap 1/2、supervision 1/2，并核对输入 SHA、修订、输出规范 SHA、真实无私有作用域锁分支、各级 START/RETURN/replay 与来源验证。记录实际命令、绝对参数、退出、stdout、4份回执、terminal、来源/数据库哈希。异常将本次结果单独封存，不自动重跑或转入后续测量。

- 原先失败的 pair-1 不混入性能计算，六份有效、完整且有退出 0 的新终态方可判读；每类 CPU 中位比≤1.02，聚合 CPU 中位比≤0.95，至少两组改善，wall 中位比≤1.05。保持实际绝对值、全部配对结果和单项计数。未达门槛则结束候选。此次授权仅补齐缺失的归档基准，无 root 产品修改、额外结构/重复基准或 900 秒节点启动授权。只有上轮其余前置均满足后才可按独立计划另行核对 SQLite 原节点门槛。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-durable-reader-purity-review-20261202/plan.md` | 10297 | `1e98c13a60fd99a000a5b2e386a399bf1b8e1fe33971b33e0fb794695b9aa9d9` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-durable-reader-purity-review-20261202/plan.json` | 12086 | `0bce08d888e2ff408c651016080b51fbe61bc02907bd4c7d3ba8bf6b8e2fe277` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-durable-reader-purity-review-20261202/measure_builtin_strings.py` | 4633 | `4d4aa5187032a66d15da1f0754a74e371e77a512d48dba3f0bd96c68840f2916` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-durable-reader-purity-review-20261202/codec-shape.public.json` | 1470 | `172bcf61f72908df57924839773f429d1df4df4e41b8d19d425fd56de77c2a78` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202/read_archived_pair.py` | 9491 | `ef99e420683f751a99bdf52e99b70d9043b02625fc6d29e6e8dc6cbf88fdc7e6` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202/verification.public.json` | 4757 | `7a242ddcc2adb8c5390f4ab3c03aa8d6362cb4efb4e5ba712aa1f0ff3ff64551` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/pair-1.stdout` | 1509 | `8dfad644f5e0089b260dee6be99ac6f591f7195c8e50d853f76cdd12df7ddd4d` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/red/structure.json` | 159 | `c6669174abef5b9c9477a15bea5d22094359b122a288ccd090e695ceadaceb40` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/green/structure.json` | 153 | `87d1eae3534e7df3ed294497a6848484b4b0f028c380c5e7845226771ddcf97e` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/red.exit` | 2 | `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/green.exit` | 2 | `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/red.stdout` | 1032 | `5ebef0864a21f224b7354e0794b894b11ea3edfbdcc204624b2d0d8680ebf10b` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/green.stdout` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/base-manifest.json` | 53464 | `a22890420389f16baf13f5d092b9c41ce9ae8b861b9cd0f200007984216191f5` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/base-controls.json` | 723 | `cd683443bb435ffc6c581aefa6bff37aeceaeabe2a249ce79f0a9e57573e5b4c` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/base-regression.xml` | 511 | `19d8a84e23be62b4f20d92c0eaced56089ad01caec61822096af692b691f3f0c` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/base-regression.stdout` | 248 | `0a4b260c3ebac9900d480e1febee314c7db9a84eacc17cc42591cb29e0995a73` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/base/src/cloud_edge_robot_arm/vision/local_temporal.py` | 121341 | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial-manifest.json` | 53464 | `2296e6ef9122ddf0fa4db48e44f459b748e0182dcc204c8aebed97bd14b95524` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial-controls.json` | 723 | `cd683443bb435ffc6c581aefa6bff37aeceaeabe2a249ce79f0a9e57573e5b4c` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial-regression.xml` | 511 | `47a934b24cb266c60cb980efd8bc059e31bbc1ebcb0b80213322a8d778880d21` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial-regression.stdout` | 249 | `2cfc4d231e1e10561607de4ec109fa15d9740444919eea7778f16662c0b98848` |
| `cache/research/proposal-all-tests-sol62-20261130/utc-exact-string-01/trial/src/cloud_edge_robot_arm/vision/local_temporal.py` | 121389 | `81a5cb3e581da21d8ed460cdac186e2e4c05da334fba539961d33ce515aca867` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-02/terminal.json` | 11704 | `467409397631e9b64ad0b07bd8dc554bdd13b151c55da2169bd63d805d6cab5b` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-02/bootstrap-1.json` | 713 | `fa69f59069c26dbc0556cedc5071fe9d9c32b84403fa7a5350b3ca76b765c506` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-02/bootstrap-2.json` | 713 | `af3cb1c201f37a857ca80405fbdc43255b1fbced5d1da5ec02cfc12396a77122` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-02/supervision-1.json` | 792 | `1c42ffb117caed0dabb8ee9856a0d8703813fa14268cfeea556cf6d85ddec9f3` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-02/supervision-2.json` | 792 | `61460b61c90c0ec5043f630d1aad1afe0aaf0c94d35ae790b506125e3d6c2e66` |
