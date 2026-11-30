# Dashboard 浏览器测试分组修复计划

**规划模型** `gpt-6.2-astra`。失败样本来自 `64596ae75cdbd1dcd851ff246853caa2f7053cf9`。

## 原始失败与根因

默认入口 npm run e2e 仅运行 playwright.config.ts；testDir 收入全部三份 spec。默认 8000/5173 服务未注册专用研究 fixture 的 missing-source 与 software-smoke-600，两项断言分别找不到缺失分母与 600/4200 记录。unregistered 的 404 在两环境均可通过。8123/5199 专用服务显式注册上述两项，三项研究测试全部通过。RGB-D 三项在默认及专用配置均通过；专用配置额外将视觉模型定向至不可用回环服务，正是其测试契约。

原默认 JUnit 共 43 项，40 通过、2 失败、1 跳过。专用研究与 RGB-D 配置各 3/3 通过，重复记录分别归属于相同 spec。唯一测试分母 43，分组为控制台 37、研究 3、RGB-D 3。唯一跳过是 E2E-06，目前仅在 PLAYWRIGHT_MUJOCO_RUNTIME=1 时执行。普通 CI 保留该可选号。

## 测试环境与实现边界

根目录的 .venv（含 FastAPI、MuJoCo）、cache/node-v22.23.3-linux-x64/bin、现有 dashboard/node_modules、PLAYWRIGHT_BROWSERS_PATH 指向 cache/playwright（Chromium 1228）。需要本地回环监听和启动浏览器的权限，互斥使用 8000、5173、8123、5199。按现有隔离方式使用临时源码目录、独立 artifact 根、数据库和 XDG 写目录，软件 EGL、LIBGL_ALWAYS_SOFTWARE=1。保留 CI 通常跳过可选仿真的条件。本地无浏览器权限时按工具要求申请真实运行权限并记录实际结果。

允许修改下列测试入口与输出路径。

- `dashboard/package.json`
- `dashboard/playwright.config.ts`
- `dashboard/playwright.research.config.ts`
- `dashboard/playwright.rgbd.config.ts`
- `dashboard/tests/e2e/research-evidence.spec.ts`
- `dashboard/scripts/run-e2e.mjs (new only if needed for aggregate entry/forwarding)`

## 实施及验证顺序

- [ ] 先刷新 plan.json 的 SHA、Git 来源和各 JUnit 的具名测试清单。将默认失败和两个专用通过的原始 JUnit、文本日志和 source.commit、status.tsv 字节复制到本轮 evidence/ 并核对 SHA。核对 19 个已纳入 Git 的研究 fixture 文件、专用后端及现有测试断言。开发协议的敏感运行目录与截图无需上传。
- [ ] 默认配置用两个精确 basename glob 的 testIgnore 排除 research-evidence.spec.ts 和 rgbd-datasets.spec.ts，未来其他常规 spec 仍自动收集。RGB-D 扩展 base 时明确覆盖 testIgnore: [] 并保留原 testMatch、不可用视觉模型回环、超时、workers 与服务器。独立 research 继续原 testMatch 与专用后端。
- [ ] 各组 Playwright 输出分别置于 dashboard/test-results/console、research、rgbd，防止后一组清理前一组。研究配置继续从冻结位置读取 backend.py 与 fixture。研究 spec 内仅把两张截图、导出和 observed-summary 的写入位置迁至 testInfo.outputPath(...) 或同组独立输出；保留所有断言、数据和导出相等性检查。现有历史证据目录在实跑前后作只读 SHA 对照。原来默认服务器的独立数据库与运行目录沿用。
- [ ] 让无参数 npm run e2e 成为串行执行上述三个配置的公共入口，沿用 prepare-e2e-tests.mjs，三组必须各自真正执行、报告退出码且任一失败令总入口失败。三个前后端不能并发占用 8000/5173。提供直接按配置调用 Playwright 的窄入口。若使用 Node 汇总脚本，转发原公共入口的显式配置/文件/grep 调用，避免悄然将定向运行变为全量或让无匹配的其他组掩盖真实失败。现有 CI、scripts/linux/test.sh 与 phase 校验器继续使用 npm run e2e；现有 workflow 已上传 dashboard/test-results，无需另改 workflow。按组指定 JUnit 路径，防止单个环境变量导致 XML 被后续覆盖。
- [ ] 以三份配置分别执行 playwright test --list，按 spec+测试名对照原始 JUnit 的 43 个唯一标识，各组互斥且合集完整，默认 37、研究 3、RGB-D 3。运行 .venv/bin/python -m pytest -q tests/test_phase10_2b_acceptance_contract.py，并运行 dashboard 的 typecheck、format:check、lint 验证修改的测试/脚本。
- [ ] 在新隔离源码快照使用公共 npm run e2e，普通模式不设 PLAYWRIGHT_MUJOCO_RUNTIME。分组检查 JUnit，预期 36/37 通过且只跳 E2E-06、研究 3/3、RGB-D 3/3，合计 42 PASS / 1 SKIP / 0 FAIL。检查输出不覆盖，历史冻结原件哈希一致。可使用独立路径的逐组 JUnit 和总入口状态对应核验。
- [ ] 同一研发输入在独立空目录执行 PLAYWRIGHT_MUJOCO_RUNTIME=1 node_modules/.bin/playwright test --config playwright.config.ts --grep E2E-06 --workers=1，单独保存 JUnit、日志及可审计的 MuJoCo result。必须 1 passed、无跳过，且原断言核实 runtime_executed=true、mock_fallback_used=false、physics_steps>0、hardware_motion_observed=false。实际阻塞或失败记录原件与条件，交下一轮处理；本次允许真实仿真，不涉及机器人、云模型或收费请求。
- [ ] 步骤报告分别记录原 43 项、按配置的覆盖清单、普通 CI 与可选实跑、退出码、未运行项及实际环境，纳入总轮阶段总结；仅暂存明确路径，推送 research/20261004-continuation 并核对本地、上游、实际远端 SHA。

