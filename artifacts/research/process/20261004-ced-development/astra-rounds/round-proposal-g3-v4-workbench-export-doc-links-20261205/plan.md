# Workbench 导出排除 15 个已登记文档 QA 链接

## 失败与收盘

原 freeze_generation.py 在完成 checkout-index 后，live_generation.inventory 遇 mathjax-full 符号链接而拒绝；尚未生成注册与角色/业务授权。保留 stderr/stdout、原锁与所有半成品。同锁下检查生成/queue/job/attempt/cost/wire/provider supervisor 回执及无活动 writer，单独记录各 stage 为未启动、出站预算消耗零；有相反证据或不能确认即暂停。仅将整套半成品在同文件系统以独占唯一名称归档，记录原路径与 stat/清单，或新建全新导出根，保留内容和旧 ledger。

## 受限文件选择

对固定 commit 用 git ls-tree -rz 枚举 mode 与 path，cat-file blob 只读 Git 内链接文本；原选择覆盖到的全部 15 条如下。后继私有 freeze/launcher 的差异只允许在 checkout-index 输入及对应预期 inventory 排除这 15 个精确 path/mode/OID；保持其它 output 普通文件。任何新增 symlink、模式/OID 漂移或 runtime 来源路径命中均拒绝，仍对所有实际导出文件严格拒链。不得跟随目标、copytree 链接、生成占位、安装 QA 依赖或修改主 Git/index/文档。角色导出仍是 assets/configs/scripts/src，并逐项对账。

## 生产哈希

生产 current_source_tree_hash 实际包含 output；保持新私有 repo 的完整 HEAD/tree 与 read-tree index 不变。15 个目录项仍在 git ls-files 中，工作文件真实缺失，生产函数按原顺序加入路径、NUL、<missing>、NUL。不要令 index 忽略它们或手写给产品传 hash。注明 source_tree_hash 是此完整 index/受限物化视图身份，不能宣称完整检出相同或工作树干净。实现者用独立只读重建复核完整原 ls-files 的引号/排序/OSError 规则、15个 lstat ENOENT、其它来源实际字节，并在与真实 Workbench 相同 cwd、只读 bind、Python 路径下运行原函数两次；freeze、queued manifest、admission 及冷读必须匹配。若另有要求完整物化/clean，停并报告。

## 验证与后续

先保留旧 RED，再用小 Git 对照覆盖合法清单、未登记链接、普通文件替换、链接目标文字变更、丢普通 runtime 源；不得以跳过 inventory 验过。新的 stage pins 包含私有 scripts 的新哈希、提交树、链接清单与实际导出 manifests。复核 b9120f 和各源不变，沿原独占 seed/queue 去重，执行 sibling freeze_generation.py b9120f394b2f7fcf45266a852aaa5998369000ee 与原必要 --seed-roster 参数，仅新目录生成一次新 nonce。保持 dry 1147954733、paid 1007387397、端口/模型/本地时限与锁；免费所有检查通过前绝不调用 provider，角色≤4 POST、业务≤1 POST、在途1、无重试。此计划未执行导出或任何调用。

## 固定链接（模式 120000）

- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/mathjax-full@3.2.2/node_modules/esm` → `../../esm@3.2.25/node_modules/esm`，Git blob `6acedd57d70f9849f06b5788f1e180b736d5be08`，SHA256 `1ab06f5bd96ea678f8fc14879a975642249316b64bc8a13621770f78c5664980`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/mathjax-full@3.2.2/node_modules/mhchemparser` → `../../mhchemparser@4.2.1/node_modules/mhchemparser`，Git blob `95b6b97da31cea03c2fb3896f72b39c44e3e1c68`，SHA256 `18db5439c431b216343651f29dfb0e76cec643182da5fe283ac95f63313492e4`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/mathjax-full@3.2.2/node_modules/mj-context-menu` → `../../mj-context-menu@0.6.1/node_modules/mj-context-menu`，Git blob `66506c536b624c14c8036ce6b372fb1a47f952f2`，SHA256 `bd52abdd0f900abb00eb07218b4c6fbf8ed4dc5fd6b2150d183ce9531e18b20e`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/mathjax-full@3.2.2/node_modules/speech-rule-engine` → `../../speech-rule-engine@4.1.4/node_modules/speech-rule-engine`，Git blob `9ddcda14226f9e77f90e437cdc37227f245f3825`，SHA256 `a5c77f5e71bc20927ba12e561fe56dc3ece26fbada6dca9b3a9e71494ffce261`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/node_modules/@xmldom/xmldom` → `../../@xmldom+xmldom@0.9.10/node_modules/@xmldom/xmldom`，Git blob `11e058ee14822cebc21fb8ba064935c926eb0734`，SHA256 `193ce64a6e1334c90b2166929343ad1f09139c839be801726604d22fd2ab5d4b`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/node_modules/commander` → `../commander@13.1.0/node_modules/commander`，Git blob `87563921f3ed6a0419525f8ffa211d4d0ffa2b3b`，SHA256 `3e1e6aefcd2ea3d70c2a8377a90369767697ae48da2dc3c6bec54d160bae6113`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/node_modules/esm` → `../esm@3.2.25/node_modules/esm`，Git blob `2864ebee38d46b977da3498d0087d01d7a8967d1`，SHA256 `6774e4bd2681f32b029c587631b7bcd6e8f0f09f27f339a1669290a7220add8b`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/node_modules/mhchemparser` → `../mhchemparser@4.2.1/node_modules/mhchemparser`，Git blob `47cc4349f33369327e9c63d0648cf373eb317d23`，SHA256 `ec401dd6ab9cfa802ffaf35a4bfa75e2d3d50920019f79e60029654fb408b442`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/node_modules/mj-context-menu` → `../mj-context-menu@0.6.1/node_modules/mj-context-menu`，Git blob `fa11cbc97e494c6cb4003b8a919fed1adf376091`，SHA256 `b001715edfea69502d088d1bd1f37156bca14e4e6ae7846755c25f4d72a06b10`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/node_modules/speech-rule-engine` → `../speech-rule-engine@4.1.4/node_modules/speech-rule-engine`，Git blob `a892de1087799ddc4f0fe6a8a7c420aaae5c4629`，SHA256 `909fa12e2620a3e0d68bd1e2041e13f47f090990193f3bbf16c1512545fdea40`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/node_modules/wicked-good-xpath` → `../wicked-good-xpath@1.3.0/node_modules/wicked-good-xpath`，Git blob `c49db9a8ed7476fcb48941976647b9ce7e3d54de`，SHA256 `2e301b368c82c186e9f8dac0b06957370a5e73e72804e1f1661fe62ff2914a82`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/speech-rule-engine@4.1.4/node_modules/@xmldom/xmldom` → `../../../@xmldom+xmldom@0.9.10/node_modules/@xmldom/xmldom`，Git blob `37c70c1f5ab0d3f337fed35667d377454fd06b9e`，SHA256 `2c1b205cf380717a910b3d30de8cd0f79cbca265654050ad9272abd8d8a41c77`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/speech-rule-engine@4.1.4/node_modules/commander` → `../../commander@13.1.0/node_modules/commander`，Git blob `8d04af65b5744dcfa43682ee7e3b066a54cde2a4`，SHA256 `f4f11a20aac2af729caac1d432a826b8a2078766204806504bde37cee0725a28`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/.pnpm/speech-rule-engine@4.1.4/node_modules/wicked-good-xpath` → `../../wicked-good-xpath@1.3.0/node_modules/wicked-good-xpath`，Git blob `53ee741ade50b7268ffa6e9ad345c78c3be07223`，SHA256 `352813f2245a6dc5736f42254b1f4739cb07d1f86bd50c9d231526072b118b15`
- `output/doc/20261002-opening-proposal/qa/math-runtime/node_modules/mathjax-full` → `.pnpm/mathjax-full@3.2.2/node_modules/mathjax-full`，Git blob `82ac98b705cf4c6ff20da409b4f747269f1d13cc`，SHA256 `4e00d9c534ffe60f3888c7f7ba62e243639b6aa4583780e62b5cc3ded490133e`

## 输入 SHA256

- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-g3-v4-live.aWDESp/freeze-stage.stdout`
- `2a222e7dae4f8de3533d1aefa6e5f48f8565794f58dc6b2aabea45eb363b80ce`  `/tmp/bigsmall-g3-v4-live.aWDESp/freeze-stage.stderr`
- `dd65fd9f06c53dca0bdd3d8589bc5852b9e7a5819672099d96894d4c06faeb75`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/check_held_reply_window.py`
- `5afe9d96727ddafd38cb5233d8e11de989b68ce4a85b2c329defe7c3315f7aa3`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/check_workbench_admission.py`
- `277fc5c44b256e3e79f26fd38858f590333cde9036a66ba4d047ad81f8519adb`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/freeze_generation.py`
- `7dc2f9f29f9a7036086699b0b0e002a2b8df0e928f3c90116855eb3136b91030`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/live_generation.py`
- `f8303d3bfa6e1a4262480081ca7b71a755e2e4f305613303c7a67ff0b6af8a8b`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/read_live_capture.py`
- `81f16d03b518b11a1c868d790a2c43f4df29bcca6ac4b6bddbb9f41f9ab8d890`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/run_workbench_bound.py`
- `92d429712a3cbe06497abd3fb649ee0427d98539d92d90eeb0715437baff16d9`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/seal_refresh_frame.py`
- `8b4a816b9d0f8d23178d1f92d4807f9f98eab022bee58bb82aad082c6e7d22b1`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/verify_sol_role.py`
- `24eca3cb9cd572a4fc3cdfb9a6c13bd3cceea5e6d6c9169bec7bbbf1fef3bbf9`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/run_cold.sh`
- `5064f1662024531f0f9a8ce212acdfb6af4b1c30ac6fec5672c0d8ad29ac2c59`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/run_stage.sh`
- `ca500fcebf11fff8199ec8fea7c300361e04b0f01e27271c0778fc89ad12c64c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-workbench-live-source-20261205/plan.json`
- `46dfa6af5fc70a06468cbc2b8c9ec99559b4d24e9f649dbb7190c59014a34551`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-workbench-fresh-seeds-20261205/plan.json`
- `a8bb4084ba1c8b22f402e48331c95dad786ec2c1b2c72822746b290737522f8a`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/real_robot/provenance.py`
