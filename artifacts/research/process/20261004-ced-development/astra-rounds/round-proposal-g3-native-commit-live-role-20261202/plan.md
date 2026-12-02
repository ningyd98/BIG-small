# G3 当前角色重新认证与唯一原生工作项

GPT-6.2 Astra · 59fbb62bdfd8596ac81bd8190797d940c78de3d8

旧角色 execution.py SHA256 3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9；当前工作区 dad3574557a08a3a45e698c78a25023070d413c444aae10c786efb72a2b4a352。

## 先定源码与新机会

观察基线 59fbb62b，当前 execution.py 为未提交改动，native_commit_evidence.py 为新文件；git archive HEAD 不能代表接线版本。先完成父轮回归、冻结实际导出 manifest 与模块 __file__（包括新 recorder 和任何新增接线），明确提交或将精确 patch 与父树共同登记。现 run_pilot_visual_worker 在 line724 仍以四参调用 run_visual_episode；必须先在这个正常接口添加默认 None 的 keyword-only recorder 并传入主入口，由开发 launcher 创建 recorder，finally 封存成功、异常或零记录；默认调用者零变化。先以正常 worker 路径软件验证传播、空记录、失败不重派及现有5个 sink 节点。禁止 monkeypatch run_visual_episode/validator、构造假 plan 或提前调用 gate 代替实际。以最终导出为授权输入；若需调整冻结 role 源清单覆盖新模块，先审查 recorder 仅观察而无执行权，明确 role 设备清单覆盖范围，新模块至少单独登记内容和导入校验；如安全决策依赖它则正式纳入源策略后再冻结、再付费。

## A0 离线角色和承诺

在同一导出下实际执行 verify_role_probe_evidence 及正常 role runtime validate。旧 ledger/response 仅审计历史；需看到当前源不匹配而拒绝，分别列旧/新 cloud、edge、device 所有哈希及 bundle，不能手改旧报告或用新 sha 冒充新探针。使用现有 ModelControlService 与 create_secret_store(encrypted) 解析用户活动 gpt-6.2-sol 绑定，空网络 socket 审计下确认 provider/model/endpoint allowlist、chat path、config_version、账单设置、参数及 secret_present；不输出 key/密文/认证 header，必要仅同已有本地 vault 权限在无联网约束下重试一次。按冻结源重新生成和验证研究 launcher 的送出限制，旧脚本硬编码旧路径/脚本摘要/历史 binding，禁止直接改旧输出。先使用固定端点 offline transport 对 redirect、额外 endpoint、第5请求、并发、重试和超时真正拒绝；实际付费阶段只允许已冻结目的地址。

## A1 独立真实 nominal

单独新目录与不可覆盖 started claim，四次=1 cold+3 warm，S01_NORMAL_STATIC 同一 reset episode、320x240，零控制命令零积分；沿 run_nominal_role/probe.run_probe 与真实加密 profile，传输限额在 DNS/发送前统一守卫，1在途、0重试/重定向、单次30秒、总发送窗120秒。共用 g3-native-renderer.lock 非阻塞 flock 和全局真实模型排他租约；不得只依赖线程 _lock，若无统一模型锁，新增所有本轮 launcher 共持的外层锁并预检其他 active 使用者。失败或不明发送占掉该名额，记录响应/费用/请求字节/UTC、单次 attempt.json.cost_ledger、原始请求/回复与角色 report，禁将 token 换算虚构价款。新包正常 verify available=true、scope=NOMINAL_PROBE_ONLY，与独立两个冷读及0动作/0physics一致后封存。此项独立推进，无需等待 B0 吞吐或 G3 动作成功。

## B0 新单槽 G3 开发资格

B0 的旧984562失败槽及 formal 480、200、2400均不复用。为 G3 预注册唯一独立开发 claim，记录 assignment/job/run/attempt、5s本地TTL/10s回包有效期、120s真实工作时限、1:1模拟、真实场景XML/尺寸/姿态/标记/相机、独立实际初始状态与所有历史排除；使用既有 compare_static_placements 几何规则和实际生成的对象/target 坐标，选择预先冻结顺序第一个合法场景。预检当前 worker 的实际 XML/capture_factory 能否保持已批准 marker/top-camera/controller；不能通过就停止运动阶段，仍交付 nominal。用相同导出的 no-network/no-model dry 证明从合法已登记 assignment、当前 probe 绑定到 PilotWorkerAttempt、真实租约、VisualRawRecorderV3 和收集器，真正回放离线拒绝保护。区分 B0 正式及已有 B0 性能门：本次只登记 G3 cloud-return 可达性，无资格承诺 PRE_SKILL；若实际 launcher 复用受 B0 门约束的动作槽，必须先通过该门，不得改名绕过。时间窗、云、端安全等任何真实产品门仍照常。

## B1 正常原门运行

