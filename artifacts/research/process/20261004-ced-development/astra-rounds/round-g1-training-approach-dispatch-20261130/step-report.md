# G1 训练专用 APPROACH 调度

两个登记摆放都通过了正常技能入口的合成调度验收。fit-a 在第 2045 个记录时钟步结束，410 次关节命令、256 次反馈。fit-b 分别为 2025、406、254。记录后端在发令后一个时钟步复制命令到模拟编码器，再以原模型计算正运动学。该响应假设只用于检验软件。实际跟踪、接触、图像质量、提前安全制停与抓取结果仍未知。

程序入口是本目录 training_entry.run_registered_approach。调用者提供已独占的 backend、已登记的 role='train'、case、同次 episode_id 及已有正常 VisualServoSession。必须先在该 backend 安装原研究作业的同步执行保护并完成同刻实测 HOLD。仅凭种子不能证明该次作业由训练调度器分配，作业归属与准入由调用者负责。入口本身不创建作业、相机或保护许可；已有保护回调须负责原逐步观测及近面拒绝。应从仓库根目录运行，使用有原 MuJoCo 和 SciPy 的 Python 环境。

入口核对种子、原场景、时钟、命令序列末项与实测关节位置，再从当前 HOLD 计算整条训练参考，检查各轴连续位置、速度和加速度解析界。它保留固定的视觉终点和原 100 ms 反馈门，经 MuJoCoSkillRobot.approach 调用原控制循环。训练子类只替换参考来源。常规实例仍使用原来的控制器；普通 APPROACH 的默认参考为 None。成功按原规则重复终端命令归零，失败执行原 HOLD。预检与轨迹计算必须在单所有者、时钟冻结的交接点完成；10 秒动作计时从原控制循环开始，未把参考编译耗时算入该预算。

两个正控的命令时间戳逐项等于 0、5、10……，反馈等于 0、8、16……，合成编码器独立记录每一时钟步。每次试验的三种序列合并做 SHA256，终端误差来自正运动学。七种拒绝/停止场景外加预置急停均保留，详见 cold-1.json。第 7 步同步保护拒绝与第 8 步视觉拒绝均仅发过两条命令，原控制器当步 HOLD。持续未动导致第 2400 步超时并 HOLD。错误角色、控制时钟、过期 HOLD、缺保护与预置急停均零运动命令。记录替身用 ValueError 检验传播，未重现原独立保护回调的内部判定。

复核从工作树根目录执行 `OPENBLAS_NUM_THREADS=1 PYTHONPATH=.:src /home/ningyd/文档/ChatGPT/BIGsmall/.venv/bin/python -B artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-approach-dispatch-20261130/verify.py`。两次独立进程输出见 cold-1.json 和 cold-2.json。初版记录见 recording.json；原时钟比较及更正见 clock-amendment.json。
