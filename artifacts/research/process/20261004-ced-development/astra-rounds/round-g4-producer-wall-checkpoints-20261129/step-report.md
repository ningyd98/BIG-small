# G4 恢复生产器的开发时钟检查

基线 020ecbc4。开发入口持有时钟租约时，从同一个活后端绑定 episode，在一次实际 inject_fault 方法调用前后记录 BEGIN 与同步 START。步进前保留待执行步号 k+1，检查使用当时已完成的 k；步后、重复快照、教师动作及采图检查都沿用同一 owner。终态在会话关闭之前读取。原 v1/v2 的公开入口继续走原调用方式。

CPU 验证使用真实 Python 注入方法和真实时钟校验逻辑，后端数据、步进、教师与相机使用测试替身，计数器使用脚本值。测试直接读回原 START、终态、逐条时钟记录与步进前控制记录。保留初帧、未成帧动作和已完成步进。独审发现中断与后续写入失败可能掩盖首因。修订后，已注入 START 的 KeyboardInterrupt 以同一异常对象传播。若关闭或单份原件写入失败，仍保存其余独立原件，并在首次异常上登记后续原因。

## 验证记录

使用项目 .venv/bin/python -B -m pytest，PYTHONPATH=src:.。先对 tests/test_protocol_generation_sources.py::test_producer_wall_clock_cpu_path 运行 --tb=line -q，原接口缺失导致 9 项 RED；新增实现后同组 9 项通过。独审负控首次运行发现脚本时钟夹具赋值缩进有误，修正后重现原 START 丢失和后续写入覆盖首因，两份 RED 日志都保留。首次修订后两个测试还要求统一 RuntimeError；按开发路径原样传播首因的约定，更新为对应的原始 ValueError。最终命令与结果如下。

```sh
PYTHONPATH=src:. /home/ningyd/文档/ChatGPT/BIGsmall/.venv/bin/python -B -m pytest -q --tb=short tests/test_protocol_generation_sources.py tests/test_recovery_wall_teacher_checkpoints.py -k 'recovery_wall or producer_wall_clock or actual_path_wires or teacher_checkpoint'
```

独审追加了原始步进日志关闭时被中断的反例。spool-red.log 复现已有首因被覆盖，修订后与关闭错误、单项写入错误在同一个 CPU 用例中验证首因与后续原件全部保留。最终结果见 spool-final.log。147 项通过，31 项未选，退出码 0。两份改动 Python 文件通过 Ruff。生产器 SHA256 为 909031a2a81cde21d793cc05143643b350b05ca5af1d685c35d07b1d7bbbe98c，生产器测试 SHA256 为 0ec4ab689809feb586ce11b689f81272b45bc25481262566eeb7a49f8ac28afe。

## 阶段结论

本片建立开发生产器的时钟检查与失败原件保全。外层定时器收紧、独立回执验证、v3 账本迁移与实际运行放行仍待完成。真模型加载、物理积分、曝光、硬件、在线模型请求和正式评分均为零。第 2 组未消耗。
