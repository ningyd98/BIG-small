# 扩展回归的本机回环隔离

直接运行扩展集时，前 20 项完成并通过。第 21 项在创建 `127.0.0.1` 测试 HTTP socket 时失败，单独复现为 `PermissionError: [Errno 1] Operation not permitted`。又一项通过后进程停止推进。以实测 PID、父进程和启动标识核实原进程，先发送 SIGINT，进程仍等待，随后只对同一进程发送 SIGTERM。原监督退出码为 143，完整 JUnit 未生成。[Astra 计划与原始输入摘要](plan.md)

新网络命名空间仅启用 `lo`，没有 IPv4 或 IPv6 默认路由，子进程同属该命名空间。测试前验证了回环 HTTP 请求与响应、Unix socketpair、asyncio 跨线程唤醒及三类非回环通信和主机 Unix socket 路径的拒绝。两项精确 pytest 均通过，覆盖原真实 HTTP 节点和按收集顺序紧随其后的 FastAPI TestClient 节点。

同一环境完整收集到原顺序的 283 项。首个原生渲染测试 setup 通过后，MuJoCo EGL 初始化在创建显示设备时触发 SIGSEGV，子进程退出 `-11`。该次只有一个 setup 阶段回执，保留原堆栈、源码和测试顺序。后继验证独立处理 EGL 设备选择。[原始失败与网络对照摘要](diagnostic.public.json) · [EGL 后继计划](../round-proposal-rgbd-vector-mask-loopback-egl-20261203/plan.md)
