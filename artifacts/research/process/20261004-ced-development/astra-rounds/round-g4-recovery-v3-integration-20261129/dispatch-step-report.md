# G4 v3 第二阶段 · 源码归档与独占租约

开发工作树生成的临时 v3 协议包含 32 项运行输入。相对同一检出生成的 v2，新增独立读回器；v3 的源归档另含生产器和读回器两份测试。逐件重算当前源码和归档摘要，结果见 dispatch-readback.public.json。历史 v2 继续按其登记的旧成员验证。源码或归档字节漂移均使 v3 预检失败。

v3 私有采集入口从原 v1 输入命名空间定位 producer/renderer.lock，将实际持有的租约传给 _run_physical，沿用该函数唯一的操作计时器。CPU 对照在进入替代采集器时确认租约身份与活动计时器，退出后检查计时器撤销；v1/v2 继续使用原 wall_deadline 路径。独立临时进程持有原路径的文件锁时，另一开发检出的 v3 在到达采集器前被拒。全部涉及锁的试验均使用临时文件，没有进入原生设备。

公开 API 和 CLI 的 v3 执行门保持在分配前。测试以失败哨兵覆盖写账本、创建输出、获取租约和采集入口，逐字节核对调用前后临时账本，验证两个公开入口均拒绝且未触发哨兵。独审复核 v3 锁路径、同一租约及版本隔离，确认本阶段源码未发现阻断。

## 验证

使用主项目解释器，PYTHONPATH=src:.，python -B -m pytest -q。第一轮四个预期失败保存在 dispatch-red.log。六个定向用例均通过，见 dispatch-targeted.log。扩大回归命令由 tests/test_protocol_generation_sources.py 和 tests/test_recovery_wall_readback.py 两文件组成，选择式为 'wall_v3 or successor or actual_path_wires or wall_deadline or execute_preserves_allocation or wall_readback'，106 项通过、166 项未选，原输出见 dispatch-green.log。定向与扩大回归存在重复。Ruff 检查和格式检查通过。

源码摘要见 dispatch-readback.public.json。既有 18 项真实证据和真实账本沿用上阶段校验。此阶段没有新增真实分配、原生恢复、物理步、曝光、远程调用、硬件或正式试次。第三阶段须先从同一临时尝试验证物理和时钟双判据，再接通公开 v3 分派。
