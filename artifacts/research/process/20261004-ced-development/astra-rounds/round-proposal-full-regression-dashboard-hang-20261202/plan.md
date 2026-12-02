# Dashboard 首节点挂起的独立诊断与全量波次接续

gpt-6.2-astra · 仅计划

1. 原标准片 standard-02 首节点 summary 只有 setup passed；冻结 poll/phases/stdout/stderr 的完整前缀在新私有 snapshot-01，SHA 基于副本。原 start pid/pgid=155,starttick=94411972；supervisor pid=3,starttick=94409206。低 CPU 与长期无输出支持阻塞，不能据此认定产品死锁。测试真实执行 httpx.ASGITransport、FastAPI、EvidenceIndex 与独立临时 RULE_BASED profile。release.wait(3)、Timer(2)、started.wait(3) 均有限时，但 await scan、ASGI handler、从线程回传事件循环及 asyncio.run 收尾可无限等。

2. 先做无副作用诊断，不向未显式安装信号处理器的原 PID 发送 USR1/QUIT。新建同环境、同测试/源/依赖、同审计、唯一测试 TMP/DB/空 vault 的独立诊断 A；包含原插件所需目录/精确单节点 selectors 环境；仓外 TMPDIR 的影响以单独改变一项的对照辨别。无云、凭据、硬件和 renderer。经静态确认单节点不取渲染资源，可与原等待并行。运行原 pytest 参数，增加 -o faulthandler_timeout=15（确认 faulthandler 插件启用），独立父进程 Popen(start_new_session=True)，记录全线程栈和 stderr；45秒硬上限，10秒 SIGINT/5秒TERM/最后KILL，wait 收割；只对本诊断已验证子进程组。必要时用临时只读诊断插件 faulthandler.dump_traceback_later(10,repeat=True) 捕获至少两次全线程栈。记录 event-loop selector、AnyIO worker、executor shutdown、SQLite/vault 或 evidence lock 的具体栈；留存线程状态和完成时间。

3. 对照 B 用同样 seccomp/OS 禁外网约束、无密钥、同测试，在隔离诊断中仅取消附加 Python 外连 hook（保留 observer 的 node/phase 记录或用同等只读 recorder）；若不能独立证明系统阻断公网，则两组均保留拒绝钩子，改用记录 event/address family/errno 的非放宽观测，并标记不能排除 hook。不得在普通联网宿主裸跑关掉安全钩子的对照。无真实外连探测；采用本地离线测试验证 AF_UNIX socketpair 两端 wakeup、asyncio.to_thread 返回、IPv4/IPv6 loopback、本地域名与禁止外部地址的模拟入参。当前 hook 只处理 connect/sendto/getaddrinfo；ASGI client 标注 127.0.0.1 不发真实 HTTP。若两组均卡且栈在 asyncio wakeup/selector，比较同样禁外网的受支持本地进程实际自唤醒/权限，与 dashboard 锁栈分别判；若疑似产品死锁，停止本轮更改并申请产品根因计划。禁止把宿主放开网络或凭据当作修复。

4. 仅在原节点仍无 call、诊断确认长阻塞且无自然进展后协调有界停止。先保存 supervisor/child 状态和追加 poll 的第二独立快照，核真实命名空间 /proc/<pid>/status NSpid、PID namespace inode、cmdline、/proc/stat starttime、父子、PGID、sid，检查两把原锁 inode 的真实 holder 与当前片。session 15034 是调用句柄，不能作 PID。优先由原 owning shell/进程控制器定向停止且收割；跨命名空间须映射精确 NSpid 链/starttick，若映射不可见，向原 launcher 的受控管理入口求证，不凭 pid/pkill 名称猜测。原 supervisor 收到子返回会自动启动下一片，因此如需终止整波，先对经验证 supervisor 暂停调度（例如定向 STOP 并确认 stopped），再向隔离的实际子 PGID 发 INT，10秒后 TERM，5秒后 KILL 仅限仍是同一组；最后对 supervisor TERM+CONT 或必要时 KILL，验证子孙清空、两原锁可重新取得，无系统性 kill。若仅需停止卡片且可以在原环境安全继续，则只停止确认的片组、让原 supervisor 收割并继续，后继不得并行抢锁。不伪造退出/JUnit，未记录终态标 interrupted/incomplete。

5. 仅在诊断证明哪个最小环境条件可正常运行、保持既有安全和真实测试入口后，登记新 sibling 波次。重放整个受影响 standard-02 及原未启动/中断分片的原 selectors；复用原 manifest/node SHA、原 HEAD 软件 EGL 与双锁、无云硬件、独占临时根及 DB，重型 UTC 单项独占不采用短诊断超时。已正常完成原片不重跑，standard-01 的 TMPDIR 后继单列。若需对共享 suite launcher 或产品作未证明的修改则先另立计划。保存每片 launch/terminal/完整 phase/JUnit；冷读原片、继任和对照分开，原始5191每 node 恰属一个终态有效分片，未完成单列，严禁将原卡片的 setup passed 作为测试通过。

快照末次时标、进程身份及输入 SHA256 见 [plan.json](plan.json)。