只有 A1 成功和 B0 新登记通过后才启用一次 run_pilot_visual_worker→run_visual_episode→run_worker_online 的正常付费任务。以已认证 active role 和 production planner，真正申请 SQLite job/唯一 lease/attempt，绝不把 MOCK reply 注入原入口；采集/费控/外部 supervisor 只观察。为这个可达性目标初始预算1条真实 planner POST、并发1、0重试；若在注册前从正常协议证明一次后续 verification 是原任务完成所必需，须先冻结允许的具体角色/条件与总数最多2（沿原真实受限 transport）再开始，默认1且不能现场追加。首个响应的 source/hash/profile/原始 usage/UTC齐全；若 10秒或120秒门失效，或二次请求被限额拒绝，保留真实拒绝与安全终态，无重跑、换候选、换模型。若预算1无法继续协议，报告停点，不将资源拒绝冒作 gate 判断。封存原 CLOUD_RETURN 若真正触达、可能 PRE_SAFETY/PRE_SKILL/worker recheck；缺则记录零及 ledger、worker、SQLite、物理 observer、lease release 和失败原因。守卫UTC必须来自同一原 now，monotonic 前后包络；输入帧/真实动作完整 bytes、校准、source/worker identities、local5s、CLOUD10s、120s及实际1:1不变。严禁额外派发。

## 验收与独立评分

每阶段使用新前缀、单 CPU/renderer/paid claimant，保留外层180秒清退预算与内层时限，至少两倍旧运行原件空间，失败保留 sha/exit/已发请求。一次开发机会不拆成若干成功试次。方法若可合规重建原契约，在冻结候选和盲输入当前硬绑定后独立 B3/JOINT，之后才读物理原件；若 MOVE_ABOVE/机器人 condition 无对应已批准盲表示，保留现场提交包与不可评分原因/UNKNOWN，不从 oracle 或 MOCK 填补。报告 A1 四个 nominal POST/零动作、B1 一次原生作业及实际1或已冻结的至多2 POST、实际 gate 记录数与动作数、独立物理及正式0分别计数。没有真实 FINAL 仍拒绝正式执行。

## 输入 SHA256

- d4e87cc42f74c5f8456632e086045935ffd498fb148d6ceec4a4b8a934d719b7  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/run_nominal_role.py
- fc1284d467b80dfe90e3b960de7a74569129050030b9c5d9a27eab2bb56fef88  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/check_nominal_budget.py
- 8b9dd66565dcf6f175c3924dcf0a287076b4136371502cf6132177c4202df079  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/read_nominal_role.py
- 59e2b35c039148bac303f9481ec1d3d51779b6dfe2671235e8d54699c5770984  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/nominal-role.public.json
- 6776daad38893ede5540f92b14b3d875a123788f78c055016ad3a40059001236  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/run_single_native.py
- 986761774ef931b39ed59baf03b314102836d2b2bc276a9bc1ade538db45745b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/sol-request-budget-candidate.py
- cf60e6cbcfcf8bfaad687650535c1e23553aae56fb350d0bbe971192ca1d4841  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/verify-sol-request-budget.py
- 64995a5170cad715a89305b4349e30db2ace3361f725439e82b197f424fb2fdc  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/compare_static_placements.py
- 0e4dc3631b1cc5b6de4d820a9a745d4bbb0d079cc6900db55c374d009720e14f  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-admission-local-vault-20261201/plan.json
- 620250de82a557604578b9b7e5cdbbbd5911f1a7bee99a0d7aba8affd0b4c4d8  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-commit-sink-20261202/plan.json
- 4120979e0cce5558526f8f4d0dcc5f831eb7eac8c983ec4a9e935837a420b3b4  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-translated-marker-pair-20261201/translated_pair.py
- dad3574557a08a3a45e698c78a25023070d413c444aae10c786efb72a2b4a352  src/cloud_edge_robot_arm/vision/execution.py
- 007e6c12eccc69d86b9e040c0f6c2d90bcbe1307c9f99193164760cf49c1c966  src/cloud_edge_robot_arm/vision/native_commit_evidence.py
- 81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2  src/cloud_edge_robot_arm/research/pilot_worker.py
- bc356e95951705e7a734431f0dfbf2a06a0aa0be310090c4fbcf328446913a99  src/cloud_edge_robot_arm/research/freeze_evidence.py
- 2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463  scripts/probe_rgbd_roles.py
- 7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf  scripts/run_rgbd_pilot.py
- 9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8  configs/research/ced_roles.yaml
- 0920e0b726774cd78d5e1e67f4c3d9c3f126f9be7ba74fa0a952f3889d9e37ec  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/role-probe-report.json
- acdac5f12981ede4f96ada8adeccac65946fddeba7bda1566c97e93f94e0da87  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/supervisor/transport-terminal.json
- d6605f00275562a13c9a7072f27b9fa30060d8f859370da08cf591432dec4da7  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/supervisor/independent-01.json
- 1224b0d6feb55a215a629b24fd523ea598450dd9b598ff63bfc5f3146c7f86c7  cache/research/proposal-all-tests-sol62-20261130/b0-admission-profile-02/verification.json
- 0c50b266187d13275745fb4f9db672d021bdfe439e7a9910808e1a7f187ac334  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-budget-offline-01/verification.json
- ce2fae86fbeefc5c9f71c183dce8606a5bac2c308b46ea84825db9f7a143ae5c  cache/research/proposal-all-tests-sol62-20261130/g3-native-commit-sink-01/fixture-green.stdout
- b90d639f4022b1054679c6fbb99c67c6fe41ffd8ae89ba9a6e920f218df82565  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/attempt.json
- b67ffd9029d9e8b733d1215d21e08547167a201f4ade2c0531dc96a2408c9efb  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/attempt.json
- c14c037d2df2a2ae8abfce8561f9ea9ccdebfd0e5d4cc295b0aa74643451fa7d  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/attempt.json
- fe88601137c32e17992a54725f4f4e815b3236b114e49ad40f38a653538ab84d  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/attempt.json
