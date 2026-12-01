# Phase 8 SQLite 双摘要独立读回计划

gpt-6.2-astra · 2026-12-01

## 原始失败

原两个 pytest 节点及相邻回归合计 53 项通过。native-1 的 Manager IPC 故障另轮记录。native-2 的 case-0 两个独立 worker 均已运行完成并通过退出码、结果和事件检查，父进程在 verify.py:104 把完整记录摘要和规范请求摘要直接比较，退出 1。没有执行 case-1，也没有最终 verification.json。冻结日志、握手、命令、两个 worker 全部文件及旧四个失败来源（062/077，各 A/B）。

## 根因及字段

mode_transitions.transition_id 是主键，task_id 和唯一 idempotency_key 是独立列。SQL payload_hash 来源为 repository._upsert_transition 调用 _hash(transition)，对完整已提交记录的 JSON 对象规范化后取 SHA256，包含内部 payload_hash 与提交状态/时间。JSON payload_hash 来源为 transition_service.prepare 对 AutoModeTransitionRequest 七个字段的规范化摘要。两者都用 json.dumps(sort_keys=True,separators=(",",":"))、默认 ensure_ascii=True、UTF-8。实际 COMMITTED 是 AutoModeTransitionStatus 枚举值（另有 PREPARED、ABORTED、ROLLED_BACK）。两个 worker 的不可变数据库独立复算均匹配，数值见 case0_readonly。

## 修改范围

仅在本轮目录复制并修正 IPC 观察器 verify_database 的读回和证据输出，保留 IPC 握手、worker 构造及所有原断言的语义。不得改产品、测试、旧计划/脚本或数据库。

## 实施及前置

先核对本轮输入 SHA、解释器与冻结原件。以不可变只读连接重查 native-2 的 case-0 双库。用独立标准库算法重算完整行与七字段请求的规范摘要，分别逐一比较两个持久化哈希。模型请求字段顺序不影响排序后的编码，禁止丢字段、忽略哈希或把 SQL 列当作原始 JSON 字节摘要。检查 transition_id、task_id、idempotency_key 在列与解码行之间一致。报告分别列出两个实际值和复算值。

## 新运行

新建 0700 的 phase8-transition-id-fix-01/native-3 和独占 native-3.txt，绝不覆盖 native-2。在 CPU 软件环境依序执行两个原场景，同 case 两真实子进程独立 SQLite 和日志，共同释放；沿用 60 秒准备及 90 秒完成上限、超时回收、单调时间和退出码。两个场景写四份完整 worker 事件/回执。不得通过只读旧 case-0 替代本次双场景验证。

## 验收

原验收全部保留：每对 PID 不同，同时就绪、释放及重叠量可查；每对完整事件逐项相等、事件哈希逐一复算，34/38 数量和两个历史结果摘要匹配。三种模式事件 prepared/deferred/committed 实体等于各自数据库真实主键，行状态为 COMMITTED，两个审计行为 prepared、committed 且身份正确。四库分别核对请求/记录摘要并记录文件 SHA，同场景 ID 一致、跨场景不同，四退出码均为零并有 verification.json。原 062 全事件只在复验可得；原 077 六摘要的证据边界保留。若任何新断言失败，留证并另立 Astra 轮。软件证据与研究/物理验收分开。

请求字段为 `task_id, from_mode, to_mode, expected_mode_version, idempotency_key, decision_id, reason`。

