# G4 独立读回第二阶段 · 故障时钟

已封存 CPU 正控的 BEGIN 下界为 26 ns，TERMINAL 上界为 117 ns。独立读取原计数得到 91 ns，故障截止为 60,000,000,026 ns，操作截止为 1,800,000,000,000 ns。操作离开上下文的最终时刻未归档，保留未知。该例有两个物理状态、一个执行器快照、零个动作。读回返回 FIXTURE_CLOCK_CONSISTENT，物理证明和开发资格均未通过。

读回器核对两个开区间上界、计数来源、同一时钟身份、前一读数与故障注入前定时器收紧的合法间隙。原故障事件和物理、执行器记录给出应有的检查顺序，覆盖教师接管时的同一步重复观察、动作和采图前后检查。零步动作须是最后一个动作，结束后直接进入终态检查。实际时钟分支另核冻结平台依据与原后端故障机制。各文件共同自洽仅支持所记录的时序；当前阶段不授予真实恢复资格。

## 验证与首败

首次测试夹具在绑定后把步号从 3 调回 0，启动失败保存在 clock-red.log。修正夹具初态后，clock-red-corrected.log 保存 21 个读回断言失败。首次实现对原后端 get_sim_time() 的来源文本漏了括号，clock-initial.log 保存了有效正控被拒的结果。随后四项补充负控先暴露了非法运动终因、故障开始前冒出的 age、收紧区间之外的未登记计数、错误 lease 类型，见 clock-controls-red.log。

独审发现零步动作分支、实际时钟身份和故障机制绑定的问题。clock-review-red.log 保留原始零步顺序被拒、伪造的后续采图被接受以及替换机制后仍通过的结果。已按教师与生产器源码修正，并保留空 namespace offsets 和合法收紧间隙的回归对照。

最终命令在工作树使用项目解释器、PYTHONPATH=src:.，执行 pytest -q tests/test_recovery_wall_readback.py tests/test_protocol_generation_sources.py tests/test_recovery_wall_teacher_checkpoints.py -k 'wall_readback or wall_deadline or recovery_wall or producer_wall_clock or actual_path_wires or teacher_checkpoint' --tb=short。217 项通过，30 项未选入。clock-readback.public.json 绑定本次正控原件摘要、实现和各阶段日志。临时 CPU 文件可由测试重建。

开发验证使用 CPU 夹具。实际恢复、正式仿真、采图、硬件、外部模型请求及新增真实 allocation 均为零。第三阶段仍须验证完整动作、帧链、命令与独立物理证明。既有真实恢复覆盖仍为 1/200。
