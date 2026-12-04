# Workbench v4 两个新种子的登记修订

## 冲突与更正

直接解析 pools.json：power[84].scene.seed=2026120525（power-0085），power[85].scene.seed=2026120526（power-0086）。保留旧计划、分配与此次拒绝；两个数字不得进入新任务。新唯一指派为 queue-dry-02=1147954733，paid-once=1007387397。两者来自固定标签 aa5eb5ac/g3-v4/20261205/ 加 queue-dry 或 paid-once 的 SHA256 首四字节大端，取模 900000000 加 1000000000，均可表示为有符号32位正整数。

## 已执行的只读核对

针对 cache/research、artifacts/research、configs、data、results、私有 live 入口与 runtime/configs，用 rg --files --hidden --no-ignore 枚举。取名称命中 pool|seed|roster|assign|prereg|registrat|queued|run_manifest|job\.json|case[-_]manifest|campaign[-_]manifest（忽略大小写）的 JSON/JSONL/YAML/YML/CSV/TOML/TXT/PY 普通非链接文件。按 pathlib.Path 排序，逐文件搜索完整十进制数（两边非数字），48836 件均无命中。逐行 path+NUL+文件 SHA256+LF 的累计 SHA256 为 95c64e151e4fbe495cffacec15e3d1cca8d32603718d7aa339f13f6a3f8f933f。此为当前可读登记资料的实查；数据库、压缩清单、由范围隐式生成的分配及并发新增不能由文本未命中推出。

## 运行前登记

实施者在原独占登记锁下复查父计划要求的完整 roster 和生成范围、两数不同、所有已知队列/实验台账与未落盘预留，解析 seed/seeds 与区间而非只做字符串搜索。以旧两数为正控准确定位旧 G4；新两数须零分配；本计划对两数的自引用作为计划声明单列。冻结来源/hash、实际覆盖/异常与物理配置；任一缺源、并发冲突、复查命中则两阶段均不得入队，保留拒绝另案。一次性登记两个 stage、nonce 与 fresh DB，独立冷读，校验 queue/paid stage 无法互换或复用。固定 S01/红块/绿区/PCSC、默认资产与已授权数据范围，不宣称 seed 本身保证物理独立。

## 实施边界

只修改下一执行副本预登记/launcher 中准确两处 seed 和相应验证期望；检查旧模板仍含 0521/0522 和旧 COMMIT，须按父计划先完成新代固化，再运行任何入口。两个新种子不得被硬编码混入旧槽。保留原轮角色最多4次、业务最多一次且目标一条真实 Sol PLAN、零重试、单在途、原端口/角色/计时/安全门不变。原登记和离线队列控制通过后才可按父计划执行真实请求。本轮未创建作业或发起任何请求。

## 输入 SHA256

- `e66288fda1867d64eb21ef07d166d25417e3f96dd0667b50ab91db293a50435b`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/pools.json`
- `ca500fcebf11fff8199ec8fea7c300361e04b0f01e27271c0778fc89ad12c64c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-workbench-live-source-20261205/plan.json`
- `2962a7b67a364ab9820d6960f1106d3efd00eb613ff4d66298e3d9d915adfdc0`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-workbench-live-source-20261205/plan.md`
- `16d65dc6c27aec4fb00cf9ae79e4a0b3bd1e5d7b03abd6337beb6c97dd028a05`  `/tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation_workbench/models.py`
- `65fc357b187eb621a928c3e610fe57c1bcf4696729cb082e331aad90d5637edd`  `/tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation_runtime/worker.py`
- `88ad186aecb796d9889871c01d9d174e35b3f8be9c352c7db8d434d7a0e0a23e`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/run_stage.sh`
- `487316028760a6794dad8089c054f7742f6920beb23d4ea944283d18489b8a53`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/run_workbench_bound.py`
- `cdd9e29b040424703c0a52d1e540dc8dd410d0520b58425f03a94f01890b3b01`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/check_workbench_admission.py`
- `5bae3c8c02c7ec9dd8def2a7783d843cc157d2648160833189f5daae076c5154`  `/tmp/bigsmall-g3-v4-live.aWDESp/live/launchers/verify_sol_role.py`
