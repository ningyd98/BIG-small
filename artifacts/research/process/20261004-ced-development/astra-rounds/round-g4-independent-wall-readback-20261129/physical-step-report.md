# G4 独立读回第三阶段 · 动作、帧和物理恢复

历史 recovery-0001 的九个原始动作与九对教师帧逐项吻合。末步为 7047。独立恢复判据从 RESET 重算 7,048 个物理样本，故障起算至末步为 28.862500230904367 仿真秒。原 T5 从教师接管起评价 6,687 个样本，重算的全部结果字段与封存值相同。两种计算采用各自的原始起点。该历史组缺本代壁钟回执，保持原有覆盖 1/200。

另一份完整合成 CPU 夹具有 1,402 个状态、九个动作和同一 episode 的全部帧。读回总入口核对 2,847 条壁钟记录，重算得到 5,605 ns 的脚本计数差，返回 FIXTURE_CLOCK_CONSISTENT、SOURCE_AND_T5_VERIFIED、development_eligible=false。旧真实组和 CPU 夹具分别读回，分别绑定原件摘要。详见 physical-readback.public.json。

## 验证

- 严格核对步进日志的原始载荷与双份物理、执行器数据，复核源文件中六类记录的身份、动作、命令半开区间和终态。每个教师帧复算通道校验，连接前后观察、相机来源、尺寸、场景、时钟、动作与最终帧，检查未完成采图及未成帧动作。
- 读取与信任计划摘要绑定的原规则，沿用原物理恢复算法。单列故障开始至末步的 60 仿真秒上限，60 秒整仍按生产器判据通过。实际开发资格同时依赖预检显式 eligible=true、实际来源的合规壁钟及完整物理证明。
- 原始缺入口和缺证据原因的两个 RED 见 physical-red.log。八项原件改动对照覆盖步记录载荷、命令范围、末条命令、执行器载荷、末帧动作、缺失校验值、未成帧动作和虚报 T5 结果。对照仅改动读入的临时数据。physical-initial.log 记录这批验证。
- 独审要求补回原生产器的预分配资格和故障起算仿真上限。physical-review-red.log 保留五个失败；完整同源 CPU 正控的首次失败在 physical-full-cpu-red.log。最终实现允许带脚本时钟的原物理格式 CPU 对照通过独立证据核对，保留 CPU 身份，不提升开发资格。独审终审未发现阶段三剩余阻断。
- 使用项目解释器、PYTHONPATH=src:.，运行 pytest -q tests/test_recovery_wall_readback.py tests/test_protocol_generation_sources.py tests/test_recovery_wall_teacher_checkpoints.py -k 'wall_readback or wall_deadline or recovery_wall or producer_wall_clock or actual_path_wires or teacher_checkpoint' --tb=short。最终 233 项通过、30 项未选，退出 0。Ruff 检查、格式检查和单文件 mypy --follow-imports=silent 均通过。
- 复核计划基线的九项输入。工作树中的生产器自阶段一增加独立读回入口，差异仅为该入口，其他八项字节与原计划一致。终审与交付源码 SHA256 为 7c773c25680c0bc47600c51251fda79173ebf729a9f3606661c72f5485890cd2，测试文件为 1cae2453566eba7173e14b0f6f2deb94500edd02d16f19b615db43784305c5d5。

本轮仅验收离线读回软件。真实 allocation、新增恢复、物理积分、曝光、正式验收、硬件与外部模型调用均为零。当前 v1/v2 执行流程与原结论保留。未来 v3 接入及实际启动条件另行核对。
