# 一次失败停稳后的真实云端求助开发演示

Astra 预登记基线 9e81ab751752b395b5fc6ac316fd400626595653。本地一个 MuJoCo 作业、一次复位、一个开发故障机会、至多一次失败后的外发请求，重试和修复均零。终态核对可为已放置、未放置或证据不足。求助链完成与放置成功分别报告。开发预算独立于 G1、B03、正式和硬件，后三者均零。

## 现成入口和缺口

H1 bigsmall-harness run-simulation 有真实 Sol 和物理读回，但它的单请求用于初始规划；既有成功演示不能证明失败之后求助。Phase6 服务端和 experiments/runtime_harness 默认用规则重规划，后者还是 MockScene。G3 固定 MOVE_TCP 是隔离原控制器，生产技能与 SafetyShield 共同准入缺失。四例 T5 开发故障原件中，第二例 +Y、NO_CONTACT 在真实关闭抓爪后失败，601 个状态、1 条命令、区内稳定 0 秒。该例给出可重复触发的首选开发场景。主项目现有 model_control.db 和已维护的只读 Sol 配置解析器可复用。未读取秘密，也未发起连通性探测。所核两树的脚本/API 中未查到一条可直接完成整个目标的现有命令。

## 最少接线

1. 增加一个专属开发维护 CLI。实现后使用下列命令；当前基线尚无该脚本。只读 prepare 检查源码、单例配置、预算、输出未占用、现有启用的用户 Sol profile、加密 secret 可用、适配器与 profile 的请求协议/endpoint 兼容、同一会话可取得足量末态样本。不可打印 secret 或 endpoint，禁止测试 HTTP。先以替身覆盖真实错误、解析拒绝、正常通过、重复发送防护和 finally 写终态。对网络超时、响应不明、第二次启动一律停止。优先复用已有 transport 和原服务，若配置 URL 已含 /v1 不得二次拼接；不能凭猜测更换供应端。
2. 用独立开发输出和唯一运行 ID；使用原分配第二例的场景种子、配置、+Y 参数与 NO_CONTACT 条件。只运行这一例。初始任务为本地确定的注册抓放技能合同，初始远程请求零。原 GRASP 真实动作结果、checkpoint 和传感/接触证据输入 EventTriggeredModeController.on_step_result；按原失败策略处理。只在实际产生 LOCAL_REPLAN_REQUEST 且 event、summary、task、plan、command_seq 一致时进入后续，未触发就封存。不得手工伪造 outbox 或把故障注入本身算作抓取失败。CPU 检查预置合同的原重试政策能自然触发求助；若不行，先查产品实际支持的失败类型，禁止实跑碰运气。
3. 先保持当前关节，采同会话的连续反馈证明停稳。开发预设用至少 0.25 仿真秒连续各臂关节绝对速度不超过 0.01 rad/s，480 个附加保持步为限；同时无新运动命令/危险接触。判据和上限在 prepare 写明。真正硬急停、失联、安全碰撞一律保持锁定，不做恢复派发。等待网络时暂停物理积分，保留原墙钟期限。发前独占登记一次请求 reservation；记录 request_id、原失败和时间因果。仅调用原 LocalReplanningService.process(request, contract, apply=False, dispatch=False) 的实远程适配器，限制一次 transport POST（已有 OpenAICompatibleReplannerAdapter._call_llm），使用既有启用配置的模型、无自动回退/重试。HTTP 回应、脱敏 provider 请求标识、模型、usage 和 ledger 分开登记；若账单未知记 null。若使用本地伪回复、预检、缓存或初始规划，不能算真实求助。
4. 本地核 task/plan/seq、修复范围、已完成前缀、原注册技能和新鲜同会话观测，重跑原 SafetyShield/SkillExecutor。仅合规的剩余动作可以走同一机器人；不默认接受云端坐标，不允许跳过抓取或重做不可重复步骤。无安全路径则登记原拒绝原因。不得为演示添加全局技能、提升云权限或自动解锁。运行中 I/O 失败保留首因。
5. 从故障前起持续观测原物理轨迹，在同一作业、同一 backend 关闭前，接受/拒绝两条路径均经 finally 先写最终工件姿态、双侧抓持、区域边界、开爪、速度与稳定窗。有安全条件时以保持态被动观察至少原 placed_stable_s=1 s；危险或错误导致终窗不完整就记未知。用原 evaluate_evidence 冷读全轨并另算末态是否释放且整件在区内及稳定持续时间。证据需绑定作业 identity、原件 SHA256、首末 step、命令、故障/求助/回复/本地决定时间。云端收到与否、本地接纳与否、实际动作数、最终放置和完整任务成功五项分别报告。

## 拟实施 CLI（当前不可调用）

在该开发工作树运行。APP 指向主目录，PROFILE_ID 由原线程在进程内从已授权配置选取；参数不包含凭据。prepare 与 run 的输出分离，run 拒绝占用路径。readback 仅冷读，不得补采。

```bash
APP=/home/ningyd/文档/ChatGPT/BIGsmall
D=cache/research/raw/20261130-g3-one-cloud-assist-01
export PYTHONPATH=src:. MUJOCO_GL=egl
"$APP/.venv/bin/python" scripts/graduation/g3_one_cloud_assist.py prepare --model-control-db "$APP/data/model_control.db" --profile-id "$PROFILE_ID" --output "$D/prepare"
"$APP/.venv/bin/python" scripts/graduation/g3_one_cloud_assist.py run --preflight "$D/prepare" --model-control-db "$APP/data/model_control.db" --profile-id "$PROFILE_ID" --allow-paid --output "$D/attempt-1"
"$APP/.venv/bin/python" scripts/graduation/g3_one_cloud_assist.py readback --attempt "$D/attempt-1" --output "$D/readback.json"
```

真正前置是单例作业接线和一次正常 outbox 触发、已启用兼容 Sol profile 以及凭据与同会话读回。无需为开发演示申请 G1 独立 key 或完成正式基线。规划未执行上述命令；未分配作业、GPU、物理步或远程预算。
