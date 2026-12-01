# 中文审计默认 tracked 覆盖计划

gpt-6.2-astra · 2026-12-02

## 证据

原 docs-05 与当前同一 git ls-files 文本口径均遗漏 2330 项。可靠 NUL 清单另发现 1 个被 Git 文本引用转义掩盖的中文 Markdown：output/doc/20261002-opening-proposal/开题报告_零基础项目准备与图解说明.md，原规则判定其内容为 OK。NUL 清单 tracked eligible 3574，旧默认去重 1252，其中 untracked 9。2330 个路径的当前分类及中文结果逐项列于 JSON。

## 范围

仅更改 scripts/check_chinese_comments.py 的默认路径发现。保留旧默认根原有的 untracked 合格文件，新增所有合格 tracked 文件；只继承原测试的顶层 artifacts、dashboard/node_modules、dashboard/dist 排除及相同 _is_audited_file 规则。显式文件或目录仍严格按用户路径运行。Git 命令仅供无参默认及 DEFAULT_AUDIT_PATHS 直接迭代，显式调用不得触发 Git。

## 实现

将固定根单独保存。DEFAULT_AUDIT_PATHS 以可重复迭代的延迟路径集合向原测试和 CLI 提供同一默认入口，迭代时用 git ls-files -z（仓库根、文件系统解码）取 tracked 路径；只纳入符合规则、实际存在且尚未由旧根覆盖的文件，与旧根合并，去重并稳定排序。显式 argv 不作“恰等于默认参数”的推断。非 Git 副本保留旧固定根能力并注明 coverage 未核 Git；仓库内命令异常不得当作全覆盖。避免 import 时搜索 Git 或递归整个工作区。

## 产品边界

冻结的 2240 个第三方依赖文件位于 output/doc 内的 node_modules，原断言确实要求覆盖。无依据新增排除。若将来要将第一方语言质量门禁与全 tracked 盘点分开，须显式变更规范后另立项。本轮不改 2330 个文件、归档第三方代码、测试或历史日志。

## 内容审计

旧 canonical 日志逐文件 MISSING 384 个。只读使用原 _audit_file 读取 2330 路径，其中 2330 个 MISSING；不将历史旧根结果与当前静查合计当作最新 canonical 运行。真实语言质量失败须独立保留。

## 验证

F20 运行时仅作轻量静查。quiet 完成后在独立输出执行原 docs-05 精确节点与 default_paths_collect_dashboard_root_configs；用临时小仓验证新 tracked、旧根 untracked、显式参数、含空格/非 ASCII 文件、顶层排除及嵌套 node_modules 纳入。核对无重复、显式输入不扩大。独立运行原 canonical CLI，保存完整逐文件状态、退出码及报告。出现新根因另立 Astra 轮。

## 遗漏路径静态对账

|分类|有中文|缺少中文|
|---|---:|---:|
|Dashboard 活跃配置|0|2|
|native clock fixture / 来源清单|0|2|
|方案 QA 及实验输出 JSON|0|65|
|方案 QA 脚本、页面、配置等|0|21|
|方案归档中的第三方依赖副本|0|2240|

## 输入 SHA256

- `a737175729a641f530400326253d84d8f179087f45fc53c67c8ef3057fb42e62`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-05/audit.json`
- `05b7abf1d010b8c4dada2719dd646839650bb4b8c2e5cba7a4882c6ac95dffd7`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-05/pytest.txt`
- `a3fe31c9b96e2ab8cbabeefe4a9918e3a2eb10455eede1e153a677f321a10e9e`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/docs-05/junit.xml`
- `3770c538a2303ad7437f44a9e19bb3d966be8990383e57c51dada2bbbdaab42f`  `cache/research/proposal-all-tests-sol62-20261130/ci-independent/chinese-comments.txt`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `cache/research/proposal-all-tests-sol62-20261130/ci-independent/chinese-comments.exit`
- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `b173ad806e7f77119d7ffaafc3c906e8f8894989b18833d86a0b92d54d354deb`  `scripts/check_chinese_comments.py`
- `7f466000541a057fffcaa05f11e2ab7ec7f18d04e91ecc05b9470d29d12b56dc`  `tests/test_chinese_comment_checker.py`
- `faeae5b03fbed0ef23413e13b37af309fcb930ae973d4415386386226dba27d1`  `output/doc/20261002-opening-proposal/开题报告_零基础项目准备与图解说明.md`
- `e99597756bf50a034a19c9b4af4ffd24b5bbe2881e71662d6d25a6d990dddf64`  `dashboard/playwright.research.config.ts`
- `8d127fad7c8177e83ba459713bef6b76ac937258f37469e3820afe30cd3f6629`  `dashboard/playwright.rgbd.config.ts`
- `3dcfd9d0f81f42fbc14afd1cac01c16a74c1ad78c124fa9d7aebbf1c373820f0`  `tools/research/native-clock-v2/testdata/software-only-exchange.json`
- `853bb5e664b578f1af4c046369feb59a2c69d66e8cd9758624dfa9ea1042fbd5`  `tools/research/native-clock-v2/upstream-source.json`
