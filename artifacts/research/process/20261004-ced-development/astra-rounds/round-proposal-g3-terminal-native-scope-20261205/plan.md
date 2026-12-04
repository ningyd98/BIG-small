# SOFTWARE_ONLY 原生停机采证准入

冻结提交 `f66937194bf08048d746acaa5d14aec987dde043` 的未提交候选。

## 两个审查问题

候选 begin_terminal_latch 在唯一真实 stop 之前同步调用 current_physics_observation，然后才比较 elapsed_ns；一个阻塞的 backend 能推迟 stop。5 ms 仅是观察合格线。bind_source 现按传入预算分配槽，未限制 source_kind；冷读对可选 worker-source.json 仅核身份相等，不能证明 SQLite 作业、租约或角色。原在线试次与验收结果保持冻结。

## 准入与真实来源

首版限定单线程独占、无网络、无硬件、无在线建议或控制权限的 SOFTWARE_ONLY 开发模拟。默认预算 None 保持普通入口；在 setup/bind 前显式选择专用诊断模式和固定 5,000,000 ns 预算，拒绝任意延长。bind_worker_source 若开启则早拒；bind_source 仅可在同一具体 MuJoCo backend、capture、executor、真实原生 model/data 及一次已观察 RESET 后启用，复核原 reset config、scenario、model asset 原字节摘要、episode、clock、完整源码清单与预登记只读输入。bind 完成前/出现 reset 或源漂移不签 COMPLETE。将规范化 native reset source 原件和哈希纳入独立 sidecar，冷读从登记 SHA 及真实已封存 reset 边界核对，不仅比较两个自报身份；旧软件 fixture 无真实来源只作结构测试。无需造数据库或角色证明。任何 worker-source、ONLINE_CED、混合标签、缺少登记/原件或伪称软件的一方都必须拒绝或记证据不足。

## 安全停机语义

在非关键初始化阶段预分配一个固定 token/快照槽和容量，固定执行线程与同一个 TERMINATION。源哈希、I/O、锁等待、元数据序列化、外部验证均移出 stop 路径。仅在独立、无硬停机时限的纯模拟诊断才允许两次不可抢占的只读测量。已有可验证剩余时间不足则跳过 pre，立即原 stop 并记 GAP；即使剩余时间充足也不声称能防 backend 阻塞。任何业务、真实安全截止或无法证明离线隔离的路径不安装此 hook。不得用信号中断、并发读 MuJoCo data 或增加物理步实现超时。保存 pre/post 实际单调起止及 stop/COMMAND 的测量边界，超预算只作 GAP，异常保留原停机结果，恰一次 stop。一次性退出后原子发布，避免持续写元数据。

## 回归失败的独立修正

transition-regression-v2 是 78 pass/1 fail。被改的 envelope 改变 v3 source_digest，测试只改文件哈希与 sidecar，未更新 raw-consistency，首先得到 v3_cold_read_mismatch。保留该副本作为完整性拒绝。另为 physical-change、late-operation 两例各建全新测试临时基线，用冻结 v3 函数从改后的 envelope/records 重新生成 consistency 和依赖报告，拓扑顺序重算所有引用哈希后才测深层语义拒绝。先独立断言重封后的基线能通过 v3 独立重算比对，再要求确切深层拒因；不可放宽 reader、删哈希或改任何真实原件。

## 验证与验收

先锁本轮输入、保留原 XML/stdout。分别测试 ONLINE_CED 和 bind_worker_source opt-in 拒绝、默认路径无新增读、嵌套或换线程拒绝、reset/asset/source 错误、伪造或混入 worker 元数据拒绝；预算边界、超预算及抛错仍只停一次，耗时回执诚实保留。用受控延迟的离线测试明确记录同步阻塞的事实。原 v3 全回归、软件负控过后，仅在独立新目录启动一次无网隔离 MuJoCo 开发验证，固定资产/源/场景，外层有限 watchdog 仅限整项止损，记录真实 pre/post、同一步、零额外积分和真实 stop 返回。独立双冷读绑定全部原件，两份结果一致才签 SOFTWARE_ONLY 终态转换。训练、研究正式接纳、在线角色包、现有 v3 判定、v4 consumer 均不在此轮；新计划外失败留证另案。

## 输入 SHA256

- `5d8a714712d413710aacab62da24ee9eeaa20d2b18c99bc7abf3193e0b5f975b`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/src/cloud_edge_robot_arm/research/terminal_transition_v1.py`
- `654ee2a1393ccf3a55da0fd51f5e81859cf6d5b98ebc8429998233c77c5ecba3`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/src/cloud_edge_robot_arm/vision/execution.py`
- `43413d6a79bf37d686ba59132daf594dc0de7b4160879073dfa772dcf742b103`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `89bf252edc4b4420e32e86dc62f0c50c4a3fb2f31bfd859ab25aa7cd8c07dceb`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/tests/test_terminal_transition_v1.py`
- `cac38887f91d66a4abf5cec565ad999c9b7b2878f775c8ec53f6ef6212999df8`  `/tmp/bigsmall-g3-stop-transition.Vixthv/runtime/tests/test_visual_raw_recorder_v3.py`
- `a638a7cb024b9632f8f4edc098ab1de125c3d5c0646205ce7cb7c1ad394fa944`  `/tmp/bigsmall-g3-stop-transition.Vixthv/transition-regression-v2.stdout`
- `d7b3846289f774707341a46fb2668fcf37b38ee3f7524064f56622e6e4b3012e`  `/tmp/bigsmall-g3-stop-transition.Vixthv/transition-regression-v2.xml`
- `6540a13b2b06300ae399914ec473a74cded1422b163cc76c2ab345d6d427b07b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-terminal-latch-evidence-implementation-20261205/plan.md`
- `90f7bd9e0326f419bfafbe7c2d7d6eaeba2eb70d8af0f3388c95392cc54f3bad`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-terminal-latch-evidence-implementation-20261205/plan.json`
