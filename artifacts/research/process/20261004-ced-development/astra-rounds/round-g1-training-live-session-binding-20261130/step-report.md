# 同作业执行保护与光学会话

两份真实训练交接均通过原 worker-side preflight；新适配器在取得 live 应用这一步明确拒绝：`exact live collection application required`。直接构造原 NativeCollectionApplication 返回 `use the exclusive collection startup factory`。直接在尚未初始化的原 MuJoCo 后端进入 enforce_execution_guard，则返回 `MuJoCo backend is not initialized`。原始输出见 original-refusal.json。没有制造 reset 身份、打开所有者注册表后门或把任意 callable 传成真实资格。

**已完成的接合。** 新代码是运行代之外的管理适配器，导入到已验证的隔离解释器中。run_bound_training_approach 接受原 prepare_worker 给出的交接，核对树内 V2 源位置/摘要，并只向其提供同一所有者已安装的原视觉 session 和刚通过原反馈的曝光读口。它没有创建原保护的第二个上下文。原保护由 NativeCollectionApplication.run_from_worker 在本次 recorder、RESET 和 worker 生命周期内通过 _collection_guard 安装；实际撤销涉及 finish_guard_stop 及可能需要执行的物理制动，不能用一个单独的装卸演示在原生后端证明安全。已发行 V2 仍明确拒绝原生发令。

进入适配器要经过原 _live 注册、进程/线程和 check_active 检查；还要验证两端同一应用、worker、作业库、job、backend、robot、分配摘要及运行代。原生保护必须是该应用的原绑定方法，处于同线程的活跃上下文、原制停范围已绑定。视觉部分检查原 ClearanceEpisode 类型、实际安装的 VisualServoSession、OpenCV provider 及原 Episode.execute 的反馈闭包和绑定的合同/技能。源 PRE 必须属于已由 RecordedExecutor 派发的同一 action clock；只在原 sample 完成 capture、provider.update、Shield 和本地 CLEAR，并产生新的同刻帧和编码器记录后，才提供给 V2。回调正常或异常退出均恢复原 sample 并使曝光读口失效。

**零动作能验证的部分。** 每个真实交接均运行八个明确标注为合成的条件。记录夹具执行原 _collection_guard、原 enforce_execution_guard 的绑定和退出逻辑，以及取自原 Episode.execute 的实际 sample 函数体；用假帧和记录型终止效果替代现场动作。原 _live 注册表从未插入夹具，原 owner guard 方法绑定到未发行实例只用于验证对象身份，其实际现场检查从未被记为通过。正控读回单个反馈；任意 callable、错误所有者、错步、重复帧、Shield 拒绝、换 episode 和替换采样函数均拒绝。记录型终止作用域共留下进入、记录制停、离开三条事件，均撤销 guard，外部持有的读口关闭。该测试没有执行真实制动或验证现场时限。两个独立进程的最终结果摘要均为 d061cfb03ff12b8d4a02fd1812251b80e0ffb86dd1bceaec37f83f7ee6f32922。

**尚缺的真实前置。** 原视觉 Owner 的构造本身会创建 SQLite worker/job；原生 collection 有独占启动厂和运行作业/租约绑定。现有两份真实子分配还缺原视觉 Owner 输入 intent_descriptor，以及 Episode 需要的 case.visual_stages_in_order。已用原构造源码所读取的字段与实际子件对照确认。仅补齐两个字段仍不能把两个独立创建的 worker、repository、backend 和 robot 变为同一所有者。实际接合需要经授权的共同所有者发行原任务语义、同次作业租约与 reset 身份，保留原 PRE/FEEDBACK、执行器、100 ms 与制停保护；这些均无现场证据。本轮没有修改旧代或已发三件、创建 attempt/instance、复位、积分或曝光。

从工作树根目录以 PYTHONPATH=.:src、OPENBLAS_NUM_THREADS=1 和项目虚拟环境 Python -B 执行本目录 verify.py，可重新从两份真实交接运行隔离的无动作测试。
