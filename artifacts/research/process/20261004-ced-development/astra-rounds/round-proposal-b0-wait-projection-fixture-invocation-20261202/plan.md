# WAIT 投影验证调用修复计划

制定模型 gpt-6.2-astra。状态为仅计划。

## 问题与证据

同一基线显式先收集 exact_row 再收集 projection，9 passed，随后 projection 第一项因 durable_plan_wait 缺失而 setup error，退出 1。相同参数仅收集 projection 为 3 passed，退出 0。大批次 base-tests.stdout 仍为现场记录，结束后单独记录完整尾部、退出状态和哈希，禁止覆盖、用历史通过替代或预先固定在写文件。

## 假设

projection 在模块顶层经 pytest_plugins 引入 exact_row，而 exact_row 同时是显式测试目标。观察支持测试收集顺序或插件注册可见性问题。两次结果不足以证明具体 pytest 内部机制。异常发生在测试体执行前。

## 允许范围

只调整本次研究门禁的 pytest 调用分组，保持用例、断言、参数和两个独立导出树原样。基线为未修改源码，候选仅两处已登记源码差异。产品树、冻结数据与原始输出只读。

## 运行前置

从项目根执行 ROOT=$PWD 并 export ROOT。核实清单与下列哈希、解释器存在、实际导入来自对应导出树；如已运行的批次结束，保存其完整结果，逐项登记原测试选择和所有额外失败。比较 base.json/cand.json 与实际文件，确认除所列两实现文件外无差异。保持相同插件和解释器环境。

## 门禁

下列四条各自开启新 Python 进程，各自保存新路径 stdout、stderr 和 exit。两导出各需 exact_row 9 passed、projection 3 passed，exit 0，无 skip/xfail、无缺项。原批次的其他模块依原选择逐一保留，独立隔开 projection 和其插件宿主，不用 -k 排除失败；逐项核对原选择并保留每个节点结果。在两导出追加父计划真实 SQLite 对照，覆盖活跃/终态、旧行、损坏、并发更新、claim 更换、当前行新读、不可变投影与失败拒绝，完整状态及副作用逐场一致。任何未解释失败、新根因或范围扩张即停并请 Astra 重新规划。

## 后续界线

以上门禁满足后仅恢复父计划一个 WAIT 候选。独立等深树及空闲 CPU，原真实 SQLite 和软件绑定，按 A1/B1、B2/A2 独立进程，每进程 12 次无包装原入口，另进程归因和正负控；active 每次 53 次来源读验及 2 次租约，WAIT 212 次及 4 次租约、两次真实配置读取、末次 check_active 均在原位。记录完整未包装 WAIT 和 active 配对绝对时间、差值及噪声；WAIT 收益仅可解释 WAIT。冻结来源保持原字节。无云、无实机、无控制命令，不晋级正式验收。

## 独立进程命令

```bash
export ROOT="$PWD"
(cd "$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base" && PYTHONPATH="$PWD/src:$PWD" "$ROOT/.venv/bin/python" -m pytest -q -x --tb=short -p no:cacheprovider tests/test_sqlite_bootstrap_exact_row.py)
(cd "$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base" && PYTHONPATH="$PWD/src:$PWD" "$ROOT/.venv/bin/python" -m pytest -q -x --tb=short -p no:cacheprovider tests/test_sqlite_bootstrap_projection.py)
(cd "$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand" && PYTHONPATH="$PWD/src:$PWD" "$ROOT/.venv/bin/python" -m pytest -q -x --tb=short -p no:cacheprovider tests/test_sqlite_bootstrap_exact_row.py)
(cd "$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand" && PYTHONPATH="$PWD/src:$PWD" "$ROOT/.venv/bin/python" -m pytest -q -x --tb=short -p no:cacheprovider tests/test_sqlite_bootstrap_projection.py)
```

## 输入 SHA256

```text
951b4ab49fcdd3f28d72bc2b5960c827b18f288f53112f7a0cab33890272fab3  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/plan.md
2b7062bbb6df6d96436aafbff10ea8ed514067062a54012a3014323ea5a64a46  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/plan.json
552ac83eebfbb208329241ba37efb717a61dfba1a6fa4e3d094421c916805ec0  cache/research/proposal-all-tests-sol62-20261130/b0-source-link-recovery-01/result.json
22b46e31905a01a058fc2a89101ca594e4561c6507754d13b126e85ea0d7dbb3  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base.json
25494c3a15bc9f35e526e5380b06a699527b8e0c956ac23d2a7783430f5f14cb  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand.json
4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/baseline-combined-probe.exit
34e2bb0a02d3baed82d794101137bf5bf2d5199149edd8121663545a9e948e10  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/baseline-combined-probe.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/baseline-projection-probe.exit
3b47581e7c535dff89573818cce83a5146d1b4e462baa7a6612c990904cc7b89  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/baseline-projection-probe.stdout
9433d3e646d6c55b9392f3272fb0075c17b0daae3042590834126959ec37111e  tests/test_sqlite_bootstrap_exact_row.py
190ea0eb8cb040768e39ff2fb49d0c5976b88948decb7b4d43b8c8ec8a6b36ff  tests/test_sqlite_bootstrap_projection.py
5e089b1608994daec50285c3a7f83166dfa51e4a373c7d4b72759a5a638a0517  src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py
77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80  src/cloud_edge_robot_arm/vision/worker_runtime.py
9433d3e646d6c55b9392f3272fb0075c17b0daae3042590834126959ec37111e  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/tests/test_sqlite_bootstrap_exact_row.py
190ea0eb8cb040768e39ff2fb49d0c5976b88948decb7b4d43b8c8ec8a6b36ff  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/tests/test_sqlite_bootstrap_projection.py
5e089b1608994daec50285c3a7f83166dfa51e4a373c7d4b72759a5a638a0517  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py
77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/src/cloud_edge_robot_arm/vision/worker_runtime.py
9433d3e646d6c55b9392f3272fb0075c17b0daae3042590834126959ec37111e  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/tests/test_sqlite_bootstrap_exact_row.py
190ea0eb8cb040768e39ff2fb49d0c5976b88948decb7b4d43b8c8ec8a6b36ff  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/tests/test_sqlite_bootstrap_projection.py
1e36509aaaa349260835a3399ede1e92f6ecfc5832af9c8a5f85ebba5af430ea  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py
5ba35b653dcc1ca77ccb6dc90a1bc6871ea46288aa1c5a7e32a13eeb447abb82  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/src/cloud_edge_robot_arm/vision/worker_runtime.py
```
