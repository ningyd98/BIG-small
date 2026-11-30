# 视觉 Owner 借用与原任务上下文

从真实 worker preflight 取得两个已发行子件后，已恢复可追溯的视觉任务上下文。原训练发行模板的 intent_descriptor 是 type=registered development intentions、model_calls=0 和八技能序列；与 fit 训练预登记、冻结发行模块的 STAGES 以及原 build_collection_contract_v2 所用 action_horizons(use_v2=True) 逐项一致。两槽均能恢复 visual_stages_in_order，APPROACH 是第二项。原角色摘要为 d7c24ddab3a8c7b3f343f2924b48679d6a0f127875fa460a24f3b67ea755fa61。交付将其保存在解释结果中，原子件未声明此角色摘要，不能把恢复的字段当作原签名，也没有把本次范围扩大为八步执行。

**首个实际阻塞。** 分别对两槽调用冻结 NativeCollectionApplication.from_startup，以真实批目录作为协议目录。原 read_protocol 找不到 protocol.json，安全文件读取器返回 ValueError: regular source file without lexical symlinks required，进入 _create 之前停止。用未发行对象请求 borrow_visual_owner 又被原 _live 直接拒绝，未向其内部注册表注入对象。首次夹具把错误类型预期为 FileNotFoundError，原失败和勘误均已保留。

**原生工厂还有不同的身份语义。** 已发行分配要求每槽固定 run_id、task_id、plan_id 和该子件摘要。现有 collection 创建任务时使用 native-collection- 随机 run_id、协议 assignment 摘要；编译合同时以 job.job_id 作 task_id、collection-<application_id> 作 plan_id、protocol.role 摘要作 role_bundle_hash。该工厂另创建普通 MuJoCoPhysicsBackend，而完整视觉净空要求精确 RegisteredAssemblyBackend、原装配、nominal 相机。简单补一个协议文件或将旧 allocation 补上角色字段不能满足这些约束。当前没有证据允许将两套身份视为等价。

**可调用的借用组件。** 管理适配器 borrow_visual_owner(handoff, app, issuer_template=…, placement_registration=…) 在原运行树隔离解释器内调用，仅接受已注册应用。它复用原生 live.worker、repository、job、lease、backend、robot、executor 和原签名合同；每次 current() 走原 NativeCollectionApplication.check_active 和原 vision.Owner.current，复核租约、尝试、任务、场景、装配、图像尺寸及执行器所绑定机器人。在有效期内取用同一执行对象；退出仅撤销借用句柄，不触发原视觉 Owner 构造、finish_attempt、release_lease、状态转换或 backend.shutdown。原 Episode.run 仍负责 reset、终端曝光和 shutdown，因此不能作为借用入口直接调用。本轮未开出具有真实权限的视觉 Episode。

**核验边界。** 两个真实子件在原树上分别完成来源恢复与原工厂拒绝核验。显式标注的结构夹具验证资源引用相同、错 lease、相机视角/分辨率、错执行器/仓库和禁止状态转换；借用结束后的访问拒绝，重复关闭不会影响原资源。夹具没有真实数据库、物理模型或应用注册。现场相机内外参、光学 PRE/FEEDBACK、安全保护和真实租约正控仍须对应作业采集。两独立最终输出 SHA256 均为 595d0ac06e7804d1aec620ee3aee2179256426bfeb212f7c6b6509c7f9d79718。

复核从工作树根目录，以项目虚拟环境 Python -B、PYTHONPATH=.:src 和 OPENBLAS_NUM_THREADS=1 执行本目录 verify.py。原私有批仍只有三份 allocation 文件，无 attempt、instance、复位、积分和曝光。
