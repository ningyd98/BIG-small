# 复采后的来源解码耗时

对一次独立开发会话的 owner 线程剖析得到 5.316 秒、约 1665 万次调用。启动记录的 _load 被调用 278 次，含子调用 1.360 秒，其中已解析 JSON 的递归检查及复制 _plain 含子调用约 1.035 秒。仓库读取、路由、解码及规范化耗时有嵌套，不能相加。剖析会增加耗时；本次在 PRECONDITION 通过后以 coherent current worker publication unavailable 停止。上轮未剖析的 SafetyShield 超时仍单列。两个进程从同一原始性能记录得到一致结果。无动作、远程、正式及硬件。
