# 原生 collection 工厂的训练资源选择

基线 3bd33e29。正常 NativeCollectionApplication.run_from_worker 现调用 select_startup_resources；同一结果提供实际 initialize 的配置、实际 RESET 的场景，以及原合同构造使用的 task_id / plan_id。普通作业继续使用通用后端、S01 和原命名。开发训练选择需要显式 registered_training_slot 和固定 run；缺任一项、双摘要错配、错误角色、场景或端翼资产均在初始化前拒绝。

两个测试作业字段来自真实只读发行物，场景选择测试使用显式软件夹具。以 -I -S 从父运行树导入原端翼 RegisteredAssemblyBackend，原 check_tree 核全量库存、校准清单与 XML 字节，再调用正常类的同一资源选择方法。fit-a/b 均实际构造正确后端；model、data 均为空，输出目录无写入，未调用 initialize、RESET 或捕获。核到质量、初始中心、yaw、320×240、种子、固定场景及任务/计划。普通对照实际构造 MuJoCoPhysicsBackend、S01 和原 job/application 身份。软件负控每槽覆盖错 manifest、跨槽、错资产、错角色和缺训练显式标记。未创建 live app、数据库、租约或签名。

首次检查误用了其他研究家族的 verify_build，原 stderr 保留。依 build-amendment 改为训练登记方原用的 SHA 固定锁与 check_tree 校验；锁还必须为 g1.training.prepare-only-runtime.v1 且 dispatch_ready=false。修正后双槽与普通对照通过。

端翼构造已解决，授权执行仍有两处具体前置。原 prepare_once 会声明作业并生成其自己的 run/job，现有真实训练发布方还未移交允许消费的同一作业和通过原来源核查的 recipe。即使交接完成，原 native digest 对 JSON 使用紧凑分隔符，原训练角色/assignment 摘要使用默认空格。两槽在完全相同的 Python 字段上实际得到不同 SHA，详见 result-overlay.json。给定训练发布件时，run_from_worker 在初始化前保留该拒绝；即便以后解决摘要，还须跨越 prepare-only 父构建的独立发行边界。没有以任一摘要替代另一项，也没有测定现场跟踪或安全许可。本轮只能证明资源参数阶段。

覆盖层为不可派发的本地派生代。以当前目录源码执行 build_overlay.py 并传入本地输出目录，SHA 地址见 overlay-id.txt；重新构建得到相同地址和字节。验证时从原父 runtime-source 目录使用项目 Python 3.12 -I -S -B 运行本轮 verify.py，唯一参数为覆盖层根目录。脚本从覆盖层导入 collection 工厂与资源选择源码，其他依赖由父树提供，签名来源适配器仅随层封装。覆盖层结果与直接加载当前源字节一致。原运行树与已发批次保持原 SHA。
