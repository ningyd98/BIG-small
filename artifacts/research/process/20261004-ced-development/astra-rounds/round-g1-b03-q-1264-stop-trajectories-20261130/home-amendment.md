# CPU 复位的原观察姿态

首个无相机 reset 在0步即拒绝，未积分，原始日志及回执保留。冻结 backend.reset 仅在渲染开关为真时设置 joint1 qpos/有效目标 −0.8；其余原图、标定与保护不变。用既有 brake-physics-replay 的原 home 初始化方法在新 CPU-only 复位后补该唯一配置分支并 mj_forward。再次从头严格比对每一帧全字段，成功后使用既定 25 条分支。追加一次无相机 reset、积分上限保持 7288，正式/在线/硬件仍零。
