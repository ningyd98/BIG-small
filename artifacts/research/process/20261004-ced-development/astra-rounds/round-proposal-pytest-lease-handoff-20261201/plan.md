# RGB-D 租约交接测试修复计划

制定模型 gpt-6.2-astra。状态为仅计划。输入版本 9f5386d94bc57ec0a6802e1ad886c1eb86313837。

## 问题与证据

- resume-184 独立模块记录 25 项，5 失败、20 通过、1 warning，19.65 s。保留上述三个本地原件与原始字节。只在新的步骤目录输出复现，记录文件权限、字节数与哈希；缓存证据未承诺远端可取。

## 根因与判别

- expiry replacement、cancel、retry 三项由测试在公共写操作的 CAS/get 回调里同步调用 _handoff。回溯落在 _writer_call 拒绝嵌套的 update_status_cas。当前 _dispatch_writer→_legacy_write_transaction 在整个外层调用持有 BEGIN IMMEDIATE；回调不代表独立竞争者。验证这一判断需在同一临时库上用独立执行者观察提交顺序和最终归属。

- expiry refresh 回调在外层事务等待它返回时，通过第二个 sqlite3.connect 写同一库，原文失败于第一条 UPDATE。按现有事务边界外层已持写锁；无需假设宿主负载。应单独验证新截止时间对旧 cutoff 的 CAS 谓词，并验证真正 heartbeat 不会复活过期租约。

- spawn 子进程构造 repo 后才发 waiting；构造调用 _initialize，而它先获取 publication_guard。父进程在同一 guard 内等 waiting，原文在第一条 5 秒等待处超时。用 ready、尝试、进入、退出四个阶段及退出码区分初始化阻塞、spawn 启动慢、子进程异常和真正的互斥失效。

## 实施前提

- 复核 HEAD 与全部输入 SHA256；若仅 HEAD 前移，逐项检查相关改动并记录适用性。当前活动套件继续使用其工作目录。本轮待独立临时根、相同本地解释器与依赖、POSIX flock 和 spawn 可用后运行。使用临时数据库、独立 artifact_root、无凭据、禁网、无设备，无需模型。确认夹具导入和收集无真实后端副作用。

## 复现和限定修改

- 先用与冻结记录一致的 Python 运行 python -m pytest -vv tests/test_rgbd_lease_handoff.py --basetemp=<新临时根>/before --junitxml=<新步骤目录>/before.xml 并完整保存 stdout/stderr 和退出码。五条节点可分别按 failed_nodes 指向单独运行，每次换新目录。若结果偏离，先定位环境与调度；新根因重立 Astra 计划。

- 仅允许修改 tests/test_rgbd_lease_handoff.py 的上述五项及其专用测试 helper。spawn 先在父进程持锁前启动子进程，子完成构造发 ready，等待父进程确认已跨两个仓库实例嵌套持锁再发 attempt 并尝试 guard。父在有限期内验证无法进入、释放后确认 acquired、join、exitcode=0；超时报阶段及子进程退出状态，异常路径释放等待者并清理。保留重入与跨进程互斥两种断言。

- 三个 ownership 场景均用独立 repo、独立执行者及 Event，提前完成构造。使用公共入口，在外层事务开始之前安排替换事务先提交，然后放行过期扫描／取消／重试。另对真实竞争验证尝试方在持锁期无法提交、释放后完成；勿在持锁回调等待竞争者提交。记录 job/worker/lease/attempt 及事件。旧 lease 快照对新 RUNNING 行的 CAS 应返回 None；取消只能作用于当前 owner；retry 应报 job_not_retryable，当前 attempt 保持打开。

- expiry refresh 先以有效租约、在旧截止前合法 heartbeat 建立可验证的刷新前后时间；给真实 update_status_cas 提供刷新前所得截止时间及正确旧 owner 条件，检查过期转换返回 None。设置受控时钟使旧到期 <= cutoff < 新到期，避免 sleep；另检验 expire_leases 扫描无中断，对照已过期且未刷新的租约恰好中断一次。冻结测试的双行直接 SQL 不可充当公共 heartbeat。

- 若独立公共入口出现不合法的最终状态、跨进程过早进入、真实 heartbeat 复活或 writer 泄漏，保留最小 RED、状态与事件轨迹，停止该项。任何产品、白名单、锁/事务边界、超时策略或调度器改动需另立 Astra 计划。

## 验证与验收

- 每项保存 RED/GREEN、命令、解释器/依赖、节点、时序与退出码；五项按独立临时目录连续 3 次通过；整个 lease handoff 模块应为 25 passed，另运行 tests/test_rgbd_lease_control.py 和 tests/test_operational_windows.py，记录任何基线差异。分别证明初始合法持有、阻塞、释放、下一持有者身份以及新证据归属；超时变长或删断言不构成验收。

- 记录步骤报告与阶段总结，核对冻结哈希；软件验证、实际设备/云运行与正式研究验收分别记录。此计划及这些 pytest 无法证明后两项。全量结果以宿主独立台账为准，修复后另列复测，不回写历史失败。

## 失败节点

- `tests/test_rgbd_lease_handoff.py::test_publication_guard_is_cross_process_and_repository_reentrant`
- `tests/test_rgbd_lease_handoff.py::test_expiry_scan_cannot_interrupt_a_replacement_lease`
- `tests/test_rgbd_lease_handoff.py::test_expiry_scan_rechecks_current_expiration_in_atomic_update`
- `tests/test_rgbd_lease_handoff.py::test_cancel_racing_handoff_cancels_current_job_without_restoring_old_owner`
- `tests/test_rgbd_lease_handoff.py::test_stale_retry_snapshot_cannot_requeue_new_owner`

## 冻结输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `tests/test_rgbd_lease_handoff.py` | 23788 | `2eea572c84097366671b22a9ca75e044a1a732ce45554dad252ae16d2fb13987` |
| `tests/test_rgbd_lease_control.py` | 5027 | `54ca60069914b222a3f558da5b807310f41bdde489cbff494ad4a43539eedaad` |
| `tests/test_rgbd_runtime_control.py` | 12952 | `3f4bda8fd4168af6434c18041940c7ef01ab892ae76d84b1cc6ead49fa327020` |
| `tests/test_operational_windows.py` | 45491 | `6ff82e2e5822a62abc9c3de8b9947b215fac2d24ceb216135c7ba4a4ed552203` |
| `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | 138430 | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
| `src/cloud_edge_robot_arm/simulation_runtime/operational_lease.py` | 43368 | `caece25a750292a58a4bc6ebc585cd294d19bf8138692d0c3c792cfa0df87f54` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-184/pytest.txt` | 31578 | `37d64c66e2bd4b595fd7fcc982c49ee79072754ed1bb1402455cbef5c42c1967` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-184/junit.xml` | 30623 | `37c405f050be4445cba5ab8bd66746ac2138910d7fcfe0ee02d9af79939e1bc9` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-184/audit.json` | 7011 | `fcafa6eac06490cc52eca37e656f6b1d5518d8a1e344d833528c8b828608678b` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round405-observer-launch-and-owner-diagnosis-20261103/plan.md` | 3331 | `6057474c14270eed7052d96f35bc50a259ec920b0e9db255f6489a989c737e91` |
