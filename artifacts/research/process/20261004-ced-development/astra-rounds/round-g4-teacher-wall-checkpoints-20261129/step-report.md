# G4 教师动作与采图检查点

输入已逐项核对基线 789bbc17 的 Git 对象和 plan.md 摘要。真实教师入口新增可选 execution_checkpoint。初帧在已有完整动作帧之前由 recorder.pending_observation 保留。后续采图成功时先登记完整帧再做 AFTER_CAPTURE 检查。AFTER_ACTION 与下一次 BEFORE_CAPTURE 拒绝时保全已执行动作；动作观察器原有顺序和结果身份保留。

纯 CPU 验证使用项目解释器，PYTHONPATH=src:.，参数为 -B -m pytest -q。首次只运行 tests/test_recovery_wall_teacher_checkpoints.py（--tb=line），退出 1，9 项缺参数失败、1 项默认调用通过。GREEN 追加 tests/test_rgbd_teacher_smoke.py 的 test_teacher_recorder_keeps_only_contiguous_same_episode_execution 和 test_teacher_recorder_does_not_self_verify_script_completion（--tb=short），退出 0，最初 12 项通过。独审发现采图中断默认处理可能改变，已将检查回调的异常保全与原采图异常处理分开。最终同命令 16 项通过，退出 0。包括省略/None/启用检查回调时中断、拒绝后下一操作数为零、已发生动作及观测身份保全。独立回读接受修订后的 CPU 子集。新增测试 Ruff 检查通过。

## 阶段结论

教师源码 SHA256 为 3244d7d14ccda8654f926abee83dc1ac9559db7aeca4ef7909a4ed131b36d3e9，新增测试为 d08fec3d4d6e602306994a3691888cfabddf4d0541b6e714df9bf12501ab6a06。生产器尚未传入真实时钟回调。故障 BEGIN、步进与终态检查、同一截止的回执和账本迁移仍待接入及验证。开发与正式实跑、硬件、曝光、积分、模型请求均为零。
