# R158 缺配波次的有界切换

gpt-6.2-astra · 仅计划

1. 建议有条件提前中断 standard-08。已冻结本轮持久化 phase/轮询/输出；当时有 7 个 failed 事件。CPU 正在增长，故理由是已知夹具要求使同一片需要完整重跑及重复算力成本，不能诊断为卡死，也不能从 failed phase 推断所有 traceback 同根因。04等其他原件照常保留。重读当前 terminal/JUnit；如已自然终结则不发送任何信号。若有条件只读检查目标进程环境，只记录 R158_COMMAND、LEGACY_GOLDENS、T2_RESOURCE_DIR、R175_RESOURCE_DIR 的存在布尔值与已准入路径/哈希是否匹配，不转储环境；未证实缺配时优先先读输出或仅作受控对照。

2. 由授权的同一 supervisor 所在命名空间或核准管理进程协调。原 supervisor 内 PID=3/start_tick=94585176，原08子 PID=PGID=1720/start_tick=94610458。对活体重新核 /proc 的 NSpid 链、namespace inode、stat starttime、PPid、PGID、SID、cmdline 中本轮唯一 selectors 与输出；两把旧锁的设备与 inode 对应 supervisor 的 fd/flock。跨 namespace 需做双向映射并与 start.json 相符。不可用历史数字、外层 exec 会话号或名称猜 PID。单进程时优先 pidfd_open 校验后发信号；对子组确认成员与所属 job，避免误及 launcher 或其他测试。映射、所有权或锁无法证明则不发信号，允许自然完成。

3. 中断前再封存 phase/stdout/stderr/poll 的独立前缀。只向08子进程组发一次 SIGINT；保留父进程运行。等待最多30秒供 pytest 退出、刷新失败回溯和部分 JUnit；核实际生存/身份后才必要时 TERM，再10秒仍在且匹配方可 KILL。父 run_recorded 的 wait 将写真实 terminal.exit；不能人为代填或事先指定 exit 2。即使 pytest 写了部分 JUnit 也标 incomplete，区分 failed、已完成、仅 setup、未运行。读到回溯后按每个失败分类；新的独立原因先重新规划。使用原 manifest/源环境核验让同一父继续顺序运行 standard-09…29，不杀父、不转移双锁、不预建其输出目录。

4. 在29结束前预置有界观察器，只允许目标集合 {utc-sqlite,utc-memory}，绝不匹配09–29。原 parent 没有 skip hook；不得编辑运行中源、注入 env 或抢锁。默认保留29自然终态，并在两个旧 UTC 各自 start.json 原子可读且进程身份、父进程、argv、对应 selector、缺少必需 fixture 均确认时，以短间隔观察（如0.25秒，遇部分JSON重读），对该子组作上步 INT/有界回收。每次等 parent 真实 terminal 和下一片状态；进程已经退出则只收证，无后续信号。分别记 launched/interrupted 与实际完成节点数，即使尚未收集也不能冒称 skipped/pass。若操作员无法使用可信 PID 映射或监听，保留原自然终态，避免不安全中断。新原件及访问均留在私有目录。09–29 内任何其他失败照实记录，不因该计划中断其独立执行。

5. 原 supervisor 的 suite-terminal 预期可含各原片真实 statuses；若低盘、异常或信号导致未生成则明确 absent，不能人工补写。确认证据完整和锁实际释放后按 R158 计划在新 sibling 完整重跑08及两独占 UTC，固定全量 manifest/原 selectors、原软件 EGL 和双锁、隔离网络/无真机/无凭据、final_new23 和只读 golden，逐片独立 T2/R175 sinks。重型保持历史充分预算并监督到真终态。若原 UTC 其实已正确配置且完整 PASS，可保留原实测，避免重复。独立归并时用完整片替代映射，每项5191恰一次，原中断与有效后继、其他 RED 和缺口分别发布。

冻结现场、精确失败节点、原 UTC 顺序及文件 SHA256 见 [plan.json](plan.json)。
