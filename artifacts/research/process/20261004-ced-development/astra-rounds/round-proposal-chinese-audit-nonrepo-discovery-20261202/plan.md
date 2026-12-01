# 中文审计非仓目录发现修复计划

gpt-6.2-astra · 2026-12-02

## 原始失败

首次夹具因 TS 注释格式错误，独立冻结。修正后 fixture-v2 正向、负向、显式文件、目录与 Git 失败分支进入最后一项；non-git-fallback.stdout 为零字节，stderr 包含 Git fatal 与 argparse 无法读取跟踪清单，CLI 退出 2。最后断言中止，不能宣称整个夹具通过。

## 现场

/tmp/.git 为权限 0555、stat 大小 40 字节、没有子项的目录；/.git 不存在。只读 git -C /tmp rev-parse --is-inside-work-tree 实测返回 128，fatal: not a git repository。128 本身无法区分仓库损坏和非仓。原实现 next(... (path/".git").exists()) 选中 /tmp，把 ls-files 失败当成真实工作树索引异常。

## 范围

仅修 scripts/check_chinese_comments.py 中无参默认审计的工作树根发现；可增加针对该边界的回归测试，保留现有测试、显式参数路径、资格筛选、中文检查语义和历史输出。

## 方案

逐级识别 .git：无入口或空目录视为无标记，继续向上；真实 Git 目录或有效 gitdir: 指针文件支持普通仓库、独立 git-dir 及 linked worktree。对存在仓库元数据的候选用 Git 自身核验真实工作树根（如 rev-parse --show-toplevel），以核实根运行 ls-files -z。非空但损坏、不完整、不可读或 gitfile 目标缺失的候选须给出发现错误，不静默回退；异常路径应捕获并按现有 CLI 返回 2。真实仓库中 Git 不可用仍返回 2。无有效标记且仅空占位的路径，使用原固定根并输出非仓提示。避免根据单一退出码、stderr 文本或 /tmp 特判。显式 argv 跳过全部根探测。

## 前置

复核全部冻结 SHA。以全新本地临时仓及独立输出保存驱动、原始 stdout/stderr、退出码和结果。回归使用可控的空 .git 占位父目录，无需写入真实 /tmp/.git；干净环境/独立临时 HOME 和无全局 Git 修改。沿用宿主安静窗口安排，不占用 E2E 资源。

## 验证

先在当前失败版本验证新增针对性回归能复现非仓空占位误判；修复后分别验证空占位回退、空占位内更近真实仓、普通仓及子目录、真实 linked worktree gitfile、真实仓缺 Git 与损坏 gitfile 都报错、显式路径在缺 Git 时仍完成。v2 正反与全部分支再以新的 v3 输出执行，保留 v1/v2。重新执行原 37 项模块与原定六个节点，报告新增测试和原节点计数、精确路径状态、退出码和 JUnit。独立 canonical 中文质量失败继续原样记录。

## 验收

只接受包含原六节点和原模块所有用例、工作树及非仓分支均有证据的开发验证。此轮不运行 Dashboard E2E 或更改 OpenAPI 文件；其它产品失败另立 Astra 轮。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `2e714d67fbd56867ef8bb23f477b64ffb8f5b866e03ff30ec70027c4130a79eb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-chinese-audit-tracked-coverage-20261202/plan.json`
- `4631c60e1ed4fcae667f74b610816ebe614d6e977566b1b89379c955f01890bc`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-chinese-coverage-fixture-20261202/plan.json`
- `6aac6818f7b540b3b7af67635fa470f0c7886c0b0bd4f3e4d0b8354409383efc`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-chinese-coverage-fixture-20261202/plan.md`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/canonical-chinese-scan.exit`
- `584f3578e7a6545a84e30ed5ccc4113ca5a1d707a8d79f393e972b2354a40abb`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/canonical-chinese-scan.txt`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/explicit-dir.stderr`
- `bb14962f6b92265245cc425b0b7b4581dccb0aa1061dab96a5b9265506393465`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/explicit-dir.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/explicit-file.stderr`
- `b9a53b21bc5aa7ab8bf17da2659d9efa177341cdc201512d73e2b0c29321225e`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/explicit-file.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/git-default.stderr`
- `7461aa46afc934c319f110f2153cb7d3dcf731bd2e0136de0a5d41b2e3d4d09d`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/git-default.stdout`
- `7e439a0d0fd47cd4501ba69d3af4c66259d9f3e58677724284fa2718ad4514a3`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/git-failure.stderr`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/git-failure.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/invalid-ts-comment.stderr`
- `ef4dc6f39156c40867001d30ab8e9346fc1416f44e7406c8f10f249614982709`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/invalid-ts-comment.stdout`
- `76c55584eed361ec85a5687a8801fe52e39b97af76cddd4c96716256f81eee85`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/non-git-fallback.stderr`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/fixture-v2/non-git-fallback.stdout`
- `3819b605ec3850d00c4d61fe6f8462b8cbf73a15fb4f06ccc0621cb9cb864345`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/junit.xml`
- `602baa619556954afcb27879d08f1c2d77943939710741042f02a8b6fd6d4c28`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/path-discovery-controls.txt`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/pytest.exit`
- `33f40534c063ff430ad1af8394b73ca6942e8f4f9327ee847a649a80f43c2079`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/pytest.txt`
- `96086702bc64853c40e11a7e4aa9b16c992ee42cda6d0101f645adf3873172c3`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/verify-path-discovery.py`
- `19c3595f7d58d740dc0b6948226c0416eeb5913fdc9bd5771cec03cc12c6bbba`  `scripts/check_chinese_comments.py`
- `7f466000541a057fffcaa05f11e2ab7ec7f18d04e91ecc05b9470d29d12b56dc`  `tests/test_chinese_comment_checker.py`
