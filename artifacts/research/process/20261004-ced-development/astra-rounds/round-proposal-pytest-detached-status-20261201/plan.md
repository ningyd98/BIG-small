# 第 22 分片独立状态行与调度交接计划

`gpt-6.2-astra`，2026-12-01，提交 `93779f96023f01edca0bfb6328dff61fa127f544`。

第 22 分片实际运行七个冻结节点，pytest 退出 0，JUnit 七项通过。第 5 个节点 `tests/test_phase12_1_actual_runner_semantics.py::test_validation_uses_actual_runners_but_gates_authority_on_provenance` 在第 12 行开始，120 秒触发线程栈，最终 PASSED 出现在第 52 行。原调度器的同行正则得到六个终态，将第 5 项加入了待重跑队列。原运行耗时 589.42 秒。

1. 核对 plan.json 的固定输入与 resume-022 已关闭的原件。逐个读取 events_snapshot 项给出的 byte_offset 和 length，对原始换行在内的字节验 SHA256；原事件文件继续只追加。将已关闭的 stdout、JUnit 及这 15 个完整事件的原始字节保留在新的诊断证据目录；留存逐文件摘要。继续写入的 attempts.jsonl、其他分片和活跃目录不得整文件钉住。

2. 编写新的独立核对器并用冻结 022 原件重放。完成分片优先从其 started 事件实际 argv 和计划冻结的节点 ID 建立允许集合，按环境固定的 pytest 8.4.2 JUnit 正向编码得到 (classname,name)，保留类嵌套、pytest 参数、方括号后的 ::、特殊字符等。解析 XML 及 testcase 子元素，比对逐节点单射、重复或缺失、suite counts、退出信息和控制台。读取 failure、error、skipped、xfail；仅当日志能区分时标出 XPASS，否则记录 XML 与日志各自可证明的语义。setup/call/teardown 多重报告或彼此冲突均保留并明确复核，不按最后一条覆盖。JUnit 缺失、截断或不唯一时保留原因。没有 JUnit 的历史基线沿用原核验的 1440 行前缀和中断节点。运行中分片只作临时进度。

3. 串行 -vv 输出可补充独立核验：只有准确匹配本次 argv 且处于唯一活跃节点的 nodeid 行，后接诊断堆栈并在下一个节点开始前出现严格匹配的独立终态/百分比，才允许归属。022 第 12 行至第 52 行复核该单一状态。栈内字符串、日志中任意出现的 nodeid、仅有 Timeout 行、已经换节点或多候选均不得绑定。异常时输出待核验节点及所有原证据；不能据退出 0 或百分比填补未知节点。

4. 按单个 (attempt,nodeid) 生成新审计记录，连结原行与 XML 散列并保留原 finished 对应的 6 个终态和错误 pending。对 022 验证精确的 7 个 PASSED、唯一的第 5 项、退出 0、零失败，修正后去重分母新增一个终态，原运行次数保持 1 次。回放其他已完成分片，核对既有逐行结果；增加缺 XML 及只有 Timeout 的反例，验证它们仍属待定。真实失败、缺失和歧义仍进入各自现有复验队列。

5. 选择针对一个待重跑项的无信号交接。旧调度器在所有 priority 分片后才进入 isolated 队列，且 run_shard 第一处动作是排他 mkdir，随后才创建资源或启动 pytest。确认旧调度器的源码和排他行为、022 已经终结、指定重复 attempt 没有 started 或现存目录。核验该节点已由 JUnit 唯一确认通过后，在旧输出根用 mkdir(exist_ok=False,0700) 原子预留精确路径 resume-022-interrupted，写一份明确的 SCHEDULER_HANDOFF 标记，只记录引用证据、用途与新调度器路径；不生成 pytest.txt、JUnit、started 或 finished。当前及后续大分片继续运行。预留仅作用于带此次根证据路径的一个确定 attempt；路径已存在或已有 started 时跳过预留并保留原尝试，等待其自然结束。

6. 在后台独立监看并准备继任调度器。只有原调度器自然到达上述排他目录、确因 FileExistsError 于创建 pytest 子进程前退出，且已核实其身份/退出/最后一个自有 pytest 的自然完成和对应 finished 记录后，才在全新输出根单实例接手。记录旧进程的真实非零退出及触发的交接标记。若旧调度器由于其他原因退出，另记实际原因和未完成节点；不得视为预期交接。若出现活跃子进程则等待归档，避免同时调度。禁止改活跃调度器脚本期待热更新、发信号终止子进程或提前另起一份全量执行器。

7. 继任者从冻结清单与全部已结束 attempt 的修正账本恢复剩余 priority/tail/isolation、17 个 closure 节点和 5 个 docs 节点；保留既有规定的重测与故障隔离策略。对已核实的 022 重复单项给出 SKIPPED_DUPLICATE_DISPATCH 调度处置，其测试状态仍为 PASSED。新轮回放其他已完成 JUnit 时同样按精确节点与尝试去重，不能取消计划中特意对失败的纠正重测。公开记录是否发生实际重复执行、未完成项目、归并前后计数、证据 SHA256 和步骤报告。

限定测试编排、调度交接与独立审计。保留正在运行的分片和原始记录；无产品或研究资格变更。
