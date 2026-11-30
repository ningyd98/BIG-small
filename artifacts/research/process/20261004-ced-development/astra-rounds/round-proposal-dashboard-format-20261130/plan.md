# Dashboard CI 格式检查修复计划

**规划模型** `gpt-6.2-astra`，2026-11-30。研发分支 `research/20261004-continuation`，输入提交 `3f1decfa59374bce276de94528479b3667d0a836`。

## 失败证据与根因

Dashboard CI 的 npm run format:check 退出 1，报告 11 个源文件和测试文件；11 月 1 日原件列出完全相同的路径。 当前 11 个目标的字节均与锁定的 Prettier 3.8.4 渲染结果不同。使用 Node 22.23.3 重跑同一 CI 命令得到相同失败。类型检查、lint 和构建退出 0，Vitest 15 文件、54 项通过。

## 实施边界与前置条件

产品修改仅为 product_paths 对应的标准 Prettier 输出；文档为本轮原件、计划、验证记录、步骤报告及总轮阶段总结。 项目根可读，研发分支可按明确路径提交与推送。 使用本地 cache/node-v22.23.3-linux-x64/bin，node v22.23.3、npm 10.9.9。dashboard/node_modules 已安装，prettier 3.8.4 与 package-lock 一致。 执行目录 dashboard；无云请求、凭据、真实设备或浏览器依赖。

## 执行顺序

- [ ] 在研发根树复核 plan.json 的 inputs_sha256 和工作区目标路径。记录代码版本、Node/npm/Prettier 版本，原失败记录以二进制复制到本轮 original-format-check.txt，逐字节比较和复算 SHA256。其他并行任务的差异单独保留。
- [ ] 从仓库根将 cache/node-v22.23.3-linux-x64/bin 前置到 PATH，再进入 dashboard。执行 npm run format:check，预期退出 1 并报告清单所列 11 路径。按明确的 11 个相对路径一次运行 node_modules/.bin/prettier --write，逐个复核文件 SHA256 等于 expected_formatted_sha256。该表来自同一 Prettier 对各原始文件的只读标准输出。
- [ ] 从 dashboard 依次运行 npm run format:check、npm run typecheck、npm run lint、npm run test、npm run build。将各命令、退出码、实际测试数量及输出保存在独立日志；预期各项退出 0、Vitest 15 个文件共 54 个测试通过。若其他任务并发修改输入，先重新核对归属和计划适用性。
- [ ] 从仓库根用 git diff --check -- dashboard 和按路径 diff 复核差异。将修复前后校验、原件哈希和验证结果写入本轮 step-report.md，在总轮阶段总结登记本门禁的结果。Playwright 实跑及其他 CI 门禁由全测总轮单独记账。
- [ ] 仅暂存 11 个产品路径和本轮计划、经复核可公开的失败原件及步骤/验证材料，提交并推送 research/20261004-continuation。核对 git rev-parse HEAD、git rev-parse @{u}、git ls-remote origin refs/heads/research/20261004-continuation 的 SHA，保留交付回执。

## 验收边界

本轮只验收开发门禁。精确输出哈希、全范围格式门禁、列出的静态/构建/单测及交付 SHA 对账均满足，方可记录本轮完成。真实运行与 G0–G4 正式研究结论独立记账。 新根因、范围扩大、输入变化导致计划失效或计划外失败时，保存独立日志，交由 gpt-6.2-astra 拟下一轮再动相关文件。其他独立测试继续。

## 输入文件 SHA256

