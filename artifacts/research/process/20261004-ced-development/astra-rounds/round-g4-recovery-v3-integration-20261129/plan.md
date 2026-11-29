# G4 RW3 版本继承与开发恢复资格接入

模型 gpt-6.2-astra；基线 a43d430d02a8a3645f749e841b5a90a6c9f9db69。

## 问题与冻结证据

基线只支持 v1→v2；_generation_inputs 对直接执行的版本核当前 source/env，preflight 仅容许一层 predecessor hash；execute_recovery_once 未使用开发 wall lease 与独立 reader。已有 source pins 未覆盖新 recovery_wall_readback.py。先前 CPU 物理+时钟软件验收不代表新版本已获准实际运行。核实原 v1/v2 内容摘要分别为 66570b912ba08e0924e4cbe31098be9df7f1f02ed43548b131f65b2695ded724、4944004b4804cf2b9f403be1981b6ca1228889b53a6c434f39b60f50a2515db8，与原文件 SHA 分列。真实 v2 头绑定六 payload、24 份旧 source archive 和 18 个既有证据文件（含 allocation）；已逐项核对。首组真实 result 为 PROVEN，1/199/200。绝对权威目录在项目主目录，开发检出里的同字节副本不能当祖先；不要回退主目录或请求重写原件。

## 阶段一 RED/GREEN：祖先与账本

先按 tests/test_protocol_generation_sources.py 的前任 CPU fixture 构造原目录 v1→v2 与已消费 ordinal，调用原 prepare_successor_generation(v2,fresh,expected_predecessor_hash=...) 留预期 RED。新增且仅新增 v2→v3；分层验证原目录、两级内容 hash、两级原文件/归档 SHA及内容、六 payload 字节、归档路径/成员全集、18 证据根的文件集合与摘要、可选 pool_source 条件、原始 config/seed2026100507/3260行/200分配/历史闭合。在真实目录读取祖先，针对 CPU 测试使用自己登记的临时 namespace。区分归档原件验证与直接运行当代 source/environment 核验：v2 现行源码漂移照常拒执行，但经验证的旧 archive 与 reviewed v2 hash 可供生成 v3。禁止通过全局跳过 drift 完成迁移。v3 只有唯一 protocol_directory、明确 direct v2 与 origin v1、两级绑定、开发 D/S 合同、归档及新环境，不创建本地 pools 或 allocations。使用原 v1/allocations，按三个已验证内容hash的精确集合逐份读记录，核同 assignment/ordinal/output 与 result 身份，拒未知hash、重复目录/输出、跨配属结果、间隙、缺 terminal 后续及 PROVEN 后续。孤立的已消费未终结 ordinal 计已消费。preflight 0001/attempt1、2 拒绝；0002 仅前置。CPU 篡改错 v1/v2、复制命名空间、源/档/旧证据增加/删除、伪第三hash均保留具体失败。阶段提交只含这一软件子集及验证。

## 阶段二 RED/GREEN：源码锁定与实际入口

新增 v3 专属运行 source 集，在原执行链、资产及环境上明确覆盖 recovery_wall_readback.py、其原 _recovery、T5/相机/原执行器与实际 CLI；归档两组定向测试，分别核 runtime 文件、归档字节、成员身份与 SHA。不能借此更改 v1/v2 source 集规则或追写旧 headers。固定 scope=DEVELOPMENT、60s BOOTTIME/原S门、1800s操作窗，formal_wall_accepted/g4_measured=false。execute_recovery_once 按预检得到的真实 schema 与经审 expected hash 分派。只在 v3 分支原顺序单次 canonical allocate 后进入现有 renderer_exclusive 返回的活 lease，再 _run_physical(plan,output,wall_lease=lease)；该调用已安装唯一 outer alarm，不能再嵌套旧 wall_deadline，也不接受用户传 clock/lease/判分。v1/v2 保持旧 renderer_exclusive+wall_deadline/无wall参数路径。保留 preflight 默认、eligibility排除、占用/异常的失败分母和原件、零隐式重试。CPU RED/GREEN 以真实分派和隔离替身检查活 lease 精确相同、未安装双计时器、旧路径、预检不分配、CPU seam 无法授实际权。单独阶段提交。

## 阶段三 RED/GREEN：双证据准入

只在 v3 使用同次 preflight 的可信 plan、唯一 allocation/output 和同源 source。原 _recovery 的独立物理成功和从注入起≤60仿真秒、独立 reader 的 envelope、RECORDED_CLOCK_CONSISTENT、SOURCE_AND_T5_VERIFIED、显式 development_eligible is True、formal/G4 false 全部成立才可给开发 PROVEN。先从完整原件运行独立检查后落最终 result；不要递归 preflight 已消费 ordinal，也不用 result.json 作 reader 自身依据。任一旧摘要/fixture_clock/失败/缺失/零动作/错scope 均拒，保留物理与时钟两侧可复核状态及首因；实际异常不能因后续读取成功改写。总保留字节和账本统计保持原语义。负控同一CPU构造路径测试各层单独失败，验明 CPU 来源不获资格；仅为决策分支注入的全真返回需明确标模拟，不报真实正控。独立复核 id/ledger/result、CPU完整时钟与物理读回、旧0001物理回执不得补写wall。单独阶段提交。

## 阶段四：CPU freeze 与读回

