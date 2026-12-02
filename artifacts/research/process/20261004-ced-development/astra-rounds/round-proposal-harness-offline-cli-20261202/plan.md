# Harness 离线 CLI 及标准安装验证

作者 GPT-6.2 Astra。

1. 定界。1712cde644cc032e80d712afc1d8c3a38864e565 的标准 wheel SHA256=3a232c8002a5d80881b720d43029cd9b1a0351dec3b5e7cc1ca07fa577cb6332，423 个已校验文件，无该分发命名的控制台入口、无包 __main__。两次 installed-only 冷读 SHA256=af3740757d1c8202b5550745fbd2ec459463c0bf9531858eb50e37c98be6cd90，原契约往返、状态机、事件游标均通过。实现前在原 clean venv、空 cwd、清洁 PATH 下查 bigsmall 文件/命令并保存实际缺失 RED，另执行该 venv 的 python -I -B -m cloud_edge_robot_arm --help 保存缺 __main__ 的非零输出。不得用已预装的其他同名命令。原新建/原旧文件分开。

2. 最小产品改动：pyproject.toml 增加 [project.scripts] 下 bigsmall = "cloud_edge_robot_arm.cli:main"；新增包内 cli.py 与极薄 __main__.py，使 python -m cloud_edge_robot_arm 使用完全相同的 main（支持从特定 venv 明确选择解释器）。标准库 argparse，main(argv=None) 返回 int，两入口传回同一退出码。唯一子命令 demo，无默认启动服务或执行动作；缺命令/未知参数由 argparse 给 usage 并非零退出，--help 与 demo --help 退出 0。不要新增对外服务、扩展命令、依赖或无关布局。仅增加就近针对 CLI 的测试和 README 最小用法。

3. 运行实现使用前轮已安装验收的实际公开 API，不从 tests/scripts/artifacts 导入。build_pick_place_contract 使用固定演示 task_id 和 aware UTC 示例时刻；TaskContract 序列化往返和 schema 字段可核对。TaskRuntimeContext.from_contract 和 TaskStateMachine.transition：以独立 context 验证 CREATED→COMPLETED 被原实现拒绝并保留 CREATED，另一个 context 依实际返回完成 CREATED→VALIDATING→READY→EXECUTING→COMPLETED。DashboardEventStream 发布两个绑定本演示 task ID 的软件生命周期事件，按实际返回数据验证 replay_after(0/1/2) 的顺序/载荷。固定 namespace 为 offline demo，全程仅内存，导入无启动副作用；不读取凭据/主机配置、启动 shell/子进程、网络、物理、环境调度或真实执行器。CLI 的结果不得将状态机 COMPLETED 呈现为实际抓放完成。

4. 输出格式冻结为单个可解析 JSON，最少含 scope=offline_software_demo、task_id、实际步骤数、契约往返结果、实际已成功状态序列、拒绝错误码、每游标的 replay 序号。可从固定内容派生摘要；省略随机事件 UUID/运行时钟使两入口语义容易对照。回执从实际返回对象读取；不能把预设状态列表直接冒充结果。验证失败清楚报错至 stderr 且非零，不使用可被 python -O 删除的 assert 作为产品成功门。README 给出标准非编辑安装 wheel 的实际命令（本地 wheel 路径使用清楚占位符、不声称已经公开发布），bigsmall demo、python -m cloud_edge_robot_arm demo 以及输出字段的含义。

5. 验证。先从旧 wheel 的客户端缺口保存 RED，新增定向用例覆盖两入口、无参数、未知参数、help、demo、契约/拒绝/重放内容，配合既有状态机与 Dashboard 相关回归和 Ruff。主要验收仍为全新 /tmp build/install 双 venv，按前轮无凭据离线 wheelhouse 复建，不能向既有成功 venv 就地覆盖。保留 candidate wheel SHA、RECORD、pip check、direct_url、模块来源，校验该分发的 console_scripts 恰为 bigsmall → cloud_edge_robot_arm.cli:main，生成脚本位于该 venv，__main__.py 在 wheel 内；从仓库外空 cwd 用绝对 bin/bigsmall demo 和对应 python -I -B -m cloud_edge_robot_arm demo 真执行。两进程 stdout 各一个 JSON、stderr 空、exit 0；独立读取并对比契约步骤/状态/拒绝/游标；同目录两种帮助及坏参数与不带子命令的非零退出。重复成本地另一独立冷读。用独立 audit hook/受限网络环境旁证 demo 运行零网络与子进程；真实控制台脚本成功判定须同时来自无插桩、无 PYTHONPATH 的正常执行。重新跑原 installed-only checker 对比原能力，只允许新增入口与证据哈希等预期变化。

6. 保留旧/新发行物、原失败、独立读取日志、实际 argv、退出码和 README 例子核验。产品只交付首个离线 CLI 收口；MuJoCo、硬件、在线模型、正式研究与冻结实验回放仍依其单独证据。计划外失败先记录原件并按 AGENTS.md 重新规划。

输入 SHA256 见同目录 plan.json。
