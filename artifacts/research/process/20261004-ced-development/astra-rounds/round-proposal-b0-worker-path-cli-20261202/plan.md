# B0 路径计时 CLI 参数恢复

GPT-6.2 Astra · 9447173fe9052e0cbe15bae6d2a61472bae214ad

## 现场

run-a 已进入 PilotWorkerAttempt 并建立软件夹具。脚本第164行在执行 live.measure 之前求值 args.reverse，parser 只注册 source、manifest、output 和必填 --utc-run，故 AttributeError。stdout、exit 1 和夹具原件保留。样本数为零，run-b 未启动，无可用路径计时。

## 唯一修改

先复核下列输入。只在原研究脚本 parser 定义处增加 parser.add_argument("--reverse", action="store_true")。缺省 False 使用现有 AB，显式参数 True 使用现有 BA。用 diff 确认为单行；不得调整业务、fixture、探针、延迟正控、计数、计时顺序或阈值。

## 启动前

使用和原命令相同的解释器及导入路径。先静态核对解析器和两处 args.reverse 引用，然后仅执行 --help，保存 stdout/exit 0，确认有 --reverse、三个位置参数及必填 --utc-run，未进入 run、未创建测量目录。两项 UTC 原节点均已退出0，启动前重核封存终态、无活跃占用、源 manifest/等深导出、原软件权限和上轮全部门。

## 一次重启

只分配全新 b0-worker-path-parts-cli-01 前缀，若已占用则另登记未用前缀；不覆盖旧目录。两个独立进程串行，A 使用原 source/manifest、全新 run-a 和原 --utc-run，不传 --reverse；A exit 0 后 B 使用等深绑定、全新 run-b、相同 UTC 依据并显式 --reverse。各保存 argv、来源、stdout/exit、result.json、夹具和关闭证据。新意外失败即停止并保留现场。

## 验收边界

两份 order 分别为 AB/BA，复核原各12次序列、延迟正控、active/owned_wait 各1/4次 inventory、2/4次 lease_join，每次 inventory 读并 hash 53个真实来源，按原规则报告 lexical_median_ns 与未包装总耗时。CLI 修复只恢复路径成本测量；收益门、原生准入和正式分母均沿父计划。

## SHA256

- cdb7c518571fd2fec7cf85b87bccc06ad249d1befb64008470e88673641c107d  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-lease-connection-replacement-20261202/measure_worker_paths.py
- 43b58dbc3684ccc6f38fcf60a63f912f4ca4a9f60252ba2f737922d2e9e27921  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-lease-connection-replacement-20261202/plan.json
- 2e73352f05f3628095a715bdbaa191345a85b5d645ef26805db433791891bcb4  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-lease-connection-replacement-20261202/plan.md
- baff8e9e09e2c7053bc423fe9b61fa7b13b747aca1b6611f74884d6880ede1f3  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-01/run-a/case/pilot-worker-source.json
- 851199f0503d55c003d9fc1b638846e4a9e4b43474aaf4c95fb5bb453af506a8  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-01/run-a/runtime/pilot-run-3aa1e968b431437499d480331dc28881/events.sqlite
- 14d13dbfceeda915d23d6de2798f619222ba9bf0cc2df0f86a56652a6b09bae9  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-01/run-a/runtime/pilot-run-3aa1e968b431437499d480331dc28881/jobs.sqlite
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-01/run-a/runtime/pilot-run-3aa1e968b431437499d480331dc28881/jobs.sqlite.publication.lock
- 4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-01/run-a.exit
- 96dc199247aa726ab5f7db20177d80308604acea5a4e2aff331c9a09773daddc  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-01/run-a.stdout
