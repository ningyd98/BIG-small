# 失败收尾的只读测试观察

真实 execute_once 结束后 _live 会拒绝访问已关闭的 owner。保留 closed-owner-red.stderr。只在进入前借用同一 live 对象以读其收尾记录，不修改生产 owner 或校核。重新运行在独立临时域，物理次数为零。