实施软件通过后，依既有 prepare CLI 固定直接 v2 的真实 protocol_directory 和预审内容hash，在稳定、唯一且全新的 producer/recovery-wall/protocol 绝对命名空间生成 v3；生成前检查输出不存在，已有内容拒绝覆盖。若落盘处选开发工作树则在记录中明确其真实绝对身份，不把 clone/copy 当可执行目录。迁移链可跨目录但每条边均需与冻结目录完全一致。禁止通过在主目录运行旧代码来取证。核 CLI 默认 PREFLIGHT_ONLY、source/environment pins 对实际运行解释器、三节点头、原证据清单与首组 18 SHA 不变；仅0002 preflight，保留 actual_calls=0 与 1/199/200。禁止对真实账本使用 execute-once 或测试分配。CPU freeze、独审和交付分别记录。真实父目录/环境/历史若不满足前置，保留实际错误并继续独立 CPU 验证；不要伪造成功或改旧协议。

## 预算、归档与停止

仅 CPU 临时夹具、纯准备/读回和独审；本轮真实 allocation、物理/仿真、renderer、曝光、模型/商业/远端、硬件、正式与真实0002全部为0。首次按所处阶段保存预期 RED、GREEN、精确命令/退出码、源码前后 SHA、分阶段 commit 与核对。CPU 选择 wall_v3/successor/actual_path_wires/wall_deadline/execute_preserves_allocation 及 readback 套件；针对 render/step/真实账本写入设置 fail sentinel。独立复核错误版本/祖先被调包与无物理时钟PASS的拒绝。范围限定于 protocol_generation.py、已有 CLI 仅在确需版本路由时、相关 CPU 测试和新轮产物；旧 raw、旧档案和原账本均只读。非预期失败或范围变化先交 Astra。后续真实0002另行满足具体唯一assignment/output、审定v3 hash、源/环境/磁盘、可用D域、全局独占/主线程alarm、配额与独审放行。时钟平台正式门、G4正式统计均待后续。

## 复核输入 SHA256

- `ea21219b1cb98b7520526457211d4ff2dbfaf5a9311451897351a56b911276ba`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/generation.json`
- `9a4f804aef2b9ff77b16dfe1114649ae0d8693aaa848f850680d97e6527e888c`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/duration-fix/successor/protocol/generation.json`
- `ea21219b1cb98b7520526457211d4ff2dbfaf5a9311451897351a56b911276ba`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/duration-fix/successor/protocol/predecessor-generation.json`
- `5dd08d0e57660c49044b321820d5ee83d52e6f1c026c494bbaae85eb31fe93db`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.md`
- `5b5f47a9f455e3731e58e14092252cadda4f97369aee2a167ccc3d354a9a8450`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.json`
- `ff15f570b405a9b9f8b09ba371f65061d8f10f2b490c637904869b332ebe9f5e`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-independent-wall-readback-20261129/plan.json`
- `41db73ed9cffd87c0c7339f8c2894599aa45a8d2f70d9a267013ca74faa217f1`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-independent-wall-readback-20261129/physical-step-report.md`
- `d8718ae002c61340963bbc3c395fc53c96d99d854ed4487b78d2fd974d4b7db7`  `src/cloud_edge_robot_arm/research/protocol_generation.py`
- `7c773c25680c0bc47600c51251fda79173ebf729a9f3606661c72f5485890cd2`  `src/cloud_edge_robot_arm/research/recovery_wall_readback.py`
- `aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154`  `src/cloud_edge_robot_arm/research/protocol_evidence.py`
- `012e75c446622270da3db1f7c153716acd6027f8858f8d8609b2b07ddaf54a89`  `tests/test_protocol_generation_sources.py`
- `1cae2453566eba7173e14b0f6f2deb94500edd02d16f19b615db43784305c5d5`  `tests/test_recovery_wall_readback.py`
- `5596a380df0f027702815d1541b6dfd5c9a64e419d83573b13c6f86ec72cbd2a`  `scripts/generate_rgbd_protocol_evidence.py`
- `03b2d58ba30c3d50c853627b3515dde6210386dc80e47e163640bbb05af975d6`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0001-attempt-1.json`
- `9e0dc35d98acd8ed4bc3e152793fde6eeeccfa8afc79474e19538453b6facc4a`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/result.json`

两份 header 的文件 SHA 与内容摘要分别登记。plan.json 中的 v2 绑定覆盖旧六份 payload、24 份 archive 和首组 18 项；执行前逐成员复核，不以数量替代身份。

## 未来实际运行的源码差异前置

实核 v2 的23项运行源码锁定与当前规划检出有12项字节不同，完整路径及双侧 SHA 见 JSON。含后端、相机、运动控制器等。这允许审查开发 overlay、CPU 准备与独立预检；重新锁定摘要不能证明物理或相机语义等价。未来真实运行前逐项审阅这12项及实施后新增差异，记录对动力学、采样、控制、安全、时钟及研究比较的影响与独立结论。存在未决差异时实际停止，不回退、覆盖或重定位主目录来消除差异。

## 分段发布的公开执行门

阶段一和阶段二只开放迁移、只读预检和私有 CPU 验证。公开 execute_recovery_once 以及所有 --execute-once 入口须按已验证 schema 显式识别 v3，并在写入 canonical allocation、创建 attempt 输出、取得 renderer 租约、设置 alarm、初始化设备或启动任何动作之前拒绝 v3。禁止回落 v1/v2 的旧执行或 PROVEN 分支；v1/v2 的既有行为照旧。各阶段提交前，以临时账本和设备 fail sentinel 对两个公开入口实测：拒绝后账本字节、目录成员和设备调用计数均不变。阶段二 lease/alarm 验证仅从私有 CPU 路径进行。第三阶段先在关闭门后完成双证据决策与 CPU 正负控验证，通过后才接通明确的 v3 专属公开分派，再从公开入口以临时独立夹具验证失败保持与双门执行；未通过则保持关闭。本轮始终零真实分配、零真实设备调用，完成接线和 CPU freeze 均不放行真实0002。
