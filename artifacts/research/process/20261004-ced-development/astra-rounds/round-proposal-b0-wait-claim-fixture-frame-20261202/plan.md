# WAIT 合成重观察帧修复计划

制定模型 gpt-6.2-astra。

## 故障

两个导出树的研究驱动均在 compare_valid_claim_change 的重观察完成时返回 None，随后测试辅助函数访问 result.record，退出 1。控制流已越过 compare_records；该运行没有写出最终 result.json。两个树独立调用 exact_row 为 9 通过、projection 为 3 通过。

## 定位

初次和再次调用 advance_capture 均默认 software-frame。COMPLETE_CAPTURE 对同 frame_id、时间未推进或相机描述变化均抛同一 ValueError；SQLite 在写前捕获并返回 None。历史调用栈行号早于格式整理，当前哈希是整理后驱动，仅以函数和调用内容关联。现有测试已明确给重观察独立 identifier。

## 前置与原始反证

核实所有输入哈希和各自实际导入位置，保留原始失败目录、stderr 及 exit。两个树各在新临时 SQLite 中重现已提交的 RESERVE_REOBSERVATION。读取并保存该 pending 行和 revision；用相同合成帧 ID 提交 COMPLETE_CAPTURE，核实绑定 claim、较晚 captured_at、相机描述一致。对同一 current/request 直接调用真实 derive_bootstrap 捕捉精确错误 new capture/frame/calibration camera source required，再核实真实存储接口返回 None 且另一连接 SELECT 到的完整行、历史和版本等于预留后的行。不要把已成功的预留也视作回滚。任一前提不符即停。

## 实施

仅修改研究驱动 check_pending_equivalence.py 的合法 claim 变化场景及必要断言。明确使用不同的首次及重观察合成 ID，并从首次 RESERVE_PLAN 已提交的历史中读取真实旧 claim_id；比较新 RESERVE_PLAN 已提交的 claim_id 与旧值确实不同。读连接重新选择当前行取到新的 PLAN claim，旧快照保持原状。真实转换、时间、来源、其他负控和仓储接口沿用原路径。冻结测试、产品源码、导出树及原记录只读。

## 验证

分别运行下列命令，使用尚不存在的输出目录，保存每次 stdout、stderr、exit 到新文件。两次必须退出 0，所有既有场景及新增断言通过。结果保留旧/新 revision 与合法 claim 不同的布尔证据；每次随机 ID 和时间留在原 SQLite，不写入跨运行比对字段。使用 cmp 逐字节对比两个已去除非确定字段且排序的 result.json。保存新驱动的 SHA256。失败或需要扩大修改范围时先另请 Astra 定计划。

## 验收边界

本轮只制定计划。较大的 owner 门禁尚待完整日志和退出状态；核对所有原节点及两个树的 SQLite 对照后才可依上轮计划进入单个 WAIT 候选软件计时。无云、无实机、无控制命令；软件测试和软件延迟各自记录。

## 命令

```bash
export ROOT="$PWD"
(cd "$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base" && PYTHONPATH="$PWD/src:$PWD" "$ROOT/.venv/bin/python" "$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/check_pending_equivalence.py" "$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-claim-cases-frame-02")
(cd "$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand" && PYTHONPATH="$PWD/src:$PWD" "$ROOT/.venv/bin/python" "$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/check_pending_equivalence.py" "$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-claim-cases-frame-02")
cmp "$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-claim-cases-frame-02/result.json" "$ROOT/cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-claim-cases-frame-02/result.json"
```

## 输入 SHA256

```text
1736c928013ca33918cd51169e3fe7df76d09ceef1f2c4cd3aa028ddc5fcbe45  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/check_pending_equivalence.py
c2fccccefdd52a780fd2d0fccca14e8a5e73dc3490201dac011b581739f7a3e8  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/check_link_window.py
59b7a3b12a0eff625f5095c3941e5673b97c47eba6a10064fdc8b3ded7cdcf4b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-lexical-open-20261202/check_source_reopen.py
951b4ab49fcdd3f28d72bc2b5960c827b18f288f53112f7a0cab33890272fab3  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/plan.md
2b7062bbb6df6d96436aafbff10ea8ed514067062a54012a3014323ea5a64a46  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/plan.json
c1ae76d80b1d0caceef33a6abe3b24e4cd8de19e5eb9080ad1234d3b3f22cd5f  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-projection-fixture-invocation-20261202/plan.md
f4d9e3826020910f822d01713b1f089d9041e016fc4f0aa9dd3589a74f7b6ac8  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-projection-fixture-invocation-20261202/plan.json
1ab439b54a053ef186f9d366ab0820d6a6aa2d562e1d5fb3e8a30a8d7e868061  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-claim-cases.stderr
4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-claim-cases.exit
2187548999ee85dba810aa92f4d7610231333cb6cab73b59705dfd2de746d0ff  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-exact_row.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-exact_row.exit
b72aa49cdec336124cc455d153c6f81c90851b086e8243211725a7b08036dd20  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-projection.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base-projection.exit
22b46e31905a01a058fc2a89101ca594e4561c6507754d13b126e85ea0d7dbb3  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base.json
5e089b1608994daec50285c3a7f83166dfa51e4a373c7d4b72759a5a638a0517  src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py
5e089b1608994daec50285c3a7f83166dfa51e4a373c7d4b72759a5a638a0517  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py
fcb2bb9f69f70b533b0ddf1ab081ee7c41d3c8a9c0c04117ac61c01c53feb978  src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py
fcb2bb9f69f70b533b0ddf1ab081ee7c41d3c8a9c0c04117ac61c01c53feb978  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py
77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80  src/cloud_edge_robot_arm/vision/worker_runtime.py
77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/src/cloud_edge_robot_arm/vision/worker_runtime.py
6daf88c45ed1c62836c26085d52b9e388f6e2fc9d451ba8d796defb0386f72d2  tests/test_visual_bootstrap_repository.py
6daf88c45ed1c62836c26085d52b9e388f6e2fc9d451ba8d796defb0386f72d2  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/base/tests/test_visual_bootstrap_repository.py
0a94959bbbef815fe6ec3b6bf6577c0c4c6594df2fe77f1ec865912a9450da65  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-claim-cases.stderr
4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-claim-cases.exit
d75a10207a630725aa421c04df7f1fbaa73f017c908a34b05243483da3a276d4  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-exact_row.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-exact_row.exit
40d1c7e52c063f4202605b43c66cc1abf6aefe99bb622e6afda9f9d82c755ab5  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-projection.stdout
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand-projection.exit
25494c3a15bc9f35e526e5380b06a699527b8e0c956ac23d2a7783430f5f14cb  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand.json
1e36509aaaa349260835a3399ede1e92f6ecfc5832af9c8a5f85ebba5af430ea  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py
fcb2bb9f69f70b533b0ddf1ab081ee7c41d3c8a9c0c04117ac61c01c53feb978  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py
5ba35b653dcc1ca77ccb6dc90a1bc6871ea46288aa1c5a7e32a13eeb447abb82  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/src/cloud_edge_robot_arm/vision/worker_runtime.py
6daf88c45ed1c62836c26085d52b9e388f6e2fc9d451ba8d796defb0386f72d2  cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/cand/tests/test_visual_bootstrap_repository.py
```
