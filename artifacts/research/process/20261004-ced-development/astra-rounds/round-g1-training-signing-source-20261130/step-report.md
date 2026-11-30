# G1 训练合同现场来源复核

fit-a/b 各自使用原 prepare 工厂重验发行物，再在临时 SQLite 中创建分域测试作业。真实 check_component_lease 读到 RUNNING/open attempt。两次独立运行合计四个软件 attempt、零现场曝光、零原生动作、零真实 fit 消费、零签名。

两槽原始失败相同。表面标定帧 fadc54fc83d584933d22e72569cf7a6da05b8b3fbbe8e12231177f5c5c1c7abb 在原 build_collection_contract_v2 中被租约采集时间拒绝。对相同像素制作已标识的软件对照，使用测试时钟和无关 episode，原身份与时间检查即到达下一项“缺完整源清单”。试验全程仅提供故意不完整的编译器输入，原编译器未返回 original。这个反例定位到输入帧 episode 被用于构造并再次比较 identity；没有证明可获得执行权。原 VisualOriginalPlan 的 binding_scope 为 SOURCE_BINDING_ONLY。

原 NativeCollectionApplication 的正常入口由当前 worker 进入，核对运行起点与原 job、租约和 attempt，创建同一 backend/robot/executor/recorder，经 require_clean_reset 后在同一实例上 settle 和 capture，tracker 的采集时限与物理步另受检查。编译器使用局部 observation。之后还要独立采集并登记 dispatch 帧与原动作。接口层允许传入帧的行为不能外推为正常路径会从归档取帧。

PreparedTrainingTask.verify_current_signing_source(app) 只接收注册 app。它复用原 owner/lease、装配及录制器检查，绑定原 RESET 场景与时钟、采集条目和反馈。原 captured_feedback 仅含 TCP 和开爪等 RobotState，不含七轴编码器。附加检查使用原相机两遍状态 SHA 及该曝光 qpos/qvel，对照当步七轴和双指位置/速度。现场只读物理观测只用于来源核查；没有传给控制器或策略。合成编码器正控、双指偏差、关节速度偏差、不同 episode 四项均符合预期。只有实际注册 app 才能走到后续合同核对，两个真实测试作业对象均在入口以 exact live collection application required 拒绝。没有真实现场正例。

原工厂通路仍使用通用 MuJoCoPhysicsBackend、S01_NORMAL_STATIC 与 job.job_id / collection-<application_id>；训练固定场景、端翼装配与固定 task_id/plan_id 不相符。另一个待解接口差异是原借用 owner 要求 job.reproducibility_hash 等于 allocation SHA，而上一轮预启动目标要求 protocol SHA。二者应在真实授权发行路径中分别绑定。当前只读检查不会调用编译器、签名服务或派发。未部署新运行代。本轮没有新增在线生产签名通路。

使用开发树根目录和项目 Python 3.12，设置 PYTHONPATH=.:src 与 OPENBLAS_NUM_THREADS=1，执行本目录 verify.py。verify.json 与 verify-final.json 字节一致；输出仅包含来源摘要与拒因。
