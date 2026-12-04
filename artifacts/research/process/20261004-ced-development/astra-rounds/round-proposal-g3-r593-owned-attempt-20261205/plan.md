# r593 回执取已验证的执行尝试

原 seed 1586068249 的 SQL SUCCEEDED、租约释放；step0 ID7 OBSERVED、404实例像素、三 pass 同状态、零指令。采集回执 attempt=0，实际首个 RUNNING attempt=1；独立冷读第84行拒收。保留完整原目录，包括 SQLite 家族和冷读失败。

_execute 先取 leased job 后 start_attempt；_run_r593_reset 两次检查当前 SQL，却从旧快照写回执。只让 check_r593_reset_job 成功时返回它已验证的唯一 SimulationJobAttempt（attempts[0]），后检成功后用返回值的 attempt 填回执。保持前检、后检、当前所有注册/取消/存活归属验证和现有发布围栏。禁止常数1、加1或改冷读判据。

RED：私有真实 SQLite 领取 job 并保留 attempt=0 的快照，通过原 start_attempt 得到1，调用原 r593 worker 路径，以回执对该 SQLite attempt 的相等断言复现。GREEN：同一路径输出1，验证 job/run/worker/lease/seed 同源。后检前撤销或释放租约应拒发布；复跑原定向回归。

通过后才在原登记锁下排除两次已用 seed 1824623731、1586068249 及全量既有分配，使用新根、新 job/attempt/lease 的一次正常 Workbench CAPTURE_ONLY。维持同一相机、零步零命令、原隔离/限额。两个独立冷进程分别对私有 DB 家族副本和冻结文件复核真实 attempt 号码、释放、媒体/物理边界和 ID7；一致后只签本次 reset，保留前轮拒收，九组计数不动。

## 输入 SHA256

- 31bbc617756bf7559d8ed5c4304c6a598c28542ab4895c6d33e72b9bb83e0155  /tmp/bigsmall-g3-r593-workbench.P52kw7/cold-a.stderr
- 86cd9e84e1db004c23b02befc05055c900ced440d884da1fd9dfd2dbbb89ac34  /tmp/bigsmall-g3-r593-workbench.P52kw7/read_reset.py
- 22feac9dd75790eae99af117552484e5df6961d0a62027a43ef990dd8f374219  /tmp/bigsmall-g3-r593-workbench.P52kw7/originals.sha256
- 14e35ed6d22cb43251ebf6167ed26a36a3cf5fbb6e4cbbb9c8e5eaa55478dd3f  /tmp/bigsmall-g3-r593-workbench.P52kw7/execution.json
- 83938d2e6506e8dd86497656d556e495c191d49b52e727e45d1a6a88f4ee5e27  /tmp/bigsmall-g3-r593-workbench.P52kw7/queued.json
- 36f8185310ad4046e43f6bb3c92c52d5e40fd5b71f2edf1e23e18f94632ba811  /tmp/bigsmall-g3-r593-workbench.P52kw7/application/phase11_1/runtime/sim-21587b2d40ef/attempts.jsonl
- 76e98b0cd17ad3e650644bd81f4554cf877793dea1d543d1f33a11495d9b5b34  /tmp/bigsmall-g3-r593-workbench.P52kw7/application/phase11_1/runtime/sim-21587b2d40ef/lease_history.jsonl
- ccd8512ab3974848099f6243b1939369b3ef834ac4216db0f03d3a90bf6edc39  /tmp/bigsmall-g3-r593-workbench.P52kw7/application/phase11_1/runtime/sim-21587b2d40ef/rgbd-attempts/lease-7a1cba0d5a5d4156/r593-reset.json
- 60f0e84e72dcab453a5ee61275ec696fcc953adb8a40b988d58e5ad95ffb5e48  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/r593_reset_recipe.py
- 224f416d61214d79c78b0233a9ac08ef8b647b56135f2dc390ac03ec54de26b4  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation_runtime/worker.py
- 03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
- b38ce385d77887d2474dda4f951c633fb42b23ad2668e7d1ad4ec697331f7188  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/tests/test_r593_teacher_reset_entry.py
- b8ff05e3b455302072d2424155ec76a5f2de2cf2d4de7aab1d308aaf8f49d5b3  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-model-evidence-property-20261205/plan.json
