# Dashboard 公共描述的生成契约补充计划

gpt-6.2-astra · 2026-12-02

## 证据

前轮 47 个目标中，和当前 components.schemas 相交的类名只有 PublicationStatusView。其 docstring 原文为 “Strict detached publication audit, separate from recorded SQL outcomes.”，已经进入 OpenAPI 描述和 TypeScript 的对应 JSDoc。生成快照中存在 ReplanRequest、ReplanResponse；目标 ReplanExecutionReceipt、ReplanApplyRecord 无组件、类型声明或 API 路由直接引用。应在本轮新导出后再次确认。

## 边界

本补充仅允许在原计划九文件 47 个节点 docstring 改动之外，用规范生成器更新 dashboard/src/api/generated/openapi.json 和 schema.d.ts。预期唯一 JSON 变化是 /components/schemas/PublicationStatusView/description，唯一 TypeScript 变化为同名类型已有 JSDoc 中的描述。保留原英文语义并加入准确中文。禁止手写生成文件、改路由/模型字段/测试/生成器或回填前次修复提交。

## 前置

前轮冻结失败和当前九源、生成器、锁文件、两生成文件与前轮 SHA 均已核实。两生成文件与 275c8d0e541ff24ee81b3f8e6762c7a7dae86126 原字节一致。现阶段只读 AST/JSON 可并行。F20 quiet 进程终结且其他竞争验证退出后再修改源码或启动导出、构建及本地浏览器。使用仓库 .venv Python，锁定的 dashboard 本地 Node/npm、依赖、已安装 Playwright；沿用本地 mock 和禁付费/禁真实动作环境。

## 生成

先保存原 JSON/TS 和九源字节至独立私有输出。前轮 docstring 修改及 AST 检查完成后，在 dashboard 目录使 python 指向仓库 .venv，运行 npm run api:generate。命令按原顺序导出真实 FastAPI app.openapi()（MockPlannerAdapter），使用 openapi-typescript 7.13.0 生成 TS，再用 prettier 3.8.4 规范化。逐项记录解释器、工具版本、退出码、命令和两个输出 SHA。

## 独立结构校验

对冻结 JSON 和生成 JSON 做递归结构比较，要求精确差集只含指定 description，值为预期文本；将此字段恢复为旧值后两个完整对象深度相等，涵盖所有 paths、操作、状态码、类型、必填/可空、约束、枚举、默认、引用及全量组件。对 TS 使用类型脚本扫描器保留全部非注释 token 与文本，并核对完整 diff 只改变 PublicationStatusView 关联的单一 JSDoc 描述；不得忽略其他注释。重复规范生成要求两文件字节 SHA 相同。在已有预期 diff 的工作树中 npm run api:check 自带 git diff 会报告变动；在含已验证目标快照的开发提交上再运行该门禁。

## 验收

保留原四 pytest 精确节点与 47 项 AST 验收。按顺序执行 dashboard 的 npm run typecheck、npm run build、npm run e2e 并记录 console/research/rgbd 三套退出状态、测试详情和独立输出目录。缺少本地运行前提或出现额外结构改变时保留失败并另立 Astra 轮。只认可软件 API/类型与本地 E2E 验证，不改变历史研究记录和哈希。

## 原生成及验证命令

