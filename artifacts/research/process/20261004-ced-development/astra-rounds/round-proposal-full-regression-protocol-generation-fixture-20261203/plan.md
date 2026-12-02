# 协议生成回归中的渲染租约所有权

gpt-6.2-astra · 仅计划

1. 现场三份 result 均已直接核对，原错误原文为 BudgetExceeded: renderer is already leased by another producer，diagnostics 空，payload 仅 execution-plan.json，allocation 已排他写入。测试替换的是 _run_physical 本地回调，三种模式均在调用之前失败。protocol_generation.py:1538 的 renderer_exclusive 先于 wall_deadline 和回调；1284起对 R07/producer/renderer.lock 做排他非阻塞 flock 并把冲突转换为该错误。原 supervisor 全片持有同 inode，现有证据支持测试编排自身占锁。历史 resume-132 JUnit 三个 exact 均 PASS。10–13及15 的独立零退出已保留。

2. 静态检查5191清单的319个 test 模块，直接调用 execute_recovery_once 和 renderer_exclusive 的位置见 JSON，均在本模块。173首次实际调用、188重入拒绝、207错误review提前拒绝、257及697的两个宽断言案例即使在错门失败也可能通过，必须复核这两个实际结果；489/491/493 是 tmp_path 自身租约的有意冲突与重获。CLI 三处均是 prepare/preflight 非 execute。盘点不能排除动态间接调用；实施前检查整片193节点及未来其他调用者原锁来源，scope 仅后继14。两项原绿色但内部失败原因也在附表。

3. 先等旧 wave 真正释放两个共享锁，且原 supervisor/其他 G4 或 renderer 无占用。新 sibling current-5191-full-regression-protocol-generation-fixture-01，沿相同隔离 netns/无凭据真机/软件EGL、固定源、私有DB/TMP。新 supervisor 全程仅独占原外层全局软件 EGL 锁（g1-visibility-pose-repair-20261124/egl.lock）。在相同 namespace 用独立 fd 对原 R07/producer/renderer.lock 非阻塞试取并立即释放，记录两 inode 及所有者，保证没有遗留/继承的 R07 fd。正式调用必须由不变产品代码亲自取得原 R07 锁；预检仅采样，不保证后续无竞争。任何外部持有人、锁忙或路径别名均拒绝，绝不可借用假路径、删除文件、跳过原锁或关闭其他运行。若发现不遵守外层互斥的真实渲染任务，停止本轮。

4. 原三份真实冲突已作负控。另可独立进程、持外层锁并只在受控子流程中让已知 owner 暂持原 R07，再用一个 fresh test protocol/attempt 执行原有 CPU mock 路径，要求相同拒绝，释放后另开全新协议才进入回调；不在同一 allocation 重试，禁止真正物理或云请求。正控：首先运行三个原 exact 节点及两个弱断言节点。独立读回 collector 各一次、speed 0.02、duration 1.0、direction -1.0、raw 第0步及终态，exception 为 actual teacher failed、budget 为 wall budget exceeded、no_fault 进入校验后缺真实证明未 PROVEN，均不得出现 lease contention。两个弱节点需确认新输出符合各自 fake_summary/CPU_ONLY_NO_PHYSICAL_CALL 预期。所有原不重试/denominator/attempted 断言保持。若通过原锁后出现不同产品异常，保存并另开计划。

5. 最后独立新 namespace/输出完整重放原193 selectors，以同一真实外层锁和产品内层租约为条件；原190通过项及新增3通过项对齐，无新增失败或跳过。保留原片和原库行为；两次核验 phases/JUnit/terminal、实际 plan、allocation、payload 哈希及原始原因，按既有5191完整分片替代清单对账。所有结果属于测试开发。

原始原因、静态调用位置及源 SHA256 见 [plan.json](plan.json)。
