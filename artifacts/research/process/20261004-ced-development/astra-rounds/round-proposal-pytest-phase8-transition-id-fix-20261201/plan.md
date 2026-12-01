# Phase 8 实验切换身份可复现修复

gpt-6.2-astra · 2026-12-01

## 已确认失败

原062/077两组失败日志、JUnit及原数据库归档见清单。复验两个原节点均退出1；S02 seed7 共34事件，仅3、4、32的 entity_id 不同；S08 seed9 共38事件，仅3、4、33不同。每对的 result_hash 分别为 fb683b1dc964fff4efe2e16667efe6c4afe89910aae8d0cc20f9526af9072bdf、2ad7809e5b7831741eeeb2edde895876c3d3e6d6f5dfa3ec5b4afe6ffaba6128。一对一替换每对唯一 transition_id 后事件相等，原077的6个摘要由原库精确复算。原062未存全轨，完整字段证明来自后来复验。

## 根因

ModeTransitionService.prepare 每次构建 transition-UUID4；RuntimeExperimentHarness 已提供稳定 task_id、decision_id 和 idempotency_key，且由其自身每运行目录的 SQLite 保存这条 transition。prepared/deferred/committed 将持久化身份写入 event.entity_id，runner._record_event 按包括该字段的原结构哈希。对独立空库运行，仓储幂等逻辑无法令第一次随机产生的身份一致。

## 限定实现

采用实验构造器注入。ModeTransitionService 增加可选、仅关键字的 transition_id_factory(request)，正常缺省继续生成原格式随机 UUID4，仅替换原 prepare 中的身份生成点。保持 repo.prepare_transition 原有幂等、CAS、权限和校验逻辑。RuntimeExperimentHarness 在构建与重建服务的共同路径注入纯函数；复用现有 config_hash（去除 artifact_dir）和 stable_hash，在结构化、带固定 Phase8 命名空间的数据中包括 config_hash、task_id 和 idempotency_key，按确定摘要生成 transition- 前缀和原长度的十六进制身份。禁用共享计数器、随机种子全局化、全局 monkeypatch、路径/墙钟盐。确定性只适用于该实验实例自己的状态库；同种子独立目录的逻辑身份可比较。普通共享仓储继续由原键冲突/重试语义管理；不为共享写同一个实验目录承诺并发支持。

## 修改面

允许修改 auto_mode/transition_service.py、experiments/runtime_harness.py 和与新回归直接相关的现有测试模块。复用 experiments/reproducibility.py 的已有函数；先检查 import 依赖无环。保持 runner、数据库结构、原哈希契约及两个失败测试断言。读取旧 transition 及终态的真实历史 ID，prepare 相同幂等键时保留已存记录。兼容性测试应覆盖旧随机 ID 记录；禁止重写旧库以统一身份。

## 前置与步骤

先核对固定 SHA 和源工作树，原始失败只读；为独立 CPU 软件验证分配新的私有输出和临时 SQLite，串行或协调有余量的窗口，无模型、网络、GPU 或硬件动作。用精确复验作为既有 RED；补一项限定身份回归，如同配置不同决策产生不同身份、同一逻辑重试/重启取原身份、默认服务独立新库生成不同 UUID，及两个独立目录并行运行不串状态。新预期失败可依本轮处理。完成代码前核验产物目录与两处服务绑定确为原程序正常入口。新根因或扩大范围另立 Astra 计划。

## 运行时软件验证

用原解释器和原 pytest 断言实跑 tests/test_phase8_1_reproducibility.py::test_same_config_and_seed_reproduce_result_and_event_trace、tests/test_phase8_reproducibility.py::test_same_config_and_seed_produce_same_result_hash_and_events 及不同 seed 的负对照。另按原无修改观察器留两组各 A/B 完整 Event 和结果，对齐种子/样本总数、时间、entity_id、payload、顺序和原事件 hash；prepared/deferred/committed 同一身份须可用各自真实 SQLite 主键查到并关联审计，结果哈希应与已确认基线相等。验证不同配置或不同幂等身份可区分，独立进程、隔离库并发同配置保持可复现，生产两个独立 service/库收到相同请求仍产生不同 ID；验证同库重试、重启和原有冲突/CAS/安全边界、回滚、事件指标。运行清单所列 ModeTransition CAS、Phase8 harness/commit/safe-boundary/metrics 和现有 Phase9 转换回归。每条记录 argv、退出状态、JUnit、实际收集数与输出校验和。

