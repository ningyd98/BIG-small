# G4 独立读回第一阶段

新增 verify_recovery_wall_receipt(output, plan)。此阶段只接受调用方独立取得的预检身份；从预期分配目录定位账本，核对路径、原始字节摘要、JSON 类型、journal 连续行号和首尾、三份时钟原件的身份及关联。失败时返回第一个原因和已解析行数。输出中的时间与物理结果保持 NOT_VERIFIED，完整开发与正式资格保持 false。

已核对九项 Git 输入。Astra 在规划时核对了临时反例摘要；pytest 后续自动回收原临时目录。原目录回收前的 13 行读回与最终回归重新生成的 13 行分别核对，公开 JSON 绑定最终重建件，旧摘要仍以原计划为准。独立读取上轮 13 份 CPU 原件，13 份账本与回执封装关系一致。原时钟状态包含 1 个 PASS、8 个 FAILED、4 个 INCOMPLETE（逐项状态见 envelope-readback.public.json）。唯一 PASS 的教师动作数为 0、完整帧数为 0，独立 T5 outcome 为空。封装核对保留所有拒绝，未将时间摘要转换为物理证明。

## 验证与验收范围

项目解释器及 PYTHONPATH=src:.，初始 21 项因读回入口缺失而失败（envelope-red.log），实现后通过（envelope-green.log）。补加输入目录交叉校验后的定向回归命令如下。

```sh
PYTHONPATH=src:. /home/ningyd/文档/ChatGPT/BIGsmall/.venv/bin/python -B -m pytest -q --tb=short tests/test_recovery_wall_readback.py tests/test_protocol_generation_sources.py tests/test_recovery_wall_teacher_checkpoints.py -k 'wall_readback or wall_deadline or recovery_wall or producer_wall_clock or actual_path_wires or teacher_checkpoint'
```

187 项通过，30 项未选，退出 0。独审接受相对于可信预检计划的文件封装核对。阶段二的时钟与截止重算、阶段三的动作和独立物理证明仍待实施。本次实际仿真、真实故障、积分、曝光、正式评分及硬件动作均为零。
