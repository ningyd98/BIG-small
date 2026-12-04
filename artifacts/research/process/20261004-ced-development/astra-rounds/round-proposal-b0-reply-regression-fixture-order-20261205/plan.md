# B0 回归测试夹具的收集顺序

冻结 final.stdout/xml/stderr 与官方 exec session 48251 的 exit 1。142 个 testcase 中141通过、唯一 setup error 为 test_settled_pilot_case_has_independently_readable_source_coverage 缺 assignments，业务断言未执行。该模块用 pytest_plugins 声明 tests.test_pilot_visual_worker 并单独导入 pipeline；assignments 实际定义在后者。较早 case_source 先收集的76项通过，仅作为排序假设证据。

在相同候选、解释器、配置、工作目录、离线隔离、六个输入叶及其余原参数下，两个全新 pytest 进程分别跑此精确节点和原142。第二次仅把 case_source 模块移到首位，其余模块保持原序；若原 argv 有节点筛选应原样保留。先用 collect-only 比较完整节点身份和重复次数与原 JUnit；有差异则停，禁止用筛选缩小分母。只有排序无法满足且独立 collect-only 和 fixture 来源证明正确时，才可另评显式插件参数，不能在失败后不断换顺序挑结果。

保留各次真实命令、模块来源、双流、JUnit 与退出码；单节点须进入并通过原 SQLite/结算断言，全集142唯一原节点应全部通过且无 setup error/skip。若仍缺夹具、出现新失败或插件重复注册，保留失败并另案，不动生产、测试或 fixture。

原生结果独立记账。控制约47.004s；候选 draft 约4.096s、caller 首见4.113s、交付20.542s，987个 WAIT 步，原 HOME 草案安全停机、零技能。真实1:1吞吐与本地5秒不达标，软件排序修复不能解除该门。此轮只写计划，不启动新原生槽、网络或付费。

## 计划模块顺序

- tests/test_pilot_case_source.py
- tests/test_visual_plan_wait_delivery.py
- tests/test_pilot_visual_worker.py
- tests/test_workbench_registered_plan_skills.py
- tests/test_workbench_plan_reply_age.py
- tests/test_visual_worker_execution.py
- tests/test_visual_worker_runtime.py
- tests/test_ced_pilot_stages.py

## 输入 SHA256

- `ca86ee6ef222e1e6ec2f0994ff2618158b694e621e2b3d31103bca0fab9a0900`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/final.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/final.stderr`
- `df1bd0ddd4fb53068bf6659334adab9560029c1a33974e3d111f923e53668851`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/final.xml`
- `2e242bf7384853e34d4f4b22228973900f20f19ed3853262a158116ee24cc942`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-candidate/timing.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-candidate/exit`
- `c2c7ce1b307a15d7ea56fcfd17dfca512fd9a035038e123265602cd06fa5d4e1`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/timing.json`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/native-control/exit`
- `10d6032da5748887477dcc5403a5c60eeace72dbfcf5a06f4847b9b11907190b`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/tests/test_visual_plan_wait_delivery.py`
- `6eb60154247773a8f86e514c4e3d847116cf747bb66e22702806bac70746a7aa`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/tests/test_pilot_visual_worker.py`
- `abc5eaf2f48fb87f4c8693a0e8cd2182429904afcec87b235c9d9265007bc99e`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/tests/test_workbench_registered_plan_skills.py`
- `97b5453af76d0f4dd81c2409d0ae6588d040bffa38853a116fc29e96c21fe2a8`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/tests/test_workbench_plan_reply_age.py`
- `9b0946b6a7660e400a7a44775fc80627888d2dae41eadb0196d7a85fb9f28b97`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/tests/test_visual_worker_execution.py`
- `e2c0e9db9aec5426997bd2c615f1838c7625452446e8400319cc266269987de7`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/tests/test_visual_worker_runtime.py`
- `d258d362f1905299f391330a33d9b56a64bc99afd33f9860eea0f040c53a48ab`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/tests/test_pilot_case_source.py`
- `726bd915f9eff65d205c0ccc85870332736b7fa1f812b5c0ecc321bd564f8d6d`  `/tmp/bigsmall-b0-reply-delivery.Lse2QZ/candidate/tests/test_ced_pilot_stages.py`
- `b367c259f607a6c7bd948a00b9afd08adc455a872991b8af8ebbd7f5a0d77d3a`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/final-case-source.stdout`
- `ed70477f02cdda6c95fdb2248f4ec0b34aff110ab8d0a7cadb6332769fd37e8d`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/final-case-source.xml`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/final-case-source.exit`
- `4d65d60ea7ffaa07893a0b17769c3e2be77d974f1ba241b69c24c6f9e87f8619`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-timing-json-20261205/plan.json`
