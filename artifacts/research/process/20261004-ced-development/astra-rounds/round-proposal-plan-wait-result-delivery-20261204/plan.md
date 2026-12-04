# PLAN 等待期间的失败交付与成功物理时间核验

## 原始事件与未观测量

唯一旧槽 984580，本地 30325 字节、cost TIMEOUT 30.536 ms；120 SETTLE、1296 WAIT、1416 终步，外层 121.233 s 归属超时，未 COMPLETE_PLAN、无技能、保护 SAFE_STOP。两次原始冷读及前轮 705 件输入清单封存。cost.finished_at 早于或邻近线程异常发布，不能据此推得队列发布、dequeue、callback 起止或确切积压批次。原 B0 两个八步批次 364.621/347.308 ms 对目标 33.333 ms 均未达标。

## 首选方案与适用范围

先写同步 RED：快速负结果在两次 check 间已排队；另一例恰在物理 batch 第一真实步执行中发布。仅在读队列前移动 check 可救前例，却会继续被在途无界 batch 阻塞。限定修改为 bounded_model_call（队列、slot、deadline）、ExperimentClock 的可选切片与同一固定目标余债、execution.plan 的 owned PLAN 接线。保留无计数时钟、普通 on_wait、监督及其他调用原契约。优先以确实抛出的 provider 异常判定负结果；任何正常返回（含不可用 draft、sentinel）走既有成功返回与后续拒绝/复核路径。加入细粒度只读时间点时仅在隔离诊断记录，不泄漏请求或干扰时钟。

## 失败、取消与并发

独立进行廉价取消/原单调截止检查；在发起调用、等容量、每次切片前后、读结果及返回前检查。取消/截止优先于已入队结果。若已确认 provider 异常即保留原异常类型抛出，经正常 episode 安全清退，不开始新的补步、不尝试 complete_plan。若切片中的 owner/守卫已拒，则传播原拒。一个真实 provider 一个 slot；调用线程实际退出才释放，早退不释放在途线程的容量，发布与启动异常不得泄漏或重复释放。区分取消时尚未启动与启动后。单个底层 step 若本身阻塞，代码不能承诺在其内部抢占或绝对毫秒上界。

## 成功与时间债

owned PLAN 物理推进每次最多一真实步，经现有 _advance_wait_steps 前后 owner/硬边界与 recorder WAIT，按实际同 episode 的进度记账。每个检查点先无阻塞查队列；有积压即处理下一切片，禁止为每一步额外固定睡 25 ms。成功必须保留旧实现收到结果后 final check 取样的单调时间：以调用者实际取得结果后、开始最终补步时的时刻为目标，不用线程结算时刻提前截断。若已在执行旧语义约定的待补批次，先完成该批次，再按此前原本会发生的最终检查补足该时刻所有到期整步；在取消/截止或守卫拒绝时结束，禁止返回半补成功。固定目标后不把执行最终补步自身的时间递归计为新一轮应补债。无法核实同 episode 进度、没有前进或来不及整批补全则明确 fail closed；禁止推进逻辑 anchor、清零余债或伪造采样来放行。保留最终 self.check_active、validate_role_boundary、complete_plan 及新鲜度、后续采用/监督等原门。固定 B0 1:1 八步整窗原样测量，任何失配继续记录。

## 同步 RED 与回归

使用 Event/Barrier、单调假时钟、可释放的物理一步和同 episode counter，禁止按 sleep 猜调度。对 pending、已排队错误、切片中发布、排队成功、切片中成功分别固定事件顺序。新旧 success 对同一预设时间序列核实原 final check 应补步数、WAIT 边界、最终 active/role 与真实 owner 检查；缺一步、陈旧 observation、失租、跨 episode、取消、截止、部分异常都不得 COMPLETE 或 dispatch。模拟 deadline 在等 slot、step 内及最终补步时跨越；检查原异常身份、晚响应丢弃、第二同 key 调用无重叠、第三调用可复用、独立 key 不串扰。保留 B0 历史 partial accounting 与 gap 对照。先让两项真实症状在旧代码红，再运行定向回归；每项先录原 exit。

## 隔离 A/B 与授权门

