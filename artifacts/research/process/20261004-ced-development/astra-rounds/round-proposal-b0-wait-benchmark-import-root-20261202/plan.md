# WAIT 计时导入根修复计划

制定模型 gpt-6.2-astra。

## 现场与假设

首次 A1 退出 1，堆栈由 measure_pending_claim.py 经计时依赖进入 measure_original_wait.py，在导入 tests.test_visual_worker_runtime 时找不到 tests。未进入计时。该调用只给导出树 src，缺少其包含 tests 包的根。冻结 190 节点两树各 188 通过、2 不适用跳过；重复帧拒绝对照通过，合法 claim 对照两个 result.json 完全相同。

## 范围

只对该进程显式设置 PYTHONPATH=<绝对导出树>/src:<绝对导出树>，不拼接宿主 PYTHONPATH。保持宿主项目根为 cwd 供既有冻结输入校验；项目产品与测试的导入必须来自选择的导出树。已固定的研究驱动仍从既有 artifacts 路径加载。禁止修改实现、测试、计时器、清单或失败文件。

## 实际运行前置

复核下面哈希及父计划的完整 inputs_sha256，verify_tree 的 426 项、两处候选差异、绑定 root 和工作进程来源校验均保留。沿用此前离线配置、解释器、CPU 亲和性、源码绑定所需的逐树环境。先在与脚本入口相同的 sys.path 顺序下预检（避免 python -c 自动把宿主 cwd 放首位，可用 -P 并显式仅添加研究脚本目录，执行 runpy.run_path 导入驱动而不运行 main）。分别记录实际导入 tests、tests.test_visual_worker_runtime、cloud_edge_robot_arm、worker_runtime 和 visual_bootstrap 的 __file__；检查所有已导入 tests.* 与 cloud_edge_robot_arm.* 实现来自本导出树相应 tests 或 src 目录并对照清单。预检确认后，以相同 PYTHONPATH 从脚本绝对路径启动真实计时；需进程内来源证据可启用仅输出导入来源的独立诊断进程，勿在 direct 计时中插入包装。

## 顺序与保存

使用下列按序独立进程，开始前确认全部新输出前缀未使用。每次在新同名前缀的 .stdout/.stderr/.exit 保存原始字节及退出码，核验 exit 0 与 result.json 才进行下一次。direct A1/B1、B2/A2，随后 trace A/B；第二对反向端点次序。保留首次 run-a1 全部字节。任何新异常停止相应工作并重新制定 Astra 计划。

## 验收

每端点每进程 12 次，4 个 direct 进程分别产出未包装时间，两个 trace 进程产出 source/lease/config、注入和空包装核验。active 为 53 来源实际读取和哈希、2 租约，WAIT 为 212、4 租约、两次真实配置读取；确认 WAIT 候选去除指定全行解码，完整状态和末次校验一致。记双对各自中位数、绝对值、配对节省及噪声，按父计划界限解释 WAIT 专用收益。软件 SQLite 与冻结开发输入只读边界沿用原方案，新增签发/云调用/物理步与控制命令均为零；不作真实系统或正式研究验收。

## 计时入口

```bash
export ROOT="$PWD"
W="$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01"
DRIVER="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/measure_pending_claim.py"
PYTHONPATH="$W/base/src:$W/base" "$ROOT/.venv/bin/python" "$DRIVER" "$W/base" "$W/base.json" "$W/base.json" "$W/run-import02-a1"
PYTHONPATH="$W/cand/src:$W/cand" "$ROOT/.venv/bin/python" "$DRIVER" "$W/cand" "$W/base.json" "$W/cand.json" "$W/run-import02-b1" --candidate
PYTHONPATH="$W/cand/src:$W/cand" "$ROOT/.venv/bin/python" "$DRIVER" "$W/cand" "$W/base.json" "$W/cand.json" "$W/run-import02-b2" --candidate --reverse
PYTHONPATH="$W/base/src:$W/base" "$ROOT/.venv/bin/python" "$DRIVER" "$W/base" "$W/base.json" "$W/base.json" "$W/run-import02-a2" --reverse
PYTHONPATH="$W/base/src:$W/base" "$ROOT/.venv/bin/python" "$DRIVER" "$W/base" "$W/base.json" "$W/base.json" "$W/run-import02-trace-a" --trace
PYTHONPATH="$W/cand/src:$W/cand" "$ROOT/.venv/bin/python" "$DRIVER" "$W/cand" "$W/base.json" "$W/cand.json" "$W/run-import02-trace-b" --candidate --trace
```

## 输入 SHA256

