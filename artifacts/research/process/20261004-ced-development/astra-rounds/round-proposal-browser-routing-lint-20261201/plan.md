# 浏览器测试启动脚本 ESLint 修复计划

**规划模型** `gpt-6.2-astra`。基线提交 `275c8d0e541ff24ee81b3f8e6762c7a7dae86126`，输入包含尚未提交的浏览器路由改动。

## 失败证据与根因

npm run lint 退出 1。新启动脚本第 11 行的 console.error 和第 41 行的 console.log 使用裸标识符，当前 ESLint 对 .mjs 应用 recommended/no-undef，未声明 Node console 全局。运行时 Node 提供 console，故前轮分组浏览器与 opt-in 均通过。相同作用域的 process 既有显式 node:process 导入。

原脚本字节送入 node_modules/.bin/eslint --stdin --stdin-filename scripts/run-e2e.mjs 得到同两处错误；仅在内存加入 node:console 的显式默认导入后，完全相同的检查退出 0。此定位复验未写入产品文件。

前轮分组运行实际通过 36+3+3 项，1 项按条件跳过。独立启用 MuJoCo 的该项通过。fixture/backend 共 20 项校验通过。

## 运行前置和实施步骤

Node v22.23.3、npm 10.9.9、ESLint 9.39.4、Playwright 1.61.0 和已安装的 Chromium 1228。沿前轮采用项目 .venv、软件 EGL、新隔离源码/数据库/产物根、可监听的回环端口和 cache/playwright。新启动脚本及其他路由改动是父轮尚待提交的工作区输入，基线提交本身不含这些改动。

- [ ] 先复核本轮所有 inputs_sha256 与前轮覆盖报告，将原始 lint-red.txt 按字节复制到本轮 evidence/lint-red.txt 并复算 SHA；保留前轮原始浏览器和 fixture 校验。独立记录工作区基线、变更路径及哈希。
- [ ] 仅修改 dashboard/scripts/run-e2e.mjs，在 node:child_process 导入行后添加 import console from "node:console";。验证文件 SHA256 等于 post_sha256，并对照原字节确认仅有一行导入差异。
- [ ] 在 dashboard 用同一 Node 运行 node --check scripts/run-e2e.mjs、node_modules/.bin/eslint scripts/run-e2e.mjs、npm run lint、npm run format:check、npm run typecheck、npm run test、npm run build 和 npm run api:check。记录命令、各退出码和原始日志；Vitest 基线 15 文件 54 项。运行仓库 .venv/bin/python -m pytest -q tests/test_phase10_2b_acceptance_contract.py 核验 CI 公共入口。
- [ ] 在新的隔离快照中核对修改后的启动脚本及其他路由输入哈希，三份 --list 应互斥覆盖 37+3+3。通过普通 npm run e2e 重跑全部 43，要求 42 passed、仅 E2E-06 skip；再按前轮命令单跑 PLAYWRIGHT_MUJOCO_RUNTIME=1 的 E2E-06，要求 1 passed 且原物理证据断言通过。新输出目录分别保留命令、完整 JUnit、日志、运行前后 20 个 fixture/backend 校验，避免覆写前轮原件。
- [ ] 将本轮原始失败、修复前后 SHA、各门禁及浏览器实跑计数、证据边界写入本轮步骤报告并更新总阶段总结。与已验收的父轮路由改动协同按明确文件列表提交和推送 research/20261004-continuation，核对本地、上游和实际远端 SHA。

预期启动脚本 SHA256 为 `9107181d93bb2b909b917cadc77920c55bfc4acf6658f03ef198896279b29f45`。

## 验收边界

本轮产品范围为启动脚本的一行导入。前轮路由分组、断言、ESLint 门槛与依赖版本按原计划保留。软件 CI 与 opt-in MuJoCo 仿真分别验收，正式开题研究指标需其独立证据。新根因、范围变化、计划失效或计划外失败时保存原件，由 gpt-6.2-astra 另行规划。

## 输入 SHA256