A 是新未消费 development 槽、未改同代受信基线；B 为另一个独立新 seed、修复后二进制与源码同代受信角色。预登记两个唯一 seed、几何去重、角色/源 SHA、丢包 schedule 和测量阈值，串行同环境各至多一次，隔离净网、真实 MuJoCo、禁实体、禁外发，先双冷校验；不得重用 984580。主假设为同样真实 PLAN 失包时 B 在当前 owner 仍活时交付 RGBDModelCallFailed，正常记录 MODEL_REQUEST_FAILED 和安全停止、零技能，外层自然完成证据导出。计时从真实异常发布至观察，若获准外部观测则记录同单调域，分类每次步界；发布后最多完成当时的一步且不新开 WAIT，记录真实 elapsed。若只有 cost.finished_at 与 episode.stop 时刻，只报该间隔上界，不声称精确 dequeue latency。A 可能自然早退，保留结果，不能预写 A 必超时或由一对不同 seed 断言普遍因果。B 若过期、无原异常或安全拒绝，照实保存。复核原 NET trace、归属 SQLite、raw ledger、物理采样与保护 payload 情况；两份隔离副本分别冷读。放行不以较少 WAIT 步数为通过。

## 正向与合法边界

软件正向用可控按时返回及晚返回，并用同冻结时间阶梯对照原安全判定；不计为真实成功模型。真实 B 能否启动取决于普通 role verifier、RoleRuntimeBinding.validate、完整 53 项以及真实云/边/端来源全部与新代码同代，且原 G0/G1/资源门有效。先核更改文件是否进入各角色源清单，若需要新 probe 走真实认证另行获得预算；旧 role 不重签，slot 不能混用旧源和新模块。无同代可信源则停在本机无网生产函数与时钟/守卫的开发对照，或单独从合法当前角色采集基线，不伪称真实 B 已运行。本轮实际云调用预算零。任何真实成功 Sol 验证另行登记、新独立槽、同代合法角色与 B0 原时钟门，此轮无预授权；已有正向原件仅用于原代对照。不得因修复传递异常而宣称实时、成功采用、校准或正式 G3。

## 实施命令与交付

先运行新增定向 RED，再运行 .venv/bin/python -m pytest -q tests/test_rgbd_runtime_control.py tests/test_b0_wait_accounting.py tests/test_visual_worker_supervision_execution.py tests/test_rgbd_lease_control.py tests/test_research_network.py tests/test_research_supervision.py tests/test_rgbd_closed_loop.py；对改动文件运行 .venv/bin/ruff check。真槽启动使用前轮 run_request_loss.py 对应的普通 worker 入口，先另建新一轮审阅过的注册/启动包装并验证源码身份和互斥锁；旧脚本含历史根/分配限制，禁止直接重放。报告原失败、改动与源码散列、每级退出码及测量边界；出现不同根因暂停相关工作。

## 开发基线与兼容性

以发布 checkout /tmp/bigsmall-5192-delivery-pvmgr63b 中 4d7c1da7f04ef98dcdbbd6518097fbaef1cd7b4f 的独立树实施并跑上述定向/回归，再在 5b93a70dc615305771e73e5f395c9bd41c74d6f6 的独立临时副本应用同一语义改动并验测。执行 git -C <各自仓> show <完整commit>:<path> | sha256sum，并比 git rev-parse <commit>:<path> 的 blob。两代 clock.py 的 SHA256 分别为 7173e003fdd97dd8408f413543c2f9a8d9236a88219eb64efc311dee8dc59d8f, abe6f84ff6dcfacc3ae36168db178e5819e7deb76a234b2feba41bef2b455ed4，差异只涉及 mapping() 排版；其它指定候选路径见逐件 Git 对象表。

## 调用接口与角色复验

保留单一 semaphore、invoke、队列和发布/取消生命周期。增加可选专用 cooperative wait 对象，仅 owned PLAN 传入；普通 on_wait 仍沿原先时序，监督调用保持原状。局部共享检查/取结果辅助函数避免复制整个请求循环。核真实 984580 preflight 的 source_generation.sources 和 role-probe-report 的 device_source_hashes 两处均有 vision/execution.py；两份实际映射未列 vision/request_control.py，不能据此免除后者源码封存及当前重验。按修复后实际云/边/端指纹重新逐件比较，execution.py 变化使旧 device 证物不足。若普通 verifier 无同代合法报告，先归档差异清单、精确代码与 probe 配方；后续按原角色探针配置和正式 verifier 重新认证、明确所需请求数和经批准预算后才执行真实 B。本轮零云预算。

逐件 SHA256 与 commit:path Git blob 见 plan.json。
