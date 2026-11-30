# Dashboard OpenAPI 生成文件修复计划

**规划模型** `gpt-6.2-astra`。本轮针对 2026-11-30 全测发现的 schema 漂移。

## 原始失败与根因

提交 64596ae75cdbd1dcd851ff246853caa2f7053cf9 的两个前端生成文件落后于后端发布状态及历史事件模型。原隔离目录内 npm run api:generate 成功输出 103 条路径，随后 cmp 报告 openapi.json 在字节 4283、第 158 行首次不同，类型声明也发生变化。 比较全部顶层键和路径定义，变化仅集中于 components.schemas。模型数从 160 增至 161，既有 8 个模型只添加下表字段，其余定义以及原字段的属性和必填性完全一致。PublicationStatusView 包含 14 个字段，recorded_sql_status、confirmation_state 必填，additionalProperties=false。

以同一提交的源文件和隔离快照核对所有所列生成输入。用当前根树源代码、独立临时输出目录、同一 Python/Node 工具链重新生成，两份输出与第一份隔离结果逐字节一致。导出脚本通过 __file__.resolve() 锚定输出根；独立生成需复制脚本实体到临时 scripts/，或显式向 Python 导出工具传递隔离 --output。首个符号链接隔离尝试中，未格式化 JSON 曾短暂写入根树；原文件已按 HEAD 与原隔离备份双重核验后恢复，并确认 git diff 为空。

| 后端模型 | 新增字段 |
|---|---|
| `AttemptView` | `publication` |
| `BatchProgress` | `confirmed_succeeded`, `unconfirmed_terminal` |
| `BatchRecord` | `publication_state` |
| `PublicationStatusView` | `accepted`, `artifact_manifest_sha256`, `attempt`, `confirmation_state`, `confirmed_artifact_paths`, `epoch`, `event_receipt_hash`, `generation`, `historical_artifact_paths`, `job_receipt_hash`, `operation_id`, `reasons`, `recorded_sql_status`, `schema_version` |
| `SimulationArtifactsResponse` | `publication` |
| `SimulationEventsResponse` | `publication` |
| `SimulationMetricsResponse` | `publication` |
| `SimulationRunRecord` | `publication` |
| `TimelineEvent` | `historical_payload` |

## 运行条件和实施步骤

Python 3.12.3、FastAPI 0.136.3、Pydantic 2.13.5、Node 22.23.3、npm 10.9.9、openapi-typescript 7.13.0、Prettier 3.8.4；FastAPI 由现有 MockPlannerAdapter 执行 schema 反射，本轮本地生成无外部模型请求。

- [ ] 核对 plan.json 输入 SHA256 和固定提交；api-check.txt、api-generate.txt、source.commit 以原字节保存到本轮 evidence/。核对两份根树目标等于 Git 原件。核对计划所列工具版本，dashboard/node_modules 和根树 .venv 可读。
- [ ] 执行目录 dashboard，将仓库 cache/node-v22.23.3-linux-x64/bin 与 .venv/bin 按顺序加入 PATH，运行 npm run api:generate。验收两个文件的 SHA256 分别等于预期 post_sha256。用 JSON 结构比较逐项核对 semantic_field_additions、顶层及 103 个 paths；再检查 Git 差异局限于两个产品路径。
- [ ] 仅在两个生成文件通过独立哈希和语义核验后，按明确路径将它们加入 Git index，保留 staged diff。此时运行 npm run api:check；其中 git diff --exit-code 比较工作树与 index，第二次生成应逐字节幂等。随后运行 npm run format:check、npm run typecheck、npm run lint、npm run test、npm run build，各自记录输出、退出码与测试数；当前 Vitest 基线为 15 文件、54 例。
- [ ] 在本轮 step-report.md 记录原始字节差异、生成前后 SHA、工具版本、语义变化、各项门禁结果。将本项记入全测试阶段总结，按明确路径提交已验证产物、计划和可公开证据至 research/20261004-continuation 并推送，核对本地 HEAD、上游和实际 origin 研发分支 SHA。

## 验收与范围

