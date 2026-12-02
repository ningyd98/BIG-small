# R319 会话构造测试的 T2 资源回执

gpt-6.2-astra · 仅计划

1. standard-25 共166项，165通过、1失败。已在宿主真实隔离挂载冷读原 session-init-case.json：一次真实 memory poll 和构造验证两项 checks 都为真，constructor 与 hooks 已恢复，assertions_completed=true、cleanup_errors=[]、command_id=null，最终唯一异常为 finally 强制缺少 T2 resource sink。该结果不能算 pytest 通过。留存原片及 packet 的原绝对路径、长度、SHA。宿主 packet 若需供新 bwrap 验证，宿主先独占逐字节复制到本次私有封存区并复核哈希，新环境只读该副本；不能在新 /tmp 查旧绝对路径。

2. 旧 R319 implementation/session_init_green 的 invocation、JUnit、case 和 SHA(nodeid).json 资源回执相符，实测 command_id=session_init_green。新验证只给目标片进程 BIGSMALL_R158_COMMAND=session_init_green 和 BIGSMALL_R158_T2_RESOURCE_DIR=<新独占0700无链接空目录>。这条路径使用 _b_t2_attempt + memory _b_t2_exercise，无需 codec golden。两次执行需独立 sink、basetemp、DB、vault 与记录目录，禁止复用历史路径。只能调整开发 launcher 分片配置，维持当前源、ASGI/设备/网络限制、无凭据/付费、软件 EGL 与双锁，独立于仍在继续的原回归。

3. 新 private current-5191-full-regression-r319-t2-fixture-01。先以原解释器 exact node 运行，保存 JUnit、stdout/stderr/exit 与真实 case、T2 sidecar。逐项核 command_id、精确 nodeid、两个 checks、一次正常返回的 poll、一个 session/构造 RETURNED、broker/heartbeat 实际结束、所有资源 cleanup_observed/无 cleanup_errors、观察器与方法恢复、test_exit_exception=null。case.final_resource_evidence 必须与本次 sidecar 的 JSON 内容相等；UUID/PID/时间等现场值不要求与旧回执相等。先检查源身份/哈希和空输出，再作相同验证。保留原缺配失败作为负控。

4. 随后以原 standard-25/selectors.txt 一次收集并运行166项，按原顺序和独占锁，预期166 passed，目标 node 回执重复独立核验。审查其余节点是否实际消费同一 helper，有则按真实 nodeid 单独计 sidecar，不强设全片只允许一个文件。保持原165其他通过项、终态及完整对账，5191覆盖只能用完整继任25替换一次；原25报告始终保留。若目标报出后续不同业务错误，封存并按新因规划。

原始 packet 路径、长度和 SHA、历史与当前输入见 [plan.json](plan.json)。
