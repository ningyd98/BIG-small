# 原状态复演首次失败

首个全接触 RK4 步的 qpos、qvel 与封存下一状态不符。已在任何接触屏蔽分支前停止，共 1 个诊断 CPU 积分步。原始差异见 first-failure.json。后续核实原生 reset 设置 noslip_iterations=5；初版读回遗漏该设置。