| 文件 | 修复前 SHA256 |
|---|---|
| `AGENTS.md` | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/plan.json` | `2dc783f7934c2a67a47aaeb471d0a0301178a7bb9d9927883dc291295c3f3d11` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round373-full-workflow-rerun-20261101/implementation/dashboard_prettier/stderr.log` | `77ec17b622498bc2ccc6a483c4a321d55f36e46734087d3c18bb72ace113d3d4` |
| `cache/research/proposal-all-tests-sol62-20261130/dashboard-format-check.txt` | `875247a286a552a5fd8d5895dd5852869602201278a6b4f814c34dd7c1c39c8d` |
| `cache/research/proposal-all-tests-sol62-20261130/dashboard-check-status.tsv` | `0dde0b3c4aa291bd8b0c8ad5346873b41585b9f77131133c24747254000a4e87` |
| `cache/research/proposal-all-tests-sol62-20261130/dashboard-unit.txt` | `a4340452f2cd45029b6bd3566b776878e11907b9fbc1e7a63e8744fc9e49a12b` |
| `cache/research/proposal-all-tests-sol62-20261130/dashboard-unit.xml` | `6f859ee6b423a5918b44c5fa96e3f11506129e741408b15d7e91d6c0aa93b615` |
| `cache/research/proposal-all-tests-sol62-20261130/dashboard-lint.txt` | `5e5a606562d20e0fe99f2d891a55044a29725aedd3af9328c511a28e3e19a82c` |
| `cache/research/proposal-all-tests-sol62-20261130/dashboard-typecheck.txt` | `717c7856d02570820ef47d0d610e155f16d4c1a55ec486a66abdee19c29f252d` |
| `cache/research/proposal-all-tests-sol62-20261130/dashboard-build.txt` | `4cdb0204633a3169fdfb1830bb6e83453649b2c74659003bbfd8d490b404bb16` |
| `.github/workflows/ci.yml` | `21604e167326da8b0f40a9f5dee18b57a9f017b51609504fbc688d2f4b851eb7` |
| `dashboard/.npmrc` | `e5cfc58349c8bd6387fd80d6c43ab1955cd15949fa79158534edd79923e22275` |
| `dashboard/package.json` | `1c68084539ee59484c222b49e92d9f44e00d8766d16f9eb2d312fda263e4edb8` |
| `dashboard/package-lock.json` | `b673ef30de1336f248d853b3c30ba122ccdc01a750ddd6aac0b45a036299f6bc` |
| `dashboard/eslint.config.js` | `fb02fceb4189da1dfc022fb9455bc22e113cf2711f3b3a5a914f79f070da17e0` |
| `dashboard/tsconfig.json` | `770b4140bbb581e2dfd9ea9946ffc9c75a1d86ba7d2db5f77c83e37cbdf9d808` |
| `dashboard/tsconfig.app.json` | `1e03a26326a5554fea77fd7df34756156494d753a28bac2acab213169ce5a4b8` |
| `dashboard/tsconfig.node.json` | `7818bf7429b3ccfa98a2556bb7bc7bedf3fc0a17a89e38bd4393456f113feef8` |
| `dashboard/vite.config.ts` | `3e33c88bf89acc72e094fc81228acd8b514b10185af6ed4c5eccf9d0dc231fbd` |
| `dashboard/playwright.rgbd.config.ts` | `9e4262e696100bedcabc7d5608de6e0a0d7fc08406fb62ce6e676d23c2216d71` |
| `dashboard/node_modules/prettier/package.json` | `2c7d58429b725977becee0620b040da1692085adea3ebfb14adfc24d76c279cf` |
| `dashboard/node_modules/prettier/bin/prettier.cjs` | `ac5523cd57e7e9d8eac71caef7e022a8a8489bcdc19ca8a778b7e728ec103b93` |
| `cache/node-v22.23.3-linux-x64/bin/node` | `fde6a4bf8d0562f7751d1a2d6cb9b417c4cfe107bbcb0aa3e9a24e125e348f48` |
| `dashboard/src/app/router.tsx` | `7530327a5749e967e167eb2ffdefbebb2901b3278a11766977834e9c5c2be6c4` |
| `dashboard/src/simulation/api/rgbdDatasetApi.ts` | `37838c8b61ae3b5b8cd226cf23039c799678595c4f6a905ff79fb62a074e99a8` |
| `dashboard/src/simulation/builders/ExperimentConfigBuilder.ts` | `6e46da5857230227e19553308a4d461953baac9d1a54fab96a1320cae8af4325` |
| `dashboard/src/simulation/builders/rgbdDraft.test.ts` | `d5a37bba5713bf078b3bf9f194f08b716e943c9d96cf02ab6b07760911a06c9f` |
| `dashboard/src/simulation/components/VisualRunEvidence.test.tsx` | `38de73375f1a606ea93bdcb72a5bd018c1cf2511b85993e555007dff42153978` |
| `dashboard/src/simulation/components/VisualRunEvidence.tsx` | `759d5d29118c0a33d15de4fe8ab090b320d80c9ce110e4439088b422a7e6eb08` |
| `dashboard/src/simulation/pages/LiveRunPage.tsx` | `dba9f9a0cffecc329bb200385a5c1e48e75997bef567e3e69e59f29cdf69fcc8` |
| `dashboard/src/simulation/pages/RGBDDatasetPage.test.tsx` | `9cd72a45f19199ae8d9c940aec4e8fcbf5efe3fa5a9ad336da509fe150f368ee` |
| `dashboard/src/simulation/pages/RGBDDatasetPage.tsx` | `e2e22d63cbfde64e3e4d28d8a00bf3cb2eceb3126fdb16e6ab9d3060d2a66769` |
| `dashboard/src/simulation/pages/SimulationWorkbenchPage.tsx` | `66fb687e77dab711329791c6f08157ba6c047c0f2120743e71d47a05df05d313` |
| `dashboard/tests/e2e/rgbd-datasets.spec.ts` | `d03cc564f3dcce56f3b69efdeebd3cbb6be4a7e32ecf3cb7444d67e6c1279ccd` |

各产品路径的预计格式化后 SHA256 见同目录 `plan.json` 的 `expected_formatted_sha256`。
