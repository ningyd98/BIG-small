# t01 原条件评估器的抬升后验读回

本轮使用冻结生成物中的 evaluate_registered_conditions_v2、该次运行的五个 POST 条件、夹爪状态及原预览评估时钟。两次独立进程输出逐字节一致。原实跑回执继续保留三项 UNKNOWN。

| 原条件 | 实跑 | 加入两项光学事实后的离线读回 |
| --- | --- | --- |
| gripper_holding | PASS | PASS |
| tcp_at_resolved_target | PASS | PASS |
| object_held | UNKNOWN | PASS |
| object_lifted | UNKNOWN | PASS |
| object_stable | UNKNOWN | UNKNOWN |

第 3184 步 ID 8 的有效像素 (202, 114) 与原 float32 轴深完全相等。入口和末端的场景、回合、登记资产、位姿、编码器时钟与原帧对应。196 个抬升反馈和 16 个保持观测的已封存关系均为 held，连续样本的步距至多为 8；末端仍有相容的双指几何及实际持有反馈。末帧与入口的中心高度差扣除两端登记误差后为 106.155 mm，超过原 50 mm 门。跨场景、错帧和错深度在构造事实时即被拒绝；张爪、未升高产生 FAIL，过期和升高误差区间跨越门槛产生 UNKNOWN。

这些判定使用冻结生产方已输出的几何与身份记录。脚本显式加入两项开发光学事实，未给稳定条件提供任何布尔值。上线仍需在实际采图链路生成同等事实，并验证保持期间的线速度和角速度证据。本轮未发起动作、渲染、采图、硬件或远程请求。正式试次与独立评分均为零。绑定输入见 plan.json，逐项状态见 binding.public.json。
