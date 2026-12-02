# 归档 reader 单次来源复验计划

gpt-6.2-astra。计划提交 6ef2af40f31968a7d14afcaafa4c9cd9493a3c10，试次源码 d3c4919f5ba178ee6cb70e952d6806fde1a0e4f7。

## 目标与原始证据

- 旧子进程在四份回执落盘后以 1 退出，没有 terminal.json。离线报告已验证两次 bootstrap（约 0.312/0.322 秒）与两次监督（约 1.426/1.436 秒）的字段和计数；原进程终端完整项目模块来源仍 UNKNOWN。该报告已把 traceback 中唯一绝对包路径转换为 src/cloud_edge_robot_arm/__init__.py 并核对历史 SHA。本次仅为新进程取得四次合法读取、同进程模块清单与退出 0 的完整终态。

## 唯一修正与预检

- 在本轮目录复制旧 read_archived_pair.py。唯一允许的行为代码差异是将 archive.package_provenance(archive.SHADOW, manifest) 改为 archive.package_provenance(archive.SHADOW.resolve(), manifest)。新入口沿用原来的 HERE/plan.json 和同级历史 codec 工具目录；本计划保留原 trial_commit、inputs、source_pins 字段，可直接沿用 prepare。独立比对入口文本 diff 恰为一行，旧入口、旧计划与输出原样保留。

- 启动前在正常仓库 cwd，使用既有离线报告的示例路径进行纯路径验证：resolved shadow 为绝对历史根，报告中的原绝对 __init__.py 可 relative_to 得到示例相对路径并符合 manifest；根外路径必须失败。此项不 import 项目或调用 getter。校验历史树、依赖、固定解释器以及 __debug__ 为真、sys.flags.optimize==0，实际启动使用同一解释器且清除 PYTHONOPTIMIZE；外部保存启动参数、资源限制和环境白名单配置，避免前次 assert 启用证据缺口。

## 准入与单次预算

- G3 长扫描已结束。须确认真实 B0 当前未运行且整个 90 秒时段互不重叠；不得中止或抢占 B0。固定本轮计划时 HEAD 为 48ab8e95，若仅 G3/证据提交前移，按源码及输入 SHA 复核并记录是否仍适用。禁网、CPU 单核、无设备/付费；新输出与旧回执路径分离，以原入口的 mkdir(exist_ok=False) 独占创建。外层排他启动标志避免重复发起。

- 一份完整 SQLite 冷副本，包括原 WAL/SHM。仅以正常仓库构造和相同公开无私有作用域锁分支，顺序 bootstrap 1、2，再 supervision 1、2，共四次。继承原只读/身份/13 个回执条件，禁止伪造作用域、lease、锁或 owner。仅一个子进程、子进程墙钟 45 秒、全流程 90 秒；TERM 后 2 秒 KILL/reap。没有自动重试，两个原 UTC 节点启动预算均为零。

## 验收与失败处理

- 独立核验外层实际退出 0、未超限、无遗留、四份新 JSON 和新 terminal.json。四读逐份对照旧回执的输入和规范输出 SHA、schema 修订、字节数、实际锁分支、每一级 START 与 RETURN，记录时差但不要求相等；每次 bootstrap 的 domain 1/envelope 77/bootstrap replay 9，supervision 的 domain 1/envelope 210/bootstrap replay 4/supervision replay 3。核对 13 匹配事务、原完整冷库哈希及新目录唯一性。

