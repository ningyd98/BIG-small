# 指定软件作业的 attempt 事务

开发树基线 990e2e6b。只读原工厂重建 fit-a/b 发行身份，核对原角色 registered development intentions 与动作范围 APPROACH。派生带 software-test 前缀的 run/scene 与独立摘要。测试临时库创建两个独立测试 job，均限制一次 attempt。新入口没有创建真实 fit 库、授权登记或物理后端的步骤。

取得指定租约后，SQLite 在一个 BEGIN IMMEDIATE 事务中复核角色、作用域、job/worker/lease、有效期、初始状态和一次上限，再复用原 start_attempt 和两次状态 CAS。关闭在另一事务中复用原 CAS、finish_attempt、release_lease，结果记 INTERRUPTED。上下文异常自动关闭。若进程在 RUNNING 提交后消失，需要恢复方在原过期处理后，用相同 job/worker/lease 显式调用 close_software_attempt；测试验证此恢复路径，未部署后台回收服务。

最终验收中，SQLite 触发器在 RUNNING 写入前注入 ABORT。重新读取到 attempt 0 且没有 attempt 行，租约随后关闭。显式重排后两条连接竞争同一作业和租约，仅一次开启。独立修改测试 batch 或 control_mode 均在写入前拒绝。原 check_component_lease 在 RUNNING、同一活租约及 open attempt 时通过，错误编号、实际 TTL 到期和关闭后均拒绝。另一作业抛出下游异常后关闭，重新调用未再消费。独立进程以只读 SQLite 连接核到两项 INTERRUPTED、两个已关闭 attempt 和三份已释放租约。

首次及最终测试各在新临时库完成两次软件 attempt，另行执行普通 MOCK worker 竞争回归一次（1 passed，依赖库弃用提示一条），合计五次软件 attempt。正式、真实训练槽、硬件、物理积分及曝光均为零。原训练批次未消费。

复现使用工作树根目录，设置 PYTHONPATH=.:src 和 OPENBLAS_NUM_THREADS=1，以项目 Python 3.12 运行本目录 verify.py；普通回归为 tests/test_phase11_1_simulation_runtime.py::test_duplicate_worker_competition_executes_runner_once。软件上下文使用者在返回前可调用原 check_component_lease；这只确认当前软件租约。现场合同签名仍需授权真实作业、同次实际源帧、相机/执行器归属及对应的活动 attempt。
