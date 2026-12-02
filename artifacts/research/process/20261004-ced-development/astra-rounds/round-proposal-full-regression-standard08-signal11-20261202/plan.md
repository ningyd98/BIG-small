# standard-08 自然 SIGSEGV 后的完整继任验证

gpt-6.2-astra · 仅计划

1. 14:38:53.194726 UTC，原 parent.wait 返回 -11（SIGSEGV，pid=1720），观察器记录自然终止分支，原 parent 随后启动09。保留原首尾、watch 及日志，未发现原片 JUnit。不能据 returncode 区分本机代码非法访存、线程栈遍历中的故障或其他 SIGSEGV 来源。观察器零信号与原返回一致；它不能证明系统范围内信号起源。

2. stderr 11778字节，两个“Timeout (0:02:00)!”分别在第1/95行；首个主线程栈经过 local_temporal._copy、case:5056，其他线程出现在 lease queue 和维护等待。第二次输出截断于 local_temporal.py 的闭引号，缺行号和换行，没有独立的 fatal/native backtrace。pytest 8.4.2 的 timeout 使用 faulthandler.dump_traceback_later，无 exit=True，默认0。原 suite 对标准片额外注入120秒。上一轮相同 SQLite 节点在 -X faulthandler + faulthandler_timeout=0 下 146.16s 正常退出，支持验证定时器影响的假设，不保证本轮相同原因。既有其他历史 crash metadata 不能代替本次 core。

3. 原 poll 的 CPU、RSS 及磁盘属抽样观测。无原 PID 绑定的 cgroup OOM 增量或 crash stack 即写 unavailable。可只读按本次 UTC、boot ID、进程 start tick 和 namespace↔宿主核对现成 kernel/coredump 元数据，不假定当下 /proc/self/cgroup 对应已退出进程，不改 core_pattern/ptrace/系统权限，不将 SIGSEGV 改判 OOM。

4. 按 selector/collected/phase 文件还原190项：167有 passed call、7有 failed call、174完成 teardown；sqlite 当前仅 setup passed；另15个没有阶段事件。按 exact node 保存状态及7个失败原始证明，缺完整 traceback 时保留未分类。不能把 setup、未运行或定时器栈计作业务终态，不为原片合成JUnit。独立于已证 R158 环境要求与前轮缺配；新失败以真实 traceback 单列。

5. 本轮首选一次完整 standard-08 的全新继任，禁止先重跑单个崩溃节点消耗重复预算。使用原190个 selector、当前固定源、真实隔离 netns/空 vault、同软件EGL双锁、CPU/空间、四线程等原要求；先核 final_new23、只读 R373 golden SHA、空独立 T2/R175 目录，前后核对。对这一片移除附加120秒诊断定时器，显式 -o faulthandler_timeout=0 并保留默认 fatal 捕获或历史 -X faulthandler；外层持续只读监视 PID/start/CPU/RSS、物理锁、stdout 和空间。新 sibling current-5191-full-regression-standard08-signal11-01，逐片 FULL JUnit 与 terminal；不干扰09–29/UTC，保持计划规定的互斥和完整独立计账。

6. 仅当继任再次出现 -11 或同一类异常信号才另存现场并触发最多一次精确节点诊断。取新 phase 定位真实在途节点（不预设必为 sqlite），冻结 Python/扩展/源码、线程和 cgroup/limits 的可用元数据，保持相同 fixture、无产品/设备修改、无付费、禁诊断定时器。只使用现成可获得的 fatal/core 元数据和受控外部监督；若须安装工具或扩大权限另作决定。继任通过仅支持该配置的完整结果，不证明定时器为根因。若因不同业务断言失败，则按独立根因规划，保留原 -11 和无 JUnit。

末尾字节、未完成节点与原件 SHA256 见 [plan.json](plan.json)。