| 输入 | SHA256 |
|---|---|
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-browser-routing-20261201/plan.json` | `dd73f2165a7a8d613511ff3ac0ccbb7c4841aa4bdd1270546ff77110bc20871f` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-browser-routing-20261201/plan.md` | `c818f1f460fef4d4ee4f464a1a10e7719a81fee1622db97a07728c55e8f25679` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/lint-red.txt` | `a070466e558b02c272694f46df66a76e995bf6aeda28a6a54560d2b084fe5445` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/console.xml` | `67bbc20b1f7e33cdfb1582041631546636e1c2dee704845010dc9703ef2e4a39` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/research.xml` | `827482c98bd5faab3ba1c9260116dd731b8e82fa12e7397754b21f6847f9c7ab` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/rgbd.xml` | `9443a4200103679605b66a12fda6c0ca47c30efaa007ac7c6d15a3ff5a2d7aea` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/mujoco-optin.xml` | `94289ae0fced516b26200577d044e3da6a65b495e19c4522dbd5ceacba17971a` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/grouped-e2e.txt` | `2a7124eb3d5eeed77f2713e484ee3ce7c6bdaf534c14c212522c17135db6684a` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/mujoco-optin.txt` | `95bb79a1f8e527c199992a1ed250a6050c3bdba061357b5c1ddba7358f4e0f02` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/fixture-before.sha256` | `c427e32c669a112a9eb9e3c3595d6c72aee68b86bc80b5ffbad79e9a8216ae41` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/fixture-after.txt` | `b1481feb964de7d923412712d4803582cf8344da32c92461af64d47f5e4e49b9` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/status.tsv` | `73f27c2d967b736f40ea2cf3a4fbd25f20a448deed1dc14e87dd6b147974630f` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/source.commit` | `f0a64ce0c7f46bbbcdf9446b813036bad3be1d37a9726e07e3dc0a770d454852` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/playwright.config.ts.list.txt` | `b7743be1b8b43578d531e7a201e423d4d307bca397d02748ac7287f4ebc781d3` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/playwright.research.config.ts.list.txt` | `46f7f0b6bd32e3a4d22a6f4a699f17c5f53a6e88494689b8627ab6b215413f7d` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-routing-recheck/playwright.rgbd.config.ts.list.txt` | `3ae6c9503c366a041f0322d3984e938fc039567ecd478e2c00a1d4c401026af8` |
| `dashboard/scripts/run-e2e.mjs` | `9ee79c2adb8966590b2966c4e7d489b4036df5213a473c5cfe1ac54768e35690` |
| `dashboard/scripts/prepare-e2e-tests.mjs` | `52173f4cac659735b82c3762f03dff9b4747eeffe43e4eae3f9bafd6fc04fc55` |
| `dashboard/eslint.config.js` | `fb02fceb4189da1dfc022fb9455bc22e113cf2711f3b3a5a914f79f070da17e0` |
| `dashboard/package.json` | `1799a127618a362d1a96a3c0e2e7da27c83dfbc2731f4bd28151d9dd18191a36` |
| `dashboard/package-lock.json` | `b673ef30de1336f248d853b3c30ba122ccdc01a750ddd6aac0b45a036299f6bc` |
| `dashboard/playwright.config.ts` | `69c0cc728d91dc62c87ced311871ff3ae19d94e828667f8e9a34530267682931` |
| `dashboard/playwright.research.config.ts` | `e99597756bf50a034a19c9b4af4ffd24b5bbe2881e71662d6d25a6d990dddf64` |
| `dashboard/playwright.rgbd.config.ts` | `8d127fad7c8177e83ba459713bef6b76ac937258f37469e3820afe30cd3f6629` |
| `dashboard/tests/e2e/console.spec.ts` | `322d9154d5f2328de2e41beed9849c6e58c843ffb474f9ecf4f6129f631be992` |
| `dashboard/tests/e2e/research-evidence.spec.ts` | `1d26977bb0dacc269db9f0a5584315af2f9b5e7f460ba7598f196040e3641a5e` |
| `dashboard/tests/e2e/rgbd-datasets.spec.ts` | `0764c0d4c7fa39b2893b993c35bb66c71bdad76eff5fa86813a293c742ce3660` |
| `.github/workflows/ci.yml` | `21604e167326da8b0f40a9f5dee18b57a9f017b51609504fbc688d2f4b851eb7` |
| `tests/test_phase10_2b_acceptance_contract.py` | `e2cf7c692312e74623b64c2d3a404c67d5268a4583dc21c36532e4f2e971b13d` |
| `cache/node-v22.23.3-linux-x64/bin/node` | `fde6a4bf8d0562f7751d1a2d6cb9b417c4cfe107bbcb0aa3e9a24e125e348f48` |
