# 中文覆盖临时验收夹具计划

gpt-6.2-astra · 2026-12-02

## 失败

原临时驱动通过 stdin 执行，日志记录第 17 行 subprocess.run(check=True) 在无参 CLI 返回 1 时抛出 CalledProcessError。该日志未保留逐文件 stdout，不能据此独立断言仅有一个 MISSING。根模块另有 37 passed 的 JUnit；OpenAPI 首次规范生成单独成功，均保留原记录。

## 根因

按驱动编写者提供的夹具内容，dashboard/playwright.config.ts 收到了 Python 三双引号模块字符串。原脚本在 .ts 上只提取开头的 // 或 /* */ 注释。该输入会合理产生 MISSING，check=True 使驱动在核对文件清单前中止。当前产品无参调用延迟 Git ls-files -z 并合并固定根，显式路径独立收集。

## 范围

仅修改独立验收驱动和新临时仓中的合成文件。源码、中文判定规则、原 pytest 期望、历史日志和现有数据库不在修改范围。

## 实施

先复核本计划散列，在全新私有输出和临时 Git 仓中一次性保存驱动源码及 SHA。正向 TS 写合法首行 // 此配置限定浏览器验收的本地服务地址。Python 使用合法首项中文 docstring。用 check=False 捕获每次命令、stdout、stderr、退出码，再分别检查发现路径、OK/MISSING 状态、退出码。将错误写法另设隔离负对照，确认该 TS 路径仍被发现且 MISSING、退出 1。

## 验证

正向小仓核实固定根内 untracked、新 tracked、Unicode/空格、同路径去重、规定的三个目录排除及非 dashboard 的嵌套 node_modules 纳入；其他不在固定根的 untracked 不应出现。显式文件及目录仅输出指定范围，非 Git 默认回退固定根并注明提示，仓库内 Git 查询失败记录独立错误。各组预期路径集合、逐项状态、退出码逐一匹配；保留未预期结果并另立计划。

## 边界

沿用当前 quiet 调度限制，只执行本地临时小仓验收，无硬件、模型或服务操作。正向与负向均得到预期结果才确认夹具控制通过；不据此改变原 37 项测试结果或宣称全仓中文审计通过。

## 输入 SHA256

- `602baa619556954afcb27879d08f1c2d77943939710741042f02a8b6fd6d4c28`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/path-discovery-controls.txt`
- `33f40534c063ff430ad1af8394b73ca6942e8f4f9327ee847a649a80f43c2079`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/pytest.txt`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/pytest.exit`
- `3819b605ec3850d00c4d61fe6f8462b8cbf73a15fb4f06ccc0621cb9cb864345`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/junit.xml`
- `1004e67c861dee91cbb4098d9a0b852c7bf9ce6d9e5cc4ebc0cd42ab24964c3c`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/api-generate.txt`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/public-docs-root-delivery-01/api-generate.exit`
- `015a243b4a83fa67219fd458c910ae8ecd34d128352d1ab20dbde7e4769395b2`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-chinese-audit-tracked-coverage-20261202/plan.md`
- `2e714d67fbd56867ef8bb23f477b64ffb8f5b866e03ff30ec70027c4130a79eb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-chinese-audit-tracked-coverage-20261202/plan.json`
- `19c3595f7d58d740dc0b6948226c0416eeb5913fdc9bd5771cec03cc12c6bbba`  `scripts/check_chinese_comments.py`
- `7f466000541a057fffcaa05f11e2ab7ec7f18d04e91ecc05b9470d29d12b56dc`  `tests/test_chinese_comment_checker.py`
- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