## 验收边界

本轮验收测试路由和开发运行，保持三个测试组与现有断言。OpenAPI 派生漂移由独立轮处理。正式研究指标、真实机器人及云端模型不在本轮。输入变化导致计划失效、新根因、范围扩大或计划外失败时保存原件，先由 gpt-6.2-astra 规划下一轮；其他独立工作可以继续。

## 输入 SHA256

| 输入 | SHA256 |
|---|---|
| `dashboard/package.json` | `1c68084539ee59484c222b49e92d9f44e00d8766d16f9eb2d312fda263e4edb8` |
| `dashboard/package-lock.json` | `b673ef30de1336f248d853b3c30ba122ccdc01a750ddd6aac0b45a036299f6bc` |
| `dashboard/playwright.config.ts` | `c0b2e24695d8d1233a09c188c1dc2ded41c1d463d01c052c26dbd97b5a42f995` |
| `dashboard/playwright.research.config.ts` | `8fc9bd966856f9e1c5e52ad4d3570bb16bd0e9ab4dabd523a4d1b18c6ac34a46` |
| `dashboard/playwright.rgbd.config.ts` | `9e4262e696100bedcabc7d5608de6e0a0d7fc08406fb62ce6e676d23c2216d71` |
| `dashboard/tests/e2e/console.spec.ts` | `322d9154d5f2328de2e41beed9849c6e58c843ffb474f9ecf4f6129f631be992` |
| `dashboard/tests/e2e/rgbd-datasets.spec.ts` | `0764c0d4c7fa39b2893b993c35bb66c71bdad76eff5fa86813a293c742ce3660` |
| `dashboard/tests/e2e/research-evidence.spec.ts` | `4c10c20ceff3f478e47a06174943e077c05b944a0d7a62a905ec42962c5b08b8` |
| `dashboard/scripts/prepare-e2e-tests.mjs` | `52173f4cac659735b82c3762f03dff9b4747eeffe43e4eae3f9bafd6fc04fc55` |
| `dashboard/vite.config.ts` | `3e33c88bf89acc72e094fc81228acd8b514b10185af6ed4c5eccf9d0dc231fbd` |
| `.github/workflows/ci.yml` | `21604e167326da8b0f40a9f5dee18b57a9f017b51609504fbc688d2f4b851eb7` |
| `scripts/linux/test.sh` | `fec6d5c3af5edd120f901f9888190a4c133b027fac5a66ca0a8ee09f629470ee` |
| `scripts/linux/env.sh` | `871f6a43cd038bcce77f3a70d48442b0313adc7ac66ad54c5044310092c5f221` |
| `scripts/verify_phase10_2b.py` | `a77a18015284d5fa7909f1cdb8219cf9a69f09658a0c6792f0bfa8400b10c33f` |
| `scripts/verify_phase11_simulation_workbench.py` | `f44053674ca61bc5086291059add5c11ea3c297be5f85ce6e2ad2a9d6a5a7827` |
| `scripts/verify_phase11_1_simulation_runtime.py` | `ac23ee9e3d104510322d3bcee68ae708bf53c4716e41e0423c3bfd132272b302` |
| `scripts/verify_phase11_2_model_control.py` | `500e6aabf006cd5a758bdb5cba6b51264ebe1438c9ca258927a0ffa17935c2bc` |
| `tests/test_phase10_2b_acceptance_contract.py` | `e2cf7c692312e74623b64c2d3a404c67d5268a4583dc21c36532e4f2e971b13d` |
| `src/cloud_edge_robot_arm/cloud/api/research_results.py` | `355590bf4468ce226c352354ec1876fd8aef3a84137287a2e33dfb920b00429d` |
| `src/cloud_edge_robot_arm/cloud/api/dev_dashboard_app.py` | `397ea822b2af99eb2a04e0537bff3e9d3bb7b8a63851ac3f4b14eb2594af2bc1` |
| `docs/research/reproduction.md` | `6bf53f1a0f005a44d20a56d9a20f1c71ef824187949c9ba3b8550e36abbb5bb6` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/backend.py` | `f291e22caa5a6dcb19da7c81e115ed63f51b804154cea8e5debd5126ad217d15` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/index.json` | `dc2c5a24fbadd4ed1acd26795598ae2e3719a9ab7ca4461eed4e8f2c6f432899` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/protocol/protocol.json` | `3970d2ddbeadfcfc2e81be8624ce7cb277609e20c2c088d162673fde4a5dd5cf` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/rebuilt/goal_status.svg` | `a1ec344c8ca83dee3ebbaa25ec9f7030e30ce7ec8260e3aca067f8e0c6871f07` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/rebuilt/goal_verdicts.csv` | `02ef49e45916310e01754850fa0751cf67b5c02c3da319c2d8e70016680c5c68` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/rebuilt/goal_verdicts.json` | `2e0cd2a108a0315b752a7be8d878fc79db1b0be0a4b96b8ef58d29eda026162a` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/rebuilt/metrics.json` | `8e457fedcbaa8b6de20cc9e51a4d21e10867cc57d82e3b92341a6c144814a925` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/rebuilt/report.json` | `2654b559df0f2def3c327da05b649ec5e2ae49318060f2c8b7568e37a25f39cd` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/rebuilt/reproduction.json` | `c586162c00efd4c8b133f0b11ff2a30b9e24ae05da4e0ee2df1608514f097c8c` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/reproduction-manifest.json` | `93c0702b38a17323273fedc165f0ccfad13d76a77b98b8e914af9a5b7ce5a0b1` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/runs/assignments.json` | `5b2509414ba050e8af78627aed02bdf60f6185e234ddb48af74f5c084b36d3aa` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/runs/pools.json` | `d166e66d1f501b70e836a4b82ae198b944496480df49207d944998445cdf4c03` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/runs/records.jsonl` | `1ad9f6bb706c32e722ad0295f8559ee2cbca49025010d6d96c63b98017e6969b` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/saved/goal_status.svg` | `a1ec344c8ca83dee3ebbaa25ec9f7030e30ce7ec8260e3aca067f8e0c6871f07` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/saved/goal_verdicts.csv` | `02ef49e45916310e01754850fa0751cf67b5c02c3da319c2d8e70016680c5c68` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/saved/goal_verdicts.json` | `2e0cd2a108a0315b752a7be8d878fc79db1b0be0a4b96b8ef58d29eda026162a` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/saved/metrics.json` | `8e457fedcbaa8b6de20cc9e51a4d21e10867cc57d82e3b92341a6c144814a925` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/saved/mpl-cache/fontlist-v3.11.0.json` | `e26f3eb0e918be133044f9f21f39bd01ea1d91975234cd79289306c27874aabc` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/saved/report.json` | `2654b559df0f2def3c327da05b649ec5e2ae49318060f2c8b7568e37a25f39cd` |
| `artifacts/research/process/20261004-ced-development/t17b-ui-module/browser/fixture/source/example.py` | `ebeb9a9fc0a6cfed22260baa9cb417efeeeda3e29696f5e4e426a76f4caf5052` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/default.txt` | `4c025093967bfa92bfc52168e1845444113212862aec0202d8619d6ae4a1a8b9` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/default.xml` | `1c9d58b5efb14cccb6cd549ceb4fba36e92da06c849fc9ea2e670db3962cb7e5` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/research.txt` | `71ad48bb57c619fe99f4d7c727bd195c898c47ced1b551289d04f4b8885106bf` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/research.xml` | `c04bfc2757a2c036f4034bf9ce63dc373a6a924ebbecf46fe53d666983e11699` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/rgbd.txt` | `b1e9f214443ae469d3df42b9afdd7348ff108b69f97a131b912739af5d674c6d` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/rgbd.xml` | `b332526ce994ac70b69e4336845bfbcaa62b47158283e3af5107849c31044ec1` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/source.commit` | `8e8313231ecfd783eb220bfa8f685cfea0cd0a8b9c9481c4fef7028b775ed122` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/status.tsv` | `f0eacfd48ad523236e7c8a9654ef41726ba488200ab29b63f30e030bddf18bfd` |
| `cache/node-v22.23.3-linux-x64/bin/node` | `fde6a4bf8d0562f7751d1a2d6cb9b417c4cfe107bbcb0aa3e9a24e125e348f48` |
| `dashboard/node_modules/playwright-core/browsers.json` | `ee39bc924bc3d1bd895626c2910f1292d109bbfeeb5abd113acb45e1951cc942` |
