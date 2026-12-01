# Phase 8 并发观察器文件握手修复计划

gpt-6.2-astra · 2026-12-01

## 原始证据与结论

原计划修复后 green.xml 实计53个节点，失败、错误、跳过均0，含两个旧复现节点。独立观察器首次日志 native-1.txt 显示 SyncManager 构建 SocketListener 时 setsockopt 被拒，父进程在 context.Manager() 读取地址时 EOFError，退出1。在进入 verify_case/构建 ExperimentRunner 前中止。保留该失败和原 verify.py。53项通过仅代表既有软件验证，独立运行与 SQLite 读回仍待交付。

## 修改范围

仅在本轮目录生成观察器副本与本轮报告；复用或原样迁移旧 verify.py 的两个 SCENARIOS、run_case 中配置与运行主体、事件/数据库/摘要断言。只替换并发握手和结果运输。不修改产品、pytest、SQLite、旧脚本或权限，不启用网络或提权。

## 执行方案

采用两个由同一解释器 subprocess.Popen 启动的独立 worker，使用 argv 列表；同一 case 父进程先后启动 a、b，在共同释放前必须二者都已构造各自独立目录的原 ExperimentRunner 并存活。每个 worker 在准备好后以独占创建的 ready-a/ready-b 文件标记 PID、side、case，父进程核对为各自 Popen.pid 且不同，再独占创建本次 case 私有目录内的 release 文件。worker 限时等待该文件并运行旧 run_case 主体。两侧分别写自己的原始 events.readback.json、result_hash 与 pid 回执，关闭 harness 后退出。父进程在两个进程均成功退出后读取各自回执，验证进程身份、完整事件与数据库。以目录权限0700和首次创建防止旧标志误唤醒；ready/release 如含数据，先完整写临时文件再原子发布或只以空文件作信号并用独立已发布回执承载数据。记录共同 release 与两个 worker 的准备、开始及结束单调时钟，区分真实并发启动和实际重叠。禁止用串行调用冒充并行。

## 时限与失败

沿用60秒握手和释放后90秒的完成窗口，按 time.monotonic 使用共同绝对截止时间；等待时检查任一子进程早退、stderr 与超时，finally 回收本观察器创建的子进程，必要时 terminate/wait/kill，仅作用于实际启动的 PID。每个 worker 使用独立日志文件防止管道堵塞，不用 Manager、socket listener 或为大轨迹引入有界队列。两种场景依次运行，每场景两进程并行；为整个执行分配独立的全新 native-2 私有目录，保留初次失败和空目录。原解释器、工作目录、虚拟时钟、seed 和 SQLite 路径不变（输出根使用新目录）。

## 验收

两个真实同种子 A/B 对分别产生34和38个原始事件，完整 model_dump 在每对逐项相同，每个稳定哈希按原字段重算；原结果哈希依次为 fb683b1dc964fff4efe2e16667efe6c4afe89910aae8d0cc20f9526af9072bdf、2ad7809e5b7831741eeeb2edde895876c3d3e6d6f5dfa3ec5b4afe6ffaba6128。每侧关闭后只读打开该侧数据库，逐一核对3个prepared/deferred/committed事件实体ID、transition表真实主键、请求哈希、COMMITTED终态、两个审计行及身份。报告四个数据库各自 SHA，跨场景身份必须不同。收集四个进程明确退出码、原始完整事件、双进程握手、命令、日志和 verification.json；若缺任何一项则独立读回未完成。原062完整轨迹只在复验保存、原077六摘要由旧证据重算的边界保留。报告软件执行与研究物理验收分开；未预期的新失败另立 Astra 轮。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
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
- `c007b04d9e8bf330d1d7629c133304f27dc121b407d1488affe147d4d105e759`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/red.txt`
- `8630c0bb4830354c147ab0cf108ff00b96bacac825123f567a17dda56c2ee272`  `cache/research/proposal-all-tests-sol62-20261130/phase8-transition-id-fix-01/red.xml`
- `4fba9dad7789056deece863d373def7671e364355620487bde87bf9e6ccb5ddb`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-062/audit.json`
- `5480280cf6843f3a675bfb1ee36c7af098a64faf950d8ed5a139bf5bc9c43d70`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-062/junit.xml`
- `4b4920ada99063a528a95ae3196efcb81613694535c04ec8310bc2a7b0830c9d`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-062/pytest.txt`
- `d482e6d75c2cabb6f9ea5d2004c6f099e1a817ba16e5bb315eec66345a10d63d`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-077/audit.json`
- `3023c7f69d0fd8eb8d4236b92f3aff9381eba7b7da1cc098705e08bd6acc522c`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-077/junit.xml`
- `59469aeb952a43055c61973056ec2a5a6f8fd6a5bee05d5ba864255c99fe55c7`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-077/pytest.txt`
- `1b5a91ffe131420c5581e1f98b800be07ccbbf8ab33c4220fe6400aa012ed09f`  `src/cloud_edge_robot_arm/auto_mode/repository.py`
- `7bd52c5e082224c651a4fadad4339176330b6607f1b5b013fe01ab86e2ec4054`  `src/cloud_edge_robot_arm/auto_mode/transition_service.py`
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