- `api:export`  `python ../scripts/export_dashboard_openapi.py`
- `api:generate`  `npm run api:export && openapi-typescript src/api/generated/openapi.json -o src/api/generated/schema.d.ts && prettier --write src/api/generated/openapi.json src/api/generated/schema.d.ts`
- `api:check`  `npm run api:generate && git diff --exit-code src/api/generated/openapi.json src/api/generated/schema.d.ts`
- `typecheck`  `tsc -b`
- `build`  `vite build`
- `e2e`  `node scripts/prepare-e2e-tests.mjs && node scripts/run-e2e.mjs`

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `6be73178f6af22b2db4110a4e5a659c32ad10d69c8375dad586f7aadf7861e4d`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-f20-readback-default-20261201/plan.json`
- `986689a146d396b2fb70d64033d5bc25aa0e743f39137ede77d42e3258df2979`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-f20-runtime-mode-20261201/plan.json`
- `93114311658e72ae743b9ab356e01dd51112b25c333808f9484460855e7c3cc8`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-public-api-docstrings-20261202/plan.json`
- `4491ab123ed3dab056718fde1e35e5143d3755d4178e410456fe2eee3cb98037`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-public-api-docstrings-20261202/plan.md`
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
- `b673ef30de1336f248d853b3c30ba122ccdc01a750ddd6aac0b45a036299f6bc`  `dashboard/package-lock.json`
- `1799a127618a362d1a96a3c0e2e7da27c83dfbc2731f4bd28151d9dd18191a36`  `dashboard/package.json`
- `52173f4cac659735b82c3762f03dff9b4747eeffe43e4eae3f9bafd6fc04fc55`  `dashboard/scripts/prepare-e2e-tests.mjs`
- `9107181d93bb2b909b917cadc77920c55bfc4acf6658f03ef198896279b29f45`  `dashboard/scripts/run-e2e.mjs`
- `a261d3814c9b84366dc1786a2747df5228e8d9dccbf4c9078931a142c15bacfa`  `dashboard/src/api/generated/openapi.json`
- `5c4740fafbd12309d7033aeda5ebf5a9cc4704c501a9f82dc0aa224f8ecff021`  `dashboard/src/api/generated/schema.d.ts`
- `b173ad806e7f77119d7ffaafc3c906e8f8894989b18833d86a0b92d54d354deb`  `scripts/check_chinese_comments.py`
- `454ecf82886f93a96916ce57ecfa6b08e36ddd87975d3b90b8996d5758fbc346`  `scripts/export_dashboard_openapi.py`
- `80f11894799187022734016061f805ebaa381957cee6dc3f9c5edf3953697e02`  `scripts/run_rgbd_smoke.py`
- `e65fe4b1e12664a489b9e3ed4385e2ed85b0107ed27ff2470d29f93a7d4d017c`  `src/cloud_edge_robot_arm/auto_mode/baseline_policies.py`
- `e3073299a5bd20185e4ef4ab4398496be102544dcf223feebaac792ec489e3a8`  `src/cloud_edge_robot_arm/auto_mode/joint_policy.py`
- `a5a8fb56f4cbf16689bbcf3378c810e6dcf756710457f5f7e385ac2efd4e0ceb`  `src/cloud_edge_robot_arm/auto_mode/judgment.py`
- `05ac89da5c71cf2cc9874976cf9fa4abdedf3609ca92baa5269746f8b5e6cfb6`  `src/cloud_edge_robot_arm/auto_mode/runtime_composition.py`
- `69cd72360fe05e663f34b5a75b83ef6a87e621635bef55d5aebb65319c179d24`  `src/cloud_edge_robot_arm/auto_mode/runtime_events.py`
- `5aeeec6a20d8ea1cabe3f2891bd3c8c0402524e526e367a4fbcca036f23332b5`  `src/cloud_edge_robot_arm/cloud/api/__init__.py`
- `4b11a990ec82aa9fbc4c820adb65fde1e565cb2158011a34e670015d9e5d04c4`  `src/cloud_edge_robot_arm/cloud/api/app.py`
- `0c9d7c5fbaaa845854babaf94ec4feb47ab3ecd5adde6c42016907e03bf6da00`  `src/cloud_edge_robot_arm/cloud/api/console_app.py`
- `56a03a1fc145c0d62a602fa9e89f7f24e02b782503950dd8d229a65604b48a09`  `src/cloud_edge_robot_arm/cloud/api/dashboard.py`
- `397ea822b2af99eb2a04e0537bff3e9d3bb7b8a63851ac3f4b14eb2594af2bc1`  `src/cloud_edge_robot_arm/cloud/api/dev_dashboard_app.py`
- `72fb6de3cb99712ea5859e373763809a54761e74c6e69d4d89615b24ee77fa73`  `src/cloud_edge_robot_arm/cloud/api/model_control.py`
- `355590bf4468ce226c352354ec1876fd8aef3a84137287a2e33dfb920b00429d`  `src/cloud_edge_robot_arm/cloud/api/research_results.py`
- `a9ade952ddecff0e9e507a0e6ed6f918e172f49235b3e71acb5a344548a72a89`  `src/cloud_edge_robot_arm/cloud/api/rgbd_datasets.py`
- `90de99376ee140edbeb5f7fcfa8be23f2844fd37cc6d954f52db9ac73d0c5418`  `src/cloud_edge_robot_arm/cloud/api/schemas.py`
- `ad975dfaa5dca7a4f3feffe84443885b78daccbce1f30762458c654b93522ab0`  `src/cloud_edge_robot_arm/cloud/api/simulation_workbench.py`
- `1c05a76c54d9d9bd1fdd5fa2fa5003be69f75ad3322862597fa55a309b93131a`  `src/cloud_edge_robot_arm/cloud/api/vision.py`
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