## 验收

两个原节点成功且独立读回无规范化即可通过原契约；默认生产身份、已存记录和并发隔离有可检验证据。保留所有历史失败，分开报告原分片状态与后续验证。此交付限软件虚拟时钟的实际执行及持久化回读，未覆盖物理研究、模型或正式研究验收。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `ac33c2a984dbf0c72422e158106421d55a60ea408c6c33ba2190cb830136f137`  `tests/test_phase8_1_reproducibility.py`
- `72e4c62696fcecade84c98da969d490f18c5afbc607df19b5b011674f1b34926`  `tests/test_phase8_reproducibility.py`
- `5c4679d8e81ce579617dc42b6f28cda9842f66fc9de0f760341e5a884be7695f`  `src/cloud_edge_robot_arm/experiments/models.py`
- `3aa55391cac38f2a6c16ad1a6d60a4fb6a7d4aecdf6986369b17d2348feadb21`  `src/cloud_edge_robot_arm/experiments/runner.py`
- `89e8155dc5975dad3e4061f6c52e827ce8f3591d322e33400cfaaba4f65b00ed`  `src/cloud_edge_robot_arm/experiments/runtime_harness.py`
- `5a87656f6e1594b8c62554b94a837214ab794783434d27f37959fffdd94c8c1b`  `src/cloud_edge_robot_arm/experiments/reproducibility.py`
- `4c26012c54ccc55bd0781f85928b022ca6fdd844404bca9d9d4fb2a87812a985`  `src/cloud_edge_robot_arm/auto_mode/transition_service.py`
- `4b4920ada99063a528a95ae3196efcb81613694535c04ec8310bc2a7b0830c9d`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-062/pytest.txt`
- `5480280cf6843f3a675bfb1ee36c7af098a64faf950d8ed5a139bf5bc9c43d70`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-062/junit.xml`
- `4fba9dad7789056deece863d373def7671e364355620487bde87bf9e6ccb5ddb`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-062/audit.json`
- `59469aeb952a43055c61973056ec2a5a6f8fd6a5bee05d5ba864255c99fe55c7`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-077/pytest.txt`
- `3023c7f69d0fd8eb8d4236b92f3aff9381eba7b7da1cc098705e08bd6acc522c`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-077/junit.xml`
- `d482e6d75c2cabb6f9ea5d2004c6f099e1a817ba16e5bb315eec66345a10d63d`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-077/audit.json`
- `250b7a4756a5275da369ad585b6514622bcf164d5d4bce31dcf284d8ba49f1b4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-reproducibility-20261201/plan.md`
- `1f7f34f58fb35488a7f62ff8c15f2af5ac1998fdc12b7f893992432469852e6f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-reproducibility-20261201/diagnose.py`
- `a01f92cb768226354dcc18732f2f96967050243ef1e41cf1f03f46d3cea1b093`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-reproducibility-20261201/plan.json`
- `f3640b12762d1390a7f2cb8fd0e27defb4a6db336da41d7c74a14dac4f73f63d`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01/verification.json`
- `fb1c6728a19ef144782ea01f5dee72f4c96b7aef5e35923e6de916f4213ddcc9`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01/attempt-1.xml`
- `d7405dbd90125d03a14dcfe5b94c07e9c639587327cf8cbc91a4fb33304a4032`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01/attempt-2.xml`
- `059046f736d3430f82f73d643ab9d0c98990adca88e4039139e6558d4b36ce22`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01/source-events-1.json`
- `0fb7c678e4aa18181344003ccda7baf914a3e530f32be0d6c311046d0da0dbfb`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01/source-events-2.json`
- `b99f00851202992a42fea1ff82d96fe34746635a4e4c646ae39116feb279e277`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01.txt`
- `a91c8e065e9dfdc67ebd72d479eee31096abfb721173257f1832efb29dfa7d1c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/b/skill-cache.sqlite3`
- `d052f65c32bd65f692b86d696ceffc0ae88fe4d5f56ab8e4a12a0e103fb5b480`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/b/supervision.sqlite3`
- `80f3e904226b25e31a989bddf7f8834da363758afa6a0aa67e216bcde36db54d`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/b/event-autonomy.sqlite3`
- `2a758274086a1f54b456a96076ab6ff69d940e4c63f4902e3965bd990594151c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/b/auto-mode.sqlite3`
- `a91c8e065e9dfdc67ebd72d479eee31096abfb721173257f1832efb29dfa7d1c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/a/skill-cache.sqlite3`
- `d052f65c32bd65f692b86d696ceffc0ae88fe4d5f56ab8e4a12a0e103fb5b480`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/a/supervision.sqlite3`
- `4deac6ea3116048a9e44f7e264c67d8a888de3565e7aaa74119dffdc0f4fe7b8`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/a/event-autonomy.sqlite3`
- `a9659247d8a852873b9270a63a5fbf8b24e36f09a87416aa38e418440a6a4a0a`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/a/auto-mode.sqlite3`
- `a91c8e065e9dfdc67ebd72d479eee31096abfb721173257f1832efb29dfa7d1c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/b/skill-cache.sqlite3`
- `d052f65c32bd65f692b86d696ceffc0ae88fe4d5f56ab8e4a12a0e103fb5b480`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/b/supervision.sqlite3`
- `98ab953f5e46a47c991c4a77baca8a7fa2a6ac8dc2696514a3a4f2a2fbcf709a`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/b/event-autonomy.sqlite3`
- `6fd6b2c6e472c98443e3ac61dbfebafe0b1f5a724b07e308c8e91fbc56029689`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/b/auto-mode.sqlite3`
- `a91c8e065e9dfdc67ebd72d479eee31096abfb721173257f1832efb29dfa7d1c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/a/skill-cache.sqlite3`
- `d052f65c32bd65f692b86d696ceffc0ae88fe4d5f56ab8e4a12a0e103fb5b480`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/a/supervision.sqlite3`
- `cf5aa9da17896200d819866b0729677fc91ce36edc5e482c4e9573f686ee48b8`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/a/event-autonomy.sqlite3`
- `54c69d42922e9b58931c31d1b28c9b905ad3f4d301ec3050f457ddac8228c95c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/a/auto-mode.sqlite3`
- `1b5a91ffe131420c5581e1f98b800be07ccbbf8ab33c4220fe6400aa012ed09f`  `src/cloud_edge_robot_arm/auto_mode/repository.py`
- `b29ebe683b5e24fd1659bd3f348720c9e5c9225400f0631bfae271057ecdd7f8`  `tests/test_mode_transition_cas.py`
- `26611dc0b3836e7eafb783baccccbaf9797acb7dd5e49593b06b4630c328c64a`  `tests/test_phase8_2_transition_safe_boundary.py`
- `6f86a0626eb77b768a5c49f542787661d709622877e536890d875ab0bd4a0669`  `tests/test_phase8_1_mode_transition_commit.py`
- `63a32585377434980a5d8e96f91d6542df2a57687b8c7896bec8069976a1ce45`  `tests/test_phase8_1_runtime_harness.py`
- `7d0b57ed8f08e8ac34cb57aee58ece418c384d3bde2732dd53cb684c2cffd3cb`  `tests/test_phase8_1_event_sourced_metrics.py`
- `6bb2e42b838419cec1ab76cf678d8129afd9f128bdb5555624067de28c621736`  `tests/test_phase9_auto_safe_transition.py`
