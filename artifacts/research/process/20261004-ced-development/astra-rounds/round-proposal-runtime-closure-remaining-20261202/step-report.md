# 剩余闭包逐项复验

首个 SQLite writer 节点按固定参数启动一次，关闭 pytest 定时全线程转储并保留外部 900 秒墙钟上限。核对 46 项输入，实际 146.160 秒退出 0。JUnit 仅含原节点，结果通过，进程全部退出。历史 SIGSEGV 保留原记录。

第二个内存 UTC 节点采用相同的监控条件，900.015 秒到达外部上限并收到 SIGTERM。未生成 JUnit，进程全部退出。最后一笔采样在 870.010 秒，进程累计 CPU 870.710 秒。原冻结记录中的 SIGSEGV 和本次外部超时均留存，节点仍为无结论。

终态发布确认超时的原节点在 241.471 秒退出 0，唯一 JUnit 用例通过，无外部超限或剩余进程。

SQLite UTC 节点按原计划单次启动，在 900.023 秒达到外部上限并收到 SIGTERM，未生成 JUnit，进程全部退出。末次采样时主线程仍累计 CPU，补充采样核对了在用 SQLite 文件上的匹配锁，节点仍为无结论。

另独立对账冻结队列的 16 个失败节点。每个节点均有后续的通过 JUnit，含文档审计、F20、Phase 8、协议分配、租约交接和 T2 资源。五个历史无结论中，memory writer、SQLite writer 和终态发布确认超时节点现有通过回执，两个 UTC 节点尚无通过终态。

各复验的来源与版本分别记录。原 5,119 项历史队列的通过、失败、跳过与无结论统计留在原台账。

[Astra 计划](plan.md) · [SQLite writer 回执](sqlite-writer.public.json) · [内存 UTC 超时回执](memory-utc-timeout.public.json) · [终态确认回执](confirmation-timeout.public.json) · [SQLite UTC 超时回执](sqlite-utc-timeout.public.json) · [原失败逐项对账](historical-retest-coverage.public.json)
