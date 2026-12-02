# G4 CPU 诊断导入修正

Astra 规划。独立 CPU 诊断因误导入 MuJoCoCamera 退出 1。源码第59行定义 MuJoCoRGBDCamera。只修正临时诊断。生产源码和 fixtures 零修改，无实际渲染、物理、登记或正式研究。

1. 固定原 worktree、根 .venv/bin/python 及父计划 PYTHONPATH，重新核对输入散列。

2. 仅在临时诊断中改用 MuJoCoRGBDCamera 与 MuJoCoSkillRobot。通过 CPU 替身调用原 _render_pass，无 meter 时成功分支只调用一次替身 render 并返回同一标记对象；异常分支只调用一次并传播相同异常实例。

3. 无 _training_approach_context 的 approach 须按源码调用 _move 一次，核对动作名与所有实参、返回身份；在新进程核实 G1 runner 调用前后均未加载。保存诊断脚本、stdout、stderr、exit。

上述 CPU 转发断言全部通过并保留 RED；父计划正常登记可独立继续。新失败留证另行规划。 输入 SHA256、cwd 与解释器见 plan.json。
