# Workbench 入队 manifest 时钟核验

## 现场与可证边界

0a2788 原 dry.stderr 在 launch 第283行的全对象比较失败。运行已通过单个 QUEUED、无租约、attempt=0 的断言；尚未构造专属 worker/单次传输。service.validate 与随后 service.create_run 内部 validate 分别实例化 ExperimentManifest，created_at 默认从 datetime.now(UTC) 取样。_manifest 的 reproducibility_hash 只哈希 normalized_config、source_commit、source_tree_hash。原第一份 receipt 和调用前后时间没有落盘，因此仅凭原 DB 不能证明旧两对象的唯一差异或重建旧时钟区间。

## 最小实证

先复核 launcher 与发布 Git 对象。保留原 dry 目录、日志及 SQLite、WAL、SHM、lock，原件不再连接或调度；如需核 SQL，用静止一致副本只读查 job、事件、零 attempt/lease。新私有根、不同 dry seed 或明确分离的新诊断目录，在拒网进程用普通空库 service 实际 start/stop 并确认线程终止，单次 validate、单次 create_run。分别在入口/返回采集带时区 UTC 与单调时标，原样保存两个 manifest、原 draft 和 queued 读回。逐路径/类型列所有差异。双 validate 可先作免费小对照，但不替代最终真实 enqueue。若发现除 created_at 外任何差异，停止并保留新 RED。

## 限定修改

仅修研究 launcher 的断言与诊断收据。严格核原 keys 与 ExperimentManifest.model_fields 一致，剥离顶层唯一 created_at 后全字段逐值逐类型比较（含 normalized_config、schema、ID、run_count、source commit/tree、复现摘要），另用既有 stable_hash 重算复现摘要，校验 job manifest_id/reproducibility_hash、run/job 主键及 job.draft 与原 ExperimentDraft.model_dump(mode="json") 全量一致。两份真实 created_at 均须为 aware UTC，各自落在本次 validate 或 create_run 对应的前后 UTC 窗口；顺序不倒退，允许时钟分辨率导致两值相等，若墙钟回拨则报告观测不可验证，不造时间、不容差覆盖源差异。保持原 QUEUED、空 lease、attempt 0 和 dispatcher 已停止条件。不改业务源码、时间服务、持久 job 或原 manifest。

## 验收与预算

离线变异对照分别改非时钟字段、嵌套配置、draft、漏字段、无时区时间和落窗之外时间，各自在 poll/付费许可前拒绝。新 dry 允许按父计划正常继续，须独立原始 stdout/stderr/exit、零实际外发；原 QUEUED job 保留未认领。仅当新 dry 及其余真实准入均通过才回到父轮单次付费决策，本轮无网络请求/worker 启动。

原件和发布 Git 对象 SHA256 见 plan.json。

## 已完成的预检

工具 3a55f0 的离线对照已完成：1 次合成 POST、0 次供应商请求。最终 check_workbench_admission.py 和 offline-controls.json 的 SHA256 已固定。新 dry 预登记 seed 2026120503、queue-dry-02，保留原 QUEUED。
