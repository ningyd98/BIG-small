# 同代 5192 节点终态归账

GPT-6.2 Astra · 只读计划

1. 冻结 generation 1b8818484b665c5153fb94b5d4c782d6b10b1b288c7a8eddea0fa86e19fcc6d0 与 product 5b93a70dc615305771e73e5f395c9bd41c74d6f6。已静态核32个selector的签收SHA、逐片行数与互不重复的全集5192，逐字核同代collection的顺序。真实分法为fixture-order、29个standard、两个UTC；29个standard内含23通用、3专用、08/10/14，所谓“26普通”不能再另加三专用。以全局nodeid（包括参数）为键，同时保留collection和selector各自序号。旧代仅提供冻结清单，不提供任何通过结果。

2. 新私有只读reader以同代固定OUT、已冻结primary_root表与明确的后继映射读取，拒绝跨代、未知epoch、替代路径或任意最新glob。早期read_standard_campaign_checkpoint仅作共同来源校验；其206与分片总数字段不足以构造节点。每次先捕获已封存来源的digest清单，读取期间前后验证稳定，双冷读或必要终态未到则pending。新出现的允许路径初次读取时记录实际SHA、generation/父selector/分段SHA并与独立冷读核对，不对活动文件预填hash。两个只读独立进程使用相同manifest快照，在新私有目录原子保存小型节点账/差异与输入摘要，永不覆盖旧快照，不复制wire/DB/原始帧；现有44924及2883不用探测、信号、重启或调度。

3. 每份类型化transport用对应版本与受限解码器重验stage、整wire/逐件SHA/尾链/EOF、内外wait与原因、来源Git、pytest argv/collected及原node selector。只读JUnit唯一bigsmall_nodeid与原序、phases每项setup/call/teardown；pass要求全通过，skip需真实阶段及JUnit理由相符，xfail/xpass/error单列。经授权的中断例外只对特定冻结摘要/节点生效，匿名残项永不生成节点结果。每行存 generation、node、两种序号、各调用ID、实际状态、最终选用理由、证据路径/摘要和独立验收状态。失败结果可终态，环境不足保持失败原因；重跑保留original_attempt，不按“最新”或“最好”覆盖。

4. 普通23片为epoch01的01/02/05/06/07与epoch02其余18，每片独立原件/终态/双冷读。01/26/27/28实际skip为6/2/3/1；特殊02代的03/04/25按各自真实raw和资源收据核，03两个外部完整RGB-D根缺失保留skip，原特殊01代R413容量失败仍留历史。07两条首轮真实失败保留，R452同代诊断解释32GiB生产前置；当前唯一ext4可用约16.2GB，无合规容量，不重跑、不清历史。fixture-order仅取02实测12；01预检失败不计。

5. 重叠唯一授权：10 的原调用#1–108与standard10-suffix-109-194-development-01的#109–194，两次读取实际原始JUnit/phase/transport/F20的540行18组及SQLite，原#109残项不算完成。14 原193的192个成功和历史一失败来自standard14-r07-development-01，exact5仅为控制；补测standard14-disk-reserve-development-01/standard-14只替换该确切node有效结论，必须核standard14-disk-slot-readback-01四槽唯一解、两真实叶与原16份R07回调证据。03新完整片与原失败片按明示后继规则签收。拒绝一切未列重叠。

6. 08从standard08-scratch-prefix-readback-01绑定原wire，首173完整通过；#174 memory为ENOSPC call失败，#175仅setup为未完成，#176–190未启动。现有45侧件按签收归属，仅前缀38+5可用于前缀成功。未来只允许standard08-scratch-segments-development-01及standard08_segment_config的固定#174/#175/#176–190，经各自双冷读/真实sidecar后按明示关系更新；#174旧失败保留，包括重试仍失败时的双重记录。UTC通过standard-long-development-01/utc-memory与utc-sqlite独立真实产生的wait、R158/R175、Git和双冷读签收，活动/等待一律pending。若目录已出现但暂缺件，输出待验并保留此前状态，不猜终态。

7. 当前对账锚为终态5174/5192，其中5157通过、14跳过、3失败（07两项和08 #174）；剩18为08 #175–190共16及UTC两项。等待出的任何新证据只更新对应ID。覆盖数为具有合格终态证据的不同节点数，原始调用次数和阶段数单列。不把全分母已决误作5192全通过，研发软件、实际研究、云/硬件和外部数据资格分别记录。最终检查完整分区、每个node恰一有效状态、各片↔全局逐项聚合与未验收差集；独立两遍输出规范化逐字一致。

8. 实施后用只读 --snapshot/--verify 对固定证据根显式触发，不等待或启动产品。合成小型负控拒参数化ID折叠、同计数不同节点/跨片、伪造generation、raw hash或wait、只有总数/单份冷读、错skip理由、匿名JUnit冒充成功、错误R175或F20归属、未审批重复覆盖、未知后继、运行中文件变化及只见setup。正控应在现有封存清单复现5174分布；若此时正式新件落盘则另存新快照和节点级变化，无需倒退活动现场。报告未核项及直接原因，不反向编辑任何原件。

## 冻结来源

逐片selector、主来源目录及逐件SHA256列于同目录plan.json。

- fixture-order：12 项，fixture-order-development-02/fixture-order
- standard-01：198 项，standard-batch-development-01/standard-01
- standard-02：187 项，standard-batch-development-01/standard-02
- standard-03：184 项，standard-special-development-02/standard-03
- standard-04：175 项，standard-special-development-02/standard-04
- standard-05：197 项，standard-batch-development-01/standard-05
- standard-06：196 项，standard-batch-development-01/standard-06
- standard-07：181 项，standard-batch-development-01/standard-07
- standard-08：190 项，standard-long-development-01/standard-08
- standard-09：194 项，standard-batch-development-02/standard-09
- standard-10：194 项，standard10-new-generation-development-01
- standard-11：196 项，standard-batch-development-02/standard-11
- standard-12：194 项，standard-batch-development-02/standard-12
- standard-13：161 项，standard-batch-development-02/standard-13
- standard-14：193 项，standard14-r07-development-01/standard-14
- standard-15：85 项，standard-batch-development-02/standard-15
- standard-16：165 项，standard-batch-development-02/standard-16
- standard-17：190 项，standard-batch-development-02/standard-17
- standard-18：139 项，standard-batch-development-02/standard-18
- standard-19：195 项，standard-batch-development-02/standard-19
- standard-20：147 项，standard-batch-development-02/standard-20
- standard-21：167 项，standard-batch-development-02/standard-21
- standard-22：193 项，standard-batch-development-02/standard-22
- standard-23：188 项，standard-batch-development-02/standard-23
- standard-24：196 项，standard-batch-development-02/standard-24
- standard-25：166 项，standard-special-development-02/standard-25
- standard-26：188 项，standard-batch-development-02/standard-26
- standard-27：200 项，standard-batch-development-02/standard-27
- standard-28：182 项，standard-batch-development-02/standard-28
- standard-29：137 项，standard-batch-development-02/standard-29
- utc-memory：1 项，standard-long-development-01/utc-memory
- utc-sqlite：1 项，standard-long-development-01/utc-sqlite
