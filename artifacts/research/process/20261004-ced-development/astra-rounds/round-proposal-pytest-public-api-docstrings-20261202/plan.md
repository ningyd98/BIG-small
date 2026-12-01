# 公共 API 中文文档字符串计划

gpt-6.2-astra · 2026-12-02

## 原始失败

docs-01 至 docs-04 是四个独立 pytest 失败。用原检查器相同的 AST 遍历和汉字区间重新核对四个根目录，当前缺项依次为 7、29、9、2。下列九文件 47 个全限定名逐项对应原失败；当前行号与冻结行号分列。

## 范围

只允许九个目标文件中列出的 47 个类、方法或函数的首条 docstring 新增或编辑。根据实现和调用者写清职责、输入输出或校验失败条件；已有英文技术说明保留或准确翻译。三个不同策略的 choose 分别描述其各自判定逻辑；密钥存储说明读写/删除与是否存在；合同摘要与回执说明各自身份和验证条件。禁止泛用占位说明。

## 源码冻结

实施前重新核对原始日志、测试与九个源文件的字节 SHA256，并记录 Git 版本与正在进行的 F20 进程。轻量只读 AST 核对可并行；若 F20 正读取当前工作树或其绑定尚未明确，等待该次进程结束后再写任何目标文件。确认预期散列仍相符才开始，否则记录变更并复核计划。

## 来源影响

九文件字节 SHA 均将改变。joint_policy_source_hashes 直接绑定 judgment.py、joint_policy.py、runtime_events.py，影响新的联合策略来源快照和 runtime_composition 当前源匹配。mode_switch_source_hashes 直接包含 baseline_policies.py，基础规则 _source_hashes 单独定义，不能将两者混同。runtime_events.py 亦进入 RGBD smoke 来源清单。contracts/models.py 属 native_references、protocol_generation 和 risk_sources 登记源，simulation_workbench/models.py 属 native_clock_publication_v2 的 REQUIRED_PREFIX_SOURCES。新工作树可能与冻结注册或角色快照不同。保留历史文件、快照、哈希及既有正式结论；记录九文件改前改后 SHA 与逐个来源关系，任何新正式验收另行执行。

## 验证

独立保存编辑前源码以 AST 解析；逐文件只删除目标全限定名的首项字符串语句后，比较前后完整 ast.dump(include_attributes=False)，并核对恰好 47 个 docstring 改动、每个有中文及语义审阅。用 token/原始 diff 确认列表之外的字节变动仅为插入 docstring 所需的行或缩进，禁止改注释、字段、装饰器、参数、返回及既有测试和审计范围。四目录按原检查器重扫，要求各为零。

## 定向运行

等待 F20 quiet 验证及竞争性原生任务结束，使用同一仓库 .venv/bin/python -m pytest，仅指定下列四个原始 nodeid，写入全新独立输出，保存 stdout、退出码及 JUnit。期望恰好 4 PASS，无 skip/error；复核冻结输入仍是原件，归档步骤报告。发生其他失败按新 Astra 轮处理。

## 边界

本轮仅为公共 API 中文说明与来源变化登记，不运行模型、设备或正式研究。docs-05 的 2330 tracked coverage 独立处理，不修改 384 个文件，不修改审计集合、历史来源或测试期望。

## 精确验证节点

- `tests/test_chinese_comment_checker.py::test_model_control_public_api_has_chinese_docstrings`（7 项）
- `tests/test_chinese_comment_checker.py::test_auto_mode_public_api_has_chinese_docstrings`（29 项）
- `tests/test_chinese_comment_checker.py::test_contracts_public_api_has_chinese_docstrings`（9 项）
- `tests/test_chinese_comment_checker.py::test_simulation_workbench_public_api_has_chinese_docstrings`（2 项）

## 当前目标节点

