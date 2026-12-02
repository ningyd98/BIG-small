# pytest 临时 case 目录的链接别名与回读恢复

gpt-6.2-astra · 仅计划

1. 原 R319 standard-25-exact 的 pytest 终态0、唯一JUnit节点 PASS；在其后 inspect 的单例解包 ValueError，外层退出1。当前真实 packet 与 sidecar 内容相符。宿主 lstat 证实 pytest 的 _current 指向原 namespace 内的绝对 _0 路径，因此宿主直接 glob 与原 namespace 的匹配数量可能不同。固定原 stdout/stderr/JUnit 和宿主物理 packet 路径与SHA，宿主若封存到私有 cache 则逐字节核对，不动原证据。

2. 只调整两个开发读取器的 case 选择与恢复入口。R319 在真实基准目录内从目录层枚举，选 case.parent 为非 symlink、规范编号的实际 case 目录，最终文件为普通非链接文件；protocol 的两个通配结果分别检查 case.parent.parent 即实际 pytest case 目录，并验证中间 attempt/new-failed-allocation 与结果文件也非链接。保留前三个已固定编号的精确路径。仅允许已知 _current 便利链接指向该同名编号 case；跳过该链接并记录映射，不跟随任意目标。规范真实路径要在登记 basetemp 内，必须恰一件。零件、两件真实编号目录、越界或额外链接均报错，禁止取首个或按内容哈希吞并两个真实 case。

3. 离线小目录反证：一个编号与其 _current 别名应返回编号；无编号、两个真实编号（哪怕字节相同）、中间链接/逃逸路径均须拒绝。取真实旧 exact 的 start、terminal、selectors、JUnit、phase、sidecar 与原 mount 只读重验所有原 inspect 断言；同意在新 sibling current-5191-full-regression-fixture-path-alias-01 写 readback，不在旧 exact 补写 verified 文件，更不能重跑已成功的 pytest。新 bwrap 使用原 mount 的精确只读见证映射或宿主先封存物理文件、核 original/sealed hash；不要在新 /tmp 假设旧 _current 可用。核对后仅在新 lane 启动此前未跑的完整 standard-25（166项），保留原独占 EGL 双锁、私有 sink、command_id、隔离网络和原验收。

4. protocol 本次快照记录见 JSON：已通过 pathfix-preflight，初读 DEST 已创建但尚无 exact/terminal，不能宣称发生过同一异常。再次只读核对 live 状态。优先让原 launcher 自然收证，不热改已加载模块、不并行抢锁。若原进程未启动可采用更正读取器；已活跃而无法切换就保留它的全部原始输出，若恰在 inspect 因别名失败，则按 R319 同样读取已完成的5个 exact，不重跑已成功 pytest，再在新目录补完整193项；若原 full 已跑仅补冷读，如独立异常则先另作计划。保持原 R07 产线真实内锁归属、外层原 EGL 锁以及11证据映射。结束时独立核对两个完整分片 JUnit、输入与回执，并分别记 pytest 终态/读取器终态；无改产品、无新增云或真机。

原始终态、路径映射、宿主 packet 和输入 SHA256 见 [plan.json](plan.json)。