```text
4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/run-a1.exit
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/run-a1.stdout
12b737ceeff76b5ddeadb4953ed1901d5ba2360dc38d388f06496cfae9fa60f6  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/run-a1.stderr
2b7062bbb6df6d96436aafbff10ea8ed514067062a54012a3014323ea5a64a46  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/plan.json
951b4ab49fcdd3f28d72bc2b5960c827b18f288f53112f7a0cab33890272fab3  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/plan.md
c2fccccefdd52a780fd2d0fccca14e8a5e73dc3490201dac011b581739f7a3e8  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/check_link_window.py
9a0e3f1b5274debd6b3acbc9eaf33829cb5776a6b59d490966e29ef1517ed389  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/check_pending_equivalence.py
2235243b7c11f5621bd87502ec12864662710c476f8c5e27457372342e087f5e  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-claim-fixture-frame-20261202/plan.md
e1da5f97225115514bf07848a4a4a3f0ce47a11adf7346fedd0f34040d87aece  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-claim-fixture-frame-20261202/plan.json
c1ae76d80b1d0caceef33a6abe3b24e4cd8de19e5eb9080ad1234d3b3f22cd5f  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-projection-fixture-invocation-20261202/plan.md
f4d9e3826020910f822d01713b1f089d9041e016fc4f0aa9dd3589a74f7b6ac8  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-projection-fixture-invocation-20261202/plan.json
c1129f8e818fc4f7a86ec37b79120bad3c1c3bcaae8d3f8247253eeae576884b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/measure_pending_claim.py
b990b3661e39f0c138771a9c467e6f6742ab7d8365a11b750f531805642c78ca  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-lexical-open-20261202/measure_wait_boundaries.py
cb0f8577728b8185382df9bd6456f7333dbaf0f7d50b5077527692a82f6b7793  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-guard-post-projection-20261202/attribute_guard.py
9fd99cec2d36f1856cc32bdb4af51beb710223478af41b4f072ca995dc9d1b0f  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/measure_live_guards.py
c65f25d39be3af97ba6d57a83d81b10482213fa2a5eee08e122e2062af20b3c6  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/measure_bootstrap_projections.py
edf2661f5bdaa19b56ac0e7d80a48a8d913deb88cb449d8ed9d2537e29c4c43b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/measure_original_wait.py
22b46e31905a01a058fc2a89101ca594e4561c6507754d13b126e85ea0d7dbb3  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base.json
c2da62a5810fa5e83edf273e6c7324660a3795b776e4732ad383cbd1fe729745  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/tests/__init__.py
e2c0e9db9aec5426997bd2c615f1838c7625452446e8400319cc266269987de7  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/tests/test_visual_worker_runtime.py
77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/src/cloud_edge_robot_arm/vision/worker_runtime.py
5e089b1608994daec50285c3a7f83166dfa51e4a373c7d4b72759a5a638a0517  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py
262a686b95fb20be986bf61002481d8d6d26e8c0dbc32fda26011b4dab8e7983  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-owner.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-owner.exit
f8d3da7f302c664c2a5aaeff6c8c11083790f3d4c948b1b1e97c0a4112fc780b  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-owner.xml
2187548999ee85dba810aa92f4d7610231333cb6cab73b59705dfd2de746d0ff  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-exact_row.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-exact_row.exit
633bfcd81d7b799bfddc5c165797bf7fb5631dc400358cbd4c744b48263d827e  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-exact_row.xml
b72aa49cdec336124cc455d153c6f81c90851b086e8243211725a7b08036dd20  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-projection.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-projection.exit
f8b5072cedca2ef36d72d41ff1c58d16249b8fe72c09119e7b18c8393d425cec  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-projection.xml
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-claim-cases-frame-02.exit
a9586a85cadf4b730366bd8b90a245cc910950f077249e5bb1fb8e7add6776d3  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-claim-cases-frame-02/result.json
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-reobservation-refusal.exit
6442081ebd6ef403e3e7561e4818615fd42b1db7d494fe37e175f887d1024b46  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-reobservation-refusal/result.json
25494c3a15bc9f35e526e5380b06a699527b8e0c956ac23d2a7783430f5f14cb  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand.json
c2da62a5810fa5e83edf273e6c7324660a3795b776e4732ad383cbd1fe729745  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/tests/__init__.py
e2c0e9db9aec5426997bd2c615f1838c7625452446e8400319cc266269987de7  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/tests/test_visual_worker_runtime.py
5ba35b653dcc1ca77ccb6dc90a1bc6871ea46288aa1c5a7e32a13eeb447abb82  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/src/cloud_edge_robot_arm/vision/worker_runtime.py
1e36509aaaa349260835a3399ede1e92f6ecfc5832af9c8a5f85ebba5af430ea  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py
a3e587139af0e2e61a6af9cb11ef5157bb7dcfe442369877feb3ccc612172391  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-owner.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-owner.exit
819e22fb67bdc9b9a084881796782fff89bf08468c86bb7c671a4cf448b58b88  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-owner.xml
d75a10207a630725aa421c04df7f1fbaa73f017c908a34b05243483da3a276d4  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-exact_row.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-exact_row.exit
beced85d5f19596dec08f1c28f957c84f191b81f97560b00fe29270db925c03f  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-exact_row.xml
40d1c7e52c063f4202605b43c66cc1abf6aefe99bb622e6afda9f9d82c755ab5  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-projection.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-projection.exit
b1a799acf26dbdcef6b31d62325567d978661dd8b3f832f56654c56887921e2c  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-projection.xml
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-claim-cases-frame-02.exit
a9586a85cadf4b730366bd8b90a245cc910950f077249e5bb1fb8e7add6776d3  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-claim-cases-frame-02/result.json
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-reobservation-refusal.exit
6442081ebd6ef403e3e7561e4818615fd42b1db7d494fe37e175f887d1024b46  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-reobservation-refusal/result.json
```