验收限于两份派生文件与现有后端声明一致，以及所列 Dashboard 开发检查通过。生产 API 或行为、路由、依赖、生成工具和前端逻辑的修改超出本轮。真实运行、浏览器检查和开题研究验收在各自阶段单列。新根因、范围扩大、输入失效或非预期门禁失败时保留原件，提交下一轮 Astra 规划。

| 派生输出 | 预期 SHA256 |
|---|---|
| `dashboard/src/api/generated/openapi.json` | `a261d3814c9b84366dc1786a2747df5228e8d9dccbf4c9078931a142c15bacfa` |
| `dashboard/src/api/generated/schema.d.ts` | `5c4740fafbd12309d7033aeda5ebf5a9cc4704c501a9f82dc0aa224f8ecff021` |

## 输入 SHA256

| 输入 | 修复前 SHA256 |
|---|---|
| `scripts/export_dashboard_openapi.py` | `454ecf82886f93a96916ce57ecfa6b08e36ddd87975d3b90b8996d5758fbc346` |
| `pyproject.toml` | `42fdefae6dff25d26e3ded9ab39c7910ee8116f4aed2e9d8f60eee23809e0933` |
| `src/cloud_edge_robot_arm/cloud/api/app.py` | `4b11a990ec82aa9fbc4c820adb65fde1e565cb2158011a34e670015d9e5d04c4` |
| `src/cloud_edge_robot_arm/cloud/api/simulation_workbench.py` | `ad975dfaa5dca7a4f3feffe84443885b78daccbce1f30762458c654b93522ab0` |
| `src/cloud_edge_robot_arm/simulation_runtime/models.py` | `3101d17a9a2faf36ad81dabadbc5b1595805df7c6021f75e66055fa7c40d5e12` |
| `src/cloud_edge_robot_arm/simulation_workbench/models.py` | `8c15b971b36438f888af01bed083ab950bd350e9a1e566d7d2513e84b28ceae2` |
| `dashboard/package.json` | `1c68084539ee59484c222b49e92d9f44e00d8766d16f9eb2d312fda263e4edb8` |
| `dashboard/package-lock.json` | `b673ef30de1336f248d853b3c30ba122ccdc01a750ddd6aac0b45a036299f6bc` |
| `dashboard/.npmrc` | `e5cfc58349c8bd6387fd80d6c43ab1955cd15949fa79158534edd79923e22275` |
| `dashboard/src/api/generated/openapi.json` | `3f4c6a858a7677c5226a2fa4ef179ab19274682623d5becc2009648fac992389` |
| `dashboard/src/api/generated/schema.d.ts` | `61251203d364c20307baed9ca538535f29e55d691dc3af977c680cb8b3c1abdd` |
| `.github/workflows/ci.yml` | `21604e167326da8b0f40a9f5dee18b57a9f017b51609504fbc688d2f4b851eb7` |
| `cache/node-v22.23.3-linux-x64/bin/node` | `fde6a4bf8d0562f7751d1a2d6cb9b417c4cfe107bbcb0aa3e9a24e125e348f48` |
| `dashboard/node_modules/openapi-typescript/package.json` | `70bb8b789fadedb1c1d0923907a5b9b9fdf64e727e8182d9fa9128bc5723769b` |
| `dashboard/node_modules/prettier/package.json` | `2c7d58429b725977becee0620b040da1692085adea3ebfb14adfc24d76c279cf` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/api-check.txt` | `a6280948704b598d14a47fb536ecb93297d4c31328cd40ab0cb2679613957333` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/api-generate.txt` | `1cb49fed356d36d97a4919255c7663ddaf9f4c596e53ff39777db99edfdea8e1` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/source.commit` | `8e8313231ecfd783eb220bfa8f685cfea0cd0a8b9c9481c4fef7028b775ed122` |
| `cache/research/proposal-all-tests-sol62-20261130/browser-integration/private-root.txt` | `ded83f79f32fb7981b1ed1fc15562fcafa1493f2ee4c8c02fb9967a060ac9eed` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/plan.json` | `2dc783f7934c2a67a47aaeb471d0a0301178a7bb9d9927883dc291295c3f3d11` |
