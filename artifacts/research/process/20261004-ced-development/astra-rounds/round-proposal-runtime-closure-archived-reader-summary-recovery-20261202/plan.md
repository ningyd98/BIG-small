# 四份归档 reader 回执的离线汇总恢复计划

gpt-6.2-astra。当前提交 48ab8e9587b5ec6e90c64b482fd6500e21ecc02a。

## 原失败与定位

- 归档读进程退出 1，无原 terminal.json。原 traceback 指向 main 在 measure 返回、源 DB 哈希复核完成后调用 package_provenance(archive.SHADOW,manifest)。第 185 行以已 resolve 的绝对 location 对相对 root 做 relative_to，抛 ValueError。四份 JSON 均已先落盘。终态聚合的失败独立于 getter 返回，两个原 UTC 节点各自原结果仍无结论。

## 离线报告恢复

- 先固定表中所有输入，另建独占恢复目录；读取原 .exit、.stdout、四份 JSON、脚本、冻结 manifest，核实原 terminal.json 缺失。禁止向原目录补写 terminal.json 或修改旧退出码。本轮只允许一次标准库离线汇总，读取预算 30 秒、单进程、无产品包 import、无数据库打开、无工作负载重放和网络调用；避让 G3。

- 独立检查四个唯一 (category,read_number)，每类恰为 1、2。两次均应有相同 input_sha256、长度、修订、对应规范输出 SHA 和 output_matches。逐行核对 starts 与 returns、dispatch/local_reader/domain_codec 各 1，bootstrap 每次 envelope 77、bootstrap replay 9，supervision 每次 envelope 210、bootstrap replay 4、supervision replay 3。缺键按零解释前区分未采样与已注册 code 的零次；保留原始键和值。计时与调用次数按次报告。

- 结合固定脚本判断 actual_lock_branch 字段的支撑：真实 _write_lock、local reader 进入时 locked 仅有 [True]、返回后释放、_local_scope_for 为 None，域类型/输出内容、源行身份一致等 assert 均在逐份写盘前。报告区分回执直接字段、依赖原脚本执行顺序和 assert 启用的推论；若解释器优化参数未获独立证据，可明确保留条件。任何不一致逐项标记，不能合并为全绿。

## 导入来源的证据边界

- 从 traceback 只可直接定位其报出的一项 cloud_edge_robot_arm/__init__.py 的原进程绝对位置，并可在当前冻结副本上将该路径相对 resolved shadow 转换后独立比较 Git/manifest 字节。prepare 中的清单核对证明历史副本内容，原源码中的 sys.path 配置及前序 assert 只提供间接证据。没有原终端 module manifest 就不能声称原进程全部动态导入的路径/SHA 已验证；后起 Python 进程的 sys.modules、旧 A–E 的清单、可推得的导入图都不能补证。

- 若只需检验汇总路径修法，可把路径解析抽为报告侧的纯路径操作，使用旧 traceback 的绝对字符串与相对 SHADOW，先对两端 resolve 后检查 is_relative_to，再核对 manifest 及拒绝逃逸。仅在恢复目录存放验证记录。这只验证路径逻辑，不补写已退出进程的 provenance，也不改变旧工作脚本。

## 恢复产出与后续决策

- 新报告标明 original_exit=1、original_terminal_present=false、四份源哈希、逐次回执是否一致、原进程全部导入证明状态 UNKNOWN，以及另行恢复报告的状态。四次结果可支持“该归档试次记录同字节连续读取时重复进入相应域解码”，加上导入来源尚不完整的限制，不升格为完整原运行通过/原节点实测次数。

- 本轮 getter 和 UTC 节点新增启动预算均为零。若交付必须提供完整可验证的端到端新试次，需另行由 Astra 规划并获得四次读取预算，只有在 G3 等重任务让出资源后方可安排；即使新试次成功也单独记录，原退出 1 保留。当前不触发自动重发。

## 固定输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-pair-20261202/plan.json` | 10794 | `ca59711d112055edb537ce6a03060253f6d6db85552e2e87d928dd308d808d41` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-pair-20261202/plan.md` | 9376 | `684b6132492492cbd47e8a15e30b1ea9d6d381808e94ce9b291642be78bb39d8` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-pair-20261202/read_archived_pair.py` | 9481 | `ab94748a1aae371aa1fbc9c1788021c8d14d7b5a9392df45407cdb30d72127d9` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-codec-cost-20261202/measure_supervision_codec.py` | 13903 | `fcbf9c51db62bd2e781195572f29d5274ba043a78e119a8e1da50274faaf760e` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-cost-01/historical-manifest.json` | 53464 | `e59e3ae69efdd831a515170081706ae60c396244db16cbbbf2203ce94abb4696` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-supervision-codec-historical-src-01/src/cloud_edge_robot_arm/__init__.py` | 185 | `fee98df345ea72bcb72b2bbc92060a1a9dc578eb1dbd93b4dc16c35aa44175ef` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01.exit` | 2 | `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01.stdout` | 1421 | `b329901bff149675cd414a8c00a9a3d689e6172652cc56555ebe9adf560b01b5` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01/bootstrap-1.json` | 713 | `5d9f9a1df2eb8adf4a0dc2744d73cea40d7be14de902f82ce129089e433ff1ff` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01/bootstrap-2.json` | 713 | `1225c976b2f8f33748dfade30e656ebe8d541fd40fb957eb9cbe259bcfc1f223` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01/supervision-1.json` | 792 | `e958704ec1dafc4ea4e83a4281b10e2b4f6c3ad803316c75e6ab89e4d423c612` |
| `cache/research/proposal-all-tests-sol62-20261130/closure-archived-reader-pair-01/supervision-2.json` | 792 | `a6e6e088b0c07a23fec274fd60ba2d24e10bcbaf35b0f12a98853dbb3583ca46` |
