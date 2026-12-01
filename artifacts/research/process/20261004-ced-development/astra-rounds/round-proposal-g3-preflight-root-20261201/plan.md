# G3 阶段零 pytest 根目录修复计划

gpt-6.2-astra · 2026-12-01

## 问题与原始证据

preflight-01.txt 和 JUnit 记录了收集错误，执行测试 0 项。pytest 8.4.2 选择根工作区的 pyproject.toml，blind_gate 导入 RegisteredCollectionStepBindingV2 时命中根工作区 owner_registration.py。

## 根因假设

显式测试文件位于根工作区。pytest 据此选择配置并按 pythonpath = ["src", "."] 插入了根源码。固定旁支源码含所需类。独立 Python 进程的先前导入核对无法证明 pytest 进程内实际解析路径。

## 限定范围

只调整阶段零 pytest 启动参数、环境和诊断输出。原测试、断言、门、历史夹具、产品代码和前次失败证据全部保留。使用新的 preflight-02 日志与 JUnit 路径。

## 前置条件

复核下列 SHA256 以及父计划与 preflight.public.json 中固定的旁支输入；确认隔离树对应提交 4dadac8ccb51a09a3236ae146c1c128f137e0057。以项目 .venv/bin/python 执行，cwd 为隔离树。将 BIGSMALL_G3_FIXTURE 设置为清单所列原始 seal.json 的绝对父路径，依 seal 再核对 t01-nominal 的 pre 与 frame。

## 实施与验证

使用隔离树 pyproject.toml 的绝对路径传给 pytest -c，并用 --rootdir 指定隔离树。PYTHONPATH 显式设为隔离树 src、隔离树根和原测试工具目录的绝对路径。传入原测试文件绝对路径。在同次 pytest 进程的收集完成钩子读取 sys.modules 中实际加载的 owner_registration 和测试依赖的项目模块，输出 __file__ 及 SHA256 并与隔离清单比对。核对 pytest rootdir、configfile、收集的测试节点和 JUnit 执行数，确认历史原门测试实际通过。保存完整输出、退出码、JUnit 及步骤报告。

## 验收边界

阶段零要求收集成功、全部测试实际执行通过、无跳过或错误、实际项目导入源及夹具校验匹配。对计划外失败留存原始证据并转新 Astra 轮次。此轮不执行物理积分、动作、网络付费调用或研究采样，真实运行与正式验收均未覆盖。

## 输入 SHA256

- `c4c653deb95fafbbd7d213e2657c1a127519ad62e6e2b9d212da2156c6310aa3`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/blind_gate.py`
- `64ee720086cdf5f4e48321d4c0f02f84aa500d7e980a7510ce3d5f76b687dd89`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/capture_opportunity.py`
- `96b25c3981f5a7da37ea168420c8ca44188e42cc454e4fe114709154e2300045`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/cross_readback.py`
- `4d546a6ef5f84959b893cc8f77d9569fd962142537293634e6995206ad4cbb72`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/join_opportunities.py`
- `2d56bf8576812ad615d65773aaadd4d4f9c5516777599b6fa9812a4905cf46a2`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/physical_readback.py`
- `81ce606f58214fedad336a859a269830ec7248813e988e958466c095d48767e4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/plan.json`
- `87dd8a7b9400d0e5f959d52b5cfc933ec7799834a2d708848b473a3b9639af72`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/plan.md`
- `928b9d1751a6df14f3db508226ff1764ecb908ef7310b8c6e4961e16bef73fb4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/preflight.public.json`
- `5ad2c8b55d7e3680c99503102a77f9d40c7886e61dd60adf73c0e8647de4570b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/sealed_bytes.py`
- `2e991f70e130afe5dfb192e3eed1ef9da06948a59b2978834e74467e4bc17051`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/step-report-preflight.md`
- `d65cae35d8e542a0a16a4705d5481d2a69d12d75720cc89daf3b5d24218fbb27`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/test_opportunity_boundary.py`
- `a73acb7542ae5e72e8f2505905029ee89c8b505c9303b3558515aee2982de4c1`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/preflight-01.txt`
- `116ab8c1cf8aedef5cc5d07a4e7ce488ff62dbd4728c8a5e2b2ba16515dec0cd`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/preflight-01.xml`
- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `42fdefae6dff25d26e3ded9ab39c7910ee8116f4aed2e9d8f60eee23809e0933`  `pyproject.toml`
- `034a85388f25f1aedfb856f1783e6d3c6a3413f00d4a1825b907fe3749399565`  `/tmp/bigsmall-g3-source-IDgFt5/pyproject.toml`
- `bc3b8eab7d3059a40edc81453b15d37777f4d6c4f12ac59344c316636041ff80`  `src/cloud_edge_robot_arm/vision/owner_registration.py`
- `c0a1816b15de6f2be01b5f342bfbae3ec256cb3ce456ee8de6b312260946f8f7`  `/tmp/bigsmall-g3-source-IDgFt5/src/cloud_edge_robot_arm/vision/owner_registration.py`
- `77398cfad634ad07d0d3eea88526ad33dcefd466186dd4738b092dfca4590f3e`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/gate-binding/blind/seal.json`
- `4c561699cc36b8e08fdee326d6f4bc67936005441f6d06fbedc1c00af875241d`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/gate-binding/blind/t01-nominal/pre.json`
- `8e41cdbd82b500aaa4f2ad0d47edc1022671c1be009b9617e5c69838370af138`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/gate-binding/blind/t01-nominal/frame.json`
