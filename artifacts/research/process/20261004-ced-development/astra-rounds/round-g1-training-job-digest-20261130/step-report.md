# 训练启动作业与分配身份

原始矛盾按槽保存在 original-failure.json。真实训练 job.reproducibility_hash 现在唯一指向该槽 allocation.json，job.manifest_id 唯一指向该槽 startup protocol.json。生产 worker 先核对 run、scene、seed、backend 和两项摘要，进入原 SQLite 选定作业事务时再次核对 job ID、run 和两项摘要。普通队列不添加筛选条件。合成软件作业由单独类型生成，不能作为训练工厂来源。

原 from_training_startup 检查固定 index 和有序槽，重新从 registration、batch、allocation、已验证 build、端翼资产、标定和角色生成协议内容，再逐字比较。原借用 owner 是协议的冻结输入，保留原字节。使用已验证 PreparedTrainingTask 的 verify_job、borrow_owner 和 verify_current_signing_source 接口。借用视图每次 current/lease 都复核双摘要然后调用原 current；下层仍要求原 allocation SHA 和真实同作业租约。prepare_scene 在同一 job 检查后构造正常 PhysicalScenarioConfig，固定场景、种子、中心、yaw 和质量。原 prepare 子进程从已验证树解析 RegisteredAssemblyBackend，未构建后端。

每次验证只在临时 SQLite 内创建两项 CREATED 记录，分别使用真实发行字段作身份核对，随后删除临时库；记录均未排队。worker 目标与签名方共用的工厂检查结果逐项一致；冻结 owner 的真实资源函数通过 job 段，停在独立租约检查 foreign lease。借用视图的后继返回使用明确的软件替身，只验证视图的委托顺序。跨槽、交换摘要、只换一个摘要、错 run、scene、seed 和错误代际均拒绝。独立运行结果完全一致。单独 SQLite 软件排队反例在查询前各项匹配、仅 manifest 不同时仍保持 QUEUED，零租约。所有验证合计零 attempt、签名、物理或曝光。

现场借用与编译仍需已授权真实作业、活跃 worker/attempt、同源 recorder，并需原 collection 工厂采用本轮构造的固定场景与任务/计划以及已发端翼 backend。当前通用工厂仍创建通用后端并按 job.job_id 生成任务；本轮未替换，现场未验收。历史软件夹具若直接替换生产目标的几个字段来伪造测试身份，将不再符合新生产字段，应使用独立的 prepare_software_target。

复现从工作树根目录以 PYTHONPATH=.:src、OPENBLAS_NUM_THREADS=1、项目 Python 3.12 运行 verify.py 和 sql_fence.py。本轮变更为管理端工厂、专属借用视图、签名前置、训练启动和软件测试类型，以及 worker/SQLite 可选的指定 manifest 参数。冻结件 SHA 由 plan.json 与最终收据核对。