- 核对新 terminal 的 verified_historical_imports 是新进程终端 sys.modules 枚举出的 cloud_edge_robot_arm 模块路径→SHA，非空，涵盖两类 codec、protocol、sqlite repo、worker_runtime 和 local_temporal，每个解析路径只在历史 src 下且对应 manifest SHA。此项不宣称覆盖第三方包、运行中已卸载模块，或补证旧进程。分别报告原退出 1 与新的真实终态，给出各原件哈希。若完整来源、退出、计数或锁断言不符即封存新失败，再立 Astra 计划；禁止补写旧终态或直接再发四读。新完整端到端结果仅支持归档读取成本后续修复决策。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-repeated-decode-readback-20261202/call-boundaries.public.json` | 2942 | `2cae9027afdd32f46d37cc4b47acad1a65cc010cc18c43b5d55273d3cac58945` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-repeated-decode-readback-20261202/step-report.md` | 1955 | `e1f53c0524f4e8c84c45497c76c85cfc4950618b762305e416d9b4c929426e7e` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-repeated-decode-readback-20261202/plan.json` | 11902 | `7e076b5a8822f8520af1344d6be17e3a4c54e4e5f907e9687f1f7aee849866e1` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/readback.public.json` | 7604 | `ce78045d1f1b06b1f5e8e953cb024ba7facd118002acc2e064fbda2bc5aa7914` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/plan.json` | 11511 | `4a4c870aa7bc1e202e93b92a12b3f1b9d749b8b8c5dc3b6c5613b0839c29265b` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/runtime.db` | 22392832 | `39a2c744d36ab53ded1b354f7d86aed82c1d4ccb3a0bb6d130d3cdf6ec85157f` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db` | 27529216 | `7c0d7337c7844dea6cd293dca81fcb6789ea439327a6623e90089f005d070492` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-wal` | 9970432 | `59fa4c71780d1473631d8ab1f08bdeb0dfa2924804f6307e5efefb88605fad45` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08/basetemp/test_local_new_schema_ignores_0/sqlite-1/events.db-shm` | 32768 | `f69dcd7b687e77229b327141a7ddafffa41ea6b2a85c6f313313d616ba836fc2` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/readback.public.json` | 4191 | `963bfb26474331a6ed9eec919324272b3081329717860c9ff83e4d94f7362637` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-codec-cost-20261202/codec-cost.public.json` | 6668 | `c32544619a0265dccc8e2c5fb3b51a725afce99938fe49ec8f187b3b1703c0bc` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-copy-performance-20261202/copy-performance.public.json` | 10692 | `e4b44056cd183135beb6f0ad691034fa75bb659ceb75a8455c19b7edf8e348cb` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-pair-20261202/plan.json` | 10794 | `ca59711d112055edb537ce6a03060253f6d6db85552e2e87d928dd308d808d41` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-pair-20261202/plan.md` | 9376 | `684b6132492492cbd47e8a15e30b1ea9d6d381808e94ce9b291642be78bb39d8` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-pair-20261202/read_archived_pair.py` | 9481 | `ab94748a1aae371aa1fbc9c1788021c8d14d7b5a9392df45407cdb30d72127d9` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-codec-cost-20261202/measure_supervision_codec.py` | 13903 | `fcbf9c51db62bd2e781195572f29d5274ba043a78e119a8e1da50274faaf760e` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/historical-manifest.json` | 53464 | `e59e3ae69efdd831a515170081706ae60c396244db16cbbbf2203ce94abb4696` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-historical-src-01/src/cloud_edge_robot_arm/__init__.py` | 185 | `fee98df345ea72bcb72b2bbc92060a1a9dc578eb1dbd93b4dc16c35aa44175ef` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01.exit` | 2 | `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01.stdout` | 1421 | `b329901bff149675cd414a8c00a9a3d689e6172652cc56555ebe9adf560b01b5` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01/bootstrap-1.json` | 713 | `5d9f9a1df2eb8adf4a0dc2744d73cea40d7be14de902f82ce129089e433ff1ff` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01/bootstrap-2.json` | 713 | `1225c976b2f8f33748dfade30e656ebe8d541fd40fb957eb9cbe259bcfc1f223` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01/supervision-1.json` | 792 | `e958704ec1dafc4ea4e83a4281b10e2b4f6c3ad803316c75e6ab89e4d423c612` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01/supervision-2.json` | 792 | `a6e6e088b0c07a23fec274fd60ba2d24e10bcbaf35b0f12a98853dbb3583ca46` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-summary-recovery-20261202/readback.public.json` | 4690 | `ef96245554d3a31e77eb1722028b0a3072ee14ee79ce307f7267ab06a8d6580b` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-summary-recovery-20261202/plan.json` | 7207 | `75d152174ce1b9afa9873363877ca53ff584f6fbd48e5e7135d93b1f14f8c627` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-summary-recovery-20261202/plan.md` | 6170 | `c1be13806c86e89f81e7c353e73939380588f47d654f86f77b8e8fb1c098b567` |


## 源码

|路径|试次 SHA256|对照 SHA256|
|---|---|---|
| `tests/test_operational_runtime_closure.py` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` | `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` | `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py` | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` | `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py` | `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e` | `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e` |
| `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` | `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c` |
| `src/cloud_edge_robot_arm/vision/worker_runtime.py` | `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c` | `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80` |
| `src/cloud_edge_robot_arm/vision/local_temporal.py` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` | `c8a5a5a45d80a9123708125e18528b5b083c388ee389a81e44536ae84dad5f9c` |
