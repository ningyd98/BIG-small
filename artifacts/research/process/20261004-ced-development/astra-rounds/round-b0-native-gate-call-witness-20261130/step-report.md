# 后继角色首个 CLOUD_RETURN 同调用留证

原正常 worker 的首个原生门现随原门行记录 first_call_witness。它记录原 now、帧与标定、给 action 和 facts 的两次状态、原 facts 摘要、原合同及步骤、实际回复 SHA、草案来源帧与角色、运行策略。沿用采纳时已读的 owner，随后使用原路由已读 publication 核对身份、revision、generation、checkpoint 和完整 publication；尚未返回路由时保留未知，发生错配时保留 false。匹配表明两个已读快照相同，其间未经采样的外界状态不能据此证明。新增字段仅用于证据，原 verdict、route 和固定周期继续按原流程执行。

保留历史原门 UNKNOWN。在独立记录替身中，正常 run_worker_online 走原门；单独延后 1 ms，或单独将第二次 TCP x 增 1 mm，得到不同证据摘要。后一项得到 states_match=false。错 owner 单列；五次 CPU 对照调用顺序相同，均只走一次固定周期初始化。仅替换原 validator 为 VALID 且路由 CONTINUE 的软件正控到达下一前置检查，未执行该检查或任何动作。三项原入口回归通过。两次独立 Python 进程读回字节一致。CPU 输入用历史开发帧及原本地语义，固定周期为替身控制变量，测试时刻仅供替身使用。

role.json 比对原四槽角色登记的全部设备文件，只有 execution.py 摘要变化。历史探针保有旧角色身份，后继角色实际探针数零。本轮没有作业、付费请求、原生积分、曝光、签发或 B03。后续真实切片需要用户授权后继角色及同域采集。在 5 秒/10 mm 条件下仍需独立几何执行误差界及活动工件未来运动界。当前见证不能提供这两项。

## 冷读复现

从开发工作树运行，解释器使用主项目 .venv/bin/python，环境 PYTHONPATH=src:.、PYTHONDONTWRITEBYTECODE=1。分别运行同目录 check_call.py、check_role.py，并逐字比较 readback.json、role.json。既有 CPU 测试为 tests/test_visual_worker_execution.py 中 worker_adoption_preserves 和 source_route_cannot 两种选择式（共三例）。计划内基线固定输入和后继交付哈希分别见 plan.json 和 manifest.sha256。
