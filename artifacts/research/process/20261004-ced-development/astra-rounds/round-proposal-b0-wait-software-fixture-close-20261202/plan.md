# B0 合法软件夹具收尾与冷读修正

gpt-6.2-astra · 2026-12-02

## 原始证据

b0-wait-components-nested-read-01 的实际 exit=1，stdout 证明 software_bootstrap 第134行在测试 events.db 的 WAL/SHM 检查处失败。此次已经过操作ID配对和原生SQLite原件逐字节复制。断言证明当时至少一项 sidecar 存在，不能仅凭该异常区别具体哪个；本轮计划检查时目录仅存 events.db/jobs.db 等，WAL 与 SHM 已不可见。保留原失败目录、实际可见清单及 SHA；不伪造消失文件的摘要。若已有失败当时清单则额外保留其真实双sidecar证据。原生源库与 cold-copy 的两份 SQLite 哈希分别比对。

## 根因

runtime_source.__wrapped__ 返回一次 yield 的 pytest generator；正常执行至 yield 后 SQLite 分支调用 events.close()。当前 finally 对真实软件lease执行 release 后调用 factory.close()，GeneratorExit 在 yield 位置终止执行，普通后续语句被跳过。此处源码并非 try/finally。原 WAL 断言发生于进程仍存活且 repository 对象被引用时，事后 sidecar 消失不能替代正确收尾。

## 限定修复

只改研究脚本 software_bootstrap 的 fixture 生命周期。继续使用原工厂、真实 SQLite job/lease/attempt、capture、reserve_plan、revision=3。以原租约身份 release 恰一次；必须在 finally 内正常推进 generator 一次并只接受 StopIteration；意外再 yield 或异常为真实失败。安排嵌套 finally，保证 release 异常仍尝试正规关闭；仅在正规收尾未关闭且异常离场时，对本夹具持有的 events repository 作一次受控关闭，避免正常路径重复调用或丢失原始异常。保留可验证的 release/close 计数或原对象委托回执、closed handle 的公开可观察结果和租约终态；不得依赖 GC、sleep、手动 unlink、重新打开写连接或更改 WAL/checkpoint 策略。正常收尾完成且两个 sidecar 都不存在，才用原 immutable/query_only 入口；保留完整性与原测量门。

## 执行与验收

使用不与此前目录重名的 b0-wait-components-fixture-close-01/-02，每个新进程各用独立的合法软件小行和 native 字节副本，stdout/exit/result 分开写。两次串行，并与后继 G3 冷读和其他性能实测错开，保留第一次和第二次历史失败。检查本次调用生命周期及复制前后原始 SHA，309对通知、32步分段、8次采样、原双进程门槛和错误传播沿用原计划。记录不同进程的可复现静态字段与各自真实动态耗时，任何异常留存后另轮。仅限本地软件与已关闭数据库读回，零新增物理、动作、付费或产品变更。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `537f74c83b02f0ef77523591ed20ce37dfac92506c2a8331d0b3179c3ab5f32f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-nested-operation-readback-20261202/plan.json`
- `fc12e49a60cc6e56bae0dbf90896ef9a0d06c47306b1cf9552bfa79382d86f39`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/plan.json`
- `7b169bdbd3a3a916088a0f513b3280bb6e7288360fe955dd17eaa1e3dd96dc8d`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/measure_original_wait.py`
- `e2c0e9db9aec5426997bd2c615f1838c7625452446e8400319cc266269987de7`  `tests/test_visual_worker_runtime.py`
- `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a`  `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2`  `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py`
- `6b59bdaceae3b4de3dc2a575dd34ea67c77b47e3f46586401490096303216609`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-nested-read-01.stdout`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-nested-read-01.exit`
- `ba48b375e98778f5fea9f10376b1f15a11d159c5a11e2b41f05d719eb28c2625`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-cold-01.stdout`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-cold-01.exit`
- `fb93045af3d4d13490446ae647e3d1f747650ff8bc9997fc1ce60a3b2532ed63`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-nested-read-01/software-fixture/events.db`
- `94f2c5c891d503bd298976ddb61363d113dda5df5c606ffb34896a0039560f0e`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-nested-read-01/software-fixture/jobs.db`
- `aa0b9fe58a039e7eb9689f555b9417db07c18d863e8719a9e89c3e86bb0b6d71`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-nested-read-01/cold-copy/events.sqlite`
- `8ea9e8ae0d1d6dd1df876658648fa582cb190f95c68169613ecf2ce043bb73d8`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-nested-read-01/cold-copy/jobs.sqlite`
- `aa0b9fe58a039e7eb9689f555b9417db07c18d863e8719a9e89c3e86bb0b6d71`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/worker-runtime/pilot-run-2b5215a9125143b1bc6490afecc4b39b/events.sqlite`
- `8ea9e8ae0d1d6dd1df876658648fa582cb190f95c68169613ecf2ce043bb73d8`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/worker-runtime/pilot-run-2b5215a9125143b1bc6490afecc4b39b/jobs.sqlite`
- `654bdf6393afb4dddbd336e8d6e208a7adf7d7ca33ba738cb9051993f54f5011`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/allocation-ledger.json`
