# B0 同次调用复用祖先路径对象的候选对照

GPT-6.2 Astra · 9447173fe9052e0cbe15bae6d2a61472bae214ad

## 证据与假设

两个软件进程分别 AB/BA。每次 active 53项实际读取及散列、818次 symlink、1042次 ancestor_item、2084次 ancestor_len、2次 lease。带包装的词法独占中位 8.424/8.294ms，整端包装约增加12ms。只有同源对照中未包装的完整 active 和 owned_wait 才能判定收益。

## 唯一候选

仅在独立导出的候选树中改 worker_owner.pin_worker_source_inventory。函数局部建立 dict[Path, tuple[Path,...]]；对每个已通过原词法规则的 name 仍取 lexical_root / name。以 path.parent 查字典，未命中才构造 (parent,*parent.parents) 存入，避免 setdefault 的急切构造。逐文件以原次序实际调用 path 及祖先链的 is_symlink，保留 any 的首错短路、原异常、原 root 检查、is_file/resolve/containment/read_bytes/SHA 与返回映射。核对特殊情况 path==path.parent 或 path==lexical_root（含允许的点路径）与原 (path,*path.parents) 等价；必要回退原链。只保存不可变的词法 Path，函数返回即释放。保持字符串 join 原样，将 PurePosixPath join 排除本次变量。

## 来源绑定与入口

在等深等宽独立目录导出同一提交/相同范围的基线、候选，仅一个受审文件字节不同；冻结 manifest、diff、解释器、模块 __file__、cwd、PYTHONPATH。核对原公开报告 cloud_snapshot、edge_snapshot、device_source_hashes 及所有实际 runtime binding 源映射，调用现有 bind_offline_role/validate 自行验证，禁止沿用旧的 worker 53项哈希做假。worker_owner 在 REQUIRED_COMPILER_SOURCES 中；每个新 PilotWorkerAttempt 必须自行登记当前树的53个文件，核对此文件对应实际 SHA、其他项一致。在只读清单内未见该文件作原报告的显式键，须以真实派生指纹核对间接引用。若 nominal 探针不适用，仅用正式工厂从各树生成新的诚实软件开发绑定和独立真实租约/源清单，两边均用同一路径创建，公开标记无 nominal 资格；禁止替换旧证据、跳过 validate、patch 哈希或改产品验证器。如果工厂无法合法建立完整入口，只在真实树加真实53项/租约的软件隔离夹具量出局部收益，记 complete active 未证并停止晋级。

## 正确性与反证

先在基线上用保留的软件 worker_owner tests 与窄新增差分用例，记录逐文件/祖先实调的相对路径序列、返回摘要或异常类别和消息、发生位置；候选只有词法对象创建数可减少。相邻同父文件间实际替换父目录为 symlink、换为缺失目录、源文件为链接、同长度同mtime字节变化均按基线拒绝；同内容同mtime以普通文件替换应与原接受行为一致。覆盖 root alias/..、绝对及重复分隔符/反斜线、缺 required、嵌套祖先、原同步 I/O 异常及拒绝后的短路；同次调用和下次调用都重查路径。保留真实释放/过期/取消和源变更拒绝以及5/10/120秒原政策。

## 实际 A/B 测量

两项 UTC 已结束；核验独占与证据，用新前缀、相同 CPU、无网络/无模型密钥、独立真实 SQLite 和 revision3 大记录。A=基线 B=候选。至少四个新解释器分别运行 A1、B1，再 B2、A2；第一对在两树均用同一默认探针顺序，第二对均用 --reverse，避免将探针顺序误作候选顺序。每进程复用原 measure，每个入口12次 direct 加12次 probed，记录逐样本 CPU/wall、空包装、同实现负对照、所有计数、时延正控和关闭状态。改研究 launcher 只为验证和加载双树，允许 candidate 自身 manifest，旧输入按基线核对；先做 import/help/干式绑定检查，禁止收紧旧 manifest 或错误使用旧树。active 原顺序818次 symlink、53读/hash、2租约；WAIT 212读/hash、4租约，其他真实 stat/resolve 顺序与等深基线相同。按 pair 计算无包装中位差；两对 active 各净省≥4.167ms，owned_wait 两对候选中位均≤各自基线，负对照噪声<0.417ms。完整列出绝对耗时、差和对照。未满足即保留实际结果、停止这个候选，不能由词法子计时替代。

## 边界

本轮只计划此一次隔离候选。验收仅软件性能和源/租约等价性，统计正式样本、云请求、物理推进、命令均为零。任何原生验证需在前置通过后按既有独立物理登记及原1:1门另行执行。

## 输入 SHA256

- 60fc458061263ed6362e6471f7e91a55a8841e3697fb1b4de47c2779fa5dbbc9  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-cli-01/run-a/result.json
- 96702f5c4527abbc92eae1f55d16c8e136cb07df7375675530058f7b80d22a5d  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-cli-01/run-b/result.json
- 9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-cli-01/run-a.exit
- 9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-cli-01/run-b.exit
- 9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  cache/research/proposal-all-tests-sol62-20261130/b0-worker-path-parts-cli-01/help.exit
- de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b  src/cloud_edge_robot_arm/vision/worker_owner.py
- 0920e0b726774cd78d5e1e67f4c3d9c3f126f9be7ba74fa0a952f3889d9e37ec  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/role-probe-report.json
- 2c3d8a142239ef4799c60696f179201fcc70bbff3c46f3fcd92434e4248b3685  tests/test_visual_worker_owner.py
- 238b8eaddacff27768d3ee6f997a230621a8f3f306ac54402157c6ed778449ac  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-lease-connection-replacement-20261202/measure_worker_paths.py
- cd1128e2ac03286703ef64406a85ca2ecec352f52f2aa6947de59bd0b08373bb  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-worker-path-cli-20261202/plan.json
- 9fd99cec2d36f1856cc32bdb4af51beb710223478af41b4f072ca995dc9d1b0f  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/measure_live_guards.py
- cb0f8577728b8185382df9bd6456f7333dbaf0f7d50b5077527692a82f6b7793  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-guard-post-projection-20261202/attribute_guard.py
- 77b24e5f4cb2c1e12630e65c6f524daa5a60c7aaadc1c70bfbbef41c8bb1e096  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/run_native_throughput.py
