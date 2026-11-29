# G4 故障注入前的定时器收紧

基线 d8bb07e6，计划七项输入已与 Git 原件逐字节核对。旧公开入口原有 SIGALRM 回归在实施前通过。开发入口从同一租约持有的操作时钟和已封存故障 BEGIN 取得两个截止，向下取整至微秒设置单个一次性唤醒。在设置前后读取原 owner 的 D 时钟。重复调用仍检查截止、句柄和当前计时器，而且不会把既有时限延长。操作截止进入 owner 的 D 检查，信号投递延后时依然检查 END、动作和终态。

## 软件证据

未修改实现时新增定向 CPU 用例 12 项因缺少开发限时器失败，原输出见 red.log。实现后独审指出三个边界，分别为内部采集入口可能接受外部绑定、操作截止较早时的终态、重复设置时计时器已被取消或替换。修订后 28 项定向 CPU 用例通过。故障在操作第 1790 秒开始时，第 1800 秒即拒绝终态；第一次收紧已超期时，已有 BEGIN 保留，测试注入调用为零。计时器取消、延长或改成周期模式后，恢复原设置也不能使原句柄重新生效。

最终使用项目解释器在独立测试进程运行：

```sh
PYTHONPATH=src:. /home/ningyd/文档/ChatGPT/BIGsmall/.venv/bin/python -B -m pytest -q --tb=short tests/test_protocol_generation_sources.py tests/test_recovery_wall_teacher_checkpoints.py -k 'wall_deadline or recovery_wall or producer_wall_clock or actual_path_wires or teacher_checkpoint'
```

退出 0，165 项通过、30 项未选。Ruff 通过。独立回读确认三处修订及 CPU 子集验收。源码 SHA256 为 3195e51c9945ed7085f1727be60cebdf9e409be7a191c3450e702c78362418b2，生产器测试 SHA256 为 012e75c446622270da3db1f7c153716acd6027f8858f8d8609b2b07ddaf54a89。

## 阶段结论

ITIMER_REAL 提供尽早唤醒，Python 在原生调用中可能延后处理信号。正式验收还需独立回执重算、协议账本迁移和真实试次。仅验证 CPU 软件，实际仿真、积分、曝光、硬件与正式评分均为零。
