# T2 构造器测试资源计划

规划模型 gpt-6.2-astra。节点 tests/test_t2_session_initialization.py::test_real_session_constructor_completion。

## 原始失败

resume-219 exit 1，stdout 与 JUnit 均为 FAILED。_b_t2_attempt 在退出时读取 BIGSMALL_R158_T2_RESOURCE_DIR 得到 None。

## 根因

resume_02.py 为普通分片使用 closure=False。单独的 T2 构造器测试复用了另一个模块的 _b_t2_attempt，未进入按模块选择的资源目录配置分支。原进程的临时 session-init-case.json 记录两个行为检查组均通过，281 个资源，assertions_completed=true，行为内部 exit_exception=null；缺少命令资源落盘导致最终失败。

## 命令授权

用户授权完成本轮全部开发测试。AGENTS.md 要求 Astra 计划先行并区分开发验证和正式研究。R319 的三个历史命令均已用尽，其限制绑定于 R319 的命令身份。本次测试使用独立命令和资源目录。tests/test_operational_runtime_closure.py 第 3485、3506–3513 行记录命令标识、检查目录并独占写入节点 JSON。当前节点不读取历史 ROOT 台账或 R235 前置记录。

## 修改范围

仅运行指定的单个 CPU 软件 pytest 节点一次，保留独立输出和原失败。范围不涉及产品、测试源码、历史台账或默认环境的修改。

## 命令绑定

- `BIGSMALL_R158_COMMAND` = `proposal_t2_session_constructor_dev_01`
- `BIGSMALL_R158_T2_RESOURCE_DIR` = `/home/ningyd/文档/ChatGPT/BIGsmall/cache/research/proposal-all-tests-sol62-20261130/t2-session-constructor-dev-01/resources`
- `output_root` = `cache/research/proposal-all-tests-sol62-20261130/t2-session-constructor-dev-01`
- `basetemp` = `cache/research/proposal-all-tests-sol62-20261130/t2-session-constructor-dev-01/basetemp`
- `max_launches` = `1`

## 实际运行前提

1. 复核必要测试及实现输入 SHA256 和冻结失败证据；临时 case 文件若在正常回收后不可用应明确记录。
2. 主执行器按本计划创建全新的专用输出目录及非符号链接 resources 子目录；按 command_binding 将精确命令 ID 和绝对 sink 路径限定至子进程。输出目录若已存在，先检查历史执行状态，不得重复启动或覆盖。
3. 使用仓库 .venv 下的 Python、独立持久 basetemp 和原节点，保留 stdout、stderr、JUnit 和退出码，单次启动。

## 后续验证

1. 使用上述绑定的解释器和环境，仅执行该 pytest nodeid 一次，保留原始 stdout、stderr、JUnit、退出码、session-init-case.json 与独占资源 JSON，核对路径、命令、节点、PID、源散列和单次 poll。
2. 验收需退出 0、stdout/JUnit 一致单项 PASS、两个行为检查组完成、原构造器和观察钩子恢复、资源清理成功，无 cleanup_errors。将新结果与旧失败分开归档。任何新根因或计划外失败应停止该修复并重新规划。

## 验收边界

仅限这个开发软件测试的资源证据；历史 GREEN 与原失败临时 case 均不能代替此次独立命令的 PASS。无提供方、硬件调用或正式研究验收。

## 输入 SHA256

- `eb944c42872cd43dd4fe1f3ac0e97d86e7fc1bf97cf7299170c4496513ce0d51`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-219/pytest.txt`
- `31f7f5054f2143d3e92d101c9f711b94c6df717c34a5420b9218c020e8652226`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-219/junit.xml`
- `7769a02735790e1a46c01471be54ea72f67996c66c50b916e711db5362308c16`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-219/audit.json`
- `715fb0d7c4452de1fc24703e0b0301c05ec47e4075fd38b9ffba7595543ba333`  `/tmp/bigsmall-resume-219-dhs50t7w/pytest/test_real_session_constructor_0/session-init-case.json`
- `944651b7b7e16a35e873b8be53209917ad4d995c7487f8559868b2e36293c246`  `tests/test_t2_session_initialization.py`
- `4faa09f6701241acd2316571595ff023a636653ccd3356f3133276efc4806440`  `tests/test_operational_runtime_closure.py`
- `63822bb9c5f66e227225dfb97a56b56b53d5108f50d6067b7c2ad1cbe8018b62`  `tests/test_t2_observer_lifecycle.py`
- `caece25a750292a58a4bc6ebc585cd294d19bf8138692d0c3c792cfa0df87f54`  `src/cloud_edge_robot_arm/simulation_runtime/operational_lease.py`
- `65fc357b187eb621a928c3e610fe57c1bcf4696729cb082e331aad90d5637edd`  `src/cloud_edge_robot_arm/simulation_runtime/worker.py`
- `a0c2c2c041ee8de5778075b2687a7b043ef6f675a5299cfa2ae80bd6f3829e65`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-baseline-resume-20261201/plan.md`
- `120eab49cb729c123ab4944d12cb23d0f34a200ef3ecf50842a9bca1af2f9fa6`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-baseline-resume-20261201/plan.json`
- `e27d485b2c2d754e353fbabc7019066a40f5f0bd5a52dbbc3f79fdea42e450fb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-baseline-resume-20261201/resume.py`
- `5b5ef59e3735b289e2b74ebe13d00188fec90e80c9c12b55a28e22deee3d694c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-interrupted-host-20261201/resume_02.py`
- `d540135098ae5c249b8ca663734c979cfe55d2697942054a74bcda790231bd64`  `artifacts/research/process/20261004-ced-development/astra-rounds/round319-p6-session-constructor-observer-bookkeeping-20261023/root-command-ledger.json`
- `fd6a6d9025c814a71ca76e22b0fc9a31e4bb812922227f33c53396e972de77a5`  `artifacts/research/process/20261004-ced-development/astra-rounds/round319-p6-session-constructor-observer-bookkeeping-20261023/root-source-acceptance.json`
- `f8c3e96b824546cfc64183a7f65df77567c29f3863a563564cb5e9342479638c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round319-p6-session-constructor-observer-bookkeeping-20261023/implementation/session_init_green/invocation.json`
- `91299e3ab5bd31f4e3eb19b6eb12db11396e2e24ae0307c77ccdc457eca9338c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round319-p6-session-constructor-observer-bookkeeping-20261023/implementation/session_init_green/prerequisite.json`
- `155269a213e280afdd6ab961cd60ada9da69c3241b9e0624fe249763566db972`  `artifacts/research/process/20261004-ced-development/astra-rounds/round319-p6-session-constructor-observer-bookkeeping-20261023/implementation/session_init_green/result.json`
- `98f798fcc3ddd5b0dcf67a28f477103206c64f6287ace3b7f30b2cb6a2a9aa9e`  `artifacts/research/process/20261004-ced-development/astra-rounds/round319-p6-session-constructor-observer-bookkeeping-20261023/implementation/session_init_green/resources/d02bf348a3ea507e2de0e810c2439f444df9f069830f073897286f27b5024693.json`
- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
