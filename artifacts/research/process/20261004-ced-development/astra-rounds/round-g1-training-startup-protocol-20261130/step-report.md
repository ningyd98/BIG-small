# 训练启动协议与消费前工厂

已在统一训练私有根的 startup-protocols/train-supervised-fit 发行协议索引和两份子协议。两次并发首发得到相同索引；原批次、两份 allocation 以及训练登记均保持原 SHA。每个新协议绑定父分配、父批次、登记、统一代际、原装配与标定、原角色及视觉阶段来源、管理适配器源码和任务参数构造代码。协议明确只有 APPROACH 在本项开发范围内。

| 原件 | SHA256 |
|---|---|
| 协议索引 | f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125 |
| fit-a 启动协议 | c195a495d2a09e6cc18ec6f8f2449c2a8cf1ac0f0e8c740c5d128e2d8ee1bcc1 |
| fit-b 启动协议 | f8046ca0e20ae448cf1cdf5c4e6c1fc0d654261b13c24d234a93f20f0f46b93d |

**实际启动准备接口。** 原管理 CLI 的 issue-training-startup 通过权威 worker handoff 派生并原子发布整组协议。prepare-training-startup 从真实私有索引及子件调用消费前工厂。它核验有序槽及父 SHA，在不可变训练树的隔离进程内检查原 V2 合同构造字段、固定 run/task/plan/scene、种子和角色，并解析到真正的 RegisteredAssemblyBackend 类，核验其 __file__/SHA、nominal 视角与端翼资产。准备器不调用其构造、initialize 或 reset。idx、协议、generation、calibration、任务、来源及固定身份均可从真实原件查回。未来授权消费者可通过 g1_training_task_factory.from_training_startup 取得原交接、协议字节和 compile_task 接口。

**原合同编译实证。** 原 V2 TaskContract 构造拆出共享的静态参数函数，普通调用仍在原 validate_camera 之后、原 lease.identity 和 compile_worker_original_plan_v2 之前构造任务。独立进程另用封存的 table-0 校准帧和明确占位时钟直接执行冻结的原 build_collection_contract_v2，不传 lease。真实相机注册校核通过，构造 TaskContract 后在缺 lease 处终止。第一次按协议 JSON 直接还原时，模型规范 JSON 相等但内存中 horizon 的 tuple 已变 list。保留首败后，消费前工厂改用原 action_horizons 与共享参数函数恢复原生类型，并逐项比对发行协议的规范字段。两槽的最终 TaskContract 对象及 model_dump_json 字节都与冻结编译器实际所得相等。对应占位时钟下的模型摘要分别为 000d0828053af264e3e2c76b804e928bd0f79bdfa212cc526349da72d961df01 和 20251941601fb6ea136370d1ad50222c53b7b302d2a22573af0cd24e28615b25。校准帧只检验合同编译路径，未作新作业的观测；没有构造现场身份或签发 VisualOriginalPlan。

**两类工厂的界限。** 开发训练协议有独立 schema，原教师工厂在软件预检中对两份真实协议均返回 registered operational calibration protocol required。其 _create 原本会建立输出目录、SQLite 库和 worker；后续执行才写 claim、create_job，再进入 RESET。本次仅使用纯训练准备工厂，未进入这些操作。要继续到真实启动，仍需一条有授权的训练所有者事务，以协议中的固定身份和装配类型实际建立并校核同一 worker/job/lease/后端，在同次曝光和原 PRE/FEEDBACK 保护通过后才可推进。原冻结代保持原字节，更新的管理和合同参数代码属于本轮开发适配层。

**复核。** 两次独立验收分别从真实协议构造任务并运行 CLI，确认不同占位时钟不改变静态参数、原停止策略和八阶段顺序。跨槽、错误父批/代际/标签、改写后端类型和角色的负控均拒绝。重复发行保持三份新原件 inode、mtime 和字节。以项目虚拟环境 Python -B，从工作树根目录设置 PYTHONPATH=.:src、OPENBLAS_NUM_THREADS=1 后运行本目录 verify.py；冻结编译器实证见 native-corrected-1/2.json，原失败及修订见 contract-amendment.json。两槽未消费；原生动作、曝光、硬件和正式评分均为零。