- `src/cloud_edge_robot_arm/model_control/encrypted_secret_store.py:36`  `EncryptedFileSecretStore`
- `src/cloud_edge_robot_arm/model_control/encrypted_secret_store.py:45`  `EncryptedFileSecretStore.set_secret`
- `src/cloud_edge_robot_arm/model_control/encrypted_secret_store.py:48`  `EncryptedFileSecretStore.get_secret`
- `src/cloud_edge_robot_arm/model_control/encrypted_secret_store.py:51`  `EncryptedFileSecretStore.delete_secret`
- `src/cloud_edge_robot_arm/model_control/encrypted_secret_store.py:54`  `EncryptedFileSecretStore.has_secret`
- `src/cloud_edge_robot_arm/model_control/secret_store.py:13`  `SecretStoreError`
- `src/cloud_edge_robot_arm/model_control/secret_store.py:71`  `create_secret_store`
- `src/cloud_edge_robot_arm/auto_mode/baseline_policies.py:300`  `PeriodicPolicy.decide.choose`
- `src/cloud_edge_robot_arm/auto_mode/baseline_policies.py:330`  `ThresholdPolicy.decide.choose`
- `src/cloud_edge_robot_arm/auto_mode/baseline_policies.py:401`  `FrozenRuleAutoPolicy.decide.choose`
- `src/cloud_edge_robot_arm/auto_mode/joint_policy.py:55`  `ActionCostEstimate`
- `src/cloud_edge_robot_arm/auto_mode/joint_policy.py:76`  `estimate_action_costs`
- `src/cloud_edge_robot_arm/auto_mode/joint_policy.py:126`  `score_actions`
- `src/cloud_edge_robot_arm/auto_mode/joint_policy.py:157`  `JointPolicyAdmission`
- `src/cloud_edge_robot_arm/auto_mode/joint_policy.py:191`  `joint_policy_source_hashes`
- `src/cloud_edge_robot_arm/auto_mode/joint_policy.py:312`  `JsonDecisionTraceSink`
- `src/cloud_edge_robot_arm/auto_mode/joint_policy.py:356`  `JointEvidencePolicy`
- `src/cloud_edge_robot_arm/auto_mode/joint_policy.py:409`  `JointEvidencePolicy.traces`
- `src/cloud_edge_robot_arm/auto_mode/joint_policy.py:563`  `JointEvidencePolicy.decide`
- `src/cloud_edge_robot_arm/auto_mode/judgment.py:27`  `JudgmentResult`
- `src/cloud_edge_robot_arm/auto_mode/judgment.py:77`  `DecisionTrace`
- `src/cloud_edge_robot_arm/auto_mode/judgment.py:119`  `DecisionJudge`
- `src/cloud_edge_robot_arm/auto_mode/judgment.py:128`  `CostDecisionJudge`
- `src/cloud_edge_robot_arm/auto_mode/judgment.py:120`  `DecisionJudge.choose`
- `src/cloud_edge_robot_arm/auto_mode/judgment.py:139`  `CostDecisionJudge.choose`
- `src/cloud_edge_robot_arm/auto_mode/runtime_composition.py:72`  `RuntimeCompositionSnapshot`
- `src/cloud_edge_robot_arm/auto_mode/runtime_composition.py:183`  `compose_decision_context`
- `src/cloud_edge_robot_arm/auto_mode/runtime_composition.py:244`  `RuntimeCompositionResult`
- `src/cloud_edge_robot_arm/auto_mode/runtime_composition.py:255`  `RuntimeCompositionAdapter`
- `src/cloud_edge_robot_arm/auto_mode/runtime_composition.py:303`  `RuntimeCompositionAdapter.evaluate`
- `src/cloud_edge_robot_arm/auto_mode/runtime_composition.py:457`  `RuntimeCompositionAdapter.validate_for_existing_submission`
- `src/cloud_edge_robot_arm/auto_mode/runtime_composition.py:312`  `RuntimeCompositionAdapter.evaluate.stop`
- `src/cloud_edge_robot_arm/auto_mode/runtime_composition.py:331`  `RuntimeCompositionAdapter.evaluate.fresh`
- `src/cloud_edge_robot_arm/auto_mode/runtime_events.py:28`  `DecisionAction`
- `src/cloud_edge_robot_arm/auto_mode/runtime_events.py:36`  `DecisionEventKind`
- `src/cloud_edge_robot_arm/auto_mode/runtime_events.py:47`  `DecisionEvent`
- `src/cloud_edge_robot_arm/contracts/models.py:580`  `replan_payload_hash`
- `src/cloud_edge_robot_arm/contracts/models.py:588`  `ReplanExecutionReceipt`
- `src/cloud_edge_robot_arm/contracts/models.py:609`  `ReplanApplyRecord`
- `src/cloud_edge_robot_arm/contracts/models.py:603`  `ReplanExecutionReceipt.aware_start`
- `src/cloud_edge_robot_arm/contracts/models.py:649`  `ReplanApplyRecord.content_hash`
- `src/cloud_edge_robot_arm/contracts/models.py:654`  `ReplanApplyRecord.identity_hash`
- `src/cloud_edge_robot_arm/contracts/models.py:674`  `ReplanApplyRecord.validate_ack`
- `src/cloud_edge_robot_arm/contracts/models.py:703`  `ReplanApplyRecord.verify_candidate_and_evidence`
- `src/cloud_edge_robot_arm/contracts/models.py:792`  `ReplanApplyRecord.validate_transition`
- `src/cloud_edge_robot_arm/simulation_workbench/models.py:268`  `PublicationStatusView`
- `src/cloud_edge_robot_arm/simulation_workbench/models.py:288`  `PublicationStatusView.confirmation_is_separate`

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `6be73178f6af22b2db4110a4e5a659c32ad10d69c8375dad586f7aadf7861e4d`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-f20-readback-default-20261201/plan.json`
- `986689a146d396b2fb70d64033d5bc25aa0e743f39137ede77d42e3258df2979`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-f20-runtime-mode-20261201/plan.json`
- `7a008922a3911e64cd38260063b6862bd33a20c1a2aa00470b313f6247721c22`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-01/audit.json`
- `ee8bd804fe91938426d2de03fd60a9e54aec31127490f55ffa3cc1ef9946cc0c`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-01/junit.xml`
- `3a937d3615e15da177003f270fec6fb78716e61ecefa4e0f05e2cadb4f91915a`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-01/pytest.txt`
- `486fa8dceae614ecd972a6e3915d0b8d7a92176ad5440654667482f1e131572f`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-02/audit.json`
- `59c89c9a9a0375a15c9bb4fc8a5e0872114d8179c95d25c1bbcf922858b68b27`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-02/junit.xml`
- `7a1804598c5b1026eb2aabce423e4091649339f6ae3b62d6cc982a4f92070a99`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-02/pytest.txt`
- `c4ce8e52e7eb106b524b523ee623acb21127b3189f061b98c7955a2d157977e9`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-03/audit.json`
- `067ad8fecc26e6d338cbcc308e5e9210d698f185addf16f798dadde856316cb7`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-03/junit.xml`
- `d06908ba81b0c778a83160625085352b0cc63e7078d6692e55c237d92b384157`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-03/pytest.txt`
- `ee8ca36d7250fc7be4c1248c12d61e4381421e5affd81b54494d5ba9271f9f8d`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-04/audit.json`
- `d52ba22ed86b2749aa7c051885a1753bebb2871abf766bb5cd3d8c34d34bed0f`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-04/junit.xml`
- `4b27b7c5107d8a470f25321043fc1db8569df1d8410c35ce6b5d81a3fa3ae66c`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-04/pytest.txt`
- `b173ad806e7f77119d7ffaafc3c906e8f8894989b18833d86a0b92d54d354deb`  `scripts/check_chinese_comments.py`
- `80f11894799187022734016061f805ebaa381957cee6dc3f9c5edf3953697e02`  `scripts/run_rgbd_smoke.py`
- `e65fe4b1e12664a489b9e3ed4385e2ed85b0107ed27ff2470d29f93a7d4d017c`  `src/cloud_edge_robot_arm/auto_mode/baseline_policies.py`
- `e3073299a5bd20185e4ef4ab4398496be102544dcf223feebaac792ec489e3a8`  `src/cloud_edge_robot_arm/auto_mode/joint_policy.py`
- `a5a8fb56f4cbf16689bbcf3378c810e6dcf756710457f5f7e385ac2efd4e0ceb`  `src/cloud_edge_robot_arm/auto_mode/judgment.py`
- `05ac89da5c71cf2cc9874976cf9fa4abdedf3609ca92baa5269746f8b5e6cfb6`  `src/cloud_edge_robot_arm/auto_mode/runtime_composition.py`
- `69cd72360fe05e663f34b5a75b83ef6a87e621635bef55d5aebb65319c179d24`  `src/cloud_edge_robot_arm/auto_mode/runtime_events.py`
- `75dedc466273ba1f02301de9880b3db533265e27c5de5c2576c7fa3859f36516`  `src/cloud_edge_robot_arm/contracts/models.py`
- `b0b9b9cf54062e8c852c25332c479e8baa6427fc5af213ef79e00ce4f18bacfc`  `src/cloud_edge_robot_arm/model_control/encrypted_secret_store.py`
- `db0acaf78236766cfd091bf20f3df0a5dd348909071b74c1360b468414a172e3`  `src/cloud_edge_robot_arm/model_control/secret_store.py`
- `7e8cfca9f4987a23d97926982ff701fd9b93211461e6d2625c791328493446cf`  `src/cloud_edge_robot_arm/research/admission.py`
- `3eed8c44c4bb0657741a3f9ab113f9f035b3d73d5aa8ed8ca4c5c24fca880105`  `src/cloud_edge_robot_arm/research/native_clock_publication_v2.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `10883ac533a86b727d6510619877c4b3a9e7ac7c0aa138c8d4eb1c48d4ece068`  `src/cloud_edge_robot_arm/research/protocol_generation.py`
- `0bf79e3ef94ee33fec9e3642b7c77f956efa6e1a1f015de17d567d0f585c983a`  `src/cloud_edge_robot_arm/research/risk_sources.py`
- `8c15b971b36438f888af01bed083ab950bd350e9a1e566d7d2513e84b28ceae2`  `src/cloud_edge_robot_arm/simulation_workbench/models.py`
- `bb15bea435b045fa931e3ae43ba92c8b843950d22fc1589325488e1b1a33a149`  `src/cloud_edge_robot_arm/vision/native_references.py`
- `7f466000541a057fffcaa05f11e2ab7ec7f18d04e91ecc05b9470d29d12b56dc`  `tests/test_chinese_comment_checker.py`
