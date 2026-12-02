# 原 UTC 节点复验启动

复核了 807b2650 下 746 个 `src`、`tests` 和项目 pytest 配置的 Git 文件，保留原 UTC nodeid、业务断言、`final_new23` 和三个场景。新监督器把完整节点的外层墙钟设为 3,600 秒，结束后核对原 JUnit、原场景证书和真实资源清理。旧 900 秒超时回执继续保留。

本次 SQLite 原节点已收集为单一 testcase。启动回执的 120 秒采样观察到实际测试进程仍在运行，进入第一个偏移场景 `sqlite-1`。原内存节点的启动条件为 SQLite 的完整成功终态及三段证明。本回执的范围是软件进程启动与现场采样。[启动回执](launch.public.json)

同一 SQLite 进程在 900.058 秒的采样中首次同时出现 `sqlite-1` 和 `sqlite1`。后者是原测试在首段运行返回后创建的 UTC 向前偏移场景。此时仍在运行原 testcase，尚未生成终态 JUnit，内存试次尚未启动。[第二段采样](second-stage.public.json)