双库当前请求摘要为 `f470cf53a5b15de073ec4523b51b11c09882b930e3a94ec8cbc24b8baabd6c3e`，完整记录摘要为 `889870542c405af85c1551b11ff8231c680324833ad135aed88705fc42b9852c`。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `cdfed1de03f230993e813a167b851204a7234a1178d62c8550f2dab720012437`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-readback-ipc-20261201/plan.json`
- `2ade977b6dfbc12cea6daeabfae43f17e43ff81c5618a10c10aecd5ae23866b1`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-readback-ipc-20261201/plan.md`
- `5b277abe0085e0358ae048dcf05d87f00351ce3931b87f373e46f820163af329`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-readback-ipc-20261201/verify.py`
- `1f7f34f58fb35488a7f62ff8c15f2af5ac1998fdc12b7f893992432469852e6f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-reproducibility-20261201/diagnose.py`
- `a01f92cb768226354dcc18732f2f96967050243ef1e41cf1f03f46d3cea1b093`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-reproducibility-20261201/plan.json`
- `250b7a4756a5275da369ad585b6514622bcf164d5d4bce31dcf284d8ba49f1b4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-reproducibility-20261201/plan.md`
- `fa0ffabbbeca1fa7de33e37104d2d77c18ce0e755aa67af5cf462d724f04b575`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-transition-id-fix-20261201/plan.json`
- `de5d831b247287c788590a2a04cc2241f7ae82182b105fec1c767524dd93ce06`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-transition-id-fix-20261201/plan.md`
- `40929f1404e271d959d56c88e07db19608122dd4eb2c1dd2c5d6f46e3989819b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-transition-id-fix-20261201/verify.py`
- `54c69d42922e9b58931c31d1b28c9b905ad3f4d301ec3050f457ddac8228c95c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/a/auto-mode.sqlite3`
- `cf5aa9da17896200d819866b0729677fc91ce36edc5e482c4e9573f686ee48b8`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/a/event-autonomy.sqlite3`
- `a91c8e065e9dfdc67ebd72d479eee31096abfb721173257f1832efb29dfa7d1c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/a/skill-cache.sqlite3`
- `d052f65c32bd65f692b86d696ceffc0ae88fe4d5f56ab8e4a12a0e103fb5b480`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/a/supervision.sqlite3`
- `6fd6b2c6e472c98443e3ac61dbfebafe0b1f5a724b07e308c8e91fbc56029689`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/b/auto-mode.sqlite3`
- `98ab953f5e46a47c991c4a77baca8a7fa2a6ac8dc2696514a3a4f2a2fbcf709a`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/b/event-autonomy.sqlite3`
- `a91c8e065e9dfdc67ebd72d479eee31096abfb721173257f1832efb29dfa7d1c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/b/skill-cache.sqlite3`
- `d052f65c32bd65f692b86d696ceffc0ae88fe4d5f56ab8e4a12a0e103fb5b480`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-062-79lo9il9/b/supervision.sqlite3`
- `a9659247d8a852873b9270a63a5fbf8b24e36f09a87416aa38e418440a6a4a0a`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/a/auto-mode.sqlite3`
- `4deac6ea3116048a9e44f7e264c67d8a888de3565e7aaa74119dffdc0f4fe7b8`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/a/event-autonomy.sqlite3`
- `a91c8e065e9dfdc67ebd72d479eee31096abfb721173257f1832efb29dfa7d1c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/a/skill-cache.sqlite3`
- `d052f65c32bd65f692b86d696ceffc0ae88fe4d5f56ab8e4a12a0e103fb5b480`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/a/supervision.sqlite3`
- `2a758274086a1f54b456a96076ab6ff69d940e4c63f4902e3965bd990594151c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/b/auto-mode.sqlite3`
- `80f3e904226b25e31a989bddf7f8834da363758afa6a0aa67e216bcde36db54d`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/b/event-autonomy.sqlite3`
- `a91c8e065e9dfdc67ebd72d479eee31096abfb721173257f1832efb29dfa7d1c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/b/skill-cache.sqlite3`
- `d052f65c32bd65f692b86d696ceffc0ae88fe4d5f56ab8e4a12a0e103fb5b480`  `cache/research/proposal-all-tests-sol62-20261130/phase8-original-private/bigsmall-resume-077-keoe65qh/b/supervision.sqlite3`
- `fb1c6728a19ef144782ea01f5dee72f4c96b7aef5e35923e6de916f4213ddcc9`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01/attempt-1.xml`
- `d7405dbd90125d03a14dcfe5b94c07e9c639587327cf8cbc91a4fb33304a4032`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01/attempt-2.xml`
- `059046f736d3430f82f73d643ab9d0c98990adca88e4039139e6558d4b36ce22`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01/source-events-1.json`
- `0fb7c678e4aa18181344003ccda7baf914a3e530f32be0d6c311046d0da0dbfb`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01/source-events-2.json`
- `f3640b12762d1390a7f2cb8fd0e27defb4a6db336da41d7c74a14dac4f73f63d`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01/verification.json`
- `b99f00851202992a42fea1ff82d96fe34746635a4e4c646ae39116feb279e277`  `cache/research/proposal-all-tests-sol62-20261130/phase8-repro-ret-test01.txt`
- `073568738e6cea5723bfd3a96a6fa565d8bbf41b1e609279bb1409b3a4d648d3`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/green.txt`
- `cfc94b4b7cece3b29ae45cac19d63e27759d36e242f539bf4a40d3ad106a7de4`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/green.xml`
- `cefa12d753b453c242577e20ecddb76b63c6720486c9e2460f1361e56009616b`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-1.txt`
- `6293dbee157af22694b64b3ec890049c664609c52bf573cd4a3803d7b64c3d56`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/a/auto-mode.sqlite3`
- `2d15c3bb51d9e3f34b5d60da84d3fed06d5b163ec920ec7bb6f3f5d4f36d2440`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/a/event-autonomy.sqlite3`
- `927286d608cf7b02bc9c556d0af9e7fce4cd9e0fd7359bf1e8b34e42b92129ae`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/a/events.readback.json`
- `a91c8e065e9dfdc67ebd72d479eee31096abfb721173257f1832efb29dfa7d1c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/a/skill-cache.sqlite3`
- `d052f65c32bd65f692b86d696ceffc0ae88fe4d5f56ab8e4a12a0e103fb5b480`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/a/supervision.sqlite3`
- `54f384e4e658fb5e61e35f8567e7833cd3a7b60648bb1aa22f2a9a82367468e8`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/a/worker.json`
- `6293dbee157af22694b64b3ec890049c664609c52bf573cd4a3803d7b64c3d56`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/b/auto-mode.sqlite3`
- `7e873abe266689a2bb527387f23dc0dd1ed8a651d791c1f0b46199e5fc60527c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/b/event-autonomy.sqlite3`
- `927286d608cf7b02bc9c556d0af9e7fce4cd9e0fd7359bf1e8b34e42b92129ae`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/b/events.readback.json`
- `a91c8e065e9dfdc67ebd72d479eee31096abfb721173257f1832efb29dfa7d1c`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/b/skill-cache.sqlite3`
- `d052f65c32bd65f692b86d696ceffc0ae88fe4d5f56ab8e4a12a0e103fb5b480`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/b/supervision.sqlite3`
- `ff5043c0cb9ebf995a1869d6890e4e2c1589865adbad40e1f6a16cd1bf8f9c60`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/b/worker.json`
- `4c80c6be38207f674f7c5ddb14fe53f88290392104951008b42405a6df1747ac`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/ready-a.json`
- `0c4b4f33f9f923d2b6f1513a77a8c7dd97086853bd41e5bf19eb21ea7c072135`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/ready-b.json`
- `8ec2efb64b7b29ff057b0f51f5bd2cc810e4e0238b21570fbd125f477b7635c8`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/release.json`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/worker-a.txt`
- `f037f603c7acbd35d895e1b1905b023af30f95a310169c31e58c29842e7dfa9b`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/worker-argv.json`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2/case-0/worker-b.txt`
- `66dcbe8a889b640238e725c82d23ffea751c12968dfba20c8195102da5816330`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/native-2.txt`
- `c007b04d9e8bf330d1d7629c133304f27dc121b407d1488affe147d4d105e759`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/red.txt`
- `8630c0bb4830354c147ab0cf108ff00b96bacac825123f567a17dda56c2ee272`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/red.xml`
- `4fba9dad7789056deece863d373def7671e364355620487bde87bf9e6ccb5ddb`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-062/audit.json`
- `5480280cf6843f3a675bfb1ee36c7af098a64faf950d8ed5a139bf5bc9c43d70`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-062/junit.xml`
- `4b4920ada99063a528a95ae3196efcb81613694535c04ec8310bc2a7b0830c9d`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-062/pytest.txt`
- `d482e6d75c2cabb6f9ea5d2004c6f099e1a817ba16e5bb315eec66345a10d63d`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-077/audit.json`
- `3023c7f69d0fd8eb8d4236b92f3aff9381eba7b7da1cc098705e08bd6acc522c`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-077/junit.xml`
- `59469aeb952a43055c61973056ec2a5a6f8fd6a5bee05d5ba864255c99fe55c7`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-077/pytest.txt`
- `cca96712c0ab35e7f802d919d0df2f65d7936922f578746adeeadbf40a9903b3`  `src/cloud_edge_robot_arm/auto_mode/models.py`
- `1b5a91ffe131420c5581e1f98b800be07ccbbf8ab33c4220fe6400aa012ed09f`  `src/cloud_edge_robot_arm/auto_mode/repository.py`
- `7bd52c5e082224c651a4fadad4339176330b6607f1b5b013fe01ab86e2ec4054`  `src/cloud_edge_robot_arm/auto_mode/transition_service.py`
- `75dedc466273ba1f02301de9880b3db533265e27c5de5c2576c7fa3859f36516`  `src/cloud_edge_robot_arm/contracts/models.py`
- `5c4679d8e81ce579617dc42b6f28cda9842f66fc9de0f760341e5a884be7695f`  `src/cloud_edge_robot_arm/experiments/models.py`
- `5a87656f6e1594b8c62554b94a837214ab794783434d27f37959fffdd94c8c1b`  `src/cloud_edge_robot_arm/experiments/reproducibility.py`
- `3aa55391cac38f2a6c16ad1a6d60a4fb6a7d4aecdf6986369b17d2348feadb21`  `src/cloud_edge_robot_arm/experiments/runner.py`
- `94fc78e039ac9d24cd6fe193e747f3b96d62664cc022afd3254cbe3e17b9b278`  `src/cloud_edge_robot_arm/experiments/runtime_harness.py`
- `597be7e6e281d3b9d67f6d1e7f97a5ccd15a145dd3cb3841a7aa53c5cce687c7`  `tests/test_mode_transition_cas.py`
- `7d0b57ed8f08e8ac34cb57aee58ece418c384d3bde2732dd53cb684c2cffd3cb`  `tests/test_phase8_1_event_sourced_metrics.py`
- `6f86a0626eb77b768a5c49f542787661d709622877e536890d875ab0bd4a0669`  `tests/test_phase8_1_mode_transition_commit.py`
- `ac33c2a984dbf0c72422e158106421d55a60ea408c6c33ba2190cb830136f137`  `tests/test_phase8_1_reproducibility.py`
- `e063acdc45905f2133f9f57b4b356de939f41be5862343ffbaef79b6cc7748d4`  `tests/test_phase8_1_runtime_harness.py`
- `26611dc0b3836e7eafb783baccccbaf9797acb7dd5e49593b06b4630c328c64a`  `tests/test_phase8_2_transition_safe_boundary.py`
- `72e4c62696fcecade84c98da969d490f18c5afbc607df19b5b011674f1b34926`  `tests/test_phase8_reproducibility.py`
- `6bb2e42b838419cec1ab76cf678d8129afd9f128bdb5555624067de28c621736`  `tests/test_phase9_auto_safe_transition.py`
